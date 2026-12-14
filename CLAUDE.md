# CLAUDE.md — 維護本 repo 時的指引

> 這份檔案寫給「**在這個 repo 裡工作、維護這個 skill 的 Claude**」，
> 不是 skill 的內容本身。skill 內容的入口是 `SKILL.md`。

## 這是什麼

`xs-skill` 是一個 **Claude Code Skill**（領域知識庫），教 Claude 撰寫 XQ 平台的
XScript（XS）程式碼。它**沒有可執行的產品程式碼**，本體是一組 Markdown 規範文件，
外加幾支重建索引／生成鏡像／測試用的 Python 腳本。改動幾乎都是改 Markdown。

## 目錄與職責

| 路徑 | 職責 | 編輯原則 |
|---|---|---|
| `SKILL.md` | 主入口：撰寫流程、自我檢查清單、frontmatter 觸發詞 | 手動維護 |
| `references/master-guide.md` | 程序性規則（怎麼做） | 手動維護 |
| `references/cheatsheet.md` | 純查表（是什麼） | 手動維護 |
| `references/anti-patterns.md` | 34 條 ❌→✅ 錯誤對照 | 手動維護，新增條目見下方同步點 |
| `references/error-codes.md` | 官方錯誤代碼四套對照表（指標/交易/雷達/選股） | 手動維護（來源：XQ lesson 教學站） |
| `references/script-types/*.md` | 五類腳本（指標/交易/警示/選股/函數）專屬規範 | 手動維護 |
| `references/examples-index.md` | 622 場景索引 | **自動生成，禁止手改**（見下方） |
| `references/xshelp/*.md`（除 DIGEST、ALIASES） | 官方 XSHelp 全站鏡像（51 分類 / 1664 項；含選單外分類 SDT/ATTRFIELD/RESTMISC，來自站內搜尋 rest API 全面掃描） | **爬蟲生成，禁止手改**：改內容請重跑 `scripts/crawl_xshelp.py` |
| `references/xshelp/ALIASES.md` | 欄位別名表（英文名／`q_` 縮寫 → 官方中文名，1138 組） | **自動生成，禁止手改**：重跑 `scripts/build-xshelp-aliases.py` |
| `references/xshelp/DIGEST.md` | 全量精讀摘要（491 條限制/陷阱） | 由精讀代理批次生成；小幅修正可手改，大改建議重跑精讀流程 |
| `references/preset/*.md` | 官方 XScript_Preset 1419 支 .xs 依類型彙整（5 檔） | **自動生成，禁止手改**：重跑 `scripts/build-preset-examples.py` |
| `references/source/*.md` | 原始來源，供 grep 查單一場景 | 唯讀為主 |
| `evals/` | 行為測試（evals.json + assertions.md） | 手動維護 |
| `scripts/*.py` | 維護工具 | 手動維護 |
| `tests/` | `xs_check.py` 回歸測試（含官方 Preset 全量不誤報） | 手動維護；改檢查器規則時同步加測試 |

## 自動生成檔（不要手改）

`references/examples-index.md` 由 `scripts/build-examples-index.py` 從
`references/source/XScript_實戰範例寶典_下.md` 生成。要改索引，請改**生成器或來源**
再重跑，**不要直接編輯產出檔**（手改會在下次重跑時被覆蓋）：

```bash
python3 scripts/build-examples-index.py
git diff references/examples-index.md   # 確認改動如預期
```

## 同步點（最容易製造不一致的地方）

**anti-patterns 的「條數」散落在多處**。新增／刪除一條 anti-pattern 時，務必同步更新：

- `references/anti-patterns.md`（本體，標題 `## N.`）
- `SKILL.md`（References 導覽表 + frontmatter 描述）
- `README.md`（簡介段 + 內容結構樹，共 2 處）
- `references/master-guide.md`（資源導航）
- `references/cheatsheet.md`（也可參考段）
- `scripts/build-examples-index.py`（產生 `examples-index.md` footer 的那行字串）

改完條數後重跑生成器，再跑一致性檢查（anti-patterns 條數、DIGEST 條數、xshelp 鏡像規模、
Preset 支數、eval 數與名稱，一次比對所有同步點；有不一致回傳 1）：

```bash
python3 scripts/check-consistency.py
```

DIGEST 條數、鏡像項目數、eval 數也有同樣的多處同步問題，改動後都跑一次。

## 已知的內容陷阱

- `XScript_實戰範例寶典_上.md`（早期 Gem prompt）**已於 2026-07-29 刪除** — 其命名規範
  與本 skill 相反、且含多個錯誤欄位名（股價自由現金流比、月頻「營收年增率」等）。
  如需考古請查 git 歷史，**不要**把它的規則抄回任何文件。
- `XScript_Preset` 系統腳本原始碼來自 **GitHub**（官方 <https://github.com/sysjust-xq/XScript_Preset>），
  本地彙整版在 `references/preset/<類型>.md`（由 `scripts/build-preset-examples.py` 生成）。
  文件中引用範例時寫這個彙整檔或 GitHub 連結，不要寫 `references/xscript_preset/...` 這種不存在的路徑。
  官方原始碼的風格（無 `_` 前綴、`value1` 暫存、函數名稱回傳）**不是**本 skill 的規範，不要抄成規則。
- **Preset 同步基準**：本 skill 最後一次對照 Preset 是 commit `d15a415`（*.20.03，2026-09-17，
  共 1419 支 .xs）。下次同步時 `git log d15a415..HEAD --name-status` 看差異，重點看「修改」檔的
  diff（官方修正常反映語法慣例變化，例如 `retval`、var 初始值改常數），新增檔則對照
  `references/xshelp/` 是否已涵蓋。最後重建本地彙整檔：

  ```bash
  git clone --depth 1 https://github.com/sysjust-xq/XScript_Preset /tmp/XScript_Preset
  python3 scripts/build-preset-examples.py /tmp/XScript_Preset
  ```

## 驗證

無法在本機編譯 XS。但每次新增／修改文件裡的 XS 程式碼範例時，請用 skill 自己的規則
自我檢查（這些是範本，Claude 會直接模仿）：

- input/var 加 `_` 前綴、無重複宣告
- 相等與賦值都用 `=`（無 `==`）
- 每句 `;` 結尾、`if-else` 用 `begin/end`
- 欄位字串含單位後綴、頻率切換正名正確（月頻「月營收年增率」vs 季年頻「營收成長率」）
- 欄位/函數名有疑義時以 `references/xshelp/`（官方鏡像）為準：`grep -rn "^## 名稱" references/xshelp/`
- 跑 `python3 scripts/xs_check.py <檔案.md 或 .xs>`：會抽出 Markdown 裡所有 ```xs／```delphi 區塊（本 repo 用 delphi 標籤給 XS 上色），檢查 `==`、
  禁用名稱、begin/end、if/then、重複宣告、PineScript 殘留、函數名與欄位字串是否存在、官方函數參數個數、陣列索引 0，以及 STYLE
  級的本 skill 命名規範（`_` 前綴、var 只放常數初始值）。文件中刻意示範的 ❌ 寫法（含同區塊
  ❌／✅ 對照造成的重複宣告）會被報出，屬預期；其餘 WARN 要逐條確認。檢查官方 Preset 或
  `references/source/` 這類他人程式碼時加 `--no-style`

常用的可重跑腳本：

```bash
python3 scripts/build-examples-index.py            # 重建場景索引
python3 scripts/write-eval-metadata.py [WORKSPACE]  # 產出 eval metadata（路徑可帶參數或用 XS_EVAL_WORKSPACE）
python3 scripts/build-preset-examples.py <Preset路徑> # 重建 references/preset/（需先 clone 官方 Preset）
python3 scripts/crawl_xshelp.py [--only 分類CODE]   # 重爬 XSHelp 鏡像（--only 只重生單一分類並更新 INDEX 該列，也會跑 rest 掃描補條目）
python3 scripts/build-xshelp-aliases.py [--dump JSON] # 重建 ALIASES.md（線上抓 rest?a= 或讀已存的回應）
python3 scripts/xs_check.py [--no-style] <檔案>     # XS 靜態檢查（.xs 或含 ```xs／```delphi 區塊的 .md）
python3 scripts/check-consistency.py                # 計數同步點一致性檢查
python3 -m unittest discover -s tests              # 檢查器回歸測試（改 xs_check.py 後必跑）
```
