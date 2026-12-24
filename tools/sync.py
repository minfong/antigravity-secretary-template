#!/usr/bin/env python3
"""跨裝置同步：進度只有一份正本（你自己的私人 Git repo），裝置只是終端。

只用 Python 標準函式庫和 git。設計重點：
- 每台裝置只寫自己的事件檔（workspace/events/<裝置>.jsonl），所以同時寫也不會衝突。
- 其他檔案真的衝突時，採用遠端版，本機版另存到 workspace/conflicts/，兩邊都不會遺失。
- 上傳前一律確認遠端不是公開 repo，並跳過疑似含金鑰或身分證字號的檔案。
- 沒跑過 setup 的裝置，hook 什麼都不做。
"""
import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "workspace" / "events"
CONFLICTS = "workspace/conflicts"
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_SCAN_BYTES = 5 * 1024 * 1024
LOCK_STALE_SECONDS = 600
PUSH_ATTEMPTS = 4

HOOK_FILES = {
    "tools/hooks/antigravity.json": ".agents/hooks.json",
    "tools/hooks/claude.json": ".claude/settings.json",
}

SECRET_PATTERNS = [
    ("私鑰", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS 金鑰", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub 權杖", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("Google 金鑰", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("API 金鑰", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("Slack 權杖", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
]
TW_ID = re.compile(r"(?<![A-Za-z0-9])[A-Z][12]\d{8}(?!\d)")
TW_ID_LETTERS = "ABCDEFGHJKLMNPQRSTUVXYWZIO"


class SyncError(Exception):
    """可以直接給使用者看的錯誤。"""


# ---------- git ----------

def git(*args, check=True, interactive=False, timeout=90):
    env = dict(os.environ)
    if not interactive:
        # hook 在背景跑，沒人能回答登入提示，寧可失敗也不要卡住。
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GCM_INTERACTIVE"] = "never"
        env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    try:
        result = subprocess.run(
            ["git", "-c", "commit.gpgsign=false", *args],
            cwd=ROOT, env=env, timeout=timeout,
            stdin=None if interactive else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except FileNotFoundError:
        raise SyncError("找不到 git，請先安裝。")
    except subprocess.TimeoutExpired:
        raise SyncError(f"git {args[0]} 超過 {timeout} 秒沒有回應。")
    if check and result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise SyncError(f"git {args[0]} 失敗：{redact(detail)}")
    return result


def redact(text):
    """錯誤訊息可能帶著含密碼的網址。"""
    return re.sub(r"(\w+://)[^/@\s]+@", r"\1***@", text)


def git_text(*args, **kwargs):
    return git(*args, **kwargs).stdout.decode("utf-8", "replace").strip()


def git_paths(*args):
    raw = git(*args).stdout
    return [os.fsdecode(p) for p in raw.split(b"\0") if p]


def has_ref(ref):
    return git("rev-parse", "--verify", "-q", ref, check=False).returncode == 0


def is_repo_root():
    result = git("rev-parse", "--show-toplevel", check=False)
    if result.returncode:
        return False
    return Path(result.stdout.decode("utf-8", "replace").strip()).resolve() == ROOT


def git_dir():
    path = Path(git_text("rev-parse", "--git-common-dir"))
    return path if path.is_absolute() else ROOT / path


def identity_args():
    """沒設定過 git 姓名信箱的電腦也要能存檔。"""
    if git("config", "user.email", check=False).returncode == 0:
        return []
    return ["-c", "user.name=secretary-sync", "-c", "user.email=secretary-sync@localhost"]


# ---------- 裝置設定（放在 .git 裡，不會被同步） ----------

def load_config():
    if not is_repo_root():
        return None
    try:
        return json.loads((git_dir() / "secretary-sync.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def require_config():
    config = load_config()
    if not config:
        raise SyncError("這台裝置還沒啟用同步。請對秘書說「設定跨裝置同步」，或看 docs/device-sync.md。")
    return config


class Lock:
    """避免兩個對話同時收尾時互相踩到。"""

    def __init__(self, wait=30):
        self.path = git_dir() / "secretary-sync.lock"
        self.wait = wait

    def __enter__(self):
        deadline = time.time() + self.wait
        while True:
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except (FileExistsError, PermissionError):
                try:
                    stale = time.time() - self.path.stat().st_mtime > LOCK_STALE_SECONDS
                except FileNotFoundError:
                    continue
                if stale:
                    self.path.unlink(missing_ok=True)
                elif time.time() > deadline:
                    raise SyncError("另一個對話正在同步，稍後會再試。")
                else:
                    time.sleep(0.3)

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


# ---------- 安全檢查 ----------

def web_url(remote):
    """把 remote 換成網頁位址；本機路徑回傳 None。"""
    if re.match(r"^(file://|/|\.|[A-Za-z]:[\\/]|\\\\)", remote):
        return None
    scp = re.match(r"^(?:[^@/]+@)?([^:/]+):(?!//)(.+)$", remote)
    if scp:
        host, path = scp.groups()
    else:
        parts = urlsplit(remote)
        host, path = parts.hostname or "", parts.path
        if parts.port and parts.scheme in ("http", "https"):
            host = f"{host}:{parts.port}"
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    return f"https://{host}/{path}"


def ensure_origin_private():
    """檢查實際會上傳到的每個位置（push 網址可以和下載網址不同）。"""
    for remote in git_text("remote", "get-url", "--push", "--all", "origin").splitlines():
        ensure_private(remote)


def ensure_private(remote):
    """不登入也讀得到就是公開。無法確認時也不上傳。"""
    url = web_url(remote)
    if url is None:
        return
    probe = f"{url}.git/info/refs?service=git-upload-pack"
    try:
        # -q 要放第一個：不讀使用者的 .curlrc，確保真的是未登入狀態。
        result = subprocess.run(
            ["curl", "-q", "-s", "-L", "-m", "20", "-o", os.devnull, "-w", "%{http_code}", probe],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30,
        )
        code = result.stdout.decode("ascii", "replace").strip()
    except (OSError, subprocess.TimeoutExpired):
        code = ""
    if code == "200":
        raise SyncError(f"{url} 是公開 repo，任何人都看得到，所以不上傳。請改用私人 repo。")
    if code not in ("401", "403", "404"):
        raise SyncError(f"無法確認 {url} 是不是私人 repo（可能沒有網路），先不上傳。")


def is_tw_id(text):
    number = TW_ID_LETTERS.index(text[0]) + 10
    digits = [number // 10, number % 10] + [int(c) for c in text[1:]]
    weights = [1, 9, 8, 7, 6, 5, 4, 3, 2, 1, 1]
    return sum(d * w for d, w in zip(digits, weights)) % 10 == 0


def problem_in(path):
    """回傳不該上傳的原因；沒問題回傳 None。只講類型，不複述內容。"""
    full = ROOT / path
    if full.is_symlink() or not full.is_file():
        return None
    size = full.stat().st_size
    if size > MAX_FILE_BYTES:
        return "檔案超過 50 MB"
    if size > MAX_SCAN_BYTES:
        return None
    text = full.read_bytes().decode("utf-8", "ignore")
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            return f"疑似含{name}"
    if any(is_tw_id(m.group()) for m in TW_ID.finditer(text)):
        return "疑似含身分證字號"
    return None


# ---------- 同步 ----------

def commit_local(config):
    """把本機變更存成一筆；有疑慮的檔案留在本機並回傳警告。"""
    git("add", "-A")
    has_head = has_ref("HEAD")
    changed = git_paths("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=d", "-z")
    held = [(p, reason) for p in changed if (reason := problem_in(p))]
    for path, _ in held:
        if has_head:
            git("reset", "-q", "--", path)
        else:
            git("rm", "-q", "--cached", "--", path)
    if git("diff", "--cached", "--quiet", check=False).returncode:
        git(*identity_args(), "commit", "-q", "-m", f"同步：{config['device']}")
    return [f"沒有上傳 {path}：{reason}。" for path, reason in held]


def merge_remote(config):
    """合併遠端。衝突時採用遠端版，本機版另存一份。"""
    upstream = f"origin/{config['branch']}"
    if not has_ref(upstream):
        return []
    marker = git_dir() / "secretary-sync.merging"
    marker.touch()
    result = git(*identity_args(), "merge", "-q", "--no-edit", upstream, check=False)
    if result.returncode == 0:
        marker.unlink()
        return []
    if not has_ref("MERGE_HEAD"):
        marker.unlink()
        detail = redact(result.stderr.decode("utf-8", "replace").strip())
        raise SyncError(f"無法合併其他裝置的進度：{detail}")

    stages = {}
    for entry in git_paths("ls-files", "-u", "-z"):
        meta, path = entry.split("\t", 1)
        stages.setdefault(path, set()).add(int(meta.split()[2]))
    folder = f"{CONFLICTS}/{datetime.now():%Y%m%d-%H%M%S}-{config['device']}"
    saved = []
    for path, present in stages.items():
        if 3 in present:
            if 2 in present:
                copy = ROOT / folder / path
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(git("show", f":2:{path}").stdout)
                saved.append(path)
            git("checkout", "--theirs", "--", path)
            git("add", "--", path)
        elif 2 in present:
            git("checkout", "--ours", "--", path)
            git("add", "--", path)
        else:
            git("rm", "-q", "--cached", "--ignore-unmatch", "--", path)
    if saved:
        git("add", "-f", "--", folder)
    git(*identity_args(), "commit", "-q", "--no-edit")
    marker.unlink()
    return [f"兩台裝置都改了 {p}，已採用遠端版，本機版存在 {folder}/{p}。" for p in saved]


def check_ready(config):
    branch = git_text("symbolic-ref", "--short", "-q", "HEAD", check=False)
    if branch != config["branch"]:
        raise SyncError(f"目前不在 {config['branch']} 分支，這次不同步。")
    if git("remote", "get-url", "origin", check=False).returncode:
        raise SyncError("找不到遠端 repo（origin），請重新設定同步。")
    private = git_dir()
    if (private / "rebase-merge").exists() or (private / "rebase-apply").exists():
        raise SyncError("有一個 git rebase 還沒做完，請先完成或取消。")
    if has_ref("MERGE_HEAD"):
        if not (private / "secretary-sync.merging").exists():
            raise SyncError("有一個 git 合併還沒做完，請先完成或取消。")
        git("merge", "--abort")  # 上次同步到一半被中斷，重來一次


def sync(config, interactive=False):
    """存檔、合併、上傳。回傳要告訴使用者的警告。"""
    with Lock():
        check_ready(config)
        warnings = commit_local(config)
        for _ in range(PUSH_ATTEMPTS):
            try:
                git("fetch", "-q", "origin", interactive=interactive)
            except SyncError as error:
                raise SyncError(f"連不上遠端，進度先存在這台裝置，下次會補傳。（{error}）")
            warnings += merge_remote(config)
            upstream = f"origin/{config['branch']}"
            if has_ref(upstream) and git_text("rev-parse", upstream) == git_text("rev-parse", "HEAD"):
                return warnings
            ensure_origin_private()
            push = git("push", "-q", "origin", f"HEAD:refs/heads/{config['branch']}",
                       check=False, interactive=interactive)
            if push.returncode == 0:
                return warnings
            detail = redact(push.stderr.decode("utf-8", "replace").strip())
            if not re.search(r"fetch first|non-fast-forward|cannot lock ref|stale info", detail):
                raise SyncError(f"上傳失敗，進度先存在這台裝置：{detail}")
        raise SyncError("其他裝置一直在更新，這次沒傳上去，下次會補傳。")


# ---------- 事件 ----------

def add_event(config, kind, **fields):
    event = {
        "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "device": config["device"], "type": kind,
        **{k: v for k, v in fields.items() if v},
    }
    EVENTS.mkdir(parents=True, exist_ok=True)
    with open(EVENTS / f"{config['device']}.jsonl", "a", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def read_events():
    events = []
    for path in sorted(EVENTS.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
                datetime.fromisoformat(event["time"])
                event["device"], event["type"]
            except (ValueError, KeyError, TypeError):
                continue  # 一行壞掉不該讓整份進度讀不出來
            events.append(event)
    return sorted(events, key=lambda e: datetime.fromisoformat(e["time"]))


def open_tasks(events):
    tasks = {}
    for event in events:
        if event["type"] == "task_add":
            tasks[event["id"]] = {"id": event["id"], "text": event.get("text", ""),
                                  "project": event.get("project"), "claims": [], "done": False}
    for event in events:
        task = tasks.get(event.get("id"))
        if not task:
            continue
        if event["type"] == "task_claim" and event["device"] not in task["claims"]:
            task["claims"].append(event["device"])
        elif event["type"] == "task_release":
            task["claims"] = [d for d in task["claims"] if d != event["device"]]
        elif event["type"] == "task_done":
            task["done"] = True
    return [t for t in tasks.values() if not t["done"]]


def status_text(config):
    events = read_events()
    lines = [f"這台裝置：{config['device']}"]
    latest = {}
    for event in events:
        if event["type"] == "handoff":
            latest[event.get("project")] = event
    for event in sorted(latest.values(), key=lambda e: e["time"], reverse=True)[:3]:
        when = datetime.fromisoformat(event["time"]).astimezone()
        lines.append(f"接續卡｜{event.get('project') or '未分類'}｜{when:%m-%d %H:%M}｜{event['device']}")
        lines.append(f"  做到：{event.get('text', '')}")
        if event.get("next"):
            lines.append(f"  下一步：{event['next']}")
        if event.get("blocked"):
            lines.append(f"  卡住：{event['blocked']}")
    if not latest:
        lines.append("還沒有接續卡。")
    tasks = open_tasks(events)
    if tasks:
        lines.append(f"未完成任務 {len(tasks)} 件：")
    for task in tasks[:15]:
        who = f"（{'、'.join(task['claims'])} 進行中）" if task["claims"] else ""
        if len(task["claims"]) > 1:
            who += " ⚠ 兩台裝置都認領了"
        project = f"[{task['project']}] " if task["project"] else ""
        lines.append(f"  {task['id']} {project}{task['text']}{who}")
    conflicts = [p for p in (ROOT / CONFLICTS).rglob("*") if p.is_file()]
    if conflicts:
        lines.append(f"⚠ 有 {len(conflicts)} 個檔案兩邊都改過，等待整合：")
        lines += [f"  {p.relative_to(ROOT).as_posix()}" for p in conflicts[:10]]
    return "\n".join(lines)


# ---------- 指令 ----------

def install_hooks():
    notes = []
    for source, target in HOOK_FILES.items():
        wanted = (ROOT / source).read_text(encoding="utf-8")
        path = ROOT / target
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write(wanted)
        elif "tools/sync.py" not in path.read_text(encoding="utf-8"):
            notes.append(f"{target} 已存在，沒有覆蓋。請把 {source} 的內容併進去。")
    return notes


def cmd_setup(args):
    fresh = not is_repo_root()
    if fresh:
        if not args.remote:
            raise SyncError("請加上 --remote 和你的私人 repo 網址。")
        ensure_private(args.remote)
        git("init", "-q", "-b", "main")
    if args.remote:
        ensure_private(args.remote)
        known = git("remote", "get-url", "origin", check=False).returncode == 0
        git("remote", "set-url" if known else "add", "origin", args.remote)
    if git("remote", "get-url", "origin", check=False).returncode:
        raise SyncError("請加上 --remote 和你的私人 repo 網址。")
    ensure_origin_private()

    branch = git_text("symbolic-ref", "--short", "-q", "HEAD", check=False)
    if not branch:
        raise SyncError("目前不在任何分支上，請先切回 main。")
    git("fetch", "-q", "--prune", "origin", interactive=True, timeout=300)
    upstream = f"origin/{branch}"
    if has_ref(upstream) and (
        not has_ref("HEAD") or git("merge-base", "HEAD", upstream, check=False).returncode
    ):
        raise SyncError("遠端已經有內容。第二台裝置請用 git clone 下載那個 repo，再到裡面跑 setup。")

    old = load_config()
    if old and not args.device:
        device = old["device"]
    else:
        name = re.sub(r"[^\w-]+", "-", args.device or "device").strip("-") or "device"
        device = f"{name}-{secrets.token_hex(2)}"
    config = {"device": device, "branch": branch}
    notes = install_hooks()
    (git_dir() / "secretary-sync.json").write_text(
        json.dumps(config, ensure_ascii=False), encoding="utf-8")
    warnings = sync(config, interactive=True)
    print(f"同步已啟用，這台裝置叫 {device}。")
    for line in notes + warnings:
        print(f"⚠ {line}")


def cmd_off(args):
    (git_dir() / "secretary-sync.json").unlink(missing_ok=True)
    print("這台裝置已停止同步，檔案都還在。")


def cmd_sync(args):
    config = require_config()
    for line in sync(config):
        print(f"⚠ {line}")
    print("同步：完成。")
    print(status_text(config))


def cmd_status(args):
    print(status_text(require_config()))


def cmd_note(args):
    add_event(require_config(), "note", project=args.project, text=args.text)
    print("已記錄。")


def cmd_handoff(args):
    add_event(require_config(), "handoff", project=args.project, text=args.text,
              next=args.next, blocked=args.blocked)
    print("已寫接續卡。")


def cmd_task(args):
    config = require_config()
    if args.action == "add":
        event = add_event(config, "task_add", id=secrets.token_hex(3),
                          text=args.value, project=args.project)
        print(f"已新增任務 {event['id']}。")
        return
    task = next((t for t in open_tasks(read_events()) if t["id"] == args.value), None)
    if not task:
        raise SyncError(f"沒有未完成的任務 {args.value}。")
    others = [d for d in task["claims"] if d != config["device"]]
    if args.action == "claim" and others and not args.force:
        raise SyncError(f"{'、'.join(others)} 正在做這件事。確定要一起做再加 --force。")
    add_event(config, f"task_{args.action}", id=args.value)
    print({"claim": "已認領。", "release": "已放開。", "done": "已完成。"}[args.action])


def cmd_hook(args):
    """給 AI 工具自動呼叫。任何錯誤都只回報，不擋住使用者工作。"""
    text = ""
    try:
        config = load_config()
        if config:
            warnings, state = [], "同步：完成。"
            try:
                warnings = sync(config)
            except SyncError as error:
                state = f"⚠ 同步：未完成。{error}"
            lines = [state] + [f"⚠ {w}" for w in warnings]
            if args.event == "start":
                text = "\n".join(lines + [status_text(config)])
            elif len(lines) > 1 or state.startswith("⚠"):
                text = "\n".join(lines)
        elif args.event == "start":
            text = "同步：這台裝置還沒啟用。需要的話，對秘書說「設定跨裝置同步」。"
    except Exception as error:  # noqa: BLE001 — hook 失敗不能影響對話
        text = f"⚠ 同步：未完成。{error}"

    if args.tool == "antigravity":
        reply = {}
        if text and args.event == "start":
            reply = {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
        print(json.dumps(reply, ensure_ascii=False))
    elif args.event == "start":
        print(text)
    elif text:
        print(json.dumps({"systemMessage": text}, ensure_ascii=False))


def build_parser():
    parser = argparse.ArgumentParser(description="秘書資料夾的跨裝置同步")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("setup", help="在這台裝置啟用同步")
    p.add_argument("--device", help="裝置名稱，例如 home-mac")
    p.add_argument("--remote", help="你的私人 repo 網址")
    p.set_defaults(run=cmd_setup)

    commands.add_parser("off", help="這台裝置停止同步").set_defaults(run=cmd_off)
    commands.add_parser("sync", help="立刻下載並上傳").set_defaults(run=cmd_sync)
    commands.add_parser("status", help="看接續卡和任務，不連網").set_defaults(run=cmd_status)

    p = commands.add_parser("note", help="記一筆進度")
    p.add_argument("text")
    p.add_argument("--project")
    p.set_defaults(run=cmd_note)

    p = commands.add_parser("handoff", help="寫接續卡")
    p.add_argument("text", help="做到哪")
    p.add_argument("--project")
    p.add_argument("--next", help="下一步")
    p.add_argument("--blocked", help="卡住什麼")
    p.set_defaults(run=cmd_handoff)

    p = commands.add_parser("task", help="任務：add、claim、release、done")
    p.add_argument("action", choices=["add", "claim", "release", "done"])
    p.add_argument("value", help="任務內容（add）或任務代號")
    p.add_argument("--project")
    p.add_argument("--force", action="store_true")
    p.set_defaults(run=cmd_task)

    p = commands.add_parser("hook", help="給 AI 工具自動呼叫")
    p.add_argument("event", choices=["start", "stop"])
    p.add_argument("tool", choices=["claude", "antigravity"])
    p.set_defaults(run=cmd_hook)
    return parser


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    try:
        args.run(args)
    except SyncError as error:
        print(f"⚠ {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
