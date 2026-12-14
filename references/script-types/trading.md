# 交易腳本專家

## 🎯 專長領域

專門處理 XS 交易腳本（Trading Script）的撰寫，確保符合 XQ 自動交易系統的部位管理規範、風險控制與防呆機制。

## 目錄

1. [核心強制規則](#1-核心強制規則)
2. [期貨 vs 股票交易差異](#2-期貨-vs-股票交易差異)
3. [股票交易專屬規範](#3-股票交易專屬規範)
4. [波段策略專屬規範](#4-波段策略專屬規範)
5. [取消委託 (CancelAllOrders)](#5-取消委託-cancelallorders)
6. [防呆機制規範](#6-防呆機制規範)
7. [張數計算規範](#7-張數計算規範)
8. [逐筆洗價與狀態保存](#8-逐筆洗價與狀態保存)
9. [完整交易腳本架構範本](#9-完整交易腳本架構範本)
10. [狀態機設計（進階）](#10-狀態機設計進階)
11. [實戰策略範例 (Reference Implementation)](#11-實戰策略範例-reference-implementation)
12. [選擇權策略專題 (Option Strategy)](#12-選擇權策略專題-option-strategy)
13. [進階語法專題 (Advanced Syntax)](#13-進階語法專題-advanced-syntax)
14. [語法重構案例 (Refactoring Case Study)](#14-語法重構案例-refactoring-case-study)
15. [期貨結算日自動轉倉（官方論壇實測範本）](#15-期貨結算日自動轉倉官方論壇實測範本)
16. [自動交易與回測的官方眉角（XQ lesson 教學站彙整）](#16-自動交易與回測的官方眉角xq-lesson-教學站彙整)
17. [SDT 共享資料表：多商品策略資金控管（官方範例）](#17-sdt-共享資料表多商品策略資金控管官方範例)
18. [SDT 比對寫入：全策略最多同時持有 N 檔（名額鎖）](#18-sdt-比對寫入全策略最多同時持有-n-檔名額鎖)
19. [部位指令全覽：SetPosition 與 Buy／Sell／Short／Cover](#19-部位指令全覽setposition-與-buysellshortcover)
20. [xs-helper 最佳實踐](#20-xs-helper-最佳實踐)
21. [撰寫檢查清單](#21-撰寫檢查清單)
22. [官方範例索引](#22-官方範例索引)
23. [參考資源](#23-參考資源)

## 1. 核心強制規則

### ⚡ 雙重部位同步檢查（CRITICAL）

**核心邏輯：**

- `filled` = 帳戶內目前執行商品的「實際部位」(Actual Position)
- `position` = 自動交易系統內目前執行商品的「預期部位」(Expected/Strategy Position)

**強制規則：**

> 所有部位異動邏輯必須同時判定 `filled` 與 `position` 的一致性

**為什麼需要雙重檢查？**
避免委託單在「送出但尚未成交」期間重複觸發訊號（`filled=0` 但 `position<>0`）

**同步判斷式範例：**

```delphi
// 🚨 強制規則：必須同時檢查 filled 與 position
if filled <>0 and position <>0 and filled = position then begin
    // 執行出場或調整邏輯
end;
```

### 📋 狀態檢查邏輯模板

#### 1️⃣ 進場前檢查

```delphi
// 確保空手且無未成交委託
if filled = 0 and position = 0 and (進場條件) then begin
    SetPosition(...);
end;
```

#### 2️⃣ 多單出場前檢查

```delphi
// 確保實際持有多單且與策略一致
if filled > 0 and position > 0 and filled = position and (出場條件) then begin
    SetPosition(0);
end;
```

#### 3️⃣ 空單出場前檢查

```delphi
// 確保實際持有空單且與策略一致
if filled < 0 and position < 0 and filled = position and (出場條件) then begin
    SetPosition(0);
end;
```

#### 4️⃣ 例外：部分成交時的保護性出場（停損、收盤強平）

`filled = position` 擋的是「委託在途時重複送單」，但**部分成交**時（如 `Position = 2`、`Filled = 1`）它也會把停損擋住，
部位就這樣卡著沒人處理。保護性出場改成只要求「有實際部位、且策略還沒送出平倉」：

```delphi
// 多單停損／強平：不等全部成交
if filled > 0 and position > 0 and (停損或強平條件) then begin
    SetPosition(0, MARKET, label:="停損出場");
end;
```

- 不會重複送單：`SetPosition(0)` 之後下一次洗價 `Position` 已是 0，條件不再成立。
- 未成交的那部分不用自己刪：官方說明 SetPosition 遇到先前委託未完全成交時，會**先刪除該委託，再依實際成交量送出新委託**（xshelp/TRANSACTIONFUNC.md「交易指令的執行方式」範例 #4）。
- 一般的訊號出場（交叉、時間）仍可沿用 `filled = position`；本段是依上述官方機制推導的設計，不是官方原文的規定。

### ⚠️ 一次洗價只執行第一個交易指令

官方規則（xshelp/TRANSACTIONFUNC.md「交易指令的優先順序」）：

1. `Position`、`Filled` 是**洗價前的快照**，同一次洗價內呼叫 `SetPosition` 後不會馬上改變。
2. 同一次洗價呼叫多個交易指令時，**只執行第一個**，之後的全部忽略。

所以程式碼順序就是優先順序：**強平、停損寫在最前面，進場寫在最後**，並用 `else if` 串成單一路徑，
避免「停利先被呼叫、停損被忽略」或同一次洗價先出場又進場（見 anti-patterns #33）。

## 2. 期貨 vs 股票交易差異

### 商品類型判斷

**Input 參數：**

```delphi
input: _Market(1, "商品類型", InputKind:=Dict(["股票", 1], ["期貨", 2]));
```

### 關鍵差異對照表

| 項目           | 期貨                             | 股票                           |
| -------------- | -------------------------------- | ------------------------------ |
| **交易單位**   | `口`                             | `張`                           |
| **部位判斷**   | `position = 0` / `position <> 0` | `Filled` + `Position` 雙重檢查 |
| **資格檢查**   | 無需檢查                         | 需檢查「買賣現沖」等           |
| **委託價格**   | `market` (市價)                  | `close`, `open`, 或讓價        |
| **未平倉成本** | `filledAvgPrice`                 | `FilledAvgPrice`               |
| **強制平倉**   | 無特殊限制                       | 當沖需收盤前平倉               |

### 期貨簡化範例

```delphi
input: _GoalPrice(30, "上漲點數"),
       _StopLost(50, "跌破點數");

var: _InCondition(false), _OutCondition(false);

// 僅支援分鐘
if barfreq <> "Min" then raiseRunTimeError("僅支援分鐘");

// 進場條件
_InCondition = close - GetField("開盤價", "D") >= _GoalPrice;

// 出場條件
_OutCondition = filledAvgPrice - close >= _StopLost;

// 期貨不需要 Filled=Position 雙重檢查
if position = 0 and _InCondition then setposition(1, market);
if position <> 0 and _OutCondition then setposition(0, market);
```

**注意：**

- 期貨無需 `Filled = Position` 同步檢查，只需 `position` 判斷
- 期貨通常使用 `market` 市價下單
- 期貨不需要現沖資格檢查

---

## 3. 股票交易專屬規範

股票（含 ETF）一律套用 §1 的雙重部位檢查模板（進場 `filled = 0 and position = 0`、出場 `filled = position`，
部分成交時的保護性出場見 §1 例外），單位是「張」（見 §7）；期貨的差異見 §2。

## 4. 波段策略專屬規範

### 資源預載 (SetBarBack/SetTotalBar)

**背景：** 波段策略需要較長的歷史資料進行回測與計算，必須在腳本開頭預先宣告資料長度。

**規範：**

```delphi
// ==============================
// 資源預載區 (波段策略必備)
// ==============================
SetBarBack(90);  // 跨頻率/跨商品引用時需要
SetTotalBar(121); // 持有期數 + 安全邊界

// 計算公式：SetTotalBar(持有期數 × 2 + 20)
// 範例：持有 60 日 → SetTotalBar(140)
````

**注意事項：**

- **當沖策略：** 不需要設定 `SetTotalBar`，系統預設足夠。
- **波段策略：** 根據 `period` 參數動態計算，建議至少 `持有期數 × 2`。
- **警示：** 200 根可能仍不足，請根據回測報錯調整。

---

## 5. 取消委託 (CancelAllOrders)

**背景：** 用於安全地撤銷所有未成交的委託單，避免在刪改單過程中因成交導致部位不同步。

**核心特性：**

- **非同步執行**：指令發出後需等待主機確認。
- **狀態鎖定**：在等待確認期間，`Position` 鎖定，後續 `SetPosition` 無效。
- **自動同步**：刪單完成後，系統會自動將 `Position` 更新等於 `Filled`。

**標準寫法 (使用 State 狀態機)：**

```delphi
var: intrabarpersist _CancelState(0);

// 觸發刪單條件 (例如：價格偏離過大)
if _CancelState = 0 and Position <> Filled and (刪單條件) then begin
    CancelAllOrders();
    _CancelState = 1; // 標記進入刪單狀態
end;

// 檢查刪單是否完成 (Position = Filled 代表已同步)
if _CancelState = 1 and Position = Filled then begin
    _CancelState = 0; // 重置狀態
    // 可在此處執行後續邏輯 (如重新掛單)
end;
```

**使用場景：**

- 追價失敗後取消舊單
- 停損觸發時撤銷所有掛單
- 收盤前清理戰場

---

## 6. 防呆機制規範

### 1️⃣ 環境與頻率防呆

```delphi
// 檢查執行頻率
if BarFreq <> "Min" then RaiseRunTimeError("僅支援分鐘線頻率");

// 檢查商品資格（現股當沖 - 分多空判斷）
input: _Period(0, "持有期數(0=當沖)");
input: _Direction(1, "方向", InputKind:=Dict(["多", 1], ["空", -1]));

// 當沖資格分多空檢查
if _Period = 0 and (
    (_Direction = 1 and not (GetSymbolInfo("先買現沖") or GetSymbolInfo("買賣現沖")))
    or (_Direction = -1 and not GetSymbolInfo("買賣現沖"))
) then return;

// 檢查 input 參數
if _StopLoss <= 0 or _TakeProfit <= 0 then
    RaiseRunTimeError("停損停利參數必須大於 0");
```

**重點說明：**

- **多單當沖：** 需要「先買現沖」**或**「買賣現沖」資格（兩者擇一即可）
- **空單當沖：** 只需要「買賣現沖」資格（無法僅先買）
- **波段策略：** 不需要現沖資格檢查

### 2️⃣ 參數歸零機制（當沖必備）

**核心邏輯：**
避免跨日汙染參數，必須在腳本運算區塊最上方偵測新交易日並將狀態變數歸零

```delphi
// 1. 每日參數歸零區
if IsFirstCall("Date") then begin
    // 狀態旗標歸零
    _EntryFlag = 0;
    _ExitFlag = 0;

    // 價格紀錄歸零
    _EntryPrice = 0;
    _StopLossPrice = 0;
    _TakeProfitPrice = 0;

    // 計數器歸零
    _BarNumberOfToday = 0;

    // 快取前一日數據（若需要）
    _Yesterday_AvgPrice = GetField("均價", "D")[1];
end;
```

### 3️⃣ 收盤前強制平倉（當沖）

```delphi
// 4. 收盤前強制出場
// 台股 13:25 進入收盤集合競價、13:30 撮合後收盤，13:30 才送單已來不及，時間要抓在 13:25 前
if CurrentTime >= 132000 then begin  // 13:20 強制平倉
    // 強平不要求 Filled = Position：有部位或在途委託都要出清，不讓部位留到隔日
    if Filled <> 0 or Position <> 0 then begin
        SetPosition(0, MARKET, label:="收盤前強制平倉");
    end;
end;

// 緊急警示（收盤前10分鐘仍有持倉）
if CurrentTime >= 132000 and filled <> 0 then begin
    Alert("注意：收盤前10分鐘仍有持倉！");
end;
```

### 4️⃣ 漲跌停鎖死防護（空單當沖）

```delphi
// 5. 漲停前強制出場（防空單鎖死）
value1 = (close - GetField("參考價", "D")) / GetField("參考價", "D") * 100;

if filled < 0 and position < 0 and value1 >= 9.5 then begin
    SetPosition(0, label:="接近漲停，強制平倉空單");
end;
```

## 7. 張數計算規範

### 🚨 強制規則：以「張」為單位

**背景：**

- 台股 1 張 = 1000 股
- XQ 自動交易目前不支援零股

**公式：**

```delphi
// ✅ 正確：計算可買張數
input: _Amount(50, "每筆投入金額(萬)");

var: _Lots(0);

// 使用漲停價計算（符合券商最嚴格額度控管）
_Lots = IntPortion(_Amount * 10000 / (GetField("漲停價", "D") * 1000));

// 進場
if _EntryCondition and filled = 0 and position = 0 then begin
    SetPosition(_Lots);
end;

// 更新進場價格 (使用成交均價)
if filled > 0 and position > 0 and filled = position then begin
    _EntryPrice = FilledAvgPrice;
end;
```

**錯誤範例：**

```delphi
// ❌ 錯誤：直接用股價計算
_Quantity = IntPortion(_Amount * 10000 / close);  // 這會算出「股數」而非「張數」
```

## 8. 逐筆洗價與狀態保存

### IntrabarPersist 關鍵字

**背景：**
XQ 日線回測預設開啟逐筆洗價，變數會在每個 Tick 重置回開盤狀態

**規範：**
凡涉及「狀態紀錄」或「累計數值」的變數，必須使用 `intrabarpersist`

```delphi
var: intrabarpersist _Flag(0);           // 狀態旗標
var: intrabarpersist _CumulativePos(0);  // 累計持倉
var: intrabarpersist _LastMonth(0);      // 最後成交月份
var: intrabarpersist _EntryPrice(0);     // 進場價格
```

## 9. 完整交易腳本架構範本

### 當沖多單策略範例

```delphi
// ==============================
// 1. 參數宣告區
// ==============================
input:
    _Amount(50, "每筆金額(萬)"),
    _StopLoss(2, "停損(%)"),
    _TakeProfit(4, "停利(%)"),
    _MA_Short(5, "短均線"),
    _MA_Long(20, "長均線");

// 1.2 交易濾網與限制 (Adv)
input: _DayMode(0, "交易日限制", InputKind:=Dict(["無", 0], ["周一休", 1], ["周二休", 2], ["周三休", 3], ["周四休", 4], ["周五休", 5]));
input: _EstVolume(3000, "預估量>N張");
input: _IndexLimit(1.5, "大盤漲跌±N%不交易"); // 極端盤勢濾網


// ==============================
// 2. 變數宣告區
// ==============================
var:
    intrabarpersist _EntryFlag(0),      // 進場旗標
    intrabarpersist _EntryPrice(0),     // 進場價格
    intrabarpersist _StopPrice(0),      // 停損價
    intrabarpersist _ProfitPrice(0),    // 停利價
    _Lots(0),                           // 下單張數
    _MA_S(0),                           // 短均線
    _MA_L(0);                           // 長均線

// ==============================
// 3. 環境預檢區
// ==============================
if BarFreq <> "Min" then RaiseRunTimeError("僅支援分鐘線頻率");
if GetSymbolInfo("買賣現沖") = false then return;

// 3.1 風險同意書 (強制)
input: _MakeSure(0, "了解風險請選是", InputKind:=Dict(["是", 1], ["否", 0]));
if _MakeSure <> 1 then RaiseRunTimeError("請確實了解腳本內容，並勾選【是】");

// 3.2 模式選擇 (實盤/回測)
input: _TradeMode(1, "交易模式", InputKind:=Dict(["實盤", 1], ["回測", 0]));
if _TradeMode = 1 and GetInfo("IsRealTime") = 0 then return; // 實盤模式下，非即時不執行

// 3.3 交易日濾網
if _DayMode > 0 and DayOfWeek(Date) = _DayMode then return;

// 3.4 大盤濾網 (極端行情不交易)
value1 = GetSymbolField("TSE.TW", "收盤價", "D");
value2 = GetSymbolField("TSE.TW", "收盤價", "D")[1];
if absvalue((value1 - value2) / value2 * 100) > _IndexLimit then return;


// ==============================
// 3.1 每日參數歸零區
// ==============================
if IsFirstCall("Date") then begin
    _EntryFlag = 0;
    _EntryPrice = 0;
    _StopPrice = 0;
    _ProfitPrice = 0;
end;

// ==============================
// 4. 邏輯運算區
// ==============================
// 計算均線
_MA_S = Average(Close, _MA_Short);
_MA_L = Average(Close, _MA_Long);

// 計算下單張數
_Lots = IntPortion(_Amount * 10000 / (GetField("漲停價", "D") * 1000));

// ==============================
// 5. 執行與輸出區
// ==============================
// 一次洗價只執行第一個交易指令（見 §1）：本範本的進場只在空手時、出場只在有部位時成立，彼此互斥；
// 自行增加指令時，把強平、停損放在停利與加碼之前。部分成交時的停損寫法見 §1「例外」。

// 5.1.1 進場邏輯（均線黃金交叉 + 濾網）
Condition1 = GetField("估計量") >= _EstVolume; // 預估量濾網

if filled = 0 and position = 0 and _MA_S cross above _MA_L and Condition1 then begin
    SetPosition(_Lots);
    _EntryFlag = 1;
    _OrderTime = Time; // 紀錄下單時間
end;

// 5.1.2 未成交處理 (N分鐘後取消或追價)
input: _NotTradedKill(5, "未成交N分後處理");
input: _NotTradedMode(1, "未成交處理模式", InputKind:=Dict(["取消", 1], ["市價補", 2]));

if _EntryFlag = 1 and Filled = 0 and Position <> 0 and TimeDiff(Time, _OrderTime, "M") >= _NotTradedKill then begin
    if _NotTradedMode = 1 then begin
         SetPosition(0, label:="未成交_超時取消");
         _EntryFlag = 0; // 重置旗標
    end else if _NotTradedMode = 2 then begin
         SetPosition(Position, MARKET, label:="未成交_市價補滿");
    end;
end;

// 5.1.1 更新進場價格與停損利 (成交後執行)
if filled > 0 and position > 0 and filled = position and _EntryFlag = 1 then begin
    _EntryPrice = FilledAvgPrice;
    _StopPrice = _EntryPrice * (1 - _StopLoss / 100);
    _ProfitPrice = _EntryPrice * (1 + _TakeProfit / 100);
end;

// 5.2 停損出場
if filled > 0 and position > 0 and filled = position and close <= _StopPrice then begin
    SetPosition(0, label:="觸發停損");
end;

// 5.3 移動停利出場 (Adv)
input: _OpenMoveSP(4, "獲利N%後開啟移動");
input: _ProfitPullback(2, "獲利回吐M%出場");
var: intrabarpersist _MaxUnrealizedProfit(0);
var: _ProfitPercent(0);

if Filled > 0 and Position > 0 and Filled = Position and _EntryPrice > 0 then begin
    _ProfitPercent = (Close - _EntryPrice) / _EntryPrice * 100;
    _MaxUnrealizedProfit = MaxList(_ProfitPercent, _MaxUnrealizedProfit);

    if _MaxUnrealizedProfit > _OpenMoveSP and (_MaxUnrealizedProfit - _ProfitPercent) >= _ProfitPullback then begin
        SetPosition(0, label:="移動停利");
    end;
end;

// 5.4 傳統停利出場
if Filled > 0 and Position > 0 and Filled = Position and Close >= _ProfitPrice and _OpenMoveSP = 0 then begin // 若未開啟移動停利才執行
    SetPosition(0, label:="觸發停利");
end;

// 5.5 收盤前強制平倉 (使用 EnterMarketCloseTime)
// N 是從「最後可送單時間」往前推：台股是 13:25（不是 13:30），N=10 → 13:15、N=5 → 13:20
// 台指期一般為 13:45、結算日 13:30（官方 Preset 函數/交易相關/EnterMarketCloseTime.xs）
input: _ExitPeriod(5, "收盤前N分平倉"); // 台股 13:20
if EnterMarketCloseTime(_ExitPeriod) then begin
    if Filled <> 0 then begin
        SetPosition(0, label:="收盤前強制平倉");
    end;
end;


// 5.6 持有時間相關出場 (Adv)

// 重點：計算持有天數 (日曆日 vs K棒數)
// 1. 日曆日 (Calendar Days)：使用 DateDiff(Date, FilledEntryDate)
// 2. K棒數 (Bars)：使用 GetBarOffset(FilledEntryDate, FilledEntryTime)
// 注意：XS 無內建 BarsSinceEntry 變數，需透過 GetBarOffset 計算；
//       分鐘線必須帶 FilledEntryTime，只傳日期會定位到進場當天，算出的 K 棒數偏多

input: _MaxHoldDays(10, "最多持有天數(日)");

if Filled > 0 and Position > 0 and Filled = Position then begin

    // 檢查持有天數 (日曆日) - 適用波段
    if DateDiff(Date, FilledEntryDate) >= _MaxHoldDays then begin
        SetPosition(0, label:="持有超時_日曆日");
    end;

    // 檢查持有 K 棒數 - 適用當沖或短波段
    if GetBarOffset(FilledEntryDate, FilledEntryTime) >= 20 then begin
        SetPosition(0, label:="持有超時_K棒");
    end;
end;


// ❌ 常見錯誤寫法 (Anti-Pattern)
// Warn: GetFieldStartOffset 是查「資料源頭」(上市多久)，不能用來查「這筆單」進場多久
// if GetFieldStartOffset(FilledEntryDate) > 10 then ... // 絕對錯誤！語法與邏輯皆不通


```

## 10. 狀態機設計（進階）

### 10.1 手動狀態追蹤模式 (進階)

當不信任系統變數或需在回測與實盤間取得絕對一致性時，可使用 `IntrabarPersist` 自行紀錄進場資訊。

```delphi
var: intrabarpersist _EntryDate(0);

// 進場邏輯
if Position = 0 and Filled = 0 and (進場條件) then begin
    SetPosition(1, Market);
    _EntryDate = Date; // 自行紀錄進場日期
end;

// 出場邏輯 (持有 N 日)
// Warn: 這裡的 [20] 在日線代表 20 天，在分鐘線代表 20 根 Bar (可能都在同一天)
if Position = 1 and Filled = 1 and Date[20] >= _EntryDate then begin
    SetPosition(0, Market);
end;
```

### 10.2 狀態機適用情境

當腳本有超過 5 種進出場判斷機制時，建議使用狀態機

```delphi
var: intrabarpersist _State(0);
// 0: 空手
// 1: 委託中
// 2: 已處理未成交
// 3: 持倉中
// 4: 收盤強平

// 狀態轉換邏輯
if _State = 0 and (進場條件) then begin
    SetPosition(_Lots);
    _State = 1;  // 轉為委託中
end;

if _State = 1 and filled > 0 and position > 0 and filled = position then begin
    _State = 3;  // 轉為持倉中
end;

if _State = 3 and (出場條件) then begin
    SetPosition(0);
    _State = 0;  // 轉為空手
end;
```

## 11. 實戰策略範例 (Reference Implementation)

### 📝 雙週期 MACD 當沖策略模板

**結構解析 (僅供語法參考)：**

_(註：本範例僅展示程式邏輯與架構之完整性，不代表獲利保證)_

1. **同頻率趨勢模擬**：示範如何在單一頻率下計算長週期指標，避免跨頻率引用之副作用。
2. **ControlBar 機制**：示範標準的 K 棒控制權寫法，防止訊號閃爍造成重複下單。
3. **複雜出場邏輯**：示範如何撰寫分段式移動停利與狀態重置。

```delphi
// 15Min MACD 做多當沖交易 (微型台指近月)
// 適用頻率：15分鐘

// 1. 環境設定
if BarFreq <> "Min" or BarInterval <> 15 then RaiseRunTimeError("限用15分鐘");

// 2. 參數宣告
input: _StartTime(084500, "程式開始時間");
input: _FastLen(5, "DIF短天數"), _SlowLen(25, "DIF長天數"), _MACDLen(2, "MACD天數");
input: _TrendFast(13, "趨勢DIF短天數"), _TrendSlow(89, "趨勢DIF長天數"), _TrendMACDLen(34, "趨勢MACD天數");
input: _StopLossPoint(35, "停損點數"), _TrailingPercent(0.2, "移動停利啟動%");

// 設定最大引用筆數 (重要：包含長週期參數)
SetTotalBar(MaxList(_TrendFast, _TrendSlow, _TrendMACDLen) * 4 + 100);

// 3. 變數宣告
var: _Price(0);
var: _Dif(0), _Macd(0), _Osc(0);           // 短週期 MACD
var: _TrendDif(0), _TrendMacd(0), _TrendOsc(0); // 長週期 MACD (模擬趨勢)
var: _DynamicStopPoint(0);                 // 動態停損點
var: _ProfitPoint(0);                      // 目前獲利點數
var: intrabarpersist _ControlBar(0);       // K棒控制權
var: intrabarpersist _HighestPrice(0);     // 持倉期間最高價

_Price = WeightedClose();

// 4. 指標計算
// 短週期 (5/25/2)
_Dif = XAverage(_Price, _FastLen) - XAverage(_Price, _SlowLen);
_Macd = XAverage(_Dif, _MACDLen);
_Osc = _Dif - _Macd;

// 長週期 (13/89/34) - 用長參數模擬大趨勢，避免跨頻率
_TrendDif = XAverage(_Price, _TrendFast) - XAverage(_Price, _TrendSlow);
_TrendMacd = XAverage(_TrendDif, _TrendMACDLen);
_TrendOsc = _TrendDif - _TrendMacd;

if CurrentTime >= _StartTime then begin

    // 5. 進場條件
    // 趨勢 MACD > 0 且柱狀體向上，短線柱狀體也向上
    condition1 = _TrendOsc > 0 and _TrendDif > 0 and _Osc >= _Osc[1] and _Osc[1] >= 0;
    // 確保同一根 K 棒不重複進場
    condition2 = _ControlBar <> CurrentBar;

    if Position = 0 and condition1 and condition2 then begin
        SetPosition(1);
        _HighestPrice = 0; // 進場重置最高價
        _ControlBar = CurrentBar; // 鎖定這根 Bar
    end;

    // 6. 出場與停利邏輯
    if Position = 1 and Filled = 1 then begin

        // A. 初始停損
        if Close <= FilledAvgPrice - _StopLossPoint then begin
            SetPosition(0);
            _HighestPrice = 0;
            _ControlBar = CurrentBar;
        end else begin

            // B. 移動停利計算
            // 更新持倉最高價
            if Close > _HighestPrice then _HighestPrice = Close;

            if _HighestPrice > 0 then begin
                _ProfitPoint = _HighestPrice - FilledAvgPrice;

                // 分段式停利邏輯
                if _ProfitPoint < 200 then begin
                    // 獲利小於 200 點：使用初始停損或百分比回檔
                    // 這裡簡化邏輯，用戶原意是動態調整 _DynamicStopPoint
                    if _ProfitPoint > (Close * _TrailingPercent / 100) then
                       _DynamicStopPoint = Close * (_TrailingPercent/100);
                    else
                       _DynamicStopPoint = _StopLossPoint;
                end else begin
                    // 獲利大於 200 點：使用 1/3 回檔法 (鎖住大部分獲利)
                    _DynamicStopPoint = _ProfitPoint / 3;
                end;

                // 觸發移動停利 或 指標反轉 (Osc 下穿 0)
                if Close <= (_HighestPrice - _DynamicStopPoint) or _Osc Cross Below 0 then begin
                    SetPosition(0);
                    _HighestPrice = 0;
                    _ControlBar = CurrentBar;
                end;
            end;
        end;
    end;

    // 7. 尾盤強制平倉
    if Position <> 0 and CurrentTime >= 134300 then begin
        SetPosition(0);
        _HighestPrice = 0;
        _ControlBar = CurrentBar;
    end;
end;
```

## 12. 選擇權策略專題 (Option Strategy)

### ⚠️ 舊世代 vs 現代化寫法對比

在早期 (2010前)，交易者習慣用「字串組裝」來指定選擇權商品（如 `TX` + `N05` + `C`）。
這種寫法維護成本極高，因為月份代碼與年份代碼會不斷變動。

**現代化最佳實踐：屬性篩選法 (Attribute Filtering)**

將腳本掛在「一籃子選擇權」群組上，讓腳本自動判斷「我是不是你要找的那檔」。

| 特性       | 舊式寫法 (String Assembly)   | 現代化寫法 (Attribute Filtering)       |
| :--------- | :--------------------------- | :------------------------------------- |
| **邏輯**   | `Symbol = "TX2N05C18000.TF"` | `GetSymbolInfo("StrikePrice") = 18000` |
| **維護性** | ❌ 需每月修改代碼            | ✅ 萬年通用 (只需掛對群組)             |
| **複雜度** | 高 (需處理年月代碼轉換)      | 低 (直接讀取屬性)                      |

### 📝 現代化週選雙賣策略 (含動態避險)

**適用場景：** 策略雷達/選股中心 (指定群組：台指選週)
**策略邏輯：** 09:00 雙賣價平外一檔，遇逆勢 20 點則平倉觀望(鎖單)，回檔則恢復持倉。

**命名規則參考 (過濾依據)：**

- **選擇權 (Options)：**
  - **月選 (不操作)**： `TXO` (含每月第三週 W3)
  - **週選 (操作)**：
    - 週三到期：`TX1`, `TX2`, `TX4`, `TX5`
    - 週五到期：`TXU`, `TXV`, `TXX`, `TXY`, `TXZ`

- **期貨 (Futures)：**
  - **大台指**：`TX` | **小台指**：`MTX` (月選), `MX1~5` (週選)
  - **電子期**：`TE` | **小電子**：`ZEF`
  - **金融期**：`TF` | **小金融**：`ZFF`

- **全日盤識別 (Full Session)：**
  - 代碼中包含 `N` 代表全日盤 (含夜盤)，例如 `FITXN*1` 或 `TXON02...`
  - 若無 `N` 只有標 (一般) 則僅含日盤 (08:45-13:45)

```delphi
// 現代化週選雙賣策略範例
// 核心概念：屬性篩選 + 狀態機動態避險



input: _Underlying("FITXN*1.TF", "標的代碼");
input: _Gap(50, "履約價間距");      // 價外 N 點
input: _RiskPoint(20, "避險點數");  // 逆勢多少點平倉
input: _MaxRetry(5, "最大避險次數");

var: _SpotPrice(0), _ATM(0);
var: _MyStrike(0), _MyType("");
// 狀態機: 0=空手, 1=持倉(雙賣), 2=避險(暫時平倉)
var: intrabarpersist _State(0);
var: intrabarpersist _EntryPrice(0);
var: intrabarpersist _Count(0); // 避險次數

// 0. 代碼過濾 (排除月選 TXO)
// 雖然掛在週選群組最保險，但增加此行可防止掛錯
// TXO 代表月選 (含 W3)，TX1/2/4/5 代表週選
if InStr(Symbol, "TXO") > 0 then return;

// 1. 計算標的價平 (09:00 定錨)
if CurrentTime = 090000 or _ATM = 0 then begin
    _SpotPrice = GetSymbolField(_Underlying, "Close");
    if _SpotPrice > 0 then begin
        _ATM = Round(_SpotPrice / 50, 0) * 50; // 週選通常為 50 點一跳
    end;
    _Count = 0; // 每日重置
end;

// 2. 獲取自身屬性
_MyStrike = GetSymbolInfo("履約價");
_MyType = GetSymbolInfo("買賣權");

// 3. 目標履約價篩選
// 賣 Call: 價平 + Gap (例如 20050)
condition1 = (_MyType = "Call" and _MyStrike = _ATM + _Gap);
// 賣 Put: 價平 - Gap (例如 19950)
condition2 = (_MyType = "Put" and _MyStrike = _ATM - _Gap);

// 09:00 進場
if _State = 0 and Position = 0 and (condition1 or condition2) and CurrentTime >= 090000 and CurrentTime < 090500 then begin
    SetPosition(-1);
    _State = 1;
    _EntryPrice = Close;
end;

// 4. 動態避險監控 (持倉狀態)
if _State = 1 and Position = -1 then begin
    // 若權利金上漲(虧損)超過避險點數 -> 先行平倉(鎖單)
    if Close >= _EntryPrice + _RiskPoint then begin
        SetPosition(0);
        _State = 2; // 轉入避險狀態
        _Count += 1;
    end;
end;

// 5. 恢復持倉監控 (避險狀態)
// 邏輯：價格跌回原價 + 時間 > 09:10 + 次數未滿
if _State = 2 and Position = 0 and CurrentTime > 091000 then begin
    if _Count <= _MaxRetry and Close <= _EntryPrice then begin
        SetPosition(-1);
        _State = 1; // 轉回持倉狀態
    end;
end;


// 6. 尾盤或次數過多強制平倉
if (CurrentTime >= 133500) or (_Count > _MaxRetry) then begin
    if Position <> 0 then SetPosition(0);
    _State = 0;
end;
```

## 13. 進階語法專題 (Advanced Syntax)

### 🔄 群組遍歷 (Group Iteration)

**用途**：在單一腳本中遍歷指定群組的所有商品（常用於盤前掃描或盤後分析）。
**注意**：此語法通常用於「自動交易中心」的策略執行，而非個別商品的回測。

```delphi
// 群組掃描範例
// 執行頻率：日 (因為要掃描收盤價)
setTotalBar(1);

input: _OpGroup(Group); // 群組變數
var: _OpGroupSize(0), _i(0);

_OpGroupSize = GroupSize(_OpGroup); // 取得群組大小

for _i = 1 to _OpGroupSize begin
    // 取得第 _i 個成員代碼與收盤價
    Print(_OpGroup[_i], GetSymbolField(_OpGroup[_i], "Close", "D"));
end;
```

## 14. 語法重構案例 (Refactoring Case Study)

### ⚠️ 可運行但有風險 (Running with Risks)

以下是一個 **「可以編譯執行」** 但隱藏潛在風險的腳本。雖然 XS 編譯器容許這些寫法，但為了資產安全，建議進行優化。

**潛在風險分析 (Risk Analysis)：**

1. **變數宣告位置**：雖然部分版本允許在 `if` 區塊內宣告變數，但這可能導致變數範圍 (Scope) 混亂，建議統一在檔案最上方宣告。
2. **條件變數持久化**：`long_condition` 使用 `intrabarpersist` 雖然配合手動重置 (`= false`) 可以運作，但邏輯較為冗餘且易出錯。
3. **收盤價停損 (關鍵風險)**：使用 `plratio` (基於收盤價) 判斷停損。若盤中瞬間暴跌 10% 但收盤拉回，**此邏輯將不會觸發停損**。這在實戰中是極度危險的。
4. **冗餘運算**：計算了 `highestPriceToday` 但進場條件未使用，徒增運算成本。

**✅ 正確重構版本 (Best Practice)：**

```delphi
// 策略：區間突破 (Donchian Channel Breakout)
// 修正重點：變數宣告置頂、觸價停損機制

input: _Length(9, "計算期數");
input: _LossPercent(2, "止損(%)");
input: _ProfitPercent(6, "止盈(%)");
input: _StartTime(091500, "開始計算時間");

// 變數宣告 (全部移到最上方)
var: _TakeProfitPrice(0);
var: _StopLossPrice(0);

// 進場條件
// 時間允許 + 突破前 N 根高點
condition1 = Time >= _StartTime and High > Highest(High, _Length)[1];

// 1. 進場邏輯
if Position = 0 and condition1 then begin
    SetPosition(1, MARKET);
end;

// 2. 出場邏輯 (持有且已成交)
if Position = 1 and Filled = 1 then begin

    // 計算停損停利價 (基於成交均價)
    _TakeProfitPrice = FilledAvgPrice * (1 + _ProfitPercent / 100);
    _StopLossPrice = FilledAvgPrice * (1 - _LossPercent / 100);

    // A. 停利 (觸價即出)
    // 若當根最高價碰到停利價 -> 出場
    if High >= _TakeProfitPrice then begin
        SetPosition(0, MARKET);
        // 註：回測可用 SetPosition(0, _TakeProfitPrice) 模擬限價單
    end;

    // B. 停損 (觸價即出)
    // 若當根最低價碰到停損價 -> 出場
    if Low <= _StopLossPrice then begin
        SetPosition(0, MARKET);
    end;
end;

// 3. 尾盤強制平倉
if Time >= 134000 and Position <> 0 then SetPosition(0);
```

## 15. 期貨結算日自動轉倉（官方論壇實測範本）

**平台語意（虎科大許教授 2025-08-20 實測確認）**：監控「近月連續合約」（如 FITXN*1.TF）時，結算日跨合約切換（8 月 → 9 月）**在策略不中斷的情況下，`Position`、`Filled`、`intrabarpersist` 變數全部保留**。這是自動轉倉可行的前提。

```xs
// 監控商品：台指期近月份合約(全日盤)(FITXN*1.TF)
if GetInfo("IsRealTime") = 0 then return;
var: intrabarpersist _switch(0);

// 結算日 13:29 起記下部位（結算日 13:30 收盤，不要用 13:44！）
if Date = GetSymbolInfo("到期日") then
    if CurrentTime >= 132900 then
        if Position <> 0 then _switch = Position;

// 15:00 夜盤開盤後，在新合約上重建部位
if CurrentTime >= 150000 and _switch <> 0 then begin
    SetPosition(Position + _switch, market);
    _switch = 0;
end;
```

三個必懂的眉角：

1. **為何是 `Position + _switch` 不是 `_switch`**：部位變數跨結算保留 — 日盤 1 口多單被結算後，程式裡 `Position`/`Filled` **仍是 1**（實際庫存已歸零）。要真的買 1 口，必須 `SetPosition(2)`。
2. **到期日判斷用 `GetSymbolInfo("到期日")`，不要用 `GetLastTradeDate`**：後者是「該月第三個星期三」的公式值，**不反映假期（如颱風假）順延**；前者當天開盤前就會更新成順延後的正確日期（教授實測含颱風假情境）。
3. **結算日時間規則**：最後交易日台指期日盤 **13:30 收盤**（非 13:45）；**到期合約本身沒有盤後時段**，但監控的連續代碼（FITXN*1）15:00 起會接上**新合約的夜盤** — 這正是轉倉程式碼能在 15:00 觸發的前提。任何以「到期合約的 13:30 之後」為前提的判斷不會執行（收盤後無 tick 洗價）— 想在 13:44「收盤前 Filled 一次」的設計整個不可行。

反面教訓（同串討論的原始想法為何行不通）：收盤後（非自動洗價）程式不執行，13:44 根本不會有洗價觸發判斷。注意本串**僅實測確認 `Position`/`Filled`/`intrabarpersist` 變數跨結算保留**；一般變數（如 `Value1`）是否同樣保留未經驗證。正解就是上面「盤中 13:29 記錄 → 15:00 重建」的兩段式。

## 16. 自動交易與回測的官方眉角（XQ lesson 教學站彙整）

> 錯誤代碼另見 `references/error-codes.md`（自動交易 1000–1501）。

### 委託／部位機制

- **`Position` = 策略目標部位（＝送出的委託單），`Filled` = 帳號實際成交部位。** 進出場只判斷 `Filled`：委託未成交而條件又成立時，會在「同一張委託書上改價」（可刻意用來每次追最新價：`if Filled=0 and 進場 then SetPosition(1)`）。只判斷 `Position`：買單未成交而出場條件成立會直接刪單，條件頻繁觸發會反覆「下單→刪單」，官方不建議。要委託價穩定就進出場都判 `Position=Filled`；要每次追價就只用 `Filled`。
- **刪未成交委託用 `CancelAllOrders()` / `CancelAllOrders(label:="標記")`，不要用 `SetPosition(Filled)`**：後者若刪單當下剛好部分成交，`Filled` 已變動，`SetPosition` 會反手送單把部位拉回目標，造成非預期成交。`CancelAllOrders` 只刪未成交、保留已成交。**重點語意：送出後不會立即改 `Position`，且刪單確認前任何 `SetPosition` 都不立即執行 — XS 會「記住最後一次」`SetPosition` 值，待刪單完成依最新 `Filled` 再執行（不是丟棄）。** 判斷刪單完成用旗標 `State=1` 搭配 `Position=Filled`。
- **收盤後系統自動把 `Position` 調成 `Filled`**（委託僅當日有效，確保隔日開盤兩者一致；整日盤期貨在夜盤結束時也做此調整）。**IOC** 未成交會被交易所取消，系統收到通知後自動把 `Position` 改回原值（否則永不同步）。**目前不支援 FOK 委託條件。** 寫跨日波段/IOC 策略別自行硬設 `Position`。

### 暖機區間必跳過下單

- 自動交易啟動時的「**資料讀取區間**」（讀 N 根歷史 K 棒暖機）內任何交易指令都不執行、`Position` 恆為 0、執行紀錄會出現錯誤提示。用 `if GetInfo("TradeMode")=0 then return;` 偵測並跳過下單。
- 若啟用「策略部位計算功能」，會進入「**策略部位計算區間**」，此區間交易指令以歷史資料**模擬撮合**（`Position`/`Filled` 會動但不送真實委託），用來讓波段策略判斷當下是否已在場內。

### 回測撮合規格（解釋「成交價/量與直覺不符」）

- **成交判斷落在「下一根（或下一筆）K 棒」**：買進市價→成交在開盤價；限價 `P>=開盤價`→成交在開盤價；`P>=最低價`→成交在委託價 `P`；`P<最低價`→不成交等下一根。賣出對稱（看最高價）。單根成交量上限 = `Min(委託量, 該 K 棒成交量)`，未足量遞延下一根。
- 🚨 **「模擬逐筆洗價」把 K 棒拆成 O/H/L/C 四筆 tick，每筆量僅 1/4**，若在 H（最高）那筆送市價買單，實際會成交在之後的最低價 L → 回測過度樂觀。修正：自動交易回測勾「**觸發即判斷成交**」（觸發當下那筆 tick 價立即成交），選股/雷達可選成交「當期收盤價」。**寫回測前務必確認此選項。**
- **總報酬率算法依產品而異，不可混用**：選股/雷達回測不含資金，用「**時間加權報酬率**」（每日再平衡）；自動交易回測有資金，用「**最大投入報酬率**」= 淨利 / 最大投入金額。獲利因子 = 毛利/ABS(毛損)×SIGN(淨利)：只賺不賠回 `+0`、只賠不賺回 `-0`、無交易回 `n/a`，一般 >1.5 才堪用。「交易分析」頁顯示的進出場價是回測頻率原始點位，**非計算報酬所用的還原價**，拿它自行驗算會對不上。

### 實單細節

- 連續月份商品（`FITX*1.TF`）實際以最近月份合約送委託；指定月份商品到期時系統自動停止該商品執行。自動交易回測有「**每日部位歸零**」選項，當沖勾了免自己寫收盤平倉。
- **送單前系統檢查是否過收單時段**：例如收到 13:30:00 收盤價觸發洗價時呼叫交易指令，因已過收盤，委託不會送出。
- 自動交易僅支援證券、期貨帳號（複委託/群組/零股不支援）。
- **鎖帳號**：`GetInfo("AT_AID")` 字串**區分大小寫**，但 XS 字串比對預設不分大小寫 — 要用 `StrCompare(a, b, False)=0` 才會區分大小寫來鎖定帳號（不符可 `RaiseRunTimeError` 擋下）。券商代碼由 `GetInfo("AT_BID")` 取得（SINOAP 永豐金、YUANTA 元大、KGIAP 凱基、FUBONFAP 富邦、MEGA 兆豐、SYSTRADE 內建模擬…）。

## 17. SDT 共享資料表：多商品策略資金控管（官方範例）

> SDT 完整規範見 `references/xshelp/DIGEST.md` SDT 段。**`_L`（策略共享）僅策略雷達與自動交易實盤支援，回測不支援。** 用來讓同一策略掛的多檔商品互通交易狀態。

經典用途：**全策略資金上限控管** — 每檔商品把自己占用的資金寫進共用 SDT，進場前先 `SDT_Sum_L` 算全策略已投入金額，未超上限才下單：

```xs
input: _AVAILABLE_FUNDS(1000000, "資金上限"), _TRADE_NUM(5, "下單張數");
vars: _usedFund(0);
array: _keyName[]("");

once begin
    SDT_SetValue_L(Symbol, "實際庫存", 0);
    SDT_SetValue_L(Symbol, "占用資金", 0);
end;

// 成交狀態變動時，更新這檔商品的實際占用資金
if Filled <> SDT_GetValue_L(Symbol, "實際庫存") then begin
    SDT_SetValue_L(Symbol, "實際庫存", Filled);
    if Position > Filled then                       // 有未成交委託：未成交部分先用漲停價保守估
        Value1 = (Filled * FilledAvgPrice + (Position - Filled) * GetField("漲停價", "D")) * 1000
    else
        Value1 = Filled * FilledAvgPrice * 1000;
    SDT_SetValue_L(Symbol, "占用資金", Value1);
end;

_usedFund = SDT_Sum_L("占用資金");                    // 全策略已投入金額

Condition1 = Close cross over Average(Close, 10);
// 進場前檢查：加碼後總資金不可超過上限（市價用漲停價估算）
Condition3 = _AVAILABLE_FUNDS >= (_usedFund + (GetField("漲停價", "D") * 1000 * _TRADE_NUM));

if GetInfo("IsRealTime") = 1 and Condition1 and Condition3
        and Position = 0 and Filled = 0 then begin
    SetPosition(_TRADE_NUM, Market);
    SDT_SetValue_L(Symbol, "占用資金", GetField("漲停價", "D") * 1000 * _TRADE_NUM);  // 送單時先記估算值
end;
```

三個要點：① 市價單無法預知成交價，**送單時先用漲停價估占用資金**（保守），**成交後再以 `FilledAvgPrice` 更新**為實際成本；② 台股張數要 `× 1000` 換股數算金額；③ 跨商品「先讀 `_usedFund` 再決定下單」有競態風險，資金控管這種強一致需求，關鍵寫入可改用 `SDT_SetValueIf_L` 保證原子性（寫法見 §18）。

## 18. SDT 比對寫入：全策略最多同時持有 N 檔（名額鎖）

§17 的資金控管是「先讀總額再下單」，多檔同時觸發時可能一起超過上限。需要**硬上限**時，把名額做成計數器，用 `SDT_SetValueIf_L` 搶名額：只有「讀到的值寫入前沒被別檔改掉」的那檔會成功。

```xs
input: _MaxHold(3, "全策略最多持有檔數"), _Qty(1, "下單張數");
var: intrabarpersist _HasSlot(false);   // 這檔是否已占用名額
var: _cur(0);                           // 讀到的目前持有檔數

// 0. 初始化共用計數器（已存在就不覆寫，避免重啟的商品把別人占的名額清掉）
once begin
    if not SDT_HasKey_L("_ALL") then SDT_SetValue_L("_ALL", "持有檔數", 0);
end;

// 1. 進場：先搶名額，搶到才下單
condition1 = Close cross over Average(Close, 10);
if GetInfo("IsRealTime") = 1 and condition1 and Position = 0 and Filled = 0 and _HasSlot = false then begin
    _cur = SDT_GetValue_L("_ALL", "持有檔數");
    if _cur < _MaxHold then begin
        if SDT_SetValueIf_L("_ALL", "持有檔數", _cur + 1, _cur) then begin
            _HasSlot = true;
            SetPosition(_Qty, Market);
        end;
    end;
end;

// 2. 出場
condition2 = Close cross under Average(Close, 10);
if GetInfo("IsRealTime") = 1 and condition2 and Position > 0 then SetPosition(0, Market);

// 3. 完全出清後歸還名額；被搶就留到下次洗價再試
if _HasSlot and Position = 0 and Filled = 0 then begin
    _cur = SDT_GetValue_L("_ALL", "持有檔數");
    if SDT_SetValueIf_L("_ALL", "持有檔數", _cur - 1, _cur) then _HasSlot = false;
end;
```

要點：

- `SDT_SetValueIf_L` 放在獨立的 `if`，不和 `_cur < _MaxHold` 用 `and` 串接（原因見 anti-patterns #32）
- `_HasSlot` 必須 `intrabarpersist`，否則下一次洗價就忘了自己占過名額，會重複歸還
- key `"_ALL"` 是自訂字串，不是商品代碼；SDT 的 key 本來就可以是任何字串
- `_L` 只能在自動交易**實盤**執行，回測會回錯誤；要先回測，請把名額鎖拿掉、改在回測報告看最大同時持倉
- 官方範例 2 原文的變數名大小寫與底線不一致（宣告 `_AVAILABLE_FUNDS`、`_TRADE_NUM`，內文寫 `_availableFunds`、`_tradeNum`），照抄會編譯失敗；§17 已改成一致寫法

## 19. 部位指令全覽：SetPosition 與 Buy／Sell／Short／Cover

官方 TRANSACTIONFUNC 有五個改部位的指令。`SetPosition` 給**絕對目標部位**，其餘四個是以目前 `Position` 為基準的**相對加減碼**（官方執行邏輯如下）：

| 指令 | 等同於 | 用途 |
|---|---|---|
| `SetPosition(N)` | 目標部位設為 N（正多、負空、0 平倉；非整數一律捨去小數） | 進出場、反手、平倉，**本 skill 預設** |
| `Buy(N)` | `Position < 0` 時 `SetPosition(N)`；否則 `SetPosition(Position + N)` | 多單加碼（空單時先全平再建多） |
| `Sell(N)` | `Position > 0` 時 `SetPosition(MaxList(Position - N, 0))` | 多單減碼，最低到 0，不會變空單 |
| `Short(N)` | `Position > 0` 時 `SetPosition(-N)`；否則 `SetPosition(Position - N)` | 空單加碼（多單時先全平再建空） |
| `Cover(N)` | `Position < 0` 時 `SetPosition(MinList(Position + N, 0))` | 空單減碼，最高到 0，不會變多單 |

- 四個相對指令的第一參數必須是**正整數**；`N = 0` 是特殊用法：`Sell(0)` 平掉全部多單、`Cover(0)` 回補全部空單、`Buy(0)` 回補全部空單、`Short(0)` 平掉全部多單，方向不符時沒有作用。
- 第二參數是委託價（例：`Buy(1, Close)`、`Buy(1, MARKET)`），不給就用策略的預設買進／賣出價格；也能加 `label:="標記"`。
- **為什麼預設用 `SetPosition`**：逐筆洗價下腳本每個 tick 都會執行，`Buy(1)` 只要條件持續成立就會一直加碼；`SetPosition(1)` 重複執行仍是 1 張。官方 Preset 64 支自動交易腳本中，只有 `1-常用下單方式/05-多單減碼.xs`、`06-空單減碼.xs` 兩支用相對指令示範分批加減碼（註解直言「每次連續上漲 3 筆時就買進 1 張，可以買進很多張，沒有限制」），其餘進出場都用 `SetPosition`。
- **把 MultiCharts 策略轉成 XS 時**：MC 的 `Buy`、`SellShort` 是「進場訊號」且預設不重複加碼，`Sell`、`BuyToCover` 是「出場」，與 XS 同名函數語意不同，一律改寫成 `SetPosition`，不要逐字保留。

確實要分批加碼時，相對指令要配上限守門：

```xs
input: _MaxLots(3, "最多加碼到幾張"), _Length(20, "均線期數");
var: intrabarpersist _LastAddDate(0);

// 每天最多加碼一次，且總部位不超過上限
if Position = Filled and Position < _MaxLots and Date <> _LastAddDate
    and Close > Average(Close, _Length) then begin
    Buy(1, label:="分批加碼");
    _LastAddDate = Date;
end;

// 跌破均線一次減 1 張；Sell 不會把部位變成空單
if Position > 0 and Position = Filled and Close < Average(Close, _Length) then
    Sell(1, label:="分批減碼");
```

### 成交紀錄函數：出場價、持有時間、自算損益

| 函數 | 回傳 |
|---|---|
| `FilledAvgPrice` | 目前未平倉部位的先進先出成本；`Filled = 0` 時回傳 0；不含交易成本 |
| `FilledEntryDate` / `FilledEntryTime` / `FilledEntryTimeMS` | 目前未平倉部位（先進先出）第一筆的建立日期／時間 |
| `FilledRecordCount` | 執行至今的**實際成交筆數**（買 5 張分 2／2／1 張成交算 3 筆） |
| `FilledRecordDate(i)` / `FilledRecordTime(i)` / `FilledRecordTimeMS(i)` | 第 i 筆成交的日期／時間，i 從 1 到 `FilledRecordCount` |
| `FilledRecordPrice(i)` / `FilledRecordQty(i)` | 第 i 筆成交價、成交量（數量一律為正） |
| `FilledRecordBS(i)` | 第 i 筆方向：買進 1、賣出 -1 |
| `FilledRecordIsRealtime(i)` | 1 = 即時區間成交、0 = 策略部位計算區間（回測一律 0） |

```xs
var: _i(0), _BuyCost(0), _SellAmt(0), _LastExitPrice(0);

// 最近一筆成交若是賣出，就是多單的出場價
if FilledRecordCount > 0 and FilledRecordBS(FilledRecordCount) = -1 then
    _LastExitPrice = FilledRecordPrice(FilledRecordCount);

// 逐筆加總買進成本與賣出金額（未含手續費與稅）
_BuyCost = 0;
_SellAmt = 0;
for _i = 1 to FilledRecordCount begin
    if FilledRecordBS(_i) = 1 then begin
        _BuyCost = _BuyCost + FilledRecordPrice(_i) * FilledRecordQty(_i);
    end else begin
        _SellAmt = _SellAmt + FilledRecordPrice(_i) * FilledRecordQty(_i);
    end;
end;
```

官方範例：Preset `自動交易/0-基本語法/06-FilledRecord函數.xs`（本地彙整見 `references/preset/自動交易.md`）。

## 20. xs-helper 最佳實踐

### 通用注意事項

適用所有腳本的通用規則（input/var 加 `_` 前綴、var 只放常數初始值、相等用 `=` 不用 `==`、回溯用 `Close[1]` 不用 `Close(-1)`、`intrabarpersist` 變數每日歸零用 `IsFirstCall("Date")`、跨頻率回溯直接寫 `GetField(...)[N]`、`SetTotalBar` 等預讀取函數不受 if 控制）統一見 `references/master-guide.md` §2.A 與 SKILL.md Step 4，本檔只列專屬注意事項。

### 交易腳本專屬注意事項

- **部位函數**：進出場用 `setposition`，狀態用 `position`、`filled`；官方的 `Buy`／`Sell`／`Short`／`Cover` 是相對加減碼，只在明確要分批加減碼時用（見 §19）
- **嚴禁使用**：`marketposition`（XQ 無此函數）
- **雙重檢查**：所有部位判斷都必須同時檢查 `filled` 與 `position`
- **狀態保存**：使用 `intrabarpersist` 宣告狀態變數

## 21. 撰寫檢查清單

- [ ] 所有部位判斷都包含 `filled` 與 `position` 雙重檢查
- [ ] 當沖腳本包含每日參數歸零機制
- [ ] 包含環境預檢（頻率、商品資格）
- [ ] 張數計算使用 `IntPortion` 且以「張」為單位
- [ ] 使用 `intrabarpersist` 宣告狀態變數
- [ ] 包含停損停利機制
- [ ] 當沖腳本包含收盤前強制平倉
- [ ] 空單腳本包含漲停前強制平倉
- [ ] 所有 input 參數都加上 `_` 前綴且有中文描述
- [ ] 關鍵邏輯有繁體中文註解
- [ ] 註解不包含「強制模板」、「雙重判定」等提示詞相關字眼

## 22. 官方範例索引

### XScript Preset 交易範例

**資源位置：** 本地彙整檔 `references/preset/自動交易.md`（官方 [XScript_Preset](https://github.com/sysjust-xq/XScript_Preset) 的 `自動交易/` 目錄全文，先 `grep -n "^## .*關鍵字" references/preset/自動交易.md` 定位再讀該段）

#### 🎯 0-基本語法（12 個核心範例）

**必讀範例：**

- `01-SetPosition.xs` - 完整的 SetPosition 函數說明
  - 學習重點：Position 概念、預期部位設定
  - 包含：市價委託、限價委託、讓價機制
- `03-Filled.xs` - Filled 函數詳解
  - 學習重點：實際部位查詢、成交狀態判斷
  - 包含：Filled vs Position 差異說明

- `07-Position跟Filled的異動時機點.xs` - 核心概念（重要）
  - 學習重點：Position 與 Filled 何時會改變
  - 包含：委託流程完整說明

**進階範例：**

- `04-SetPosition範例#4(追價).xs` - 追價策略
- `04-SetPosition範例#5(加碼).xs` - 加碼邏輯
- `05-FilledAvgPrice以及停損停利範例.xs` - 停損停利實作
- `06-FilledRecord函數.xs` - 成交記錄查詢

#### 📋 1-常用下單方式

包含常見的下單模式範例：

- 市價單、限價單
- 追價單、停損單
- 分批進場策略

#### 🚪 2-下單出場方式

包含各種出場策略：

- 停損停利出場
- 時間出場
- 訊號反轉出場
- 移動停損

#### 🤖 3-Algo策略委託

量化交易進階功能：

- TWAP（時間加權平均價格）
- VWAP（成交量加權平均價格）
- 冰山委託

#### 📊 常見技術分析

基於技術指標的交易策略：

- 均線策略
- KD 策略
- MACD 策略
- 布林通道策略

### 學習路徑建議

#### 初學者（第 1-2 週）

1. **必讀**：`01-SetPosition.xs` - 理解交易腳本基礎
2. **必讀**：`03-Filled.xs` - 理解部位查詢
3. **必讀**：`07-Position跟Filled的異動時機點.xs` - 理解核心機制
4. **練習**：撰寫簡單的買進持有策略

#### 進階者（第 3-4 週）

1. **學習**：`05-FilledAvgPrice以及停損停利範例.xs` - 風險控制
2. **學習**：`04-SetPosition範例#4(追價).xs` - 進階委託
3. **練習**：撰寫均線交叉策略 + 停損停利
4. **參考**：`常見技術分析` 資料夾的策略範例

#### 專家（第 5 週以上）

1. **研究**：`3-Algo策略委託` 資料夾
2. **研究**：多策略組合
3. **實戰**：回測優化、參數調整
4. **進階**：開發自訂指標與函數

### 範例特色標記

我們為每個範例標記了特色，方便快速查找：

- 🔰 **入門級**：適合初學者，概念清晰
- ⭐ **推薦**：經典範例，必讀必懂
- 🎯 **實戰**：可直接用於實盤
- 🧪 **實驗**：進階技巧，需謹慎使用
- 📖 **教學**：包含詳細註解說明

## 23. 參考資源

- **官方範例索引**: `references/examples-index.md` (自動交易腳本段落)
- **XS 語法手冊**: <https://xshelp.xq.com.tw/XSHelp/>（SetPosition、Buy、Sell、GetQuote 等完整說明）
- **常見錯誤**: `references/anti-patterns.md`
- [XScript Preset Repository](https://github.com/sysjust-xq/XScript_Preset)

### 官方範例庫（本地 `references/preset/`，來源 GitHub）

- **官方範例集：** <https://github.com/sysjust-xq/XScript_Preset> 的 `自動交易/` 目錄
- **12 個基本語法範例**
- **完整的技術分析策略範例**
