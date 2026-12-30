# 跨裝置同步

在公司電腦做到一半，回家打開另一台，秘書直接告訴你上次做到哪。這是選用功能；只用一台電腦可以跳過。

## 怎麼運作

進度只有一份正本，放在**你自己的私人 GitHub repo**。每次開新對話，自動下載最新進度；每次秘書回覆完，自動上傳。說「收尾」會多寫一張接續卡：做到哪、下一步、卡住什麼。

沒有網路也能工作，連上後會補傳。同步命令成功只代表取得／送出本次版本；另一個 agent 真正讀回同一版本才算交接完成。使用 [任務控制台](task-control.md) 的卡片核對完整版本與接收收據。

## 事前準備

- 一個 GitHub 帳號。
- [Git](https://git-scm.com/downloads)。
- [Python](https://www.python.org/downloads/) 3.9 以上。
- 這台電腦的 git 已經能登入 GitHub。Windows 版 Git 第一次會跳出瀏覽器登入；Mac 可安裝 [GitHub CLI](https://cli.github.com/) 後執行 `gh auth login`。

以下指令 Mac 用 `python3`，Windows 把 `python3` 換成 `py -3`。

## 第一台電腦

1. 在 GitHub 按 **New repository**，選 **Private**，不要勾選加入 README。
2. 在秘書資料夾裡執行，名稱和網址換成你的：

   ```
   python3 tools/sync.py setup --device home --remote https://github.com/你的帳號/你的repo.git
   ```

## 第二台以後

1. 下載那個私人 repo（不要再下載範本 ZIP）：

   ```
   git clone https://github.com/你的帳號/你的repo.git
   ```

2. 進到資料夾執行：

   ```
   python3 tools/sync.py setup --device office
   ```

3. 用 Antigravity 或 Claude Code 打開資料夾，問「上次做到哪？」

## 會上傳什麼

整個資料夾，`.gitignore` 列的除外。上傳前有兩道檢查：

- repo 不登入就看得到，或無法確認是不是私人，就不上傳。
- 疑似含金鑰、權杖、身分證字號，或超過 50 MB 的檔案留在本機並提醒你。

第二道只認得常見文字格式，無法可靠辨識大型／二進位／圖片內容、姓名、電話、病歷或公文；不要將這類檔案或符號連結放進同步資料夾。上傳過的檔案會留在 Git 歷史裡，刪檔不會消失。所以資安四條照舊：機敏資料一開始就不要放進來。公務資料能不能放 GitHub，先問資訊單位。

## 兩台同時改了同一個檔案

正式位置保留先上傳的版本，另一版存到 `workspace/conflicts/`。對秘書說「整合兩邊的版本」。

## 出錯時

| 看到什麼 | 怎麼辦 |
|---|---|
| 連不上遠端 | 進度還在這台，連上網路後開新對話就會補傳 |
| 是公開 repo | 自己建立空白 Private repo 或確認現有 repo 可適當改為 Private，先檢查歷史是否已公開；不要修改公開範本的可見性 |
| 上傳失敗，提到 authentication 或 403 | 重新登入 GitHub，再執行 `python3 tools/sync.py sync` |
| 開場沒出現「同步：」 | 自動觸發沒跑，手動執行 `python3 tools/sync.py sync` |
| 想停用 | `python3 tools/sync.py off`，檔案不會刪除 |

不要同時用 iCloud、OneDrive 或 Dropbox 同步這個資料夾。

## 目前限制

- 自動觸發支援 Antigravity 和 Claude Code。其他工具要手動執行 `sync`。
- 同步程式有自動測試；**在 Antigravity 裡的自動觸發還沒有實機測過**。官方論壇有[舊版 IDE 在 Windows 上不觸發的回報](https://discuss.ai.google.dev/t/stop-and-posttooluse-hooks-in-agents-hooks-json-never-fire-antigravity-ide-1-107-0-windows/178288)。第一次使用請確認開場有出現「同步：」。
- 手機還不能更新進度，只能在 GitHub App 看檔案。
- 只設計給一個人用多台裝置，不適合多人共用。

自動觸發的格式依據：[Antigravity hooks](https://antigravity.google/docs/hooks)、[Claude Code hooks](https://code.claude.com/docs/en/hooks)。
