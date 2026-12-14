# 指標腳本專家

## 🎯 專長領域

專門處理 XS 指標腳本（Indicator Script）的撰寫與優化，確保符合 XQ 平台的繪圖規範與技術指標計算邏輯。

## 📋 核心規範

### 1️⃣ Plot 繪圖規範

#### 必要語法結構

```delphi
plot1(close,"收盤價");
plot2(value1,"自訂數值");
```

**強制規則：**

- `plot` 無法定義顏色、線條樣式與線條粗細
- 必須包含：plot 序列、名稱與要繪製的數值
- 必須包含 checkbox 參數

#### 多色線處理（重要）

> **⚠️ 嚴禁使用一條主線疊加多條色線**

若指標需根據數值正負或趨勢改變顏色（如 SuperTrend），應：

- ✅ 使用多條 plot 分別繪製不同狀態
- ❌ 避免圖層重複渲染
- ✅ 確保數據視窗 (Data Window) 的數值顯示清晰

**錯誤範例：**

```delphi
// ❌ 錯誤：疊加多條色線
plot1(supertrend, "SuperTrend");
if trend = 1 then plot2(supertrend, "上升趨勢");
if trend = -1 then plot3(supertrend, "下降趨勢");
```

**正確範例：**

```delphi
// ✅ 正確：條件式繪製
if trend = 1 then plot1(supertrend, "上升趨勢");
if trend = -1 then plot2(supertrend, "下降趨勢");
```

#### Plot 偏移參數 (shift:=N)

> ✅ 已確認為官方功能（XQ lesson「繪圖偏移說明」）：`shift:=N` 讓 `Plot`/`PlotN`/`PlotK`/`PlotFill` 以當根 K 棒為基準偏移（正=向右/未來、負=向左/過去，單位 K 棒數）。`PlotLine` 因本身可指定位置，**不支援** shift。每個 Plot 只能一個偏移值（給複數值會報錯）。
>
> **向右偏移畫不出來的陷阱**：正偏移超出「保留空間」不會畫；保留空間會隨 K 棒增加而縮減。到「技術分析設定 → 一般」勾「**固定保留空間**」使寬度固定不縮（最大 60），並確保設定的 K 棒數 > 偏移量。

**背景：** 在某些指標（如一目均衡表、預測指標）中，需要在當前 K 棒的基礎上向前（未來）或向後（過去）偏移繪製數值。

**支援的 Plot 函數：**

```delphi
Plot(序列編號, 數值, shift:=N)
Plot(序列編號, 數值, "序列名稱", shift:=N)
PlotN(數值, shift:=N)
PlotN(數值, "序列名稱", shift:=N)
PlotK(序列編號, vOpen, vHigh, vLow, vClose, shift:=N)
PlotK(序列編號, vOpen, vHigh, vLow, vClose, "序列名稱", shift:=N)
PlotFill(序列編號, vFrom, vTo, shift:=N)
PlotFill(序列編號, vFrom, vTo, "序列名稱", shift:=N)
```

**參數運作方式：**

- **shift 為整數**：正值向右/未來偏移，負值向左/過去偏移
- **偏移単位**：K 棒數量（例：`shift:=-2` 為向左 2 根 K 棒）
- **限制**：
  - 每個 Plot 只能有一個偏移值
  - 超出繪圖範圍的部分不會顯示

**範例：一目均衡表 (Ichimoku Cloud)**

```delphi
input: _ConvPeriod(9, "轉換天數");
input: _BasePeriod(26, "樞紐天數");
input: _LagPeriod(52, "延遲天數");

// 轉換線
Value1 = (Highest(High, _ConvPeriod) + Lowest(Low, _ConvPeriod)) / 2;

// 樞紐線
Value2 = (Highest(High, _BasePeriod) + Lowest(Low, _BasePeriod)) / 2;

// 先行帶 A
Value3 = (Value1 + Value2) / 2;

// 先行帶 B
Value4 = (Highest(High, _LagPeriod) + Lowest(Low, _LagPeriod)) / 2;

// 繪圖
Plot(1, value1, "轉換線");                      // 當根 K 棒
Plot(2, value2, "樞紐線");                      // 當根 K 棒
Plot(3, Close, "後行時間", shift:=-_BasePeriod+1); // 向左偏移 25 根
Plot(4, Value3, "先行時間(1)", shift:=_BasePeriod-1); // 向右偏移 25 根
Plot(5, Value4, "先行時間(2)", shift:=_BasePeriod-1); // 向右偏移 25 根
PlotFill(6, Value3, Value4, shift:=_BasePeriod-1);   // 雲帶填充
```

**使用場景：**

- 🔮 **預測指標**：向未來繪製預測走勢（`shift:=N`）
- 🔙 **落後指標**：向過去繪製轉折點（`shift:=-N`）
- ☁️ **雲帶指標**：結合 PlotFill 圖形化區間

---

### 2️⃣ PlotK 繪 K 棒規範

**語法結構：**

```delphi
PlotK(序列編號, 開盤價, 最高價, 最低價, 收盤價, "名稱");
```

**範例：**

```delphi
PlotK(1, open, high, low, close, "自訂K棒");
```

**限制：**

- 程式碼內不能指定顏色；2025-06-30 起柱體與外框顏色可在「繪圖設定」分別修改（見下方 PlotK 專節）
- 參數順序必須嚴格遵守

### 3️⃣ 跨頻率數據處理

#### 使用 GetField 取得不同頻率數據

```delphi
value1 = GetField("內盤量", "1");  // 1分鐘頻率
value2 = GetField("內盤量", "5");  // 5分鐘頻率
value3 = GetField("內盤量", "D");  // 日線頻率
```

#### 跨商品數據引用（強制規則）

```delphi
// ✅ 正確：使用 GetSymbolField
value1 = GetSymbolField("TSE.TW", "收盤價", "D");

// ❌ 錯誤：直接引用其他商品數據
value1 = Close of "TSE.TW";  // XS 不支援此語法
```

### 4️⃣ 繪圖設定規範

#### 使用 SetPlotLabel 設定動態標籤

```delphi
plot1(value1);
SetPlotLabel(1, "自訂標籤名稱");
```

#### 依數值變色：拆成兩個 Plot 序列

XS **沒有**在腳本中設定繪圖顏色的函數（官方鏡像無 `SetPlotColor`，也沒有 `Red`／`Green` 顏色常數）；
顏色一律由使用者在「繪圖設定」調整。要讓正負值顯示不同顏色，把它拆成兩個序列，各自在繪圖設定給色：

```delphi
if value1 >= 0 then begin
    plot1(value1, "正值");
    NoPlot(2);
end else begin
    plot2(value1, "負值");
    NoPlot(1);
end;
```

## 🔧 常見應用模板

### 📊 移動平均線指標

```delphi
input: _Length(20, "均線週期");

var: _ma(0);

// 計算移動平均
_ma = Average(Close, _Length);

// 繪圖
plot1(_ma, "移動平均線");
```

### 📈 KD 指標

```delphi
input: _Length(9, "KD 週期"), _Smooth1(3, "K 平滑"), _Smooth2(3, "D 平滑");

var: _rsv(0), _k(0), _d(0);

// 計算 RSV
_rsv = 100 * (Close - Lowest(Low, _Length)) / (Highest(High, _Length) - Lowest(Low, _Length));

// 計算 K 值
_k = Average(_rsv, _Smooth1);

// 計算 D 值
_d = Average(_k, _Smooth2);

// 繪圖
plot1(_k, "K值");
plot2(_d, "D值");
```

### 🌊 布林通道指標

```delphi
input: _Length(20, "週期"), _StdDev(2, "標準差倍數");

var: _middle(0), _upper(0), _lower(0), _std(0);

// 計算中軌
_middle = Average(Close, _Length);

// 計算標準差
_std = StandardDev(Close, _Length);

// 計算上下軌
_upper = _middle + (_StdDev * _std);
_lower = _middle - (_StdDev * _std);

// 繪圖
plot1(_upper, "上軌");
plot2(_middle, "中軌");
plot3(_lower, "下軌");
```

### 📊 成交量指標（跨頻率）

```delphi
input: _Freq("5", "頻率", InputKind:=Dict(["1分鐘","1"],["5分鐘","5"],["日線","D"]));

var: _vol(0);

// 取得指定頻率的成交量
_vol = GetField("成交量", _Freq);

// 繪圖
plot1(_vol, "成交量");
```

### 📊 期貨三大法人未平倉差值（外資淨 － 投信淨）

**沒有現成的「淨口數」欄位** — 官方只提供多空兩邊，淨額要自己相減：`外資買方未平倉口數` / `外資賣方未平倉口數` / `投信買方未平倉口數` / `投信賣方未平倉口數`（另有 `自營商…`、`三大法人買方未平倉`／`三大法人賣方未平倉`（此組**無**「口數」後綴））。四個欄位語法皆為「期貨 選擇權」，掛在台股/大盤上會**靜默回傳 0**。

```delphi
// 商品：台指期（建議近月連續 FITXN*1.TF）｜頻率：日線

// 0. 環境設定（設定函數不受 if 控制，一律放最上方）
SetAlign("籌碼", 1);        // 公布日對位：盤中取最近一筆已公布的籌碼；改 0 = 絕對對位
SetBarBack(60, "D");        // 均線回溯用

input: _MaLen(5, "差值均線天期");

var: _ForeignBull(0), _ForeignBear(0), _TrustBull(0), _TrustBear(0);
var: _ForeignNet(0), _TrustNet(0), _NetDiff(0), _DiffMa(0), _Len(0);

// 1. 環境預檢：三大法人未平倉只有日頻
if BarFreq <> "D" then RaiseRunTimeError("三大法人未平倉為日頻資料，請將週期切換為『日』");

if _MaLen < 1 then begin
    _Len = 1;
end else begin
    _Len = _MaLen;
end;

// 2. 讀取多空未平倉口數
_ForeignBull = GetField("外資買方未平倉口數", "D", Default:=0);
_ForeignBear = GetField("外資賣方未平倉口數", "D", Default:=0);
_TrustBull   = GetField("投信買方未平倉口數", "D", Default:=0);
_TrustBear   = GetField("投信賣方未平倉口數", "D", Default:=0);

// 3. 淨口數與差值
_ForeignNet = _ForeignBull - _ForeignBear;
_TrustNet   = _TrustBull   - _TrustBear;
_NetDiff    = _ForeignNet  - _TrustNet;
_DiffMa     = Average(_NetDiff, _Len);   // 同為日頻序列，可直接取均線

// 4. 繪圖：差值用雙色柱，另附均線與零軸
if _NetDiff >= 0 then begin
    Plot1(_NetDiff, "外資淨－投信淨(正)", checkbox:=1);
end else begin
    Plot2(_NetDiff, "外資淨－投信淨(負)", checkbox:=1);
end;

Plot3(_DiffMa,     "差值均線",     checkbox:=1);
Plot4(0,           "零軸",         checkbox:=1);
Plot5(_ForeignNet, "外資淨未平倉", checkbox:=0);
Plot6(_TrustNet,   "投信淨未平倉", checkbox:=0);
```

三個關鍵點：

1. **對位**：指標腳本預設絕對對位，而當日未平倉要收盤後才公布 → 盤中讀當根日 K 抓不到資料（`Default:=0` 會讓最後一根掉成 0，畫出假訊號）。`SetAlign("籌碼", 1)` 改公布日對位可解，代價是序列相對 K 棒往後挪一天（即「當下真的能知道的值」）。要嚴格依資料日做盤後分析才用 0。
2. **鎖日線**：這些欄位只有日頻。若要在分鐘線上跑，均線必須改成直接對欄位回溯 `GetField("外資買方未平倉口數","D")[N]`，**不可**對變數用 `[N]`（跨頻率對位錯，見 anti-patterns #3）。
3. **商品別**：數值屬於「掛載的那個期貨商品」，大台（FITX/FITXN）與小台（FIMTX）不同；第一次使用建議與期交所當日公布數字對帳一次。

掛上圖後：Plot1/Plot2 分設紅綠、樣式選「柱狀」，且**兩者座標軸必須設為同一個**，座標範圍選「對稱」讓零軸置中。要改掛在大盤等非期貨商品上看，把四行改成 `GetSymbolField(_FutSymbol, "外資買方未平倉口數", "D", Default:=0)` 並以 `input: _FutSymbol("FITXN*1.TF", "台指期商品代碼");` 傳入即可（第一參數只吃字串字面量／input／`Group[i]`）。

## 🚨 常見錯誤與修正

### ❌ 錯誤 1：Plot 序列不連續

```delphi
// ❌ 錯誤
plot1(value1);
plot3(value2);  // 跳過 plot2
```

**修正：**

```delphi
// ✅ 正確
plot1(value1);
plot2(value2);
```

### ❌ 錯誤 2：未處理除以零

```delphi
// ❌ 錯誤
value1 = (High - Low) / (High[1] - Low[1]);
```

**修正：**

```delphi
// ✅ 正確
if (High[1] - Low[1]) <> 0 then
    value1 = (High - Low) / (High[1] - Low[1])
else
    value1 = 0;
```

### ❌ 錯誤 3：跨頻率數據使用變數暫存

```delphi
// ❌ 錯誤：容易造成對位錯誤
var: _dayClose(0);
_dayClose = GetField("收盤價", "D");
value1 = close cross above _dayClose;
```

**修正：**

```delphi
// ✅ 正確：直接使用 GetField
value1 = close cross above GetField("收盤價", "D");
```

### 4️⃣ 進階：商品群組 (Group) 與跨商品掃描

**背景：**
XQ 提供了強大的 `Group` (商品群組) 功能，允許腳本動態指定或遍歷一組商品。搭配 `GetSymbolInfo` 和 `GetSymbolField`，可以在單一腳本內實現「跨商品掃描」與「配對交易監控」。

**核心語法：**

#### 1. 宣告與指定群組

```delphi
// 方法 A：使用者手動選擇 (Input)
input: _MyGroup(Group, "選擇群組");

// 方法 B：腳本動態指定 (Variable)
variable: _SysGroup(Group);
_SysGroup = GetSymbolGroup("TSE.TW", "成分股");
// 支援類型："成分股", "細產業", "概念股", "集團股", "期貨", "選擇權", "權證", "可轉債"
```

#### 2. 遍歷群組 (Scanning)

```delphi
// 取得群組大小
value1 = GroupSize(_MyGroup);

// 遍歷迴圈 (Index 從 1 開始)
For i = 1 to GroupSize(_MyGroup) begin
    // 取得代碼：_MyGroup[i]
    // 取得報價：GetSymbolField(_MyGroup[i], "Close")
    // 取得屬性：GetSymbolInfo(_MyGroup[i], "履約價")
end;
```

**實戰範例：自動搜尋價平選擇權 (ATM Option Scanner)**

```delphi
input: _OPGroup(Group, "選擇權群組");

variable: _i(0), _iSpotPrice(0), _KK(0);
variable: _CC(0), _PP(0);
variable: _isCallFound(false), _isPutFound(false);

// 1. 取得標的價格與價平履約價
_iSpotPrice = GetSymbolField("FITMN*1.TF", "收盤價");
_KK = Round(_iSpotPrice * 0.01, 0) * 100; // 假設間距 100

// 2. 遍歷群組尋找價平合約
_isCallFound = false;
_isPutFound = false;

For _i = 1 to GroupSize(_OPGroup) begin
    // 判斷該商品履約價是否等於價平
    if GetSymbolInfo(_OPGroup[_i], "履約價") = _KK then begin

        // 分別紀錄 Call 與 Put 的價格
        if GetSymbolInfo(_OPGroup[_i], "買賣權") = "Call" then begin
            _CC = GetSymbolField(_OPGroup[_i], "Close");
            _isCallFound = true;
        end else begin
            _PP = GetSymbolField(_OPGroup[_i], "Close");
            _isPutFound = true;
        end;

        // 若兩者都找到則提早結束迴圈
        if _isCallFound and _isPutFound then break;
    end;
end;

// 3. 輸出結果
if _isCallFound and _isPutFound then begin
    Print(Date, Time, "標的=", _iSpotPrice, "價平=", _KK, "Call=", _CC, "Put=", _PP);
end;
```

**⚠️ 限制與最佳實踐：**

1.  **InputKind 限制**：可使用 `InputKind:=SymbolGroup("類型")` 限制使用者只能選特定類型的群組。
    - 範例：`input: _OptGroup(Group, "選擇權", InputKind:=SymbolGroup("選擇權"));`
    - **⚠️ 注意**：部分 XQ 版本不支援 `InputKind:=SymbolGroup(...)`，會報「未知的關鍵字 SymbolGroup」或「目前版本不支援 InputKind 語法」。若遇此錯誤，請改成 `input: _OptGroup(Group, "選擇權群組");` 不帶 InputKind 子句，靠使用者掛指標時自行選對群組。
2.  **變數限制**：`GetSymbolField` / `GetSymbolInfo` 第一個參數**只接受 String 字面量、Input 變數、或 `Group[i]` 形式**，不接受一般 `var: _sym("")` 字串變數。（另注意：官方 FIELDFUNC 只列出 `GetSymbolInfo("欄位")` 單參數形式；本節的雙參數跨商品用法是實測可行、官方文件未收錄。）若先把 `_OptGroup[_i]` 存到 `_sym` 再傳入，會編譯錯「第 1 個參數應該是 String/Input/Group」。
3.  **聚合代碼過濾**：選擇權群組常包含 `TXO00.TF` 這類「聚合/總代碼」（代表全部合約合計），對它呼叫 `GetSymbolField(_, "未平倉", "D")` 會報「不支援 TXO00.TF」。遍歷時應先用 `GetSymbolInfo` 確認是具體合約再往下取資料：

    ```delphi
    _strike = GetSymbolInfo(_OptGroup[_i], "履約價");
    _cp = GetSymbolInfo(_OptGroup[_i], "買賣權");
    if _strike > 0 and (_cp = "Call" or _cp = "Put") then begin
        // 只在這個條件成立才呼叫 GetSymbolField
    end;
    ```

4.  **效能注意**：遍歷大型群組（如所有上市櫃股票）極度消耗資源，建議僅用於小型群組（如成分股、期權鍊）。

---

## 💡 xs-helper 最佳實踐

### 通用注意事項（適用所有腳本）

1. **命名規範**
   - `input` 和 `var` 名稱前都加上 `_`，避免使用內建名稱
   - 範例：`input: _Length(20);` ✅

2. **var 宣告限制**
   - var 只可以包含變數名稱與初始值，不能包含其他描述
   - 範例：`var: _Flag(0);` ✅
   - 錯誤：`var: _Flag(0, "標記");` ❌

3. **函數優先原則**
   - 優先使用 XS 內建函數，找不到才自己寫計算式
   - 範例：`value1 = Average(Close, 20);` ✅（使用內建函數）
   - 避免：手寫移動平均計算 ❌

4. **序列存取方式**
   - 使用方括號 `[]` 加索引值取得歷史資料
   - 範例：`Close[1]`（昨日收盤）✅
   - 錯誤：`Close(-1)` ❌

5. **首根 K 棒判斷**
   - 不要用 `newday` 判斷是否為當天第一根 K 棒
   - 使用：`IsFirstCall("Date")`（intrabarpersist 變數）或 `Date <> Date[1]`（一般變數）✅

6. **跨頻率取值注意**
   - 如有需要取用前期資料且資料頻率與主頻不同時
   - 不要使用變數，直接用 `GetField`，避免中間變數誤用
   - 範例：`if Close > GetField("收盤價", "D") then ...` ✅

### 指標腳本專屬注意事項

- **plot 限制**：無法定義顏色、線條樣式與線條粗細
- **必要元素**：僅包含要繪製的數值、序列名稱跟 checkbox
- **PlotK 順序**：必須嚴格遵守開、高、低、收的參數順序

## 📚 官方範例索引

### XScript Preset 指標範例

**資源位置：** 本地彙整檔 `references/preset/指標.md`（官方 [XScript_Preset](https://github.com/sysjust-xq/XScript_Preset) 的 `指標/` 目錄全文，先 `grep -n "^## .*關鍵字" references/preset/指標.md` 定位再讀該段）

#### 📊 技術指標（83 個範例）

**基礎指標：**

- `KD 隨機指標.xs` - 經典 KD 指標實作
- `MACD.xs` - MACD 指標實作
- `BB指標.xs` - 布林通道
- `RSI.xs` - 相對強弱指標
- `DMI.xs` - 趨向指標

**進階指標：**

- `股性綜合分數指標.xs` - 多維度評分系統
- `波動率指標.xs` - 市場波動度量
- `動量指標.xs` - 價格動量分析
- `多空力道指標.xs` - 多空對比

**完整清單：** 共 83 個技術指標範例，涵蓋：

- 趨勢指標（均線、DMI、ADX 等）
- 震盪指標（KD、RSI、威廉指標等）
- 量能指標（OBV、MFI 等）
- 波動指標（ATR、布林通道等）

#### 🔄 跨頻率指標（重要）

- `分鐘與日KD.xs` - 如何在分鐘線中引用日線 KD
- `週KD.xs` - 週線 KD 指標實作

#### 📈 其他類別

- **XQ技術指標**（官方精選）
- **主圖指標**（疊加在 K 線圖上）
- **籌碼指標**（結合籌碼數據）
- **量能指標**（成交量分析）
- **財報指標**：*.20.01 新增 `基本面指標/合約負債與月營收.xs`、`合約負債與季營收.xs`，示範季頻財報欄位與月頻營收疊圖：

```xs
variable: _CL(0), _MR(0);
_CL = GetField("合約負債", "Q", Default := 0);   // 季頻；無資料時回 0
_MR = GetField("月營收", "M");
Plot1(_CL, "合約負債(百萬)");
Plot2(_MR, "月營收(億)");
```

  注意單位不同（合約負債為百萬、月營收為億），且季報採公告日對齊，約有 45 到 60 天發布延遲。

### 如何使用官方範例

1. **瀏覽範例**

   官方範例集：本地 `references/preset/指標.md`（來源 <https://github.com/sysjust-xq/XScript_Preset>）
   範例索引（含路徑與關鍵字）：`references/examples-index.md`

2. **學習順序建議**
   - 初學者：從 `XQ技術指標` 資料夾開始
   - 進階者：參考 `跨頻率指標` 學習跨頻率處理
   - 專家：研究 `技術指標` 資料夾的進階範例

3. **範例特色**
   - ✅ 使用官方推薦的函數與語法
   - ✅ 包含完整的 input 參數設定
   - ✅ 遵循最佳實踐規範

### 📚 參考資源

- **官方範例索引**: `references/examples-index.md` (指標腳本段落)
- **XS 語法手冊**: <https://xshelp.xq.com.tw/XSHelp/>（Plot、技術指標計算、進階語法完整說明）
- **常見錯誤**: `references/anti-patterns.md`
- [XScript Preset Repository](https://github.com/sysjust-xq/XScript_Preset)

### 官方範例庫（本地 `references/preset/`，來源 GitHub）

- **官方範例集：** <https://github.com/sysjust-xq/XScript_Preset> 的 `指標/` 目錄
- **83 個技術指標範例**
- **跨頻率指標範例**

## ✅ 撰寫檢查清單

完成指標腳本後，請確認以下事項：

- [ ] 所有 plot 序列編號連續（1, 2, 3...）
- [ ] 所有 plot 都有明確的名稱標籤
- [ ] 涉及除法的地方都有檢查分母是否為 0
- [ ] 跨頻率數據使用 GetField 且未使用變數暫存
- [ ] 跨商品數據使用 GetSymbolField
- [ ] input 參數都有中文描述且加上 `_` 前綴
- [ ] 關鍵計算邏輯有繁體中文註解
- [ ] 已設定 SetBarBack 與 SetTotalBar 確保數據足夠

## 9. 跨頻率繪圖專題 (Cross-Frequency Plotting)

### 📊 3分K 畫 1分K 高低點 (含延後開盤偵測)

**核心概念：**

1. **資料對齊**：在 3分K 上，`GetField("...", "1")` 默認對應當根 3分K 的結束時間點。
2. **開盤偵測**：透過檢查細頻率成交量 (`Volume=0`) 來判斷是否延後開盤，動態調整引用位置。

```delphi
// 適用頻率：3分鐘
if barFreq <> "Min" or barinterval <> 3 then raiseRunTimeError("限用3分鐘頻率");

var: _myBar(0);
var: _High1(0), _Low1(0);

// 每日開盤第一根 3分K (09:03)
if date <> date[1] then begin

    // 檢查 1分K 的時間是否為 09:02:00 (中間那根)
    // 正常 3分K (09:03) 包含 09:01, 09:02, 09:03
    // 若 GetField("Time", "1") 回傳 09:02 (這裡邏輯視資料源而定)
    if GetField("Time", "1") = 090200 then begin

        // 檢查第一根 1分K (09:01) 是否有量
        // [2] 代表往前推 2 根 (09:03 -> 09:02 -> 09:01)
        if GetField("Volume", "1")[2] = 0 then begin
            // 延後開盤 (09:01 沒量)
            // 改抓當前或前一根
            _High1 = GetField("High", "1");
            _Low1 = GetField("Low", "1");
            _myBar = currentBar; // 線段起點
        end else begin
            // 正常開盤
            // 抓 09:01 的高低點
            _High1 = GetField("High", "1")[2];
            _Low1 = GetField("Low", "1")[2];
            _myBar = currentBar - 2; // 線段起點 (模擬 1分K 位置)
        end;
    end;
end;

// 畫水平線 (從開盤延伸至今)
plotline(1, _myBar, _High1, currentBar, _High1, "第一根1分K高點", add:=1);
plotline(2, _myBar, _Low1, currentBar, _Low1, "第一根1分K低點", add:=1);
```

## 10. 統計分析專題 (Statistical Analysis)

### 📈 特定時段波動率統計 (盤中/盤後通用版)

**核心概念：**

1. **時段過濾**：只統計開盤後特定時段 (如 08:45-09:45) 的 K 棒。
2. **動態計數**：使用變數 `_Count` 累積符合條件的 K 棒數，而非硬編碼除數，確保統計精確。
3. **模式判斷**：透過 `GetInfo("TradeMode")` 區分即時盤中與歷史回測，彈性決定是否包含當日資料。

```delphi
// 計算過去 N 天「特定時段」的平均振幅
// 適用頻率：5分鐘 (或其他分K)

input: _Days(10, "統計天數");
input: _StartTime(084500, "統計開始時間");
input: _EndTime(094000, "統計結束時間");
input: _IncludeToday(false, "盤中是否包含今日");

// 設定引用筆數
// 全日盤一天約 230 根，10天需 2300 根，建議設大一點確保足夠
SetTotalBar(3000);

var: _Sum(0), _Count(0);
var: _IsRealTime(false);

// 判斷是否為即時模式 (1=Realtime)
_IsRealTime = (GetInfo("TradeMode") = 1);

// 核心迴圈
if Time >= _StartTime and Time <= _EndTime then begin

    // 盤中過濾邏輯：若不包含今日且為即時模式，則跳過今日資料
    if _IsRealTime and Date = CurrentDate and _IncludeToday = false then begin
        return;
    end;

    // 計算單根 K 棒振幅 (%)
    // 公式：(高-低)/低 * 100
    value1 = 0;
    if Low > 0 then value1 = 100 * (High / Low - 1);

    // 累加
    _Sum += value1;
    _Count += 1;

    // (可選) 列印詳細資料
    // Print(Date, Time, "振幅%", value1);
end;

// 結算輸出
if IsLastBar then begin
    if _Count > 0 then begin
        value2 = _Sum / _Count; // 平均振幅
        Print("統計期間:", _Days, "天",
              " 總K棒數:", _Count,
              " 平均振幅:", value2, "%");

        // 可畫圖或作為指標輸出
        Plot1(value2, "時段平均振幅");
    end else begin
        Print("樣本不足");
    end;
end;
```

## 11. 繪圖函數行為與座標（XQ lesson 教學站彙整）

> 錯誤代碼另見 `references/error-codes.md`（指標 1002–1043）。特別：`1040` = 指標腳本不支援 Quote 報價欄位語法（指標不能用 GetQuote/q_）；`1010` = 最大引用小於腳本需要範圍。

### PlotLine（畫直線／射線）

`PlotLine(序列編號, x1, y1, x2, y2 [, "名稱"])`：X = 第幾根 bar（1~CurrentBar）、Y = 價位；序列編號 1~999 與 Plot 共用（不可重複）。

- **預設每次呼叫會清掉同序列先前的 PlotLine** 並以本次起訖點取代 → 逐 bar 重畫只留最後一條。要疊加多段用 `add:=1`。
- 樣式只能「線條」或「線段」：**線條**會把終點沿斜率延伸到最新 bar（射線效果，只延終點不延起點）；**線段**只畫指定範圍。
- 起點永遠在 X 較小側（`PlotLine(1,5,5,10,10)` == `PlotLine(1,10,10,5,5)`）；起訖 X 相同 = 水平線（換日只需呼叫一次即可畫滿整日）；清線用 `PlotLine(1,0,0,0,0)`。
- 底層仍是 Plot：序列編號須為 constant 不可動態；每個 X 只有一個 Y（**無法畫垂直線**）。

### PlotK（自訂 K 棒）

`PlotK(序列編號, Open, High, Low, Close [, "名稱"])`。某次洗價未執行到 PlotK 則該 bar 不畫，要清除用 `NoPlot`。**2025-06-30 起柱體與外框顏色可在繪圖設定分別修改**（舊版「不支援指定顏色」已過時）。取代主圖 K 棒的技巧：把主圖 K 線改「連線圖」且連線色設同背景，再把 PlotK 指標設主圖疊圖。可畫 Heikin-Ashi，或把他檔 OHLC（GetSymbolField）丟進 PlotK 做跨商品比較（各除同一起始 bar 價以對齊起點）。

### PlotFill（區塊填色）

`PlotFill(序號, vFrom, vTo [, "名稱"])` 把**相鄰兩次呼叫**的上緣連上緣、下緣連下緣圍成區塊：**第一次執行只畫垂直線不填，第二次起才填**。

- 🚨 兩次呼叫的 `vFrom`/`vTo` 順序相反（一次 100,200 一次 200,100）→ 填色**交叉成蝴蝶結**而非矩形。兩次呼叫間插 `NoPlot(序號)` 可切斷該段填色。
- PlotFill 在**查價視窗不顯示數值**，只有填色 — 需要邊緣數值要另外用 Plot 畫。

### 進出場訊號座標軸（免乘係數的官方做法）

繪圖設定選「**點**」樣式後，座標軸多出「置頂/置底/最高/最低」四選項，免去舊做法（把訊號值乘某數字才能定位）。置頂/置底 = 主圖最上/最下；最高/最低 = 該 K 棒上/下方。搭配：進場 `plot1(low*0.98, "entry")`、出場 `plot2(high*1.02, "exit")`，樣式改「點」挑 ▲▼。

### 座標範圍四模式 + 雙色柱狀圖

- 座標範圍：**自動**（副圖一般用此）、**對稱**（零軸固定中央，適合 MACD 柱體等零軸擺盪）、**自訂**（手動上下限）、**價位座標**（套主圖 K 棒比例，均線/成本線/通道等主圖疊圖類**務必選此**否則比例不符）。每個指標最多 2 座標軸。
- 🚨 **雙色柱狀圖**（紅漲綠跌，如 MA-Osc）：因單一 plot 只能一色，依正負拆兩條 `if v>=0 then Plot1(v,"+") else Plot2(v,"-")` 各設不同色。**兩序列座標軸必須設同一個**，否則上下比例被各自座標拉錯、圖形失真。

## 12. 跨商品價差樣板（頻率 × 模式雙層 switch）

### 📐 期現價差 / 近遠月價差（點數與百分比可切換）

**適用情境：** 台指期 vs 加權（期現價差、正逆價差判斷）、近月 vs 遠月（轉倉價差觀察），且同一支指標要能掛在日線也能掛在分鐘線。

**核心概念：**

1. **雙層 switch 分派**：外層依 `BarFreq` 決定跨商品取值要用哪個頻率字串（分鐘線用 `"1"`、日/週/月用 `"D"`），內層依模式決定「對照腿」是誰。兩層各自把頻率字串寫死，不用變數當頻率參數。
2. **點差與百分比共用同一條計算**：先算絕對價差，百分比模式再除以對照腿；分母為 0（無資料或非交易時段）時歸零，避免除零。
3. **對照腿是現貨就必須濾時段**：加權指數只有 09:00–13:30 有報價，夜盤與盤前的分鐘 K 會拿到停滯值，價差沒有意義 — 該時段要用 `NoPlot` 把**所有序列一起清掉**（只清一條，另一條會留著上一根的數值）。

```delphi
//==========================================================
//  台指期價差指標（switch 分派頻率與模式）
//  日線 / 分鐘線皆可；加權價差 / 近遠月價差 / 加權價差% 可切換
//==========================================================

input: _Mode(1, "價差類型", InputKind:=Dict(
    ["加權價差",   1],
    ["近遠月價差", 2],
    ["加權價差%",  3]
), Quickedit:=True);

var: intrabarpersist _near(0);      // 近月台指期
var: intrabarpersist _ref(0);       // 對照腿
var: intrabarpersist _spread(0);    // 價差（模式 3 為百分比）
var: _freqMode(0);                  // 0=日線(含週月), 1=分鐘

SetTotalBar(3600);

if BarFreq = "min" then begin
    _freqMode = 1;
end
else begin
    _freqMode = 0;
end;

switch (_freqMode)
begin

    case 1:   //==== 分鐘線：頻率寫死 "1" ====
        _near = GetSymbolField("FITXN*1.TF", "收盤價", "1");
        switch (_Mode)
        begin
            case 1:
                _ref = GetSymbolField("TSE.TW", "收盤價", "1");
                SetPlotLabel(1, "加權價差");
            case 2:
                _ref = GetSymbolField("FITXN*2.TF", "收盤價", "1");
                SetPlotLabel(1, "近遠月價差");
            case 3:
                _ref = GetSymbolField("TSE.TW", "收盤價", "1");
                SetPlotLabel(1, "加權價差%");
            Default:
                _ref = 0;
        end;

        _spread = _near - _ref;

        // 百分比模式：除以加權指數換算成相對比率，分母 0 代表當下取不到加權報價
        if _Mode = 3 then begin
            if _ref <> 0 then begin
                _spread = _spread / _ref * 100;
            end
            else begin
                _spread = 0;
            end;
        end;

        if _Mode = 1 or _Mode = 3 then begin
            // 對照腿是加權指數，只有現貨盤 09:00–13:30 的價差才有意義
            if Time > 090000 and Time < 133000 then begin
                plot1(_spread, "價差");
                plot2(average(_spread, 5), "均線");
            end
            else begin
                noplot(1);
                noplot(2);
            end;
        end
        else begin
            // 近遠月價差：兩腿都是期貨，夜盤同樣有報價，連續畫
            plot1(_spread, "價差");
            plot2(average(_spread, 5), "均線");
        end;

    Default:  //==== 日線 / 週 / 月：頻率寫死 "D" ====
        _near = GetSymbolField("FITXN*1.TF", "收盤價", "D");
        switch (_Mode)
        begin
            case 1:
                _ref = GetSymbolField("TSE.TW", "收盤價", "D");
                SetPlotLabel(1, "加權價差");
            case 2:
                _ref = GetSymbolField("FITXN*2.TF", "收盤價", "D");
                SetPlotLabel(1, "近遠月價差");
            case 3:
                _ref = GetSymbolField("TSE.TW", "收盤價", "D");
                SetPlotLabel(1, "加權價差%");
            Default:
                _ref = 0;
        end;

        _spread = _near - _ref;

        if _Mode = 3 then begin
            if _ref <> 0 then begin
                _spread = _spread / _ref * 100;
            end
            else begin
                _spread = 0;
            end;
        end;

        plot1(_spread, "價差");
        plot2(average(_spread, 3), "均線");

end;
```

**設計要點：**

1. **`Case` 可以用逗號列舉多值**：官方 Preset 就有 `case 1,2,5:`（警示「階梯式下跌」）與 `case "M","AM":`（指標「當沖」）的寫法，另有 `Case 6 to 20:` 區間形式。本例模式 1 與模式 3 雖然取同一條對照腿，但 `SetPlotLabel` 的名稱不同，所以仍分開寫兩個 `case`；分支內容完全相同時，直接用逗號合併即可。
2. **`SetPlotLabel` 讓同一條線隨模式改名**：`Plot` 第二參數只吃固定字串，模式切換後的動態名稱一律用 `SetPlotLabel(序號, 字串)`。
3. **百分比模式要乘 100**：`(近月 - 加權) / 加權` 是比率（0.0035），選項名掛 `%` 就要 `* 100` 才會顯示成 0.35；兩者只差一個係數，但查價視窗讀起來差很多。
4. **模式切換不會污染均線**：`Average(_spread, N)` 吃的是 `_spread` 序列，改參數會整支重算，不會混到上一個模式的點數值。但**時段濾掉的 K 棒仍然有被賦值**（只是沒畫），所以分鐘線的均線會含到非現貨時段的停滯價差 — 要更嚴謹可在時段外讓 `_spread` 維持前值或改用計數式均線。
5. **`GetSymbolField` 無視 if 條件預先載入**（見 anti-patterns #18）：三個代碼 × 兩種頻率的資料在初始化階段就會全部載入，switch 只影響「用哪個」而非「載不載」，模式再多也不會省到載入成本。
