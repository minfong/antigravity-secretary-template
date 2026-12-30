---
name: weekly-review
description: 週回顧（loop 範例）。使用者說「週回顧／這週做了什麼／weekly review」時使用，也適合用 /automation 每週排程執行。
---
# 週回顧

這個 skill 會被排程在全新對話裡執行，所以不依賴任何對話記憶，全部從檔案讀。

1. 讀 `workspace/registry/projects.yaml` 取 active 專案。
2. 每個專案讀過去 7 天的 `daily/`，整理：完成了什麼、卡住什麼。
3. 讀 `workspace/decision_queue.md`：列出等待超過 7 天的席位。
4. 讀 `workspace/refs/loops.yaml`：列出 `last_ok` 過期的 loop。
5. 檢查 `as_of` 超過 14 天的 `current_state.md`。
6. 檢查已建立的任務卡，區分工作結案、品質達標與部署，列未驗收版本、卡點和資料過時的來源。
7. 把結果寫到 `workspace/reviews/weekly-review-YYYY-MM-DD.md`（只寫新檔；既有同日輸出不覆蓋，回報此次未產新件），格式：

```
# 週回顧 YYYY-MM-DD
## 本週完成
## 卡住／過時
## 等你裁決
## 下週建議 ≤3 件
```

8. 重新讀回完整輸出，確認資料範圍與實際核對結果，再在 `workspace/refs/loops.yaml` 的 `weekly-review` 項目更新 `last_ok`。資料不完整就記卡點、不冒充成功。
