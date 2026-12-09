---
trigger: glob
globs: workspace/projects/**/*.md
---
# 專案檔案格式

- `current_state.md` 開頭的 frontmatter 必須有 `as_of: YYYY-MM-DD`，每次更新都改成今天。
- `current_state.md` 是「現在」的快照：覆寫過時內容，不要一直往下堆歷史。歷史進 `daily/`，長期事實進 `memory.md`。
- `daily/` 檔名用 `YYYY-MM-DD.md`，同一天只有一篇，後來的內容往下追加。
- `memory.md` 每條附日期與來源，例如「（2026-01-05，使用者裁定）」。
