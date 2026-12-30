#!/usr/bin/env python3
"""Read-only local check for optional secretary task cards. Python 3.9+, no dependencies."""
import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
STAGES = ("none", "artifact", "verified", "observed", "consumed")
MODES = {"one_off": ("artifact", "verified"),
         "runtime": ("artifact", "verified", "observed"),
         "handoff": ("artifact", "verified", "consumed"),
         "runtime_handoff": ("artifact", "verified", "observed", "consumed")}
MAX_CARD_BYTES = 256 * 1024
MAX_ARTIFACT_BYTES = 50 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clean_string(value):
    return isinstance(value, str) and bool(value.strip())


def known_string(value):
    return clean_string(value) and value.strip() not in ("待補", "待確認", "待指定", "unknown", "UNKNOWN")


def instant(value):
    require(isinstance(value, str), "時間必須是含時區的 ISO 8601 字串")
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("時間格式不符 ISO 8601")
    require(t.utcoffset() is not None, "時間缺時區")
    return t


def finite(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def no_duplicate_pairs(pairs):
    result = {}
    for key, val in pairs:
        require(key not in result, "JSON 欄位重複")
        result[key] = val
    return result


def no_nonfinite(_):
    raise ValueError("JSON 不允許 NaN 或 Infinity")


def load_card(path):
    require(path.is_file() and not path.is_symlink(), "僅允許本機一般任務卡檔")
    require(path.stat().st_size <= MAX_CARD_BYTES, "任務卡過大")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicate_pairs,
                      parse_constant=no_nonfinite)


def artifact_hash(root, value):
    # Only explicit, ordinary worktree files within workspace. Never follow links.
    require(isinstance(value, str) and "\\" not in value and ":" not in value,
            "交付物路徑須為正斜線相對路徑")
    rel = PurePosixPath(value)
    require(not rel.is_absolute() and ".." not in rel.parts and len(rel.parts) > 1
            and rel.parts[0] == "workspace", "交付物只能在 workspace/ 內")
    path = root
    for part in rel.parts:
        require(not part.startswith(".") and part not in ("conflicts", "events")
                and not part.endswith((".pem", ".key")) and "credential" not in part.lower(),
                "不接受隱藏、衝突、憑證或事件檔")
        path = path / part
        require(not path.is_symlink(), "不接受符號連結")
    require(path.is_file(), "找不到一般交付檔")
    require(path.stat().st_size <= MAX_ARTIFACT_BYTES, "交付檔過大，改人工驗收")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def calculate_metrics(m):
    require(isinstance(m, dict), "metrics 必須為物件")
    counters = ("assigned", "accepted", "autonomous_accepted", "attempts", "tokens")
    for key in counters:
        x = m.get(key)
        require(x is None or (type(x) is int and x >= 0), f"metrics.{key} 須為非負整數或 null")
    n, q, qa, attempts = (m.get(k) for k in counters[:4])
    require(n is None or q is None or q <= n, "accepted 不可大於 assigned")
    require(qa is None or (q is not None and qa <= q), "自主合格件數不可大於合格件數")
    require(attempts is None or q is None or attempts >= q, "attempts 不可小於合格件數")
    for key in ("cost_total", "wall_hours", "gpu_hours"):
        require(m.get(key) is None or finite(m[key]), f"metrics.{key} 須為非負有限數字或 null")
    scope = m.get("cost_scope", "unknown")
    currency = m.get("cost_currency")
    require(scope in ("complete", "partial", "unknown"), "metrics.cost_scope 不符")
    require(currency is None or (isinstance(currency, str) and re.fullmatch(r"[A-Z]{3}", currency)),
            "metrics.cost_currency 須為三碼幣別或 null")
    require(scope != "complete" or (m.get("cost_total") is not None and currency),
            "完整成本須有金額與幣別")

    def per(a, b):
        return a / b if a is not None and b else None

    return {"acceptance_rate": per(q, n), "autonomous_rate": per(qa, n),
            "cost_per_accepted": per(m.get("cost_total"), q) if scope == "complete" else None,
            "cost_currency": currency, "cost_scope": scope,
            "accepted_per_wall_hour": per(q, m.get("wall_hours")),
            "tokens_per_accepted": per(m.get("tokens"), q),
            "gpu_hours_per_accepted": per(m.get("gpu_hours"), q)}


def check_card(card, root, filename, now):
    warnings = []
    require(isinstance(card, dict), "任務卡必須是 JSON 物件")
    require(type(card.get("schema_version")) is int and card["schema_version"] == 1, "schema_version 須為 1")
    for key in ("task_id", "project_id"):
        value = card.get(key)
        require(isinstance(value, str) and ID.fullmatch(value), f"{key} 格式不符")
    require(filename == card["task_id"] + ".json", "檔名須與 task_id 相同")
    for key in ("owner", "goal", "deliverable", "next_step"):
        require(clean_string(card.get(key)), f"{key} 必填")
    state, mode, stage = card.get("state"), card.get("mode"), card.get("verification_stage")
    require(state in ("planned", "in_progress", "blocked", "closed"), "state 不符")
    require(isinstance(mode, str) and mode in MODES, "mode 不符")
    require(stage in STAGES, "verification_stage 不符")
    require(card.get("blocked_reason") is None or clean_string(card.get("blocked_reason")), "blocked_reason 須為文字或 null")
    require(state != "blocked" or known_string(card.get("blocked_reason")), "blocked 必填原因")
    quality = card.get("quality")
    deployment = card.get("deployment")
    require(quality in ("not_evaluated", "met", "not_met", "not_applicable"), "quality 不符")
    require(deployment in ("not_deployed", "deployed", "not_applicable"), "deployment 不符")
    require(type(card.get("independent_review_required")) is bool, "獨立複審欄位須為布林值")

    criteria = card.get("acceptance")
    require(isinstance(criteria, list) and criteria, "須填至少一個驗收條件")
    names = set()
    for c in criteria:
        require(isinstance(c, dict) and clean_string(c.get("criterion")), "驗收條件必須有文字")
        require(c["criterion"] not in names, "驗收條件重複")
        names.add(c["criterion"])
        require(c.get("result") in ("pass", "fail", "pending"), "驗收條件 result 不符")
        require(c["result"] == "pending" or known_string(c.get("detail")), "驗收通過／失敗均須具體依據")

    items = card.get("evidence")
    require(isinstance(items, list), "evidence 須為陣列")
    revision = card.get("revision")
    require((revision is None and stage == "none") or known_string(revision),
            "有證據階梯時必須填確切版本")
    receipts = {}
    times = {}
    for e in items:
        require(isinstance(e, dict), "證據必須為物件")
        kind = e.get("kind")
        require(kind in STAGES[1:] and kind not in receipts, "證據種類不符或重複")
        require(STAGES.index(kind) <= STAGES.index(stage), "證據不能超出申報的階梯")
        require(e.get("revision") == revision, "證據版本不一致")
        require(known_string(e.get("actor")) and known_string(e.get("detail")), "證據須有具體驗證者及說明")
        at = instant(e.get("at"))
        require(at <= now, "證據時間晚於查核時間")
        times[kind] = at
        receipts[kind] = e
        if kind == "artifact":
            sha = e.get("sha256")
            require(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha), "交付物須填 SHA-256")
            require(artifact_hash(root, e.get("path")) == sha, "交付物雜湊不一致")
        if kind == "observed":
            require(known_string(e.get("run_id")), "自然執行須有 run_id")
        if kind == "consumed":
            require(known_string(e.get("receipt_id")), "接收須有 receipt_id")
            require(e["actor"].strip().casefold() != card["owner"].strip().casefold(), "接收證據須由實際接收方提供")
    require(stage == "none" or stage in receipts, "缺申報階梯的同版證據")
    for kind in STAGES[1:3]:
        if STAGES.index(kind) <= STAGES.index(stage):
            require(kind in receipts, "缺前一階段證據")
    if stage == "consumed" and mode in ("runtime", "runtime_handoff"):
        require("observed" in receipts, "正式流程需先有自然執行證據")
    ordered = [times[k] for k in STAGES[1:] if k in times]
    require(ordered == sorted(ordered), "驗收階梯時間倒置")
    if "verified" in receipts and card["independent_review_required"]:
        require(receipts["verified"]["actor"].strip().casefold() != card["owner"].strip().casefold(),
                "需要非主責驗證者")

    policy, sources = card.get("source_policy"), card.get("sources")
    require(policy in ("required", "not_required") and isinstance(sources, list), "來源政策或清單不符")
    assertive = stage in STAGES[2:] or state == "closed"
    reference = max(ordered) if assertive and ordered else now
    if policy == "required" and not sources:
        require(not assertive, "缺必要來源時間，不能驗收")
        warnings.append("必要來源待確認")
    if policy == "not_required":
        require(not sources, "有來源時 source_policy 須為 required")
    seen = set()
    for source in sources:
        require(isinstance(source, dict) and known_string(source.get("source_id")), "缺來源 ID")
        source_id = source["source_id"]
        require(source_id not in seen, "來源 ID 重複")
        seen.add(source_id)
        data, checked, ttl = (source.get(k) for k in ("data_as_of", "checked_at", "max_age_hours"))
        if data is None or checked is None or ttl is None:
            require(not assertive, "必要來源時間或上限未知，不能驗收")
            warnings.append("來源新鮮度待確認")
            continue
        data, checked = instant(data), instant(checked)
        require(finite(ttl) and ttl > 0, "max_age_hours 須為正數")
        require(data <= checked <= reference, "來源時間／查核時間與驗收時間順序不符")
        if (reference - data).total_seconds() / 3600 > ttl:
            require(not assertive, "必要來源已過期，不能驗收")
            warnings.append("來源已過期")

    if state == "closed":
        require(all(known_string(card[k]) for k in ("owner", "goal", "deliverable")), "結案不可用佔位內容")
        require(all(c["result"] == "pass" and known_string(c["criterion"]) for c in criteria), "未通過驗收清單，不可結案")
        require(not card.get("blocked_reason"), "有卡點不可結案")
        require(all(k in receipts for k in MODES[mode]), "未達此任務模式最低驗收階梯，不可結案")
        require(quality != "not_evaluated", "品質尚未評估，不可結案")
    if deployment == "deployed" and quality in ("not_evaluated", "not_met"):
        warnings.append("已部署但品質未達標／未評估，不代表可正式採用")

    metrics = calculate_metrics(card["metrics"]) if "metrics" in card else None
    return {"state": state, "verification_stage": stage, "quality": quality,
            "deployment": deployment, "warnings": warnings, "metrics": metrics}


def check_directory(root, now):
    """Validate card files without recursively reading projects or unrelated content."""
    records, errors = {}, []
    directory = root / "workspace" / "tasks"
    require(not (root / "workspace").is_symlink() and not directory.is_symlink(),
            "不讀取符號連結的工作區")
    if not directory.exists():
        return records, errors  # Upgraded older templates may not have the optional folder.
    require(directory.is_dir(), "workspace/tasks 必須是資料夾")
    for path in sorted(directory.glob("*.json")):
        try:
            result = check_card(load_card(path), root, path.name, now)
        except (OSError, ValueError, TypeError, OverflowError, RecursionError) as e:
            # OSError and JSON decoder messages can contain paths/input. Show only type
            # for system errors, parser errors and decoding failures.
            detail = str(e) if type(e) is ValueError else type(e).__name__
            errors.append((path.name, detail))
        else:
            records[path.name] = result
    return records, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", help="查核時間（ISO 8601，含時區；預設現在）")
    args = parser.parse_args()
    try:
        now = instant(args.as_of) if args.as_of else datetime.now(timezone.utc)
        records, errors = check_directory(ROOT, now)
    except (OSError, ValueError) as e:
        print(f"檢查失敗：{type(e).__name__}")
        return 1
    print(json.dumps({"checked": len(records) + len(errors), "valid": len(records),
                      "records": records, "errors": errors}, ensure_ascii=True, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
