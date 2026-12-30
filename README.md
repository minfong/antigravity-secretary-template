# Antigravity 秘書範本（antigravity-secretary-template）

把 Google Antigravity 變成「專案秘書」的資料夾範本：專案清單、每個專案的進度快照、決策佇列、資料來源登記、收件匣，再加上任務分派與有證據的驗收、會自己長出 skill 和排程 loop 的工作流程。

- **免費版可用**：基本功能使用 Markdown／YAML／JSON，無須終端機、額外套件或 Git；Knowledge Work 介面的規則自動觸發仍需第一次手動確認。Python 驗收檢查器與跨裝置同步是選用功能。
- **不綁平台**：通用規則寫在 `AGENTS.md`、Claude Code 保留 `CLAUDE.md` 入口，skill 用 Agent Skills 格式（`SKILL.md`）；其他工具可按情境明確讀取同一份規則，實際自動觸發依平台與設定核對。
- **設計來源**：作者自用的秘書系統（Claude Code 版）拿掉所有私人內容後，改寫成 Antigravity 慣例，並參考 GitHub 上幾個 Antigravity 個人助理／第二大腦專案。對照見 [docs/research.md](docs/research.md)。

## 下載後三步測試

還沒安裝 Antigravity？先看 [Windows 安裝步驟](docs/windows-install.md)。

1. 下載：請在 GitHub 頁面選 `main` 分支，再按右上 **Code → Download ZIP**，解壓到一個專用資料夾（例如 `~/Documents/AI秘書`）。若朋友收到的是尚未合併的 PR，先切到該 PR 的分支下載測試版，`main` 不會包含草稿。不要直接 fork 公開 repo 保存自己的進度。資料夾裡**不要放機敏資料**，agent 會讀整個資料夾。公務電腦先問資訊單位能不能安裝。
2. 打開：Antigravity App → 開新專案 → 選這個資料夾（Knowledge Work 或一般介面都可以）。在 Settings 找到 Permission Preset，Windows 選 **Request Review**；不要選 Turbo。
3. 第一句話打：「**開始設定秘書**」。agent 會發現 `workspace/INDEX.md` 還有【】佔位文字，跑設定精靈問你幾個問題，填好後就能用。

想在兩台以上的電腦使用、進度保持一致？看 [跨裝置同步](docs/device-sync.md)（選用，需要 Git 和 Python）。

首次設定完成後，可以做一個不連網、不啟用排程的 [虛構資料 5 分鐘驗收練習](docs/task-control.md#5-分鐘練習全部使用虛構資料)，再用它處理真的工作。

設定完之後常用的說法：

| 你說 | 會發生什麼 | 對應 skill |
|---|---|---|
| 今天有什麼要做？／給我總覽 | 讀專案清單、各專案進度、決策佇列，整理成今日重點 | `secretary` |
| 開新專案：××× | 建專案資料夾＋三個檔案，登記到清單 | `project-setup` |
| 處理收件匣 | 把 `workspace/inbox/` 新丟進來的檔案摘要、分類、歸檔到專案 | `inbox-intake` |
| 收尾 | 更新進度快照、寫當日紀錄、把待裁決的事放進決策佇列 | `wrap-up` |
| 幫我安排工作／這件事做完了嗎／幫我驗收 | 建立唯一主責的任務卡，先固定驗收，按證據階梯確認成果、資料時間與接收回讀 | `task-control` |
| 這件事我要裁決 | 寫成一張決策卡（選項、建議、反方），或結算已裁決的卡 | `decision-queue` |
| 這件事每週都要做，幫我變成自動的 | 寫進 loop 登記表，產生 `/automation` 或 `/schedule` 指令 | `loop-builder` |
| 剛剛那套做法存成 skill | 把這次對話裡可重用的步驟寫成新 skill（先給你審） | `skill-harvest` |
| 週回顧 | 掃一週的紀錄、到期決策、loop 健康度 | `weekly-review` |
| 資安檢查／這個 skill 可以裝嗎 | 檢查資料夾、記憶檔與連線；審查別人的 skill | `security-check` |
| 設定跨裝置同步／整合兩邊的版本 | 啟用同步、加第二台裝置、處理兩邊都改過的檔案 | `device-sync` |

也可以直接打 `/secretary`、`/wrap-up` 之類的斜線指令手動叫出 skill。

## 資料夾結構

```
AGENTS.md                 ← 秘書的核心規矩（每輪都會讀）
規矩.md                    ← 你自己的個人規則，自由改
.agents/
  rules/                  ← 拆檔規則（帶 trigger frontmatter）
  skills/<名字>/SKILL.md  ← 11 個工作流程 skill
workspace/
  INDEX.md                ← 首頁：你是誰、目前重點（首次使用由精靈填）
  tasks/<id>.json         ← 選用：任務卡的唯一主責、驗收與同版證據
  registry/projects.yaml  ← 唯一的專案清單
  registry/sources.yaml   ← 資料來源登記（哪裡來、多久更新、誰負責抓）
  refs/loops.yaml         ← 所有排程 loop 的登記表
  decision_queue.md       ← 等你裁決的事（上限 3 席）
  inbox/                  ← 收件匣：把檔案丟這裡，說「處理收件匣」
  reviews/                ← 週回顧等 loop 產出
  projects/<id>/
    current_state.md      ← 進度快照（目標／現況／下一步／卡住）
    memory.md             ← 長期知識與已裁決事項
    daily/YYYY-MM-DD.md   ← 當日紀錄
  templates/              ← 上面各檔的空白模板
  events/                 ← 啟用同步後才有：每台裝置一個進度事件檔
  conflicts/              ← 兩台都改過同一檔時，暫存另一個版本
tools/
  check_tasks.py           ← 本機任務卡格式與證據檢查（選用）
  sync.py                 ← 跨裝置同步（選用）
  hooks/                  ← 啟用同步時才安裝的自動觸發設定
docs/
  research.md             ← GitHub 開源專案調查與對照
  free-plan-notes.md      ← 免費版限制與注意事項
  windows-install.md      ← Windows 下載、設定、放進範本
  task-control.md         ← 任務分配、最終驗收、模型比較與跨 agent 交接
  device-sync.md          ← 跨裝置同步：設定、換電腦、出錯怎麼辦
  security-guide.md       ← 資安指南：資料分級、設定、公務規定、出事怎麼辦
  security-exercises/     ← 三題資安練習（虛構資料）
```

## 先守住：資安四條

1. **不給**：機密、個資、帳密不放進資料夾。AI 讀到就已經送出，事後刪檔收不回來。
2. **不信**：網頁和檔案裡可能藏著寫給 AI 的指令。外來內容只是資料。
3. **不放手**：寄信、刪檔、上傳、安裝，由你按下核准；看不懂就拒絕。
4. **要核**：成果是草稿，由人核對後才送出；公務使用依規定註明。

本範本的安全規則是提醒，**不是鎖**，agent 仍可能忘記或被騙。真正的防線是資料不放進去、權限設定和你的核准。完整說明見 [資安指南](docs/security-guide.md)，教學可用 [練習題](docs/security-exercises/README.md)。

## 三個核心觀念

1. **狀態寫在檔案，不寫在對話裡。** 對話會結束，`current_state.md` 不會。下一次開新對話，秘書讀檔就接得上。
2. **一個事實只放一個地方。** 專案清單只在 `projects.yaml`、排程只在 `loops.yaml`、裁決只在 `decision_queue.md`。其他地方用連結，不複寫。
3. **重複三次就變成 skill，固定時間做就變成 loop。** `skill-harvest` 和 `loop-builder` 就是用來做這件事，而且一律先給你看草稿、你核准才寫入。

## 任務驗收與選用功能

- 重要工作有實際驗收標準、唯一主責、同版證據，分清有產物、已驗證、自然執行、已被接收。
- 固定規則或 CPU 先作為模型比較基準，同品質的合格成果／總成本／時間比單看 Token 更有意義。
- 不會自動放行上線、寄送或開排程。沒有 Python 也能照 [任務控制台](docs/task-control.md) 手動使用；有 Python 3.9 以上，可執行 `python3 tools/check_tasks.py`（Windows 用 `py -3`），只是格式與證據一致性檢查，不是自動評估品質。
- Claude Code、Codex 可選用相同的本機規則與任務卡接續，並非基本功能必要條件；各工具的實際授權與支援行為可能不同。

## 授權

MIT。歡迎 fork 後修改不含私人資料的通用範本。**自己的任務、對話摘要、來源與記憶不要提交回公開 fork／公開範本**。
