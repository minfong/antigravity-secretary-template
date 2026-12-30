# Windows 安裝步驟

> 2026-12-23 依官方文件整理，尚未在 Windows 實機逐步測試；畫面和選單位置可能隨版本改變。

**公務電腦先問資訊單位能不能安裝。** 私人帳號只拿來練習，只放公開或虛構資料。

## 一、下載安裝

需要 Windows 10（64 位元）以上。

1. 自己輸入 `https://antigravity.google/download`，不要點搜尋結果的廣告。
2. 選 **Antigravity App** 的 Windows x64，檔名 `Antigravity-x64.exe`。不要選 Antigravity IDE。
   「設定 → 系統 → 系統資訊 → 系統類型」寫 ARM 的電腦，才選 ARM64。
3. 執行安裝檔，照精靈按下一步。
4. 打開後按 **Continue with Google**，瀏覽器登入完按 **Open Antigravity** 回來。
5. 問「What best describes your work?」選 **Knowledge Work**。按 Skip 會變成工程師介面；選錯可到 Settings → General → Interface Layout 改。
6. 讀 **Terms & Data Use**：互動內容可能用來改進產品，也可能有人查看。

## 二、檢查設定

| 設定 | 選什麼 | 位置 |
|---|---|---|
| Permission Preset | **Request Review**，不要選 Turbo | Settings → Permissions；找不到就在 Settings 搜尋 permission |
| Enable Telemetry | 關閉 | Settings → Account |

Request Review 是官方預設：讀新網站、碰專案以外的檔案都會先問。Windows 11 24H2 加 2026 年 8 月更新才有沙盒；沒有沙盒的電腦，每個指令都會問。

## 三、放進秘書範本

1. 從 GitHub 的 `main` 分支按 Code → Download ZIP（尚未合併 PR 的測試版需選 PR 的分支），基本使用不需 Git 或 Python。在 ZIP 上按右鍵 →「解壓縮全部」，放到短一點的路徑，例如 `C:\AI秘書`。避開 OneDrive 正在同步的資料夾。
2. 首頁訊息框下方的專案選單 → **New Project** → **Add Folder** → 選看得見 `AGENTS.md` 的那一層 → **Create**。如果問 Local 或 New worktree，選 Local。
3. 輸入「開始設定秘書」。設定精靈也會用掉免費額度。
4. 做 [五分鐘的虛構資料練習](task-control.md)，再開新對話確認能讀回進度。先不要安裝同步或啟用排程。

## 卡住時

- **Windows 或防毒擋下安裝**：不要關掉防護。先確認下載的是 App 而不是 IDE，再問資訊單位。官方論壇有[IDE 版被智慧型應用程式控制擋下的回報](https://discuss.ai.google.dev/t/cant-open-antigravity/200475)，Google 的回覆是改用 App。
- **任務停著不動**：看畫面有沒有等你按允許。沒有的話按停止；反覆重試也會扣額度。
- **額度用完**：免費版每週重置，官方沒有公布次數。

## 來源

[下載頁](https://antigravity.google/download)、[Getting started](https://antigravity.google/docs/getting-started)、[Knowledge Work](https://antigravity.google/docs/learn/knowledge-work/)、[權限](https://antigravity.google/docs/permissions?app=antigravity)、[設定](https://antigravity.google/docs/settings)
