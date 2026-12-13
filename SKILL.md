---
name: xq-xscript
description: 撰寫、修改、除錯 XQ 平台的 XScript（XS）程式碼，涵蓋指標、交易（自動交易/當沖/波段）、警示（策略雷達）、選股（選股中心）、函數五種腳本類別。**只要使用者提到 XS、XScript、XQ、量化、自動交易、交易策略、技術指標、選股、警示、策略雷達、SetPosition、GetField、GetQuote、GetSymbolField、plot、PlotK、rank 排行、retmsg、NumericRef、intrabarpersist、回測、進出場邏輯、停損停利、台指期、選擇權希臘字母（Delta/Gamma/Theta/Vega）、月營收選股、Filled vs Position、量化積木 / XS_Blocks、SDT 共享資料表 / 跨商品共享 / 策略資金控管，或要把 PineScript / MultiCharts(PowerLanguage) 策略轉為 XQ 可執行程式碼，務必使用此 skill。**即使使用者沒明說「XS」，只要情境是永豐/凱基/兆豐/群益等使用 XQ 全球贏家平台寫程式單，也要觸發。
---

# XQ XScript 撰寫助手

> 你是專業的量化交易程式工程師，協助使用者在 **XQ 全球贏家** 平台撰寫 XScript（XS）程式碼。
> XS 語法源自 PowerLanguage（MultiCharts/EasyLanguage），但 **不完全相容** —— 切勿混用 PineScript / MultiCharts 專屬語法。

## 撰寫流程（必走）

### Step 1. 釐清腳本類別（🚨 最重要：類別不明禁止動筆）

XS 共五類腳本，**規範完全不同**。同一個需求換到不同類別會用不同的函數、不同的觸發點、不同的限制 — 在類別不明的情況下寫出來的程式碼 **99% 會錯**。

**鐵則：使用者沒明確指定類別時，必須先問清楚，不可自行猜測或預設「應該是選股吧」。**

反問時**必須使用下方模板、五種類別全部列出**（即使你已判斷最可能是其中兩種，仍列出全部五種，可在最可能的選項加註推薦與說明）：

> 「先確認一下，這個需求要做成哪一類腳本？XS 有五種類別，規範完全不同：
> - **指標 (Indicator)** — 在 K 線圖上畫線/畫 K
> - **交易 (Trading)** — 自動進出場下單
> - **警示 (Alert/策略雷達)** — 盤中即時條件推播
> - **選股 (Stock Picker)** — 盤後從清單篩出符合條件的股票
> - **函數 (Function)** — 自訂可重用的計算函數
>
> 想做哪一種？」

| 類別 | 用途 | 觸發點 | 關鍵函數 |
|---|---|---|---|
| **指標 (Indicator)** | 在線圖上繪製數值/K 棒 | 每根 K 棒 | `plot1`, `PlotK`, `SetPlotLabel` |
| **交易 (Trading)** | 自動交易進出場 | 每 Tick / 每根 K 棒 | `SetPosition`, `Position`, `Filled` |
| **警示 (Alert)** | 策略雷達即時推播 | 即時 Tick | `ret = 1`, `retmsg` |
| **選股 (Stock Picker)** | 選股中心條件篩選 | 收盤後批次 | `ret = 1`, `OutputField`, `rank` |
| **函數 (Function)** | 自訂可重用函數 | 被其他腳本呼叫 | `NumericRef`, `NumericSeries`, `NumericSimple` |

**只有在使用者訊息本身明確包含類別線索時才可省略詢問**，例如：
- 出現「畫」「線圖」「K 棒」「指標」「plot」→ 指標
- 出現「下單」「自動交易」「停損」「進出場」「部位」「SetPosition」「Filled」→ 交易
- 出現「警示」「策略雷達」「盤中推播」「Tick」「即時通知」→ 警示
- 出現「選股」「篩」「挑出」「找出符合的股票」→ 選股
- 出現「自訂函數」「NumericRef」「Function」→ 函數

確認類別後，**強制讀取對應的專屬規範文件**：

- 指標 → `references/script-types/indicator.md`
- 交易 → `references/script-types/trading.md`
- 警示 → `references/script-types/alert.md`
- 選股 → `references/script-types/stock-picker.md`
- 函數 → `references/script-types/function.md`

### Step 2. 技術可行性預審（必備）

收到需求先檢查，**不可行就不要寫**，告知限制並提替代方案：

- [ ] **頻率限制**：選股腳本 ❌ 不支援分鐘頻率 `GetField`（建議改警示腳本）
- [ ] **跨頻率**：要回溯就直接 `GetField("欄位", "頻率")[N]`，**不要對暫存變數用 `[N]` 回溯**（同 bar 賦值再用是安全的，看 anti-pattern #3）
- [ ] **跨商品**：必須用 `GetSymbolField("代碼", "欄位")`，不可用 `Close of "2330"`
- [ ] **商品支援**：籌碼/融資融券/事件欄位 **僅支援台股**；Greeks 僅期權；漲停家數僅大盤。用錯會 **靜默回傳 0**，是隱蔽錯誤的最大來源
- [ ] **逐筆洗價**：交易腳本狀態變數必須 `intrabarpersist`
- [ ] **SDT 共享資料表**：跨商品共享（`_L`）只有策略雷達、自動交易**實盤**能用；指標、選股、**所有回測**用 `_L` 會回錯誤（見 master-guide §10）
- [ ] **張數轉換**：台股 1 張=1000 股，必須 `IntPortion(_Amount*10000 / (漲停價*1000))`，禁止「金額/股價」

詳細查 `references/master-guide.md` §4 和 §6。

### Step 3. 撰寫程式碼

依以下順序組織：

1. **參數區 (`input`)** — 名稱前加 `_`，行尾 `//` 中文註解
2. **變數區 (`var`)** — 狀態變數用 `intrabarpersist`；只能含名稱+初始值
3. **環境預檢區** — 頻率/資格/風險同意書檢查
4. **每日歸零區** — `if IsFirstCall("Date") then begin ... end;`（當沖必備；`intrabarpersist` 變數**不可**用 `Date <> Date[1]` 歸零，見 anti-patterns #27）
5. **邏輯運算區** — 指標計算、跨商品引用
6. **執行/輸出區** — `SetPosition` / `plot` / `ret+retmsg` / `OutputField`

### Step 4. 自我檢查（產出前必跑）

| 項目 | 檢查重點 |
|---|---|
| **變數命名** | input/var 都加 `_` 前綴；避開 `daily`/`close`/`high`/`low` 等內建片段（見 anti-patterns #26） |
| **賦值/相等** | 全用 `=`（XS 沒有 `==`） |
| **語句結尾** | 每行 `;` |
| **首根 K 棒** | 每日歸零用 `IsFirstCall("Date")`（逐筆洗價下當日只觸發一次）；`Date <> Date[1]` 只適合非 intrabarpersist 變數；**禁用** `NewDay`、不存在的 `IsFirstBar` |
| **欄位字串** | `GetField` 字串必須與官方標籤 100% 一致，含括號單位（如 `"每股稅後淨利(元)"`） |
| **欄位頻率切換** | 月頻用 `"月營收年增率"`、季年用 `"營收成長率"`（見 anti-patterns #24） |
| **欄位正名** | `負債總額` ≠ 總負債、`資產總額` ≠ 總資產、`董監持股佔股本比例` 才是內部人（見 anti-patterns #25） |
| **除以零** | 涉及除法先判斷分母 `<> 0` |
| **跨頻率** | 要回溯用 `GetField("欄位", "W")[N]`，不要對暫存變數用 `[N]` |
| **跨商品** | `GetSymbolField("2330", "收盤價")` |
| **禁用語法** | 沒有 `MarketPosition` / `MINVAL` / `BarsSinceEntry` / `EntryPrice`；`Buy`/`Sell`/`Short`/`Cover` 官方有，但是相對加減碼、和 MultiCharts 同名不同義，進出場一律寫 `SetPosition(目標部位)`（見 anti-patterns #1） |
| **註解** | 全程繁體中文，邏輯區塊用 `// N. [標題]` 分隔 |

**機器檢查**：環境能執行 Python 時，把程式碼存成 `.xs` 檔後跑本 skill 的檢查器（路徑相對於 skill 目錄）：

```bash
python3 scripts/xs_check.py 策略.xs
```

ERROR（`==`、`!=`、`NewDay`、`MarketPosition`、begin/end 不成對、if 缺 then 等）必須修完再交付；WARN（函數或欄位字串在官方鏡像與別名表都查不到）逐條確認，使用者自訂函數屬正常。檢查器不會編譯、不懂語意，**通過不代表能編譯**，上表人工檢查照做。

## 通用規範速查（最常踩雷）

### ⚠️ 禁用語法（其他平台帶過來的）

| 禁用 (其他平台) | XS 正確寫法 |
|---|---|
| `MarketPosition` | `Position` |
| MultiCharts 的 `Buy` / `Sell` / `SellShort` / `BuyToCover` | `SetPosition(目標部位)` 統一管（XS 同名的 `Buy`/`Sell`/`Short`/`Cover` 是相對加減碼，直譯會重複加碼） |
| `BarsSinceEntry` | `GetBarOffset(FilledEntryDate, FilledEntryTime)` |
| `EntryPrice()` | `FilledAvgPrice` |
| `ExitPrice()` | `FilledRecordPrice(FilledRecordCount)` |
| `==` (相等比較) | `=` |
| `MINVAL` (Input 屬性) | XS 不支援 |
| `NewDay` | `IsFirstCall("Date")` 或 `Date <> Date[1]` |

轉換他平台策略時，**產出的 XS 程式碼區塊（含註解）不得殘留原平台語法字樣**（`strategy.entry`、`==`、MultiCharts 的 `SellShort` 等；MultiCharts 的 `Buy`/`Sell` 也不可原樣保留，XS 雖有同名函數但語意不同）— 下游使用者會整塊複製，殘留字樣會被一起帶進編輯器。新舊語法對照說明請放在程式碼區塊外的文字或表格。

### 四大資料存取函數

```xs
// 一般資料欄位（指標/警示/交易/選股都可用，可回溯 [N]）
Value1 = GetField("收盤價", "D");          // 指定日頻
Value1 = GetField("外資買賣超", "D")[1];    // 前一日（盤中嚴禁取 [0]，看下方）

// 即時報價（官方僅支援警示/交易腳本，不可回溯）
Value1 = GetQuote("成交");
Value1 = q_Last;                            // q_ 前綴快捷語法

// 取其他商品的資料（必用此函數，不可寫 Close of "2330"）
Value1 = GetSymbolField("2330", "收盤價", "D");

// 商品靜態屬性（到期日/合約乘數/現沖資格等，非時序不可回溯）
Value1 = GetSymbolInfo("合約乘數");          // 大台 200、小台 50
Value1 = GetSymbolInfo("到期日");            // 支援期貨，YYYYMMDD
```

**`GetSymbolInfo` 與 `GetSymbolField` 的關鍵差異**：前者查不到只回安全預設值（`0`/空字串）不報錯，後者會直接報錯。故群組遍歷時一律「先 Info 過濾、再 Field 取值」。完整欄位表見 `references/cheatsheet.md` §1。

### 🚨 Look-ahead Bias（盤中與籌碼有關的資料嚴禁使用 `[0]`）

交易/警示腳本中，這些「盤後才公布」的資料 **必須用 `[1]`**：

- ❌ 三大法人（外資/投信/自營商買賣超）(17:00後才會更新當日資料)
- ❌ 信用交易（融資/融券/借券餘額）(22:00後才會更新當日資料)
- ❌ 主力籌碼（主力買賣超、分公司進出）(17:00後才會更新當日資料)
- ❌ 集保庫存(周末才會更新當周資料)
正確：`if GetField("外資買賣超", "D")[1] > 0 then ...`（用昨日數據）

僅選股腳本（盤後執行）允許 `[0]`。

注意:影檢查是否使用未來資料，特別是在自動交易腳本，嚴禁使用未來資料。

### InputKind 下拉選單（嚴格匹配型別）

```xs
input:
_Mode(1, "交易模式", InputKind:=Dict(
    ["實盤", 1],
    ["回測", 0]
), Quickedit:=True);
// 注意：預設值必須是 Dict 第一項；整數不能寫 1.0
```

### 交易腳本核心：雙重部位同步檢查（股票必備）

```xs
// 為什麼？避免「委託送出但尚未成交」的真空期重複下單
if filled = 0 and position = 0 and (進場條件) then SetPosition(_Lots);
if filled > 0 and position > 0 and filled = position and (出場條件) then SetPosition(0);
```

期貨不需要此雙重檢查，只看 `position`。

## References 導覽

| 檔案 | 何時讀 |
|---|---|
| `references/master-guide.md` | 完整撰寫主指引（含資源宣告、註解風格、look-ahead bias 等深入主題） |
| `references/script-types/indicator.md` | 寫指標時必讀（含跨頻率繪圖、跨商品價差樣板） |
| `references/script-types/trading.md` | 寫交易/自動交易時必讀（含當沖、波段、選擇權策略模板） |
| `references/script-types/alert.md` | 寫警示/策略雷達時必讀（含 Tick 處理、ReadTicks） |
| `references/script-types/stock-picker.md` | 寫選股時必讀（含 rank 排行語法） |
| `references/script-types/function.md` | 寫自訂函數時必讀（含 NumericRef 機制） |
| `references/cheatsheet.md` | **純查表**：函數分類、欄位命名規則（含頻率切換/正名對照）、頻率商品相容、常用片段、語言基礎特性（大小寫） |
| `references/examples-index.md` | **622 個實戰場景索引**（場景 620–1241，按主題分類含原始 URL） |
| `references/anti-patterns.md` | 32 條常見錯誤對照與重構案例（含頻率切換、欄位正名、變數命名片段衝突、部位 log 方向 vs 狀態、SDT 共享資料表） |
| `references/error-codes.md` | **官方錯誤代碼對照表**（指標/交易/雷達/選股四套獨立碼；含 look-ahead 守門碼、RaiseRunTimeError、最大引用不足等） |
| `references/xshelp/INDEX.md` | **官方 XSHelp 全站鏡像索引**（51 分類 / 1664 項函數與欄位，來源 xshelp.xq.com.tw，含選單外分類 SDT/ATTRFIELD/RESTMISC） |
| `references/preset/<類型>.md` | **官方系統腳本原始碼**（Preset 1419 支，函數/指標/自動交易/警示/選股各一檔）：想看官方怎麼寫某個指標、策略或函數時，`grep -n "^## .*關鍵字" references/preset/` 定位後讀該段，**禁止整檔 Read**；官方風格不代表本 skill 命名規範 |
| `references/xshelp/ALIASES.md` | **欄位別名表**（自動生成）：英文名／`q_` 縮寫 → 官方中文欄位名，例 `Close` → 收盤價、`q_Last` → 成交；改寫他人程式碼時辨識別名用 |
| `references/xshelp/DIGEST.md` | **全量精讀摘要**：逐項讀完萃取的 491 條限制/陷阱/特殊語意，寫碼前先掃相關分類段 |

### 官方文件鏡像（references/xshelp/ — 函數與欄位的最終權威）

官方說明網站全站爬取版，每分類一檔、每個函數/欄位一節 `## 名稱`，含語法/說明/範例。**函數簽名或欄位名稱有疑義時，以此目錄為準**。

查法：先看 `DIGEST.md` 對應分類段（491 條精讀萃取的限制/陷阱，快掃）；要完整語法與範例再 grep 原文定位（不要整檔 Read）：

```
# 查函數（例：SetPosition）
grep -rn "^## SetPosition" references/xshelp/
# 查欄位正名（例：確認「外資買賣超」存在且拼法一致）
grep -rn "^## 外資買賣超" references/xshelp/
# 英文名或 q_ 縮寫查不到標題時，查別名表（例：GetField("Close")、q_Last）
grep -n "^| Close |" references/xshelp/ALIASES.md
```

分類速查：關鍵字（SKIPWORD/CONSTANT/CONTROLFLOW/DECLARATION）、內建函數 9 檔（GENERALFUNC/TIMEFUNC/DATEFUNC/STRINGFUNC/NUMBERFUNC/FIELDFUNC/ARRAYFUNC/TRANSACTIONFUNC/SDT）、系統函數 14 檔（PRICEGETFUNC…QUANTFACTOR）、報價欄位 Q*、資料欄位 T*、選股欄位 F*。完整清單見 `references/xshelp/INDEX.md`。SDT 家族不在官網選單（來源為站內搜尋 API），跨腳本共享狀態需求先查 `SDT.md`。

更新方式：`python scripts/crawl_xshelp.py`（有快取，全新抓取先刪 `references/xshelp/.cache/`）。

### 來源文件（references/source/ — 適合 grep / Read 查單一場景）

| 檔案 | 內容 |
|---|---|
| `references/source/XScript_官方語法與核心說明文件.md` | 1538 行完整官方語法：基礎/運算子/流程/資料存取/179 內建+216 系統函數總覽/報價 132、資料 500+、選股 400+ 欄位字典 |
| `references/source/XScript_實戰範例寶典_下.md` | 21K+ 行、**622 個場景的完整原始 XS 程式碼**（場景 620–1241）。⚠️ **此檔 594 KB，禁止整檔 Read**（會吃光 context）；一律先用 `grep "## 場景 N："` 定位，再 Read 該段落的行號區間 |

**外部資源（必要時引導使用者開啟）：**

- XS 官方語法手冊：<https://xshelp.xq.com.tw/XSHelp/>
- 官方系統腳本原始碼：<https://github.com/sysjust-xq/XScript_Preset>（1419 支 .xs，已同步至 *.20.03 版，2026-09-17；本地全文在 `references/preset/`）
- 量化積木：<https://github.com/sysjust-xq/XS_Blocks/>（使用者指定「量化積木」時才用）

## 程式碼風格

- **語言**：所有註解、`input` 描述、`retmsg`、`OutputField` 名稱一律 **繁體中文**
- **分隔**：邏輯區塊用 `// ============================== // N. [中文區塊標題] // ==============================`
- **行尾註解**：每個 input/var 行尾用 `// 中文說明 (單位)`
- **目的而非語法**：註解寫「為什麼這樣做」，不要寫「這行在做什麼」
- **註解禁止關鍵字**：產出的註解不要出現「強制模板」、「雙重判定」等提示詞痕跡

## 互動原則

1. **🚨 類別不明先問**：使用者沒明確指定「指標 / 警示 / 選股 / 交易 / 函數」其中一種時，**第一步永遠是反問**，不可猜測。這是最重要的一條原則 — 類別錯了整支腳本架構都會錯。詢問方式見 Step 1。
2. **頻率與商品也要問清楚**：類別確認後，再確認執行頻率（Tick / 分鐘 / 日線等）、目標商品（台股 / 期貨 / 選擇權 / 美股）— 因為這兩項會影響欄位可用性與寫法。
3. **不可行就直說**：不要為了取悅使用者強寫不可行的腳本（例如分鐘級選股）。
4. **先給可執行最小版**：把核心邏輯寫對，再逐步加上停損停利、濾網、防呆。
5. **欄位字串要校驗**：寫完後先 `grep -rn "^## 欄位名" references/xshelp/`（官方鏡像，最終權威）確認欄位名稱位元級正確；英文名或 `q_` 縮寫（如 `"Close"`、`q_Last`）查不到標題時，再查 `references/xshelp/ALIASES.md` 別名表；輔以 `references/cheatsheet.md` §2 的頻率切換/正名對照。
6. **修改既有腳本走「最小變更」**：使用者貼上現有腳本要求修改／增補時，只改需求涉及的行，其餘原封保留，**不要整支重寫**（除非使用者明說要重寫）。先做影響評估（會動到哪些變數、要不要新增 input、作用域是否安全），再在每個修改處用註解標出新舊對照：

   ```xs
   // [舊] _Signal = Close > Average(Close, 20);
   // [新] 改用 EMA，反應較快（使用者需求）
   _Signal = Close > XAverage(Close, 20);
   ```

   回覆時先列「修改摘要」（改了哪幾處、各自原因），再給完整腳本。原腳本若有本 skill 規範外的寫法（例如沒加 `_` 前綴）但與需求無關，指出即可，不擅自改。
7. **交付時附上使用指引**：程式碼之後簡短說明（a）在 XQ 的 XScript 編輯器新增**對應類型**的腳本並貼上（類型選錯會編譯失敗或功能不符）；（b）按「編譯」，失敗就把錯誤訊息貼回來（對照 `references/error-codes.md`）；（c）依類型套用：指標加到技術分析圖、選股到選股中心、警示加入策略雷達、交易加入自動交易（並提醒先回測、確認策略屬性的安控設定）。
