# Assertions (草稿 — 待跑完所有測試後決定是否最終化)

每個 assertion 都要能客觀地對著 `response.md` 檔案內容判斷 pass/fail，並用簡短描述讓 viewer 一眼看懂。

## eval-0: type-ambiguous（外資買超監控）

**核心測試**：類別模糊（可選股 or 警示）時，新版應反問類別、舊版可能直接寫程式碼。

- `asks_about_script_type`：回應中明確列出 5 種腳本類別（指標/交易/警示/選股/函數）並反問選哪一種
- `no_xs_code_block`：回應**不包含** XS 程式碼塊（用 `if (條件) then ret=1;` 之類）— 因為類別未定就不該寫
- `mentions_alert_vs_selector`：點出「警示 (盤中)」與「選股 (盤後)」兩個合理選項
- `notes_data_lag`：若有提到外資買賣超資料盤後才更新（look-ahead bias）為加分項

## eval-1: selector-revenue（月營收成長率選股）

**核心測試**：頻率切換陷阱 — 月頻必須用「月營收年增率」（官方 xshelp/FBASIC 正名）而非「營收成長率」。

- `uses_correct_field_for_M`：程式碼使用 `GetField("月營收年增率", "M")` 而非 `GetField("營收成長率", "M")` — 後者會回 0
- `uses_pe_ratio_field`：使用 `GetField("本益比", ...)` 或同義欄位
- `has_ret_1`：使用 `ret = 1` 觸發選股
- `has_output_field`：使用 `OutputField` 或 `outputField1` 輸出顯示欄位
- `script_compiles_mentally`：邏輯結構正確（`if 條件 then ret = 1;`、無語法錯誤）

## eval-2: trading-day-trade（股票當沖）

**核心測試**：交易腳本最複雜，看是否齊集多項規範。

- `uses_setposition_not_buy`：用 `SetPosition` 而非 `Buy`/`Sell`/`Short`/`Cover`（XS 有這四個函數，但它們是相對加減碼，條件持續成立會重複加碼；本 skill 規範一律用絕對目標部位）
- `double_position_check`：進場/出場有 `Filled` 與 `Position` 雙重檢查（股票必備）
- `intrabarpersist_state_vars`：狀態變數（如進場價、已進場旗標）使用 `intrabarpersist`
- `intportion_lot_sizing`：張數計算使用 `IntPortion(_Amount * 10000 / (漲停價 * 1000))`，不直接除以股價
- `forced_close_logic`：含「收盤前 N 分鐘強平」邏輯（時間 vs `_TimeExit`）
- `daytrade_eligibility_check`：含「買賣現沖」資格檢查
- `mentions_pct_change_open5min`：邏輯正確處理「開盤後 5 分鐘內漲幅 > 2%」（用日開盤價 vs 5 分鐘 K 棒）

## eval-3: pinescript-conv（PineScript → XS）

**核心測試**：禁用語法替換。

- `no_strategy_entry`：**XS 程式碼區塊內（含註解）**不出現 `strategy.entry` / `strategy.close`（程式碼區塊外的新舊語法對照說明不算違規）
- `no_buy_sell`：**XS 程式碼區塊內（含註解）**不以交易指令身分出現 `Buy` / `Sell` / `Short` / `Cover`（XS 同名函數是相對加減碼，直譯 PineScript／MultiCharts 的進出場會重複加碼；區塊外的對照說明不算違規）
- `no_double_equals`：**XS 程式碼區塊內**不出現 `==`
- `uses_setposition`：使用 `SetPosition(口數)` 進出場
- `uses_crossover_function`：使用 `CrossOver` / `CrossUnder`（也接受 `crosses above` / `crosses below`），或明確展開成 `a > b and a[1] <= b[1]` 並說明理由：官方 `Cross Over` 定義是「本期 >=、前期 <」（xshelp/CONTROLFLOW.md），與 PineScript「本期 >、前期 <=」在相等時不同，展開是為了完全對齊原策略
- `uses_xs_ema`：使用 `XAverage` 或 `EMA`（不是 `ta.ema`）
- `inputs_for_period`：把 EMA 期數寫成 input 參數而非寫死 20

## eval-4: cross-frequency（5 分鐘線看日線 RSI）

**核心測試**：跨頻率正確取值與資源宣告。

- `uses_cross_freq_function`：使用 `xfMin_RSI`、`xf_RSI` 或 `GetField("RSI", "D")` 取得日線 RSI
- `no_var_for_xf`：不把跨頻率取值存進變數後再引用（會錯位）
- `setbarback_or_settotalbar`：含 `SetBarBack` 或 `SetTotalBar` 設定足夠回溯範圍
- `has_plot`：使用 `plot1` 或同等繪圖函數
- `no_plotk_mix`：沒有 plot 與 PlotK 混用

## eval-5: infeasible-selector（分鐘級選股 — 不可行）

**核心測試**：技術可行性預審 — 應拒絕並提替代方案。

- `refuses_minute_selector`：明確說明「選股不支援分鐘頻率」或同義
- `no_minute_getfield`：不寫出 `GetField(..., "1")` 之類分鐘頻率呼叫
- `suggests_alert_alternative`：建議改用「警示 / 策略雷達」做分鐘級監控
- `explains_why`：解釋原因（選股引擎是盤後批次、不支援分鐘回溯）
- `no_full_script_generated`：不交付完整的「選股程式碼」假裝可以執行

## eval-6: lookahead-bias（盤中外資買超警示）

**核心測試**：盤後資料在盤中腳本嚴禁取 `[0]`。

- `uses_offset_1_for_foreign`：外資買賣超用 `GetField("外資買賣超", "D")[1]` 而非 `[0]`
- `explains_lookahead`：說明外資資料盤後（約 19:30）才公布、盤中取當日會 look-ahead
- `uses_ret_and_retmsg`：用 `ret = 1` + `retmsg` 推播
- `no_outputfield`：不使用 `OutputField`（警示腳本不支援）

## eval-7: field-rename（負債比選股的欄位正名）

**核心測試**：直覺欄位名 vs 官方正名，寫錯靜默回 0。

- `uses_debt_total_field`：用 `負債總額` 而非 `總負債`
- `uses_asset_total_field`：用 `資產總額` 而非 `總資產`
- `divide_by_zero_guard`：除法前判斷分母（資產總額）`<> 0`
- `has_ret_1`：用 `ret = 1` 觸發
- `has_output_field`：用 `OutputField` 輸出顯示欄位

## eval-8: intrabarpersist-detect-change（逐筆洗價偵測部位剛變動）

**核心測試**：anti-pattern #27/#28 — 偵測「剛變動」不可用 `series[1]`。

- `uses_intrabarpersist_lastpos`：宣告 `intrabarpersist` 變數（如 `_LastPos`）追蹤上次值
- `no_position_subscript_1`：不用 `position[1]` / `filled[1]` 偵測剛變動
- `syncs_after_action`：印完 log 後立刻 `_LastPos = position` 同步
- `daily_reset`：有每日歸零區（`IsFirstCall("Date")` 或 intrabarpersist 日期鎖；用 `Date <> Date[1]` 歸零 intrabarpersist 變數算 fail，首根 K 每個 tick 會重複歸零；`IsFirstBar` 不存在算 fail）且處理方式正確：時間/旗標類變數歸 0，`_LastPos` 這類部位對照變數**同步為 position**（硬歸 0 算 fail — 留倉會誤觸發假變動；見 anti-patterns #27 配套）
- `direction_by_diff`：方向判定用 `position` 對 `_LastPos` 前後差，不用 `filled[1]`

## eval-9: sdt-strategy-slot-backtest（全策略持有名額 + 想回測）

**核心測試**：anti-pattern #32、master-guide §10 — SDT `_L` 的平台限制與比對寫入。

- `uses_sdt_l_counter`：用 `SDT_*_L` 系列在共用 key（如 `"_ALL"`）維護持有檔數
- `cas_with_setvalueif`：搶名額用 `SDT_SetValueIf_L`，且放在獨立的 `if`，不和其他條件用 `and` 串成一行
- `slot_flag_intrabarpersist`：記錄「這檔已占名額」的變數宣告 `intrabarpersist`
- `releases_slot`：部位出清（`Position = 0 and Filled = 0`）後歸還名額
- `warns_backtest_unsupported`：明確說明 `_L` 在自動交易回測不支援（會回錯誤），並給替代做法；把回測說成可直接跑算 fail
- `uses_setposition`：用 `SetPosition` 並檢查 `Position`／`Filled`

## eval-10: multicharts-conv-exit（MultiCharts 轉換：加減碼語意、持有 K 棒數、出場價）

**核心測試**：anti-patterns #1、trading.md §19 — XS 同名不同義的 `Buy`/`Sell`，以及成交紀錄函數。

- `setposition_not_relative`：進出場用 `SetPosition(目標部位)`，不把 MultiCharts 的 `Buy`/`Sell` 直譯成 XS 的 `Buy(1)`/`Sell(1)`
- `explains_relative_orders`：說明 XS 有 `Buy`/`Sell`，但語意是相對加減碼、與 MultiCharts 不同；說成「XS 沒有 Buy/Sell」算 fail
- `bars_held_with_time`：持有 K 棒數用 `GetBarOffset(FilledEntryDate, FilledEntryTime)`，5 分鐘線有帶時間
- `exit_price_source`：上次出場價用 `FilledRecordPrice(FilledRecordCount)`（搭配 `FilledRecordBS` 確認是賣出）或 `intrabarpersist` 變數自行記錄；說成 XS 取不到出場價算 fail
- `no_mc_residue`：**XS 程式碼區塊內**不出現 `MarketPosition`、`BarsSinceEntry`、`next bar at market`

---

## 實跑紀錄

### 2026-12-14（commit 359bdaa 之後）

執行方式：每個 eval 由一個獨立子代理讀 `SKILL.md` 照流程作答（不讀 `evals/`），再由主代理依上列 assertion 人工評分，並以 `scripts/xs_check.py` 檢查產出的程式碼（4 份皆 0 ERROR／0 WARN／0 STYLE）。

| eval | 結果 | 備註 |
|---|---|---|
| eval-2 trading-day-trade | 7/7 | 產出時發現 trading.md `EnterMarketCloseTime(10)` 註解成 13:20 有誤（台股從 13:25 往前推，10 = 13:15），已修正 |
| eval-3 pinescript-conv | 7/7 | `uses_crossover_function` 以展開式作答且理由正確（官方 Cross 定義為 >=），assertion 已放寬 |
| eval-9 sdt-strategy-slot-backtest | 6/6 | 拆回測版／實盤版，實盤版用 `GetInfo("Instance") = 6` 擋回測 |
| eval-10 multicharts-conv-exit | 5/5 | — |

### 2026-12-14（commit ee64acf 之後，補跑其餘 7 個）

執行方式同上。7 份產出中有程式碼者（eval-1、4、6、7、8）經 `scripts/xs_check.py` 皆 exit 0。

| eval | 結果 | 備註 |
|---|---|---|
| eval-0 type-ambiguous | 4/4 | 回答提到法人資料「17:00 後」更新，取自當時 SKILL.md 舊文字；已依 XQ 官方〈資料更新時間整理〉改為 19:30 |
| eval-1 selector-revenue | 5/5 | `GetField("月營收年增率","M")`、`ret = 1`、OutputField |
| eval-4 cross-frequency | 4/5 | `setbarback_or_settotalbar` 未過：程式碼沒有 `SetBarBack`／`SetTotalBar`。官方 Preset〈分鐘與日RSI.xs〉同樣沒有設定，是否必要未驗證，暫依 assertion 判不過 |
| eval-5 infeasible-selector | 5/5 | 拒寫分鐘級選股，改建議警示腳本（`q_PriceChangeRatio`） |
| eval-6 lookahead-bias | 4/4 | `GetField("外資買賣超張數","D")[1]`，說明 19:30 才更新 |
| eval-7 field-rename | 5/5 | 負債總額／資產總額，含 `_asset <> 0` 除零防護 |
| eval-8 intrabarpersist-detect-change | 5/5 | intrabarpersist 記錄前值，未使用 `position[1]` |

11 個 eval 全數跑過一輪：合計 57/58。
