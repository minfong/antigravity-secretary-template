---
name: secretary
description: 秘書總覽與首次設定。使用者問「今天要做什麼／給我總覽／哪個專案優先／目前狀況」或 workspace/INDEX.md 還有【】佔位文字時使用。單一專案的細部工作不用這個 skill。
---
# 秘書總覽

## A. 首次設定精靈（INDEX.md 有【】時必跑）

一次問一題，最多 6 題，每題給預設答案讓使用者只回「好」：

1. 怎麼稱呼你？主要做什麼工作？
2. 目前手上有哪幾件事（2–6 件）？每件一句話＋狀態（進行中／暫緩／已結束）。
3. 你希望秘書多主動？（只回答問題／完成後提醒下一步／主動提醒到期事項）
4. 有沒有固定要做的例行工作？（例：每週五週報、每天早上看信）
5. 有沒有一定要遵守的規則？（寫進 `規矩.md`）
6. 這台電腦和帳號是公務還是私人的？（預設：私人，只放公開或虛構資料。答公務就提醒先確認機關規定，結果寫進 `規矩.md`）

問完後：
- 填 `workspace/INDEX.md`（拿掉所有【】）。
- 每件事跑 `project-setup` skill 的步驟建專案（可批次）。
- 例行工作先記在 `workspace/refs/loops.yaml` 的 `proposed`，提醒使用者之後可以說「幫我變成自動的」。
- 刪除或改名 `workspace/projects/example-project/`（先問使用者）。
- 請使用者確認 Permission Preset 不是 Turbo，並指出 `docs/security-guide.md`。
- 最後用三行告訴使用者：建了什麼、怎麼用、下一步。

## B. 每日／隨時總覽

1. 讀 `workspace/registry/projects.yaml`，只取 `status: active`（必要時加 `warm`）。
2. 逐一讀這些專案的 `current_state.md`。`as_of` 超過 14 天的標「⚠ 過時」。
3. 讀 `workspace/decision_queue.md`，列出等裁決的席位與等了幾天。
4. 看 `workspace/inbox/` 有沒有未處理檔案（不含 `processed/`）。
5. 已啟用跨裝置同步時，跑 `python3 tools/sync.py status`（Windows 用 `py -3`），列出未完成任務和等待整合的檔案。
6. 看 `workspace/refs/loops.yaml`，列出 `last_ok` 超過預期週期兩倍的 loop；排程成功不代表資料新鮮，確認實際來源期間及輸出／下游讀回。
7. 若有 `workspace/tasks/*.json`，只看 active 專案的任務卡；先去重、列主責、卡點及尚未驗收的階梯、品質未達標與部署狀態。專案優先序由依賴、影響和期限決定；不要重派正在做的工作。

輸出格式（精簡）：

```
今日重點（≤3 件，依「離完成多近、卡多久」排序）
1. …
等你裁決：N 席（最久 X 天）
收件匣：N 個新檔
過時專案／異常 loop：…
待驗收任務：…（交付版本／卡點／下一步；沒有則略）
```

不要把每個專案全文貼出來；使用者要細節再展開。
