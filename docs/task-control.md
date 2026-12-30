# 任務控制台：有證據才結案

這是選用加強功能，第一次下載仍可完全用 Antigravity 的聊天介面，不需要終端機、不需要額外帳號、不必設定 Git。

## 5 分鐘練習（全部使用虛構資料）

設定完秘書後，對它說：

> 開一個「練習週報」專案。只用這個資料夾：甲週完成 6 件／預計 8 件、乙週完成 9 件／預計 10 件（都是虛構資料）。建立一張任務卡，指定你為主責，寫一段摘要，核對兩週完成率與分母，確認檔案真有寫入才回報。不要上網、寄信、部署或啟用排程。

它應建立專案、任務卡與摘要；先寫「預計做」，再用算式核對 75% 和 90%，記錄檔案及複核證據後才可結案。若只寫了草稿或只說已完成，要求重新讀檔核對。

「今天最重要的三件事？」應讀 active 專案和任務卡，只列下一步、未驗及等待你的決定。關掉對話再開新對話，問「上次做到哪？」，確認同一任務 ID、版本、下一步和卡點能接上。若不能接上，先修檔案，不要假設對話記憶會自動同步。

## 任務卡分工

每個有意義的多步任務在 `workspace/tasks/<task_id>.json` 只有一張正本，範本為 [workspace/templates/task.json](../workspace/templates/task.json)。使用英文小寫、數字及連字號組成穩定 ID。日誌寫執行歷史；專案快照只連任務卡，不複寫驗收數據。相同任務不要另起卡。簡單問答不用建卡。

| 欄位 | 用法 |
|---|---|
| `owner` | 一位主責（字串），交接時才改；另一 agent 讀同一版，不同時寫 |
| `goal` / `deliverable` | 這次真正要達成什麼，以及實際交付物在哪裡 |
| `state` | planned / in_progress / blocked / closed（結案是工作有了可核對結論，不等於模型達標） |
| `mode` | one_off（一次性）、runtime（正式流程）、handoff（其他接收方）、runtime_handoff（兩者） |
| `acceptance` | 事前固定每項 `criterion`；result 為 pending/pass/fail，驗證後補 `detail`。研究的任務驗收可以是「真實、完整報告正反結果」，不把模型勝負混入任務交付。 |
| `revision` | 此交付物的確切版號、commit 或雜湊；改版重驗。尚無交付物時為 null。 |
| `verification_stage` | none / artifact / verified / observed / consumed |
| `independent_review_required` | true 時至少要有非主責驗證者的 verified 證據（高風險、程式邏輯、研究裁定等建議 true；人可核對，也可另委託獨立 agent） |
| `quality` | not_evaluated / met / not_met / not_applicable；模型或流程品質與結案分開 |
| `deployment` | not_deployed / deployed / not_applicable；部署仍須獨立授權與核對，不可只靠填欄位 |
| `next_step` / `blocked_reason` | 目前下一步與卡點；blocked 必填原因，不自己繞過 |
| `source_policy` | not_required / required；需要外部資料才判斷真實時間與新鮮度 |

每一筆 `evidence` 如下（時間用含時區的 ISO 8601；不放敏感內容）：

```json
{
  "kind": "verified",
  "revision": "demo-v1",
  "actor": "另一位複審者",
  "at": "2026-01-01T09:00:00+08:00",
  "detail": "已重新計算示範週報的 6/8 = 75%"
}
```

artifact 證據另填 `path`（相對資料夾根目錄的 `workspace/...`）及 `sha256`（檔案實際雜湊）；不能取得版本或交付檔案時就保留 none 或待驗。有能力核對檔案而無終端機時，可由人工記下確切檔名、可識別版本、讀回時間與驗收說明；不能得到雜湊時不要編值，明記「人工讀檔、雜湊未驗」，選用程式檢查器不會放行這種缺雜湊的卡，但可採人工驗證流程。observed 必填自然執行 `run_id`；consumed 必填實際接收的 `receipt_id`，actor 是接收者，不是送出者。

### 階梯不是每件都要跑完

| 模式 | 最低驗收 |
|---|---|
| one_off | artifact + verified |
| runtime | artifact + verified + observed（同版真實自然執行） |
| handoff | artifact + verified + consumed（同版接收方讀回，無需假造自然排程） |
| runtime_handoff | 四種都要 |

不能靠假設補上 observed、consumed，或拿上一版收據當新版成功。尚未上線／尚未被下游消費，就如實說仍在驗證。送出、已產檔、測試通過、部署、自然班次、接收回讀分開說。重大改動需獨立複審，人工核准的權限不因測試而改變。**未達標的模型可以完成評估任務，但不可以把結案寫成上線或推薦使用。**

### 來源新鮮度

來源登記 `workspace/registry/sources.yaml` 是唯一來源清單；資料需要依期間與內容時間驗證，不能只看檔案修改時間或排程綠燈。有依賴來源的任務令 source_policy = required，把下表的欄位放入 sources 陣列，每個必要來源一筆：

```json
{
  "source_id": "demo-notes",
  "data_as_of": "2026-01-01T08:00:00+08:00",
  "checked_at": "2026-01-01T08:30:00+08:00",
  "max_age_hours": 24
}
```

最後驗收時間點的資料年齡超過上限，不能以已完成掩蓋。必要來源未知、沒查到原始資料、時區不明、日期不合或查驗晚於驗收時刻，就先標未驗。歷史結案使用當時的資料新鮮度；重新使用歷史資料作現在判斷時需要重新確認，不因此說歷史結案從未發生。

## 選用模型與成本驗收

先問「適合用固定規則、公式或現行工具嗎？」比對 CPU 基準與模型候選，先小批公開或虛構樣本；用同一批事前凍結的資料及標準驗收。沒有可信標註、獨立測試、清楚改善目標或授權額度，先不訓練／升級。若需要另一個 agent，可額外核對，不要同時用數個最貴模型猜答案。

任務卡可選擇添加 `metrics`（只填能取得的量），示意皆為虛構：

```json
{
  "assigned": 100,
  "accepted": 90,
  "autonomous_accepted": 70,
  "attempts": 105,
  "cost_total": 30,
  "cost_currency": "TWD",
  "cost_scope": "complete",
  "tokens": 50000,
  "wall_hours": 2,
  "gpu_hours": null
}
```

- accepted / assigned＝合格完成率；autonomous_accepted / assigned＝不用升級或人工重做的合格完成率。
- 成本／合格成果＝完整實付及歸屬成本 / accepted；包含所有嘗試、工具、重試、算力、人工複核與實際必要攤提。只知道部分費用時 cost_scope = partial，不能比較「完整單件成本」。零通過或費用未知時不硬算。兩邊同幣別、同品質、同統計範圍才能比較。
- 有效產能＝accepted / wall_hours。tokens / accepted 與 gpu_hours / accepted 只是資源強度，不是能力。
- 每個唯一任務只計一次（不把重試當更多成果）；重大錯誤與缺資料另列，不靠平均數掩蓋。以上公式不取代實際品質驗證。

## 選用：本機格式驗證器

可用既有 Python 3.9 以上（標準函式庫），不需要安裝其他套件、也不連網：

```sh
python3 tools/check_tasks.py
# Windows: py -3 tools/check_tasks.py
```

它讀取本資料夾的 `workspace/tasks/*.json` 以及明確列出的工作區交付檔案，核對欄位、ID、版號、資料時點、最低驗收階梯及雜湊、計算可得的指標。不寫檔、不啟動模型、不開排程。不會實際重跑外部流程、判斷數字真假、確認來源登記完整、掃描所有私密資料，或替人核准。**檢查通過不等於實際驗證或資安認證。**

## 跨 agent 交接（選用）

不必有 Claude Code／Codex 才能用秘書。已有者可在自己的本機資料夾開同一份 `AGENTS.md`，只傳必要的任務卡 ID、交接摘要與同版產物位置。平台不同時先確認讀到相同版本、安全規則和權限，讀不到就當未交接。禁止把整個私人資料夾自動貼給其他模型；資料外送或新服務須由使用者核准。

跨裝置只使用自己的私人 repo；[選用同步](device-sync.md) 的 task add/claim/done 是傳輸與認領協調，不是證據卡的結案證明，離線同時認領仍可能衝突。卡在 `workspace/tasks/` 的內容只應由主責寫；沒有同步時用普通檔案接續即可。
