---
name: device-sync
description: 跨裝置同步。使用者說「設定跨裝置同步／加第二台電腦／換電腦接著做／同步失敗／整合兩邊的版本」，或同步訊息出現 ⚠ 時使用。單純收尾用 wrap-up。
---
# 跨裝置同步

指令都在 `tools/sync.py`。Mac／Linux 用 `python3 tools/sync.py …`，Windows 用 `py -3 tools/sync.py …`。

## A. 設定（會把整個資料夾上傳，先說明再等使用者同意）

1. 確認 `git --version` 和 Python 3.9 以上可用。缺的話請使用者照 `docs/device-sync.md` 安裝，不要自己安裝。
2. 請使用者自己在 GitHub 建一個 **Private**、空白的 repo，給你網址。
3. 告訴使用者：這個資料夾的所有檔案會上傳到那個 repo，之後每次回覆結束都會自動上傳。等他同意。
4. 第一台：`setup --device <名稱> --remote <網址>`。
   第二台以後：使用者先 `git clone` 那個 repo，再到裡面跑 `setup --device <名稱>`。
5. 顯示「是公開 repo」或「無法確認」就停下來告訴使用者。不要改程式繞過。

## B. 整合兩邊的版本

兩台裝置改了同一個檔案時，正式位置是先上傳的版本，另一版在 `workspace/conflicts/<時間>-<裝置>/<原路徑>`。

1. 兩份都讀，列出差異。
2. 事實可以並存就合在一起；互相矛盾（例如下一步不同）就問使用者以哪個為準。
3. 寫回正式位置，請使用者看過後，再刪掉 `workspace/conflicts/` 裡那一份。

## C. 任務

- `task add "內容" --project <id>`、`task claim <代號>`、`task release <代號>`、`task done <代號>`。
- 別台裝置正在做的任務會被擋下，先問使用者再加 `--force`。
- 隨手記一筆進度：`note "內容" --project <id>`。

## D. 同步未完成

照訊息說的做，並告訴使用者「進度還在這台裝置，還沒上傳」。不要用 `git push --force`、`git reset --hard`，也不要刪 `.git`。常見情況見 `docs/device-sync.md`。
