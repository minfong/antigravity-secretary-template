---
name: loop-builder
description: 把例行工作變成排程 loop。使用者說「每天／每週都要做這件事」「幫我變成自動的」「排個提醒」「看一下 loop 有沒有在跑」時使用。
---
# Loop 建造器

Antigravity 有兩種排程（依官方文件 2026-12）：

| | `/automation` | `/schedule` |
|---|---|---|
| 適合 | 無人值守的例行工作（每天整理收件匣、每週回顧） | 這次對話內的提醒、稍後回來檢查 |
| 執行方式 | 每次開一個**全新對話**，不記得上一次 | 喚醒原本這個對話 |
| 平台 | 僅 Antigravity App | App、CLI、IDE |
| 注意 | 新建後預設**暫停**，要到 Automations 分頁打開；無人值守時需要核准的動作會自動被拒 | 屬於建立它的對話 |

## 步驟

1. **先判斷值不值得**：這件事有沒有明確的「做完＝」？結果誰看？做錯會怎樣？說不出來就先不要排程。
2. **寫成 skill**：loop 每次都是新對話，所以步驟必須完整寫在一個 skill 裡（沒有就先用 `skill-harvest` 建）。skill 只能動這個資料夾內的檔案，不可做需要核准的動作（寄信、刪檔）。無人看著的 loop 不要同時「讀外來內容」和「能對外傳送」。
3. **登記** `workspace/refs/loops.yaml`（照檔內格式）：`id`、`schedule`、`skill`、`goal`、`done_when`、`output`、`human_gate`、`status: proposed`。
4. **產生指令給使用者貼上**，例如：
   ```
   /automation 每週五下午 4 點（Asia/Taipei），用 weekly-review skill 做本週回顧，結果寫到 workspace/reviews/
   ```
   一次性或對話內的：`/schedule 30 分鐘後，檢查 workspace/inbox/ 有沒有新檔案並處理`
5. 提醒使用者：到 Automations 分頁先按 **Run Now** 測一次，確認內容、日期、來源及權限正確；使用者核准打開後，才把 `status` 改成 `active`。Run Now 是試跑，不能取代自然執行證據。
6. **健康檢查**：每個 loop 成功並核對完整輸出後才更新 `last_ok`；另外記實際資料日期、查核時點、是否為自然執行、版本和下游讀回（若需要）。無法驗證則寫明卡點，不得用空輸出、重播或舊資料當成功。`secretary` 總覽會列出超過兩個週期沒更新的 loop。
7. **退役**：不再需要的 loop，先在 Automations 分頁關掉，再把 `status` 改 `retired`（保留紀錄不刪）。

## 免費版注意

免費方案有每週額度上限。loop 先用固定規則和既有工具，不需要模型就不用；需要模型時選較省額度且能過驗收的版本、頻率能低就低（每天 1 次通常就夠），避免把額度耗在排程上。
