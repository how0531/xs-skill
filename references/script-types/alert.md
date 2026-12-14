# 警示腳本專家

## 🎯 專長領域

專門處理 XS 警示腳本（Alert Script）的撰寫，確保符合策略雷達的執行規範與即時監控邏輯。

## 📋 核心規範

### 1️⃣ 基本警示語法

```delphi
// 觸發警示
if (觸發條件) then begin
    ret = 1;
    retMSG = "警示訊息內容";  // 必須設定警示名稱
end;
```

**⚠️ 重要：**

- 警示腳本**無法使用** `OutputField`
- 必須使用 `retMSG` 設定警示名稱以利推播

### 2️⃣ 盤中即時資料欄位

警示腳本支援分鐘頻率的即時欄位，可即時監控盤中變化

```delphi
// 取得 1 分鐘頻率數值
value1 = GetField("內盤量", "1");
value2 = GetField("外盤量", "1");
value3 = GetField("均價");  // 不指定頻率則依執行頻率

// 常用即時欄位
value4 = GetField("買進特大單量", "1");
value5 = GetField("賣出特大單量", "1");
value6 = GetField("量比");
value7 = GetField("成交金額(元)", "1");   // 官方欄位名含 (元)；無單位別名僅限 "D" 頻率
```

**支援的即時欄位：**

- 成交金額、均價
- 內盤量、外盤量、上漲量、下跌量
- 估計量、量比
- 總成交次數、內盤成交次數、外盤成交次數
- 買進/賣出特大單量、大單量、中單量、小單量
- 買進/賣出特大單金額、大單金額、中單金額、小單金額
- 累計委買、累計委賣、基差、波動率等

### 3️⃣ Tick 資料處理

#### 基本 Tick 欄位

```delphi
value1 = GetField("Date", "Tick");        // 成交日期
value2 = GetField("Time", "Tick");        // 成交時間
value3 = GetField("Close", "Tick");       // 成交價格
value4 = GetField("Volume", "Tick");      // 成交單量
value5 = GetField("BidAskFlag", "Tick");  // 內外盤標記（1=外盤, -1=內盤, 0=中立）
value6 = GetField("BidPrice", "Tick");    // 買進價格
value7 = GetField("AskPrice", "Tick");    // 賣出價格
value8 = GetField("SeqNo", "Tick");       // 資料編號（每日從 1 開始）
```

> ✅ 已查證：`BidAskFlag`=內外盤、`BidPrice`=買入價、`AskPrice`=賣出價、`SeqNo`=當日序號（官方搜尋 API ename 對應，中英文皆可用）。`TickGroup` 也確認存在（官方教材「台股逐筆撮合的連續成交Tick序列」），標示逐筆撮合下每筆成交的位置，5 種值：
> - `-1` 非逐筆撮合（開盤第一筆、收盤那筆）
> - `0` 逐筆撮合但只撮出單筆
> - `1` 連續成交序列的第一筆、`2` 中間任一筆、`3` 最後一筆
>
> 用途：一筆大額委託吃掉多檔委賣會產生「連續成交序列」（多筆不同價的成交同屬一筆委託），靠 `TickGroup` 把整串找出來加總，才是這筆的真實力道。`ReadTicks` 會自動把連續成交序列合併成一列（省去手動用 TickGroup 拼），故有 ReadTicks 時通常不需自己讀 TickGroup。

#### 讀取 Tick 序列

```delphi
// 讀取當前 Tick
value1 = GetField("Close", "Tick");

// 讀取前一筆 Tick
value2 = GetField("Close", "Tick")[1];

// 讀取前兩筆 Tick
value3 = GetField("Close", "Tick")[2];
```

#### 使用 ReadTicks 函數（推薦）

ReadTicks 會自動合併連續成交序列，簡化邏輯

```delphi
input: _filterMode(1, "篩選方式", inputkind:=dict(["買盤",1], ["賣盤",-1]));
input: _filterVolume(100, "大單門檻");

var: intrabarpersist _readtick_cookie(0);   // ReadTicks 內部使用
array: _tick_array[100, 11](0);              // 儲存 Tick 資料的二維陣列
var: _row_count(0), _idx(0);

// 讀取 Tick 資料
_row_count = ReadTicks(_tick_array, _readtick_cookie);

for _idx = 1 to _row_count begin
    // _tick_array[_idx, 5] = 內外盤標記
    // _tick_array[_idx, 10] = 總成交量（連續成交序列會自動合併）
    if _tick_array[_idx, 5] = _filterMode and _tick_array[_idx, 10] >= _filterVolume then begin
        ret = 1;
        retMSG = "觸發大單";
    end;
end;
```

**ReadTicks 回傳的陣列結構：**

| Column | 內容 |
|--------|------|
| 1 | 日期 |
| 2 | 時間 |
| 3 | 成交價 |
| 4 | 成交量 |
| 5 | 內外盤註記（1=外盤, -1=內盤） |
| 6 | Tick 編號（SeqNo） |
| 7 | 成交方式註記（-1=集合競價；0=逐筆撮合單筆成交；>0=MultiTick 序列的 Tick 筆數，官方 PRICERELFUNC 明定） |
| 8 | 連續成交序列第一筆位置 |
| 9 | 連續成交序列最後一筆位置 |
| 10 | 總成交量（連續序列會合併） |
| 11 | 總成交金額（元） |

### 4️⃣ 連續成交序列（TickGroup）

```delphi
value1 = GetField("TickGroup", "Tick");
```

**TickGroup 回傳值：**

- `-1`: 不是逐筆撮合（如開盤、收盤）
- `0`: 逐筆撮合，只產生一筆成交
- `1`: 連續成交序列的第一筆
- `2`: 連續成交序列的中間筆
- `3`: 連續成交序列的最後一筆

**應用：**
判斷大單是否由單一委託產生多筆成交

### 5️⃣ 進階：歷史時間區間分析 (GetBarOffset)

**用途：** 鎖定過去特定時間區間（例如：昨日 12:00 ~ 收盤），計算該區間的高低點或成交量，並與今日即時數據比較。

**核心邏輯：**

1. 找出區間起始與結束的 K 棒位置 (Offset)。
2. 計算區間長度 (Length)。
3. 使用 `SimpleHighest` 或 `SimpleLowest` 配合 `[Offset]` 引用。

**範例：今日開盤 < 昨日午盤(12:00~13:29) 最高價**

```delphi
// 設定 K 棒位置
variable: _idx_start(0), _idx_end(0), _interval_len(0);
variable: _yst_high(0);

if Date <> Date[1] then begin
    // 取得昨日(Date[1]) 特定時間的 Offset
    // 12:00:00 (較早，Offset 較大)
    _idx_start = GetBarOffset(Date[1], 120000);
    // 13:29:00 (較晚，Offset 較小)
    _idx_end = GetBarOffset(Date[1], 132900);

    // 計算區間長度
    _interval_len = _idx_start - _idx_end;

    // 確保區間有效
    if _idx_end > 0 and _interval_len > 0 then begin
        // 計算該區間最高價
        // SimpleHighest(序列, 期數)[位移]
        // 從 _idx_end (昨日收盤前) 開始，往回算 _interval_len 根
        _yst_high = SimpleHighest(High, _interval_len)[_idx_end];
    end;
end;

// 觸發條件
if _yst_high > 0 and Open < _yst_high then begin
    ret = 1;
    retMSG = "開盤低於昨日午後高點";
end;
```

**⚠️ 注意事項：**

- `GetBarOffset` 回傳的是「距離現在」的根數，所以時間越早，數值越大。
- 引用序列時，位移值應使用「較晚的時間點 (`_idx_end`)」。

## 🔧 常見應用模板

### 📊 大單監控（使用報價欄位）

```delphi
input: _filterMode(1, "篩選方式", inputkind:=dict(["買盤",1], ["賣盤",-1]));
input: _filterVolume(100, "大單門檻");

value1 = GetField("Time", "Tick");       // 時間
value2 = GetField("Close", "Tick");      // 價格
value3 = GetField("Volume", "Tick");     // 單量
value4 = GetField("BidAskFlag", "Tick"); // 外盤=1, 內盤=-1

if value4 = _filterMode and value3 >= _filterVolume then begin
    ret = 1;
    retMSG = text("大單：", numtostr(value3, 0), "張");
end;
```

### 🔔 盤中漲幅排行

```delphi
input: _S(group, "排行股票");
array: _rankRT[2000, 2](-9999);

SetTotalBar(10);
value1 = GroupSize(_S);

// 將清單的商品代碼與漲跌幅放入陣列
for value2 = 1 to value1 begin
    value3 = 100 * (GetSymbolField(_S[value2], "Close", default = 0)
        - GetSymbolField(_S[value2], "參考價", "D", default = 0))
        / GetSymbolField(_S[value2], "參考價", "D", default = 1);
    _rankRT[value2, 1] = strtonum(leftStr(_S[value2], 4));
    _rankRT[value2, 2] = value3;
end;

// 將陣列依漲跌幅排序
Array_Sort2d(_rankRT, 1, value1, 2, false);

print("========== 漲跌幅前10 ==========");
print("日期時間：", numtostr(datetime, 0));

for value2 = 1 to 10 begin
    print(text("排名", numtostr(value2, 0), "商品: "),
        text(numtostr(_rankRT[value2, 1], 0), ".TW"),
        " / 漲跌幅: ", _rankRT[value2, 2]);
end;

print("==============================");

if symbol = text(numtostr(_rankRT[1, 1], 0), ".TW") then begin
    ret = 1;
    retMSG = "進入漲幅榜首";
end;
```

### ⚡ 均價突破監控

```delphi
// 當分鐘收盤價突破當日均價時觸發
value1 = GetField("均價");

if close cross above value1 then begin
    ret = 1;
    retMSG = "價格突破均價";
end;
```

### 📈 量比異常監控

```delphi
input: _Threshold(2.0, "量比門檻");

value1 = GetField("量比");

if value1 >= _Threshold then begin
    ret = 1;
    retMSG = text("量比達", numtostr(value1, 2), "倍");
end;
```

### 🔍 大戶連續買超

```delphi
input: _Days(3, "連續天數");

var: intrabarpersist _Count(0);

// 計算大單買超
value801 = GetField("買進特大單量", "1") + GetField("買進大單量", "1");
value802 = GetField("賣出特大單量", "1") + GetField("賣出大單量", "1");
value888 = value801 - value802;

// 每日歸零
if Date <> Date[1] then _Count = 0;

// 如果今日大單買超，計數器加 1
if value888 > 0 then _Count += 1;

// 連續 N 分鐘大單買超則觸發
if _Count >= _Days then begin
    ret = 1;
    retMSG = text("連續", numtostr(_Count, 0), "分鐘大單買超");
end;
```

## 🚨 常見錯誤與修正

### ❌ 錯誤 1：使用 OutputField

```delphi
// ❌ 錯誤：警示腳本不支援
outputField1(value1, "數值");
```

**修正：**

```delphi
// ✅ 正確：使用 retMSG
if (條件) then begin
    ret = 1;
    retMSG = text("數值：", numtostr(value1, 2));
end;
```

### ❌ 錯誤 2：報價欄位 vs Tick 欄位混淆

```delphi
// ⚠️ 風險：q_Last 會隨洗價更新，可能與 K 棒不一致
value1 = q_Last;  // 報價欄位

// ✅ 建議：使用 Tick 欄位保證與洗價一致
value1 = GetField("Close", "Tick");
```

### ❌ 錯誤 3：未設定 retMSG

```delphi
// ❌ 錯誤：無法推播警示名稱
if (條件) then ret = 1;
```

**修正：**

```delphi
// ✅ 正確：設定 retMSG
if (條件) then begin
    ret = 1;
    retMSG = "警示內容";
end;
```

## 💡 xs-helper 最佳實踐

### 通用注意事項

適用所有腳本的通用規則（input/var 加 `_` 前綴、var 只放常數初始值、相等用 `=` 不用 `==`、回溯用 `Close[1]` 不用 `Close(-1)`、`intrabarpersist` 變數每日歸零用 `IsFirstCall("Date")`、跨頻率回溯直接寫 `GetField(...)[N]`、`SetTotalBar` 等預讀取函數不受 if 控制）統一見 `references/master-guide.md` §2.A 與 SKILL.md Step 4，本檔只列專屬注意事項。

### 警示腳本專屬注意

- **禁止使用 OutputField**：警示腳本不支援 OutputField
- **必須使用 retMSG**：設定警示訊息以利推播
- **Tick 數據處理**：使用 ReadTicks 自動合併連續成交
- **分鐘頻率支援**：支援分鐘線 GetField 即時監控

## 📚 官方範例索引

### XScript Preset 警示範例

**資源位置：** 本地彙整檔 `references/preset/警示.md`（官方 [XScript_Preset](https://github.com/sysjust-xq/XScript_Preset) 的 `警示/` 目錄全文，先 `grep -n "^## .*關鍵字" references/preset/警示.md` 定位再讀該段）

#### 🚨 !語法範例

- Tick 數據處理範例
- retMSG 警示訊息設定
- 即時監控邏輯

#### 📋 17 個專題類別

- **籌碼監控**：大單追蹤、法人買超等
- **市場常用語**：常用警示條件
- **出場常用警示**：停損、停利警示
- **技術分析**：KD、MACD 警示
- **當沖交易型**：當沖監控策略
- **短線操作型**：短線警示條件
- **波段操作型**：中長線警示

### 📚 參考資源

- **官方範例索引**: `references/examples-index.md` (警示腳本段落)
- **XS 語法手冊**: <https://xshelp.xq.com.tw/XSHelp/>（GetQuote 報價、RetMsg、GetField 完整說明）
- **常見錯誤**: `references/anti-patterns.md`
- [Tick 欄位應用](https://www.xq.com.tw/lesson/xspractice/tick%E6%AC%84%E4%BD%8D%E7%9A%84%E6%87%89%E7%94%A8/)
- [盤中即時欄位](https://www.xq.com.tw/lesson/xspractice/%E7%9B%A4%E4%B8%AD%E5%8D%B3%E6%99%82%E8%B3%87%E6%96%99%E6%AC%84%E4%BD%8D%E7%9A%84%E6%87%89%E7%94%A8/)
- [連續成交序列](https://www.xq.com.tw/lesson/xspractice/%E5%8F%B0%E8%82%A1%E9%80%90%E7%AD%86%E6%92%AE%E5%90%88%E7%9A%84%E7%A9%BF%E5%83%B9tick/)

### 官方範例庫（本地 `references/preset/`，來源 GitHub）

- **官方範例集：** <https://github.com/sysjust-xq/XScript_Preset> 的 `警示/` 目錄
- **17 個專題類別**
- **Tick 數據處理範例**

### 系統內建警示範例

可參考策略雷達內建策略：

- 價量異常 → 量比異常
- 大單監控 → 特大單買超
- 技術指標 → 均線突破

## ✅ 撰寫檢查清單

- [ ] 觸發條件設定 `ret = 1`
- [ ] 設定 `retMSG` 警示訊息
- [ ] 未使用 `OutputField`
- [ ] 使用分鐘頻率執行時，確認 GetField 頻率參數正確
- [ ] 使用 Tick 資料時，確認是否需要 ReadTicks
- [ ] 使用 `intrabarpersist` 宣告狀態變數（若需累計）
- [ ] input 參數都有 `_` 前綴且有中文描述
- [ ] 關鍵邏輯有繁體中文註解
- [ ] 已設定 SetBarBack 與 SetTotalBar 確保數據足夠

## 策略雷達的官方眉角（XQ lesson 教學站彙整）

> 錯誤代碼另見 `references/error-codes.md`（雷達即時 5023–5032、雷達回測 4–34）。

### 觸發頻率由面板「觸發設定」決定，不是腳本

同一支 `ret=1` 腳本，實際通知頻率看雷達面板「觸發設定」四模式：

- **連續觸發**：每次成交/洗價符合都通知
- **K 棒內單次觸發**：同一根 K 棒只通知第一次，換 K 棒可再通知
- **啟動後只觸發一次**：整個執行期間只通知第一次
- **單次洗價模式**：只把「最後一根 K 棒」符合的商品列出即停止，執行邏輯類似選股中心 — 可拿逐筆洗價的警示腳本當「即時掃描一次」用

同一段腳本配不同觸發設定，結果數量差很多。

### 跨商品前提條件的兩種做法（計算跟誰的行情走不同）

- **基準商品參照**（雷達設定畫面右方按鈕）＝等於同時跑另一支獨立雷達，只有基準商品先符合、原雷達觸發才發出。不用改腳本，計算跟著**基準商品**行情更新。
- **腳本內** `GetSymbolField("TSE.TW", "收盤價")`（TSE.TW=加權指數）取值、末參數指定頻率做跨頻率 — 計算跟著**觸發商品（當前個股）**行情更新，較精確但要改腳本。
- 兩商品報價更新時間差，即使邏輯相同結果仍可能略不同。

### SDT 跨商品分享運算值（策略雷達支援 `_L`）

內建 `Stochastic` 這類函數只能算執行商品。策略雷達裡同一策略的每檔商品把自己的運算結果寫進策略共享 SDT，任一商品就能讀到全部（改寫自官方「SDT 共享資料表全攻略」範例 1，規範見 master-guide §10）：

```xs
SetTotalBar(100);
input: _Ratio(60, "多數門檻 (%)");
var: _rsv(0), _k(0), _d(0);              // 自己的 RSV / K / D
var: _i(0), _n(0), _bull(0), _fresh(0);  // 迴圈索引、key 數、K>D 檔數、今日有更新檔數
array: _keyName[]("");                   // 動態字串陣列，接 SDT_GetKeys_L 的結果

value1 = Stochastic(9, 3, 3, _rsv, _k, _d);

if CurrentBar > 31 then begin
    // 1. 寫入自己的最新 KD，附日期讓別檔判斷新鮮度
    SDT_SetValue_L(Symbol, "K", _k);
    SDT_SetValue_L(Symbol, "D", _d);
    SDT_SetValue_L(Symbol, "Date", Date);

    // 2. 掃全策略：只計入今天有更新的商品（沒成交的商品不會更新，值可能是舊的）
    SDT_GetKeys_L(_keyName);
    _n = Array_GetMaxIndex(_keyName);
    _bull = 0;
    _fresh = 0;
    for _i = 1 to _n begin
        if SDT_GetValue_L(_keyName[_i], "Date") = Date then begin
            _fresh = _fresh + 1;
            if SDT_GetValue_L(_keyName[_i], "K") > SDT_GetValue_L(_keyName[_i], "D") then _bull = _bull + 1;
        end;
    end;

    // 3. 自己 KD 黃金交叉，且全策略多數商品 K > D 才觸發
    if _k cross over _d and _fresh > 0 and _bull * 100 >= _Ratio * _fresh then begin
        ret = 1;
        retmsg = text("KD 黃金交叉，全策略 ", numtostr(_bull, 0), "/", numtostr(_fresh, 0), " 檔 K > D");
    end;
end;
```

- `_L` 只在策略雷達**實盤**有效，雷達回測會回錯誤；要回測只能拿掉跨商品濾網
- 很多商品都要讀同一檔代表商品（如 TSE.TW）的運算結果時，也可以只讓代表商品寫入、其他商品讀取，省掉每檔重算
- 官方原範例在 `Print` 裡對 `SDT_GetValue_L(...)` 加了 `[1]`，SDT 不保留前期值，請勿模仿（見 anti-patterns #32）

### 自動洗價的送單與重洗機制

- 自動洗價可在盤前/無成交時運算，但**「送單」只在券商收單時段執行**，超出則紀錄顯示「非收單時段」且交易指令不執行。
- **換 Bar 後第一次自動洗價會重洗已結束的 K 棒，該次不觸發警示或交易。** 自動洗價不產生新 K 棒；商品持續無成交時運算用的仍是最後一次成交的 K 棒。間隔可設 1~60 秒。
- 期貨盤前 2 分鐘不能刪改單、證券盤前不能下市價單；雷達/自動交易的期貨一律送「範圍市價單」。

### 回測解讀

- 🚨 **回測「交易方向」預設**：雷達沒設方向時系統預設「**作空**」（非直覺的作多）。回測起訖日預設近 3 個月，重啟後回復預設、自訂區間不保留 — 回測前務必明設方向與區間。
- **整體統計用時間加權報酬率（TWR）**，項目名後標「**(單筆)**」者才是單一交易逐筆進出的報酬 — 兩套數字別混。
- 「模擬逐筆洗價」：日頻回測用「當天 1 分鐘 K 棒」洗價、週/月頻用「日資料」洗價；不勾則只用每根 K 棒最後的開高低收量。進/出場價只有「下期開盤價」或「當期收盤價」兩選項。
- 6.20 起回測「出場方式」可指定「**出場腳本**」（用另一支警示腳本做客製化出場），四種出場至少勾一種。回測「證券單邊交易費用」要換算：例手續費 3 折 + 交易稅 0.3%，單邊 ≈ 0.19% = `((0.1425%×0.3×2)+0.3%)/2`。

### 跨「分鐘＋日＋週」三重濾網要拆腳本串接

單一雷達腳本**無法**在一支內做「日線+週線+盤中分鐘」多頻率濾網（選股只支援日線以上、不含分鐘/Tick）。標準做法：把日線以上濾網寫成**選股腳本**設每日自動執行，結果餵給一支**盤中洗價的策略雷達**當第三重（Triple Screen）。

### 看盤常用但欄位表未列的即時報價欄位

`q_CashDirect`（佔大盤成交比重%）、`q_BoughtLotsAtOpen`（開盤委買張數）、`q_BoughtAverageAtOpen`（開盤委買均張）、`q_BidAskDiff`（委買賣差）、`q_UpSecurities`（上漲家數）、`q_UpLimitSecs`（漲停家數）、`q_OutSize`/`q_InSize`（外/內盤比）。可做盤中強勢股掃描。
