"""用一個本機裸 repo 當遠端，模擬兩台裝置。跑法：python3 -m unittest discover tests"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
STATE = "workspace/projects/example-project/current_state.md"

spec = importlib.util.spec_from_file_location("sync", REPO / "tools" / "sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True).stdout.decode("utf-8")


def run(device, *args, ok=True):
    result = subprocess.run([sys.executable, "tools/sync.py", *args], cwd=device, capture_output=True)
    text = (result.stdout + result.stderr).decode("utf-8")
    if ok and result.returncode:
        raise AssertionError(text)
    return text


class TwoDevices(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = {"GIT_CONFIG_GLOBAL": str(self.tmp / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.remote = self.tmp / "remote.git"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.remote))
        # 第一台：像下載 ZIP 一樣，沒有 .git
        self.a = self.tmp / "裝置 A"
        files = git(REPO, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
        for name in filter(None, files):
            target = self.a / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / name, target)
        run(self.a, "setup", "--device", "home", "--remote", str(self.remote))
        self.b = self.tmp / "b"
        git(self.tmp, "clone", "-q", str(self.remote), str(self.b))
        run(self.b, "setup", "--device", "office")

    def test_whole_template_is_uploaded(self):
        self.assertEqual(git(self.a, "status", "--porcelain"), "")
        self.assertTrue((self.b / ".agents/hooks.json").exists())

    def test_alternating_five_times(self):
        for i in range(5):
            here, there = (self.a, self.b) if i % 2 == 0 else (self.b, self.a)
            run(here, "hook", "start", "claude")
            run(here, "handoff", f"第{i}步完成", "--project", "report", "--next", f"做第{i + 1}步")
            (here / STATE).write_text(f"現況 {i}\n", encoding="utf-8")
            run(here, "hook", "stop", "claude")
            seen = run(there, "hook", "start", "claude")
            self.assertIn(f"第{i}步完成", seen)
            self.assertIn(f"做第{i + 1}步", seen)
            self.assertEqual((there / STATE).read_text(encoding="utf-8"), f"現況 {i}\n")

    def test_simultaneous_writes_lose_nothing(self):
        def work(device, name):
            for i in range(6):
                run(device, "note", f"{name}{i}")
                run(device, "hook", "stop", "claude")
        threads = [threading.Thread(target=work, args=x) for x in ((self.a, "甲"), (self.b, "乙"))]
        [t.start() for t in threads]
        [t.join() for t in threads]
        for device in (self.a, self.b, self.a):
            run(device, "sync")
        for device in (self.a, self.b):
            text = "".join(p.read_text(encoding="utf-8") for p in (device / "workspace/events").glob("*.jsonl"))
            for name in ("甲", "乙"):
                for i in range(6):
                    self.assertEqual(text.count(f"{name}{i}"), 1)

    def test_same_file_conflict_keeps_both(self):
        (self.a / STATE).write_text("甲版\n", encoding="utf-8")
        (self.b / STATE).write_text("乙版\n", encoding="utf-8")
        run(self.a, "sync")
        self.assertIn("等待整合", run(self.b, "sync"))
        self.assertEqual((self.b / STATE).read_text(encoding="utf-8"), "甲版\n")
        copies = list((self.b / "workspace/conflicts").rglob("current_state.md"))
        self.assertEqual([c.read_text(encoding="utf-8") for c in copies], ["乙版\n"])
        self.assertIn("等待整合", run(self.a, "sync"))

    def test_edit_beats_delete(self):
        (self.a / STATE).unlink()
        run(self.a, "sync")
        (self.b / STATE).write_text("還在用\n", encoding="utf-8")
        run(self.b, "sync")
        run(self.a, "sync")
        self.assertEqual((self.a / STATE).read_text(encoding="utf-8"), "還在用\n")

    def test_daily_keeps_both_sides(self):
        daily = "workspace/projects/example-project/daily/2026-02-02.md"
        (self.a / daily).write_text("# 2026-02-02\n", encoding="utf-8")
        run(self.a, "sync")
        run(self.b, "sync")
        for device, line in ((self.a, "甲做的\n"), (self.b, "乙做的\n")):
            with open(device / daily, "a", encoding="utf-8") as file:
                file.write(line)
        run(self.a, "sync")
        run(self.b, "sync")
        text = (self.b / daily).read_text(encoding="utf-8")
        self.assertIn("甲做的", text)
        self.assertIn("乙做的", text)

    def test_offline_work_is_sent_later(self):
        moved = self.tmp / "away.git"
        self.remote.rename(moved)
        run(self.a, "handoff", "離線寫的")
        self.assertIn("未完成", run(self.a, "hook", "stop", "claude"))
        moved.rename(self.remote)
        run(self.a, "hook", "start", "claude")
        self.assertIn("離線寫的", run(self.b, "hook", "start", "claude"))

    def test_interrupted_merge_recovers(self):
        (self.a / STATE).write_text("甲版\n", encoding="utf-8")
        run(self.a, "sync")
        (self.b / STATE).write_text("乙版\n", encoding="utf-8")
        git(self.b, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "x")
        git(self.b, "fetch", "-q")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "merge", "origin/main"],
                       cwd=self.b, capture_output=True)
        self.assertIn("還沒做完", run(self.b, "sync", ok=False))
        (self.b / ".git/secretary-sync.merging").touch()
        self.assertIn("等待整合", run(self.b, "sync"))

    def test_task_claim_is_visible_on_other_device(self):
        code = run(self.a, "task", "add", "寫週報").split()[1].strip("。")
        run(self.a, "task", "claim", code)
        run(self.a, "sync")
        self.assertIn("進行中", run(self.b, "sync"))
        self.assertIn("正在做", run(self.b, "task", "claim", code, ok=False))
        run(self.b, "task", "done", code)
        run(self.b, "sync")
        self.assertNotIn("寫週報", run(self.a, "sync"))

    def test_secrets_stay_local(self):
        (self.a / "workspace/inbox/key.txt").write_text("ghp_" + "a" * 36, encoding="utf-8")
        (self.a / "workspace/inbox/id.txt").write_text("A" + "123456789", encoding="utf-8")
        (self.a / "workspace/inbox/ok.txt").write_text("一般內容", encoding="utf-8")
        text = run(self.a, "sync")
        self.assertIn("GitHub 權杖", text)
        self.assertIn("身分證字號", text)
        run(self.b, "sync")
        names = {p.name for p in (self.b / "workspace/inbox").iterdir()}
        self.assertIn("ok.txt", names)
        self.assertFalse(names & {"key.txt", "id.txt"})

    def test_antigravity_output_is_json(self):
        run(self.a, "handoff", "給另一台")
        self.assertEqual(json.loads(run(self.a, "hook", "stop", "antigravity")), {})
        reply = json.loads(run(self.b, "hook", "start", "antigravity"))
        self.assertIn("給另一台", reply["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_off_and_other_branch_do_nothing(self):
        git(self.a, "checkout", "-q", "-b", "side")
        self.assertIn("不同步", run(self.a, "hook", "stop", "claude"))
        run(self.b, "off")
        before = git(self.b, "rev-parse", "HEAD")
        (self.b / STATE).write_text("只在本機\n", encoding="utf-8")
        self.assertEqual(run(self.b, "hook", "stop", "claude"), "")
        self.assertEqual(git(self.b, "rev-parse", "HEAD"), before)

    def test_push_address_is_checked_too(self):
        # 連不到的網址無法確認是私人，所以不能上傳
        git(self.a, "remote", "set-url", "--push", "origin", "https://127.0.0.1:9/me/notes.git")
        run(self.a, "note", "x")
        self.assertIn("無法確認", run(self.a, "sync", ok=False))

    def test_second_zip_copy_is_refused(self):
        c = self.tmp / "c"
        shutil.copytree(self.a, c, ignore=shutil.ignore_patterns(".git"))
        self.assertIn("git clone", run(c, "setup", "--remote", str(self.remote), ok=False))


class PrivateCheck(unittest.TestCase):
    def test_web_url(self):
        want = "https://github.com/me/notes"
        for remote in ("https://github.com/me/notes.git", "https://user:tok@github.com/me/notes",
                       "git@github.com:me/notes.git", "ssh://git@github.com:22/me/notes.git"):
            self.assertEqual(sync.web_url(remote), want)
        for remote in ("/srv/x.git", "C:\\x.git", "C:/x.git", "file:///x.git", "\\\\nas\\x.git"):
            self.assertIsNone(sync.web_url(remote))

    def check(self, code):
        with mock.patch.object(sync.subprocess, "run", return_value=mock.Mock(stdout=code)):
            sync.ensure_private("https://github.com/me/notes.git")

    def test_only_confirmed_private_is_allowed(self):
        for code in (b"401", b"404"):
            self.check(code)
        for code in (b"200", b"000", b"502", b""):
            with self.assertRaises(sync.SyncError):
                self.check(code)

    @unittest.skipUnless(os.environ.get("SYNC_LIVE_TEST"), "需要直接連 GitHub")
    def test_live_github(self):
        with self.assertRaisesRegex(sync.SyncError, "是公開 repo"):
            sync.ensure_private("https://github.com/minfong/antigravity-secretary-template.git")
        # 私人與不存在的 repo，GitHub 對未登入者的回應相同
        sync.ensure_private("https://github.com/minfong/this-repo-does-not-exist-0.git")


if __name__ == "__main__":
    unittest.main()
