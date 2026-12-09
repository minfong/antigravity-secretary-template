---
name: project-setup
description: 立新專案。使用者說「開新專案／立案／幫我追蹤一件新的事」時使用。只是更新既有專案進度時不要用。
---
# 立案

1. **先查重**：讀 `workspace/registry/projects.yaml`，有類似的專案就問要不要併入。
2. **WIP 上限**：active 專案超過 6 個時，先請使用者選一個暫緩（warm）或結案（archive）。
3. 問清楚三件事（能從對話推得的就不要問）：
   - 目標：做完長什麼樣子？（一句話，可檢查）
   - 第一步：明天就能做的一件事
   - 資料來源：會用到哪些檔案、網站、信件？（有新來源就登記到 `workspace/registry/sources.yaml`）
4. 取一個英文小寫加連字號的 `id`（例：`weekly-report`）。
5. 從 `workspace/templates/` 複製建立：
   - `workspace/projects/<id>/current_state.md`
   - `workspace/projects/<id>/memory.md`
   - `workspace/projects/<id>/daily/<今天>.md`（寫「立案」）
6. 在 `projects.yaml` 加一筆（照檔內格式）。
7. 回報：專案 id、目標、第一步，各一行。
