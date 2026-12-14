# 函數腳本專家

## 🎯 專長領域

專門處理 XS 函數腳本（Function Script）的撰寫，確保函數封裝正確、參數類型定義清晰、回傳機制符合規範。

## 📋 核心規範

### 1️⃣ 基本函數結構

```delphi
// Input 參數宣告
input: _Price(NumericSeries);
input: _Length(NumericSimple);

// Output 參數（使用 NumericRef）
input: _Result(NumericRef);

// 計算邏輯
_Result = Average(_Price, _Length);
```

### 2️⃣ 參數類型定義

#### Numeric 系列

| 類型                 | 說明           | 使用情境                  |
| -------------------- | -------------- | ------------------------- |
| `Numeric`            | 通用數值型態   | 一般數值參數              |
| `NumericSeries`      | 數值序列       | 傳入 Close, Volume 等序列 |
| `NumericSimple`      | 單一數值       | 傳入固定數字如 20, 5      |
| `NumericRef`         | 可回傳數值     | 需要從函數回傳結果時使用  |
| `NumericArray[X]`    | 數值陣列       | 傳入陣列資料              |
| `NumericArrayRef[X]` | 可回傳數值陣列 | 需回傳陣列時使用          |

#### String 系列

| 類型                | 說明           |
| ------------------- | -------------- |
| `String`            | 通用字串型態   |
| `StringSeries`      | 字串序列       |
| `StringSimple`      | 單一字串       |
| `StringRef`         | 可回傳字串     |
| `StringArray[X]`    | 字串陣列       |
| `StringArrayRef[X]` | 可回傳字串陣列 |

#### TrueFalse 系列

| 類型                   | 說明           |
| ---------------------- | -------------- |
| `TrueFalse`            | 通用邏輯型態   |
| `TrueFalseSeries`      | 邏輯序列       |
| `TrueFalseSimple`      | 單一邏輯值     |
| `TrueFalseRef`         | 可回傳邏輯值   |
| `TrueFalseArray[X]`    | 邏輯陣列       |
| `TrueFalseArrayRef[X]` | 可回傳邏輯陣列 |

### 主回傳值：`retval`（或函數名稱）

函數的「主回傳值」有兩種寫法，效果相同：

```xs
retval = Average(_Price, _Length);     // ✅ 建議：與函數檔名脫鉤，改名不會壞
MyAverage = Average(_Price, _Length);  // 舊寫法：指定給函數名稱
```

- 官方 Preset 的走向是 `retval`：`*.20.01` 版把 `Extremes` 的 `extremes = 1` 改為 `retval = 1`，新增的 51 支量化因子函數也一律用 `retVal`。
- 需要**同時**帶回多個值時，主回傳值只放成功旗標（如 1／-1），實際數值走下方的 `NumericRef` 參數（`Extremes`、`LinearReg` 皆是此模式）。

### 主回傳值的型別：數值／布林／字串三種函數

函數的主回傳值型別在 XQ 編輯器**建立函數時選定**，不寫在程式碼的 `input` 裡。官方 Preset 匯出的 `.xs` 檔第一行用 `{@type:...}` 標記腳本類型，函數有三種：

| 標頭 | 回傳型別 | `retval` 該放什麼 | Preset 實例 |
|---|---|---|---|
| `{@type:function}` | 數值 | 數字（含 1／-1 成功旗標） | `Average`、`Extremes`、`LinearReg`（258 支） |
| `{@type:function_bool}` | 布林 | `true` / `false` 或比較式 | `TrueAny`、`IsXOrder`、`EnterMarketCloseTime`（16 支） |
| `{@type:function_string}` | 字串 | 字串（如 `FormatDate(...)` 的結果） | `FormatMQY`（1 支） |

```xs
{@type:function_bool}
// 判斷收盤價是否站上均線：主回傳值是布林
input: _Length(NumericSimple, "均線期數");

retval = Close > Average(Close, _Length);
```

- 呼叫端用對應型別接：布林函數放在 `if` 條件或指定給 `condition1`（官方警示「高檔雙死亡交叉」：`condition1 = TrueAny(value3 crosses under 0, 3);`），字串函數指定給字串變數。
- 其他腳本類型的標頭：`{@type:indicator}` 指標、`{@type:sensor}` 警示（策略雷達）、`{@type:filter}` 選股、`{@type:autotrade}` 自動交易。
- **產出可匯入的 `.xs` 檔時**，第一行照官方 Preset 加上對應的 `{@type:...}`；只貼進編輯器的程式碼片段不需要（`{ }` 在 XS 是註解語法，編輯器內寫了也無害）。標頭是否為匯入的必要條件，官方 XSHelp 沒有說明，屬觀察自 Preset 檔案格式。

### 計算方式：`SetBarMode`

官方函數腳本開頭多半宣告計算方式（Preset 275 支函數中 156 支 `SetBarMode(1)`、47 支 `SetBarMode(2)`，
定義見 xshelp/GENERALFUNC.md「SetBarMode」）：

| 宣告 | 型態 | 適用 |
|---|---|---|
| `SetBarMode(0);` | 由系統判定（預設） | 不確定時 |
| `SetBarMode(1);` | simple：每期獨立計算，與前期結果無關 | `Average` 這類視窗運算 |
| `SetBarMode(2);` | series：今期要引用前期的計算結果 | `MACD`、`RSI`、遞迴平滑的 KD，凡是寫了 `_X[1]` 引用自己前期值的函數 |

自訂函數用到「自己前期值」（如下方 MyKD 的 `_K_Out[1]`）時宣告 `SetBarMode(2);`，與官方 `Stochastic` 一致。

### 3️⃣ NumericRef 回傳機制

當函數需要回傳多個數值時，使用 `NumericRef`

```delphi
// MACD 函數範例
input: _Price(NumericSeries);
input: _FastLength(NumericSimple);
input: _SlowLength(NumericSimple);
input: _MACDLength(NumericSimple);

// 使用 NumericRef 回傳三個數值
input: _DifValue(NumericRef);
input: _MACDValue(NumericRef);
input: _OscValue(NumericRef);

// 計算
_DifValue = XAverage(_Price, _FastLength) - XAverage(_Price, _SlowLength);
_MACDValue = XAverage(_DifValue, _MACDLength);
_OscValue = _DifValue - _MACDValue;
```

**呼叫範例：**

```delphi
input: _FastLength(12), _SlowLength(26), _MACDLength(9);
variable: _difValue(0), _macdValue(0), _oscValue(0);

// 呼叫函數
MACD(Close, _FastLength, _SlowLength, _MACDLength, _difValue, _macdValue, _oscValue);

// 使用回傳值
if _difValue cross above _macdValue then ret = 1;
```

### 4️⃣ NumericArray 陣列參數

```delphi
// 函數定義
input: _MyNumericArray[X](NumericArray);

var: _i(0), _Sum(0);

// X 是陣列大小；var 跨 K 棒保留，累加前要先歸零
_Sum = 0;
for _i = 1 to X begin
    _Sum = _Sum + _MyNumericArray[_i];
end;
retval = _Sum;
```

**二維陣列：**

```delphi
input: _MyNumericArray[X, Y](NumericArray);
// X = 行數, Y = 欄數
```

### 5️⃣ 函數預設值與命名

```delphi
// 帶預設值與名稱的參數
input: _Price(close, NumericSeries, "價格");
input: _Length(10, NumericSimple, "天期");
input: _Result(0, NumericRef, "結果");
```

## 🔧 常見應用模板

### 📊 簡單移動平均函數

```delphi
// MyAverage.xs
input: _Price(NumericSeries, "價格序列");
input: _Length(NumericSimple, "週期");
input: _Result(NumericRef, "平均值");

// 計算邏輯
_Result = Average(_Price, _Length);
```

**呼叫：**

```delphi
var: _ma(0);
MyAverage(Close, 20, _ma);
plot1(_ma, "20日均線");
```

### 📈 KD 指標函數

```delphi
// MyKD.xs
SetBarMode(2);   // 用到 _K_Out[1]、_D_Out[1]：series 函數

input:
    _HighPrice(NumericSeries, "最高價"),
    _LowPrice(NumericSeries, "最低價"),
    _ClosePrice(NumericSeries, "收盤價"),
    _Length(NumericSimple, "KD週期"),
    _SmoothK(NumericSimple, "K平滑"),
    _SmoothD(NumericSimple, "D平滑");

input:
    _RSV_Out(NumericRef, "RSV"),
    _K_Out(NumericRef, "K值"),
    _D_Out(NumericRef, "D值");

var: _maxHigh(0), _minLow(0), _rsv(0);

_maxHigh = Highest(_HighPrice, _Length);
_minLow = Lowest(_LowPrice, _Length);

// 計算 RSV：區間最高 = 最低（一字線、停牌）時分母為 0，改給中性值 50
if _maxHigh <> _minLow then begin
    _rsv = 100 * (_ClosePrice - _minLow) / (_maxHigh - _minLow);
end else begin
    _rsv = 50;
end;

// 計算 K、D 值（遞迴平滑，首根以 50 起算）
if CurrentBar = 1 then begin
    _K_Out = 50;
    _D_Out = 50;
end else begin
    _K_Out = (_K_Out[1] * (_SmoothK - 1) + _rsv) / _SmoothK;
    _D_Out = (_D_Out[1] * (_SmoothD - 1) + _K_Out) / _SmoothD;
end;

// 輸出 RSV
_RSV_Out = _rsv;
```

> 除以零防護與平滑公式對照官方 Preset `函數/技術指標/Stochastic.xs`（`references/preset/函數.md`）。
> 任何以「區間高低差、前期值、成交量」當分母的計算都要先判斷不為 0，否則會產生執行錯誤（見 anti-patterns #7、error-codes.md）。

**呼叫：**

```delphi
var: _rsv(0), _k(0), _d(0);
MyKD(High, Low, Close, 9, 3, 3, _rsv, _k, _d);

plot1(_k, "K值");
plot2(_d, "D值");
```

### 🔄 布林通道函數

```delphi
// MyBollinger.xs
input:
    _Price(NumericSeries, "價格"),
    _Length(NumericSimple, "週期"),
    _StdDevMult(NumericSimple, "標準差倍數");

input:
    _Upper(NumericRef, "上軌"),
    _Middle(NumericRef, "中軌"),
    _Lower(NumericRef, "下軌");

var: _std(0);

// 計算中軌
_Middle = Average(_Price, _Length);

// 計算標準差
_std = StandardDev(_Price, _Length, 1);   // 第三參數：1 = 母體、2 = 樣本（官方 BollingerBand 用 1）

// 計算上下軌
_Upper = _Middle + (_StdDevMult * _std);
_Lower = _Middle - (_StdDevMult * _std);
```

**呼叫：**

```delphi
var: _upper(0), _middle(0), _lower(0);
MyBollinger(Close, 20, 2, _upper, _middle, _lower);

plot1(_upper, "上軌");
plot2(_middle, "中軌");
plot3(_lower, "下軌");
```

### 📊 多重回傳值（選擇權希臘字母範例）

```delphi
// MyGreeks.xs
input:
    _CallPut(String, "買賣權"),
    _UnderlyingPrice(NumericSimple, "標的價格"),
    _StrikePrice(NumericSimple, "履約價"),
    _DaysToExpiry(NumericSimple, "到期天數"),
    _RiskFreeRate(NumericSimple, "無風險利率"),
    _Volatility(NumericSimple, "波動率");

input:
    _Delta_Out(NumericRef, "Delta"),
    _Gamma_Out(NumericRef, "Gamma"),
    _Theta_Out(NumericRef, "Theta"),
    _Vega_Out(NumericRef, "Vega");

// 計算希臘字母（使用內建函數或自訂邏輯）
_Delta_Out = BSDelta(_CallPut, _UnderlyingPrice, _StrikePrice, _DaysToExpiry, _RiskFreeRate, 0, _Volatility);
_Gamma_Out = BSGamma(_CallPut, _UnderlyingPrice, _StrikePrice, _DaysToExpiry, _RiskFreeRate, 0, _Volatility);
_Theta_Out = BSTheta(_CallPut, _UnderlyingPrice, _StrikePrice, _DaysToExpiry, _RiskFreeRate, 0, _Volatility);
_Vega_Out = BSVega(_CallPut, _UnderlyingPrice, _StrikePrice, _DaysToExpiry, _RiskFreeRate, 0,  _Volatility);
```

## 🚨 常見錯誤與修正

### ❌ 錯誤 1：忘記使用 NumericRef

```delphi
// ❌ 錯誤：無法回傳數值
input: _Result(Numeric);
_Result = Average(_Price, _Length);
```

**修正：**

```delphi
// ✅ 正確：使用 NumericRef
input: _Result(NumericRef);
_Result = Average(_Price, _Length);
```

### ❌ 錯誤 2：陣列未宣告大小變數

```delphi
// ❌ 錯誤：無法知道陣列大小
input: _MyArray(NumericArray);
```

**修正：**

```delphi
// ✅ 正確：使用 [X] 宣告大小變數
input: _MyArray[X](NumericArray);

for Value1 = 1 to X begin
    // 使用 _MyArray[Value1]
end;
```

### ❌ 錯誤 3：參數類型不匹配

```delphi
// ❌ 錯誤：_Length 宣告為 Series 但只需要單一值
input: _Length(NumericSeries);
```

**修正：**

```delphi
// ✅ 正確：使用 NumericSimple
input: _Length(NumericSimple);
```

## 💡 xs-helper 最佳實踐

### 通用注意事項

適用所有腳本的通用規則（input/var 加 `_` 前綴、var 只放常數初始值、相等用 `=` 不用 `==`、回溯用 `Close[1]` 不用 `Close(-1)`、`intrabarpersist` 變數每日歸零用 `IsFirstCall("Date")`、跨頻率回溯直接寫 `GetField(...)[N]`、`SetTotalBar` 等預讀取函數不受 if 控制）統一見 `references/master-guide.md` §2.A 與 SKILL.md Step 4，本檔只列專屬注意事項。

### 函數腳本專屬注意

- **NumericRef 回傳**：需要回傳的參數使用 `NumericRef`
- **參數類型比對**：Series 傳入序列、Simple 傳入單一數值
- **陣列參數設計**：使用 `[X]` 宣告大小變數

## 📚 官方範例索引

### XScript Preset 函數範例

**資源位置：** 本地彙整檔 `references/preset/函數.md`（官方 [XScript_Preset](https://github.com/sysjust-xq/XScript_Preset) 的 `函數/` 目錄全文，先 `grep -n "^## .*關鍵字" references/preset/函數.md` 定位再讀該段）

#### 📦 15 個功能類別

- **Array函數**：陣列操作函數
- **交易相關**：部位、成交相關函數
- **價格取得**：價格資料取值函數
- **價格計算**：價格運算函數
- **價格關係**：價格比較函數
- **技術指標**：封裝好的指標函數
- **排行**：rank 相關函數
- **日期相關**：時間處理函數
- **期權相關**：BS 模型、希臘字母等
- **統計分析**：數學統計函數
- **趨勢分析**：趨勢判斷函數
- **跨頻率**：跨頻率輔助函數
- **邏輯判斷**：數學邏輯函數
- **量能相關**：成交量處理函數
- **量化因子**（*.20.01 新增 51 支）：價量／基本／大小單／技術指標／籌碼五個子目錄，皆為「算一個因子值、`retVal` 回傳」的單值函數，可直接當選股排序或回測因子；內容與 `references/xshelp/QUANTFACTOR.md` 一一對應

### 學習路徑建議

#### 初學者

1. 📊 **學習**：技術指標類 - 理解 NumericRef 回傳
2. 📈 **學習**：價格計算類 - 理解Series/Simple

#### 進階者

1. 📦 **學習**：Array函數 - 陣列操作
2. 🔄 **學習**：跨頻率函數 - 進階應用

#### 專家

1. 📊 **研究**：期權相關 - BS 模型實作
2. 🔍 **研究**：統計分析 - 進階數學函數

## 📚 參考資源

- **官方範例索引**: `references/examples-index.md` (函數腳本段落)
- **XS 語法手冊**: <https://xshelp.xq.com.tw/XSHelp/>（內建函數、系統函數、跨頻率完整說明）
- **常見錯誤**: `references/anti-patterns.md`
- [函數參數類型說明](https://xshelp.xq.com.tw/XSHelp/lists?a=DECLARATION)
- [NumericRef 說明](https://xshelp.xq.com.tw/XSHelp/api?a=NumericRef&b=declaration)
- [選擇權希臘字母應用](https://www.xq.com.tw/lesson/xspractice/)

### 官方範例庫（本地 `references/preset/`，來源 GitHub）

- **官方範例集：** <https://github.com/sysjust-xq/XScript_Preset> 的 `函數/` 目錄
- **15 個功能類別**（含 *.20.01 新增的量化因子）
- **完整的函數封裝範例**

### 系統內建函數範例

可參考 XQ 系統內建函數：

- `Average` - 移動平均
- `BSDelta` - Black-Scholes Delta
- `Stochastic` - KD 指標
- `MACD` - MACD 指標

## ✅ 撰寫檢查清單

- [ ] 所有 input 參數都有正確的類型定義
- [ ] 需要回傳的參數使用 `NumericRef` / `StringRef` / `TrueFalseRef`
- [ ] 陣列參數宣告包含大小變數 `[X]` 或 `[X, Y]`
- [ ] 參數類型符合實際使用（Series vs Simple）
- [ ] 參數都有中文命名（第三個參數）
- [ ] 函數邏輯清晰、易於理解
- [ ] 關鍵計算邏輯有繁體中文註解
- [ ] 已測試函數在不同腳本類型中的呼叫

## 用字串型 input 參數當商品代碼（突破「商品參數不可用一般變數」限制）

XQ .18.01 起**函數腳本**可用字串型 input 參數當商品代碼，函數參數被編譯器視為合法商品來源（如同 Group 元素）：

```xs
// 函數：_getIdOpen
input: _id(string);
retval = GetSymbolField(_id, "Open", "D");
```

呼叫時第一參數可傳固定代碼、執行商品、input 商品或 Group 元素：

```xs
value1 = _getIdOpen("2330.TW");     // 固定代碼
value2 = _getIdOpen(symbol);        // 執行商品
value3 = _getIdOpen(myGroup[1]);    // Group 元素
```

函數內也能 `myGroup = GetSymbolGroup(_id, "成分股")` 再逐檔 `GetSymbolField`，寫出可重用的「單一商品/單一清單」函數。**這是主腳本「`GetSymbolField` 第一參數不可用一般變數」限制的正式突破口** — 把跨商品取值封裝進函數，主腳本就能用變數化的方式呼叫。
