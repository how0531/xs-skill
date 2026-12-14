# 選股腳本專家

## 🎯 專長領域

專門處理 XS 選股腳本（Stock Picker Script）的撰寫，確保符合選股中心的執行規範與排行邏輯。

## 📋 核心規範

### 1️⃣ 基本選股語法

```delphi
// 符合條件才選取
if (篩選條件) then ret = 1;

// 輸出自訂欄位
outputField1(GetField("月營收", "M"), 0, "月營收");
outputField2(GetField("本益比", "D"), "本益比");
```

### 2️⃣ Rank 排行語法（重要）

#### 基本結構

```delphi
rank myRank begin
    Value1 = Average(Close, 10);
    retval = (Close - Value1);  // retval 是排行依據
end;

// 使用排行結果篩選
if myRank.pos <= 100 then ret = 1;  // 前 100 名
```

#### Rank 物件屬性

| 屬性       | 說明                            | 精確公式 / 範例              |
| ---------- | ------------------------------- | ----------------- |
| `pos`      | 排行名次，整數，從 1 開始（1=第一名） | `myRank.pos`      |
| `range`    | 排行 %，**實數**，越小越前面     | `pos / count * 100`，範圍 0~100 |
| `pr`       | Percentile Rank %，第一名=100    | `(count - pos) / (count - 1) * 100`，範圍 100~0；PR95=前 5% |
| `count`    | 參與排行的商品個數（對任一商品都固定） | `myRank.count`    |
| `value`    | retval 回傳數值                 | `myRank.value`    |
| `avgvalue` | 所有商品 value 的平均值         | `myRank.avgvalue` |
| `medvalue` | 所有商品 value 的中位數         | `myRank.medvalue` |
| `minvalue` / `maxvalue` | 所有商品 value 的最小值／最大值 | `myRank.maxvalue` |
| `Q1` / `Q3` | value 由小到大排序後 25%／75% 位置的數值 | `myRank.Q3` |
| `isvalid`  | 0 或 1；0 代表這檔沒有加入排行（沒指定 retval 或執行出錯） | `if myRank.isvalid = 1 then ...` |

> 屬性清單依官方 xshelp/DECLARATION.md「Rank」。
>
> `.range` vs `.pr`：兩者都是百分位，但方向相反。`.range` 越小越前（第一名趨近 0）；`.pr` 越大越前（第一名=100）。取「前段班」用 `.range <= 5` 或 `.pr >= 95`。

#### Rank 語法注意事項

**🚨 強制規則：**

##### 1. Rank 只支援選股腳本

```delphi
// ✅ 選股腳本可用
// ❌ 指標、交易、警示腳本不可用
```

##### 2. Rank 物件名稱不可重複

```delphi
// ❌ 錯誤：與變數名稱重複
var: myRank(0);
rank myRank begin
    retval = Close;
end;

// ✅ 正確：名稱不重複
rank myRank1 begin
    retval = Close;
end;
rank myRank2 begin
    retval = Volume;
end;
```

##### 3. Rank 必須放在最上層

```delphi
// ❌ 錯誤：放在 if 內
if close > open then begin
    rank myRank begin
        retval = Close;
    end;
end;

// ✅ 正確：放在最上層
rank myRank begin
    retval = Close;
end;

if close > open and myRank.pos <50 then ret = 1;
```

##### 4. Rank 是獨立空間，無法傳入外部變數

```delphi
// ❌ 錯誤：無法使用外部 input
input: len(10);
rank myRank begin
    Value1 = Average(Close, len);  // len 無法傳入
    retval = (Close - Value1);
end;

// ✅ 正確：rank 內另行宣告
rank myRank begin
    var: _len(10);
    Value1 = Average(Close, _len);
    retval = (Close - Value1);
end;
```

##### 5. 可使用前面其他 Rank 的結果

```delphi
// Alpha 13 因子範例
rank rank_close begin
    retval = close;
end;

rank rank_volume begin
    retval = volume;
end;

// 使用前面 rank 的結果
rank rank_alpha_13 begin
    retval = Covariance(rank_close.pr, rank_volume.pr, 5);
end;

ret = 1;
OutputField1(rank_alpha_13.value, "相關性");
```

##### 6. Rank 預設大到小，可用 desc/asc 控制

```delphi
// 大到小（預設）
rank myRank1 desc begin
    retval = Close;
end;

// 小到大
rank myRank2 asc begin
    retval = Close;
end;
```

##### 7. Rank 排行結果是序列

```delphi
rank myRank begin
    retval = Close;
end;

// 篩選出前期排行與當期排行不同的商品
if myRank.pos[1] <> myRank.pos then ret = 1;
```

**應用：偵測「首次進入前 N 大」**——`pos` 是序列，比對 `pos` 與 `pos[1]` 就能抓「這期進榜、上期不在榜」：

```delphi
ret = holdingRank.pos <= 10        // 這期前 10
  and holdingRank.pos[1] > 10      // 上期不在前 10 → 首次進榜
  and holdingRank.value >= R1;     // 並過最低門檻
outputField1(holdingRank.value, "增加持股比例%", order:=1);
outputField2(holdingRank.pos,    "排名");
outputField3(holdingRank.pos[1], "上期排名");
```

##### 8. Rank over Rank：在排名範圍中再用另一個值排名

要做「**先 A 排名前 10，這 10 檔再用 B 排名前 10**」這類兩層篩選，宣告兩個 Rank，**在第二個 Rank 內把不符第一層的商品 retval 打成極小值（-999）擠到最後**：

```delphi
// 第一層：主力持股增加排名
rank myRank1 begin
    var: _N(3);
    value1 = GetField("主力持股", "D");
    value2 = value1 - value1[_N];
    retval = value2;
end;

// 第二層：外資持股增加排名，但只在「第一層前 10」的範圍內比
rank myRank2 begin
    var: _N(3);
    value1 = GetField("外資持股比例", "D");
    value2 = value1 - value1[_N];
    if myRank1.pos > 10 then value2 = -999;   // 不符第一層 → 打到最後
    retval = value2;
end;

ret = myRank2.pos <= 10 and myRank2.value > 0;
outputField1(myRank2.pos,   "排名", order:=-1);
outputField2(myRank2.value, "增加持股比例");
```

關鍵：rank 是獨立空間不能用外部 input（見規則 4），但 **可以引用前面其他 rank 的結果**（如 `myRank1.pos`，見規則 5）。「打 -999 擠到最後」是 Rank over Rank 的核心手法。

##### 9. 排除離群值：SetRemoveOutlier

`SetRemoveOutlier("zscore", value:=3)` 或 `SetRemoveOutlier("IQR", value:=1.5)` 讓離群商品在排行前就被剔除，
也**不計入** `avgvalue` 等統計屬性（官方 xshelp/GENERALFUNC.md「SetRemoveOutlier」）。三個限制：

- 只能寫在 rank 區塊內，**每個 rank 只能一個**
- 必須在 rank 內的**最上層**，不能放進 `if`、`for`
- 第二個參數要大於 0（預設 zscore 3、IQR 1.5）

```delphi
rank myRank begin
    SetRemoveOutlier("zscore", value:=3);
    retval = HVolatility(Close, 20);
end;
```

### 3️⃣ OutputField 輸出欄位

官方簽名（xshelp/GENERALFUNC）：`OutputField1(數值, 小數位數, 輸出欄位名稱)` — **第二參數是小數位數**，欄位名稱在第三個位置（5.60 版後支援）；或用 `OutputField1(數值); SetOutputName1("名稱");` 兩段式。

```delphi
// 基本輸出（官方三參數形式：數值, 小數位數, 名稱）
outputField1(GetField("月營收", "M"), 0, "月營收");
outputField2(GetField("本益比", "D"), 1, "本益比");

// 輸出排行（order:=1 表示由大到小排序）
outputField3(value888, 0, "大單買超", order:=1);
```

⚠️ 舊範例常見的兩參數寫法 `outputField1(數值, "名稱")` 把字串放在「小數位數」的位置，**不符官方簽名**；請一律用三參數或 SetOutputName。

### 4️⃣ 資料長度判斷 (GetFieldStartOffset)

**用途：** 判斷個股某欄位的歷史資料起始點（例如：上市多久、營收資料長度）。
**限制：** 僅支援選股腳本。

**語法：** `GetFieldStartOffset("欄位名稱", "頻率")`

- 回傳值：目前 K 棒距離該欄位起始點的 K 棒數。

**常見誤區 (CRITICAL)：**

- ❌ **不可用於計算由進場持有至今的天數**。
- ✅ **正確用途**：過濾上市時間不足的新股、確保長週期指標有足夠數據。

**範例：排除上市未滿 100 天的新股**

```delphi
value1 = GetFieldStartOffset("收盤價", "D");
if value1 < 100 then return; // 資料不足 100 天則跳過
```

**範例：檢查「月營收」是否創掛牌後新高**

```delphi
value1 = GetFieldStartOffset("月營收", "M");

if value1 = 0 then begin
    ret = 1;  // 只有 1 期，當成創新高
    outputField1(GetField("月營收", "M"), 0, "月營收");
end else if value1 > 0 then begin
    // 算出前 N 期的最大值
    value2 = Highest(GetField("月營收", "M")[1], value1);
    if GetField("月營收", "M") > value2 then ret = 1;
    outputField1(GetField("月營收", "M"), 0, "月營收");
end;
```

**⚠️ 注意：**

- `GetFieldStartOffset` 目前僅支援選股腳本
- 第一筆資料位置依公司上市櫃日期決定（不含興櫃期間）

## 🔧 常見應用模板

### 📊 營收創新高

```delphi
value1 = GetFieldStartOffset("月營收", "M");

if value1 > 0 then begin
    value2 = Highest(GetField("月營收", "M")[1], value1);
    if GetField("月營收", "M") > value2 then begin
        ret = 1;
        outputField1(GetField("月營收", "M"), 0, "月營收");
        outputField2(GetFieldDate("月營收", "M"), "資料日期");
    end;
end;
```

### 📈 大單買超排行

```delphi
value801 = GetField("買進特大單量", "D") + GetField("買進大單量", "D");
value802 = GetField("賣出特大單量", "D") + GetField("賣出大單量", "D");
value888 = value801 - value802;

// 大單買超 = (買進特大單+買進大單)-(賣出特大單+賣出大單) > 0
if value888 > 0 then ret = 1;

outputField1(value888, "大單買超由大到小排名", order:=1);
```

### 🌟 多重條件篩選 + 排行

```delphi
// 宣告排行
rank revRank begin
    var: _len(10);
    retval = GetField("月營收", "M");
end;

// 條件 1：月營收前 50 名
condition1 = revRank.pos <= 50;

// 條件 2：本益比 < 15
condition2 = GetField("本益比", "D") < 15 and GetField("本益比", "D") > 0;

// 條件 3：近 5 日平均量 > 1000 張
condition3 = Average(GetField("成交量", "D"), 5) > 1000;

// 篩選
if condition1 and condition2 and condition3 then ret = 1;

// 輸出
outputField1(revRank.value, "月營收");
outputField2(revRank.pos, "月營收排名");
outputField3(GetField("本益比", "D"), "本益比");
outputField4(Average(GetField("成交量", "D"), 5), "近5日均量");
```

### 🔍 Alpha 101 因子範例

```delphi
// Alpha 13 = -1 * rank(covariance(rank(close), rank(volume), 5))
// 邏輯：若過去 5 日 close 排名與 volume 排名正相關則賣出，負相關則買進

// 收盤價排行
rank rank_close begin
    retval = close;
end;

// 成交量排行
rank rank_volume begin
    retval = volume;
end;

// 兩者相關性排行
rank rank_alpha_13 begin
    retval = Covariance(rank_close.pr, rank_volume.pr, 5);
end;

ret = 1;
OutputField1(rank_alpha_13.value, "相關性");
OutputField2(rank_alpha_13.pos, "相關性排名");
```

## 🚨 常見錯誤與修正

### ❌ 錯誤 1：選股腳本使用分鐘頻率 GetField

```delphi
// ❌ 錯誤：選股腳本不支援分鐘頻率
value1 = GetField("內盤量", "1");  // 選股引擎不支援分鐘回溯
```

**修正：**

```delphi
// ✅ 正確：使用日線或更長頻率
value1 = GetField("內盤量", "D");
```

### ❌ 錯誤 2：Rank 内使用外部變數

```delphi
// ❌ 錯誤
input: _Length(10);
rank myRank begin
    retval = Average(Close, _Length);  // 無法使用外部 input
end;
```

**修正：**

```delphi
// ✅ 正確：rank 內另行宣告
rank myRank begin
    var: _Length(10);
    retval = Average(Close, _Length);
end;
```

### ❌ 錯誤 3：OutputField 沒有命名

```delphi
// ❌ 錯誤：沒有命名
outputField1(GetField("月營收", "M"));
```

**修正：**

```delphi
// ✅ 正確：加上中文名稱
outputField1(GetField("月營收", "M"), 0, "月營收");
```

## 💡 xs-helper 最佳實踐

### 通用注意事項

適用所有腳本的通用規則（input/var 加 `_` 前綴、var 只放常數初始值、相等用 `=` 不用 `==`、回溯用 `Close[1]` 不用 `Close(-1)`、`intrabarpersist` 變數每日歸零用 `IsFirstCall("Date")`、跨頻率回溯直接寫 `GetField(...)[N]`、`SetTotalBar` 等預讀取函數不受 if 控制）統一見 `references/master-guide.md` §2.A 與 SKILL.md Step 4，本檔只列專屬注意事項。

### 選股腳本專屬注意

- **rank 區塊限制**：rank 是獨立空間，無法傳入外部參數和變數
- **無法使用 input 值**：rank 內需重新宣告變數
- **可建立變數**：名稱可與外部相同，但建議使用不同名稱
- **頻率限制**：選股腳本不支援分鐘頻率 GetField

## 📚 官方範例索引

### XScript Preset 選股範例

**資源位置：** 本地彙整檔 `references/preset/選股.md`（官方 [XScript_Preset](https://github.com/sysjust-xq/XScript_Preset) 的 `選股/` 目錄全文，先 `grep -n "^## .*關鍵字" references/preset/選股.md` 定位再讀該段）

#### 📚 00.語法範例（19 個基礎範例）

**必讀範例：**

- `_基本範例.xs` - 選股腳本基礎結構
  - 學習重點：ret = 1 用法、OutputField 輸出
  - 包含：完整的選股邏輯說明

**技術指標範例：**

- `N期股價趨勢向上.xs` - 價格趨勢判斷
- `收盤價近N期漲幅大於X%以上.xs` - 漈跌幅過濾

**基本面範例：**

- `EPS連續N季成長.xs` - 盈餘成長篩選
- `最近4季EPS合計大於X元.xs` - EPS 篩選
- `本益比小於X倍.xs` - 本益比篩選
- `月營收創N期新高.xs` - 營收創高

**技術指標範例：**

- `股價大於近N期平均.xs` - 均線篩選
- `週轉率大於X%.xs` - 流動性篩選

#### 🔍 01.常用過濾條件

包含常見的篩選條件：

- 價格過濾（高低點、收盤價範圍）
- 量能過濾（成交量、量比）
- 市值過濾（大型、中型、小型股）

#### 📊 02.基本技術指標

基於技術指標的選股：

- KD 指標篩選
- MACD 指標篩選
- RSI 指標篩選
- 均線系統篩選

#### 🎯 03.進階技術分析

進階技術分析策略：

- 背離型態
- 躁隨想應策略
- 波浪理論應用

#### 💰 04-11.專題選股

- **04.價量選股**：價量關係、量增價漲等
- **05.型態選股**：K棒型態、範例
- **06.籌碼選股**：法人買超、融資券等
- **07.月營收選股**：營收成長、創新高等
- **08.財報選股**：EPS、ROE、毛利率等
- **09.時機操作**：低接、高出時機
- **10.價值投資**：深度價值分析
- **11.選股機器人**：綜合選股系統

### 學習路徑建議

#### 初學者（第 1-2 週）

1. 📚 **必讀**：`00.語法範例/_基本範例.xs`
2. 📊 **練習**：基本技術指標篩選（KD、MACD）
3. 💰 **練習**：簡單的價量篩選

#### 進階者（第 3-4 週）

1. 📈 **學習**：月營收選股、財報選股
2. 🎯 **學習**：進階技術分析
3. 🔍 **練習**：多條件組合篩選

#### 專家（第 5 週以上）

1. 🤖 **研究**：選股機器人資料夾
2. 📊 **研究**：rank 排行進階應用
3. 🚀 **實戰**：回測驗證、優化參數

## 📚 參考資源

- **官方範例索引**: `references/examples-index.md` (選股腳本段落)
- **XS 語法手冊**: <https://xshelp.xq.com.tw/XSHelp/>（GetField 選股欄位、Rank 排行語法、基本面欄位完整說明）
- **常見錯誤**: `references/anti-patterns.md`
- [排行語法教學](https://www.xq.com.tw/lesson/xspractice/%E6%8E%92%E8%A1%8C%E8%AA%9E%E6%B3%95/)
- [創掛牌新高語法](https://www.xq.com.tw/lesson/xspractice/%E9%81%B8%E8%82%A1%E4%B8%AD%E5%BF%83/)

### 官方範例庫（本地 `references/preset/`，來源 GitHub）

- **官方範例集：** <https://github.com/sysjust-xq/XScript_Preset> 的 `選股/` 目錄
- **12 個專題資料夾**
- **完整的選股策略範例**

### 系統內建選股範例

可參考選股中心系統內建策略：

- 價值投資 → 巴菲特概念stock
- 成長投資 → 營收創新高
- 籌碼選股 → 大單買超

## ✅ 撰寫檢查清單

- [ ] 所有 rank 物件都放在最上層（非 if/for 內）
- [ ] rank 物件名稱不與變數/參數重複
- [ ] rank 內使用的變數都在 rank 內宣告
- [ ] 所有 outputField 都有中文名稱
- [ ] 未使用分鐘頻率的 GetField
- [ ] 使用 `ret = 1` 標記符合條件的商品
- [ ] input 參數都有 `_` 前綴且有中文描述
- [ ] 關鍵邏輯有繁體中文註解
- [ ] 已設定 SetBarBack 與 SetTotalBar 確保數據足夠

## 官方選股實戰補遺（XQ lesson 教學站彙整）

> 錯誤代碼另見 `references/error-codes.md`（選股 50xxx/59xxx）。特別：`50020`「嘗試取得未來資料，請注意 [] 是否使用負數」是 look-ahead 守門；`50305` 最大引用筆數比資料長度長。

### OutputField 用具名參數 `order:=` 直接排序（最省事）

v2.30 起 `OutputField` 可把輸出欄位當排序鍵：`OutputField(1, GetField("每股稅後淨利(元)","Q"), 2, "EPS", order:=1)` → 整份結果依該欄位**由大至小**排序；`order:=-1` 由小至大。免再手動點欄位排序或另寫 rank 區塊。`order` 接在 `(序號, 數值, 小數位數, 欄位名)` 之後。

### 股權分散表大戶/散戶欄位：param 級距語意不對稱 + 只支援週頻

集保股權分散在 XS 有 7 個欄位（大戶/散戶 各「持股比例/持股張數/持股人數」+「總持股人數」）。用法 `GetField("大戶持股比例", "W", param:=1000)`。

- 🚨 **同一 param 在大戶=「該張數以上」、在散戶=「該張數以下」**（大戶 `param:=1000` 是 ≥1000 張大戶比例；散戶 `param:=1000` 是 ≤1000 張散戶比例）。級距多段（1/5/10/15/20/30/40/50/100/200/400/600/800/1000 張，**以官方欄位頁為準**）。「總持股人數」不吃級距 param。
- **資料每週更新一次**（官方鏡像 TCHIP「每週更新一次」）；頻率**不支援日頻 `"D"`**，週以上（`"W"`/`"M"`/`"Q"`/`"H"`/`"Y"`）皆可。這些欄位在指標/警示/**交易**/函數腳本同樣可用。

### 以公司事件日算「事件後至今漲跌幅」（填息選股骨架）

```xs
Value1 = GetField("除息日期");
If datediff(Date, Value1) >= 0 and datediff(Date, Value1) <= _dist then begin
    Value2 = GetBarOffset(Value1);          // 事件日 → 相對 K 棒數
    Value3 = RateOfChange(Close, Value2);   // 事件日至今漲跌幅
    if Value3 >= _ratio then Ret = 1;
end;
```

要點：`GetField("除息日期")`/`("除息值")` 是選股/指標/警示/函數共用的資料欄位；`datediff(Date, 事件日)` 在 0~N 之間即「事件後 N 日內」；`GetBarOffset(日期)` 把交易日轉相對 K 棒數當 `RateOfChange` 期數。**選股資料筆數要設 ≥ `_dist`**，否則 `GetBarOffset` 取不到會錯。

### 籌碼集中度自訂算法（無現成欄位時）

```xs
// 籌碼集中度 = 主力 N 日買賣超張數 / N 日成交量 × 100
if summation(volume, _days) <> 0 then
    value1 = summation(GetField("主力買賣超張數"), _days) / summation(volume, _days) * 100;
```

`主力買賣超張數` 是可直接 `GetField` 的籌碼欄位；對成交量標準化才能跨個股比較。搭配「集中度高但區間漲幅還小」選潛伏股。

### 選股因子分析工具（2025/12 新增，驗證因子有效性）

用一支只算因子值、經 `retVal` 回傳的函數當因子，系統每日把全市場依因子值分 **D1–D10 十等分**畫「等分報酬率圖」，看各分位未來平均報酬與勝率。好因子 = D1→D10 報酬**單調遞增/遞減**。樣本可選 原始值/ZScore(剔 |z|>3)/IQR 去離群值。驗證後套進選股：

```xs
rank myfactor begin retval = CallFunction("52週動能_最高價"); end;
if myfactor.pr >= 90 then ret = 1;    // 取 D10
```

系統附內建因子函數可直接 `CallFunction`（52週動能_最高價、QMJ_safe、ROE_P、外資10日買張佔股本比…）。
