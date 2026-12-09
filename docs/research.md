# 調查：GitHub 上給 Antigravity 用的專案管理／秘書類開源專案

> 調查日期：2026-12-09。Antigravity 功能變化快，以 [官方文件](https://antigravity.google/docs/skills) 為準。

## 一、Antigravity 目前的官方機制（2026-12）

| 機制 | 位置 | 重點 |
|---|---|---|
| 資料夾規則 | `AGENTS.md` 或 `GEMINI.md`（無 frontmatter） | 對該資料夾以下永遠生效 |
| 拆檔規則 | `.agents/rules/*.md`（舊的 `.agent/rules/` 仍可） | frontmatter `trigger:` 四種：`always_on`、`model_decision`、`glob`、`manual`；拼錯會被默默丟掉；單檔 24,000 bytes 截斷 |
| 全域規則 | `~/.gemini/AGENTS.md`、`~/.gemini/config/rules/*.md` | 所有專案共用 |
| Skills | `.agents/skills/<名>/SKILL.md`；全域 `~/.gemini/config/skills/` | 開放 Agent Skills 標準；agent 每輪只看 `name`＋`description`，相關才讀全文；可用 `/<名>` 手動叫 |
| Workflows | `.agents/workflows/` | **官方已標淘汰**，改用 skill；App 2.12+ 有 `/migrate-workflows` |
| `/learn` | 內建指令 | 從對話抽出規則或 skill，先產生 `learning_proposal.md` 給你核准才寫入 |
| `/schedule` | 內建指令 | 對話內的一次性計時或 cron，喚醒同一個對話 |
| `/automation` | 僅 App | 無人值守排程，每次全新對話；預設暫停；無人時需核准的動作自動拒絕；存在 `~/.gemini/config/sidecars/` |
| Knowledge Work 介面 | App（2026-11 推出） | 給非工程使用者的簡化介面，隱藏終端機與 diff；skills、rules、MCP 照常在背後運作 |
| 預算 | — | skills、workflows、MCP 工具共用約 20,000 token 的清單預算；always_on 規則另有 20,000 token 預算 |

來源：[Skills](https://antigravity.google/docs/skills?app=antigravity-ide)、[Workflows to skills](https://antigravity.google/docs/migration/workflows-to-skills/)、[/learn](https://antigravity.google/docs/commands/learn)、[/schedule](https://antigravity.google/docs/commands/schedule/)、[/automation](https://antigravity.google/docs/commands/automation/)、[Plans](https://antigravity.google/docs/plans/)、[Rules 整理](https://www.antigravityskills.org/antigravity-rules)、[Knowledge Work 介面報導](https://webutility.io/tool-news/google-antigravity-knowledge-work-layout-non-coders)

## 二、開源專案怎麼做

| 專案 | 規模 | 專案管理 | 資料輸入 | Skill／Loop |
|---|---|---|---|---|
| [huytieu/COG-second-brain](https://github.com/huytieu/COG-second-brain) | ~1.4k★ | `04-projects/` 每專案一夾，PM skill 可讀寫 GitHub/Linear/Jira | braindump 自動分類、URL、會議逐字稿、整合 Slack/GitHub | 數十個 skill；日／週／月節奏；harvest skill 從 session 提案 skill 修補（需核准）；驗證者不改作業（V-model） |
| [study8677/repobrain](https://github.com/study8677/antigravity-workspace-template)（原名 antigravity-workspace-template） | ~1.4k★ | `mission.md`＋OpenSpec | 程式碼與 git 歷史 | 每模組一個 agent 產知識文件、增量 refresh；偏工程用 |
| [s0ck3t/antigravity-personal-assistant](https://github.com/s0ck3t/antigravity-personal-assistant) | 小 | GTD，Trello 21 欄看板、WIP 上限 10 | Gmail/日曆（MCP）、Google Tasks 語音、Trello API | 4 個 skill（含 onboarding 精靈）；早 07:00、晚 20:30、週日回顧三個排程 |
| [DizBalanser/antigravity-second-brain](https://github.com/DizBalanser/antigravity-second-brain) | 小 | PARA 資料夾＋單一 `_pool/todo.md` | `00_Inbox/` 快速擷取、語音、Telegram | onboarding 寫 PROFILE/RULES；`core_memory` skill 持續更新偏好；每 3.5–4 小時主動提醒 |
| [richmondsogo/antigravity-project-starter-repo](https://github.com/richmondsogo/antigravity-project-starter-repo) | 小 | `docs/steps/` 工程日誌＋`docs/adr/` 決策紀錄 | 手填 `CONTEXT.md` | 固定流程：理解→計畫→核准→實作→驗證→紀錄 |
| [harikrishna8121999/antigravity-workflows](https://github.com/harikrishna8121999/antigravity-workflows)、[fabioferreccio/antigravity-skills](https://github.com/fabioferreccio/antigravity-skills)、[addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/blob/main/docs/antigravity-setup.md) | — | — | — | skill／workflow 合集，可挑來裝 |

## 三、共通做法（本範本採用的）

1. **首次設定精靈**：幾乎都有 onboarding，把使用者資料寫進檔案，之後靠檔案而非對話記憶。
2. **單一收件匣**：新資料先進 inbox，再由 skill 分類歸檔（COG、second-brain、GTD 版都一樣）。
3. **單一真相源**：一份待辦／一份專案清單，其他地方只連結。
4. **固定節奏的 loop**：早晨整理、晚間對帳、週回顧是最常見的三個。
5. **從使用中長 skill，但要人核准**：COG 的 harvest、Antigravity 官方 `/learn` 都是「提案→核准→寫入」。

## 四、跟原本秘書系統（Claude Code 版）的對照

| 原秘書 repo | 本範本 | 差異說明 |
|---|---|---|
| `AGENT.md`＋`CLAUDE.md`／`GEMINI.md` 轉接 | `AGENTS.md`＋`規矩.md` | Antigravity 原生讀 `AGENTS.md`，不需轉接檔 |
| `workspace/registry/projects.yaml` | 同名 | 欄位精簡（拿掉多機器、研究主線等個人欄位） |
| `projects/<id>/current_state.md`、`memory.md`、`daily/` | 同 | 相同三層：現況／長期／當日 |
| `decision_queue.md`（3 席上限、只有人能 resolved） | 同 | 保留核心規則，拿掉 CLI 結算腳本 |
| `refs/loops.yaml`（三台機器排程） | 同名，對應 `/automation`、`/schedule` | 不需自架排程器 |
| `.claude/skills/`（50+ 個領域 skill） | `.agents/skills/`（8 個通用 skill） | 只留管理類；領域 skill 用 `skill-harvest`／`/learn` 自己長 |
| wrap-up-review 四行裁定 | `wrap-up` | 保留四行格式 |
| project-setup、WIP 上限 | `project-setup` | 保留查重與 WIP 上限 |
| Python 腳本、hook、多機器排程管線 | 無 | 免費版 Knowledge Work 不開終端機，全部改成純 Markdown 流程 |

本範本**刻意不做**的：多機器分工、資料庫、自動下單或任何金融交易功能、需要 API 金鑰的整合。這些適合有工程背景的人在 fork 後自己加。
