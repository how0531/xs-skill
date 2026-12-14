"""scripts/xs_check.py 的回歸測試。

執行：python3 -m unittest discover -s tests
每條規則各一組「該報」與「不該報」的最小範例；另外對官方 Preset 全量掃描，確保規則不對官方程式碼誤報。
"""
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import xs_check  # noqa: E402

NAMES, FIELDS = xs_check.load_reference()
ARITY = xs_check.load_arity()


def run(src, style=True):
    return xs_check.check(src, NAMES, FIELDS, style, ARITY)


def has(issues, level, text):
    return any(lv == level and text in msg for _, lv, msg in issues)


class CleanCode(unittest.TestCase):
    def test_conforming_script_has_no_issues(self):
        src = (
            'input: _Length(20, "均線期數");\n'
            "var: _MA(0), intrabarpersist _Flag(0);\n"
            "_MA = Average(Close, _Length);\n"
            "if Close > _MA then begin\n"
            "    _Flag = 1;\n"
            "end else begin\n"
            "    _Flag = 0;\n"
            "end;\n"
            'value1 = GetField("收盤價", "D");\n'
            "plot1(_MA);\n"
        )
        self.assertEqual(run(src), [])


class ErrorRules(unittest.TestCase):
    def test_double_equals(self):
        self.assertTrue(has(run("if Close == Open then value1 = 1;"), "ERROR", "`==`"))

    def test_banned_name(self):
        self.assertTrue(has(run("if MarketPosition = 0 then value1 = 1;"), "ERROR", "MarketPosition"))
        self.assertTrue(has(run("value1 = SetPlotColor(1, 2);"), "ERROR", "SetPlotColor"))

    def test_unbalanced_begin_end(self):
        self.assertTrue(has(run("if Close > Open then begin\n value1 = 1;\n"), "ERROR", "begin"))

    def test_if_without_then(self):
        self.assertTrue(has(run("if Close > Open value1 = 1;"), "ERROR", "then"))

    def test_duplicate_declaration_is_case_insensitive(self):
        src = "input: _TrendMACD(34);\nvar: _TrendMacd(0);\n"
        self.assertTrue(has(run(src), "ERROR", "重複宣告"))

    def test_rank_blocks_have_own_scope(self):
        src = (
            "rank r1 begin\n var: _N(3);\n retval = Close;\nend;\n"
            "rank r2 begin\n var: _N(3);\n retval = Volume;\nend;\n"
            "ret = r1.pos <= 10;\n"
        )
        self.assertFalse(has(run(src), "ERROR", "重複宣告"))

    def test_foreign_syntax(self):
        self.assertTrue(has(run("value1 = ta.ema(Close, 20);"), "ERROR", "PineScript"))
        self.assertTrue(has(run("if Close > Open && Close > 0 then value1 = 1;"), "ERROR", "&&"))
        self.assertTrue(has(run('value1 = Close of "2330.TW";'), "ERROR", "忽略字"))

    def test_keyword_glued_to_number_is_accepted(self):
        # 官方 Preset 有 `s1>0then` 這種寫法，可以編譯
        self.assertFalse(has(run("var: _s1(0);\nif _s1>0then value1 = 1;"), "ERROR", "then"))


class WarnRules(unittest.TestCase):
    def test_relative_order(self):
        self.assertTrue(has(run("if Close > Open then Buy(1);"), "WARN", "相對加減碼"))

    def test_unknown_field(self):
        self.assertTrue(has(run('value1 = GetField("每股稅後淨利");'), "WARN", "每股稅後淨利"))

    def test_unknown_function(self):
        self.assertTrue(has(run("value1 = MyMagicFunc(Close);"), "WARN", "MyMagicFunc"))

    def test_argument_count(self):
        self.assertTrue(has(run("value1 = StandardDev(Close, 20);"), "WARN", "3 個參數"))
        self.assertFalse(has(run("value1 = StandardDev(Close, 20, 1);"), "WARN", "參數"))

    def test_array_index_zero(self):
        src = "Array: _a[10](0);\n_a[0] = Close;\n"
        self.assertTrue(has(run(src), "WARN", "索引 0"))
        # 序列的 [0] 是當根值，不該報
        self.assertFalse(has(run("Array: _a[10](0);\n_a[1] = Close[0];\n"), "WARN", "索引 0"))


class StyleRules(unittest.TestCase):
    def test_missing_prefix(self):
        self.assertTrue(has(run("input: Length(20);"), "STYLE", "`_` 前綴"))
        self.assertFalse(has(run("input: Length(20);", style=False), "STYLE", "`_` 前綴"))

    def test_var_initial_value(self):
        self.assertTrue(has(run("input: _N(5);\nvar: _M(_N * 2);"), "STYLE", "不是常數"))
        self.assertTrue(has(run('var: _Flag(0, "旗標");'), "STYLE", "描述文字"))
        self.assertFalse(has(run("variable: _SysGroup(Group);"), "STYLE", "不是常數"))


class MarkdownExtraction(unittest.TestCase):
    def test_xs_and_delphi_blocks_are_checked(self):
        md = "說明\n```xs\nvalue1 = 1;\n```\n```delphi\nvalue2 = 2;\n```\n```python\nx == 1\n```\n"
        blocks = xs_check.xs_blocks(md)
        self.assertEqual([b[1] for b in blocks], ["value1 = 1;", "value2 = 2;"])


class OfficialPresetRegression(unittest.TestCase):
    """官方 Preset 是能編譯的程式碼：ERROR 一律是誤報，WARN 只容許已知的少數幾筆。"""

    def test_preset_has_no_errors(self):
        for path in glob.glob(os.path.join(ROOT, "references", "preset", "*.md")):
            with open(path, encoding="utf-8") as f:
                md = f.read()
            for start, code in xs_check.xs_blocks(md):
                for line, level, msg in run(code, style=False):
                    if level == "ERROR":
                        self.fail(f"{os.path.basename(path)}:{start + line - 1}: {msg}")
                    self.assertNotIn("參數", msg, f"{os.path.basename(path)}:{start + line - 1}: {msg}")


if __name__ == "__main__":
    unittest.main()
