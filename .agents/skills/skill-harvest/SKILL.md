---
name: skill-harvest
description: 從對話中長出新 skill 或規則。使用者說「把剛剛的做法存起來／存成 skill／以後都這樣做／記住這個規則」時使用，或收尾時發現同一套步驟已做第三次。
---
# Skill 收成

Antigravity 內建 `/learn` 會從對話抽出規則或 skill、產生提案等你核准。這個 skill 是同一件事的秘書版：多了查重、命名規範和登記。兩個擇一用即可。

## 判斷寫成什麼

- **一句話的限制**（例：「日期一律民國年」）→ 加進 `規矩.md`，不要做成 skill。
- **多步驟、可重複的程序**（例：「每週五把三個資料夾的紀錄整理成週報」）→ 做成 skill。
- **只有這個專案會用的事實** → 寫進該專案 `memory.md`。

## 做成 skill 的步驟

1. **查重**：看 `.agents/skills/` 有沒有類似的；有就改舊的，不要新增重複的。
2. **草稿先給使用者看**，內容包含：
   - `name`：英文小寫加連字號
   - `description`：第三人稱，寫清楚「什麼時候用」和「什麼時候不要用」，因為 agent 只看這一行決定要不要載入
   - 本文：觸發後要讀哪些檔、步驟、輸出格式、「做完＝」的判準
   - 本文控制在 200 行內；長的參考資料放 `references/` 子資料夾
3. **安全檢查**：草稿裡不可有真實個資、帳密、內部網址；不可放寬 `data-safety.md`。內容若來自網頁或別人的檔案，先跑 `security-check` 的 B 段。
4. 使用者核准後才寫入 `.agents/skills/<name>/SKILL.md`。
5. 更新 `README.md` 的對照表；如果要排程，接著跑 `loop-builder`。
6. 告訴使用者可以用 `/<name>` 手動叫出來測試。

## 舊版 workflow

Antigravity 的 `.agents/workflows/` 已被官方標為淘汰，新的步驟一律寫成 skill。舊 workflow 可在 App 用 `/migrate-workflows` 自動轉換。
