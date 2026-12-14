# -*- coding: utf-8 -*-
"""XS 程式碼靜態檢查：產出程式碼前，用本 skill 的鏡像資料抓「名稱不存在」與基本語法錯誤。

檢查項目：
  ERROR  `==` / `!=`（XS 相等用 `=`、不等用 `<>`）
  ERROR  其他平台或不存在的名稱：MarketPosition、NewDay、IsFirstBar、BarsSinceEntry、EntryPrice、ExitPrice、MINVAL
  ERROR  begin / end 數量不成對
  ERROR  if 之後、下一個 `;` 之前沒有 then
  WARN   GetField / GetSymbolField / GetQuote / GetSymbolInfo 等的欄位字串，在鏡像與別名表都查不到
  WARN   q_ 報價欄位名稱在別名表查不到
  WARN   呼叫的函數不在 XSHelp 鏡像、也不是 Preset 函數或腳本內宣告的名稱（可能是自訂函數，請確認）
  ERROR  同一個名稱重複宣告
  ERROR  其他平台語法殘留：strategy.／ta.／request.／math. 前綴、&&、||
  ERROR  `Close of "2330"`：of 是忽略字，不能指定商品
  WARN   Buy／Sell／Short／Cover：XS 是相對加減碼，確認不是要 SetPosition(目標部位)
  STYLE  本 skill 命名規範（官方原始碼不適用，可用 --no-style 關閉）：
         input/var/array 名稱缺 `_` 前綴、var 帶描述文字、var 初始值不是常數

不做的事：無法編譯、不檢查型別與語意、不檢查缺少的 `;`。通過檢查不等於能編譯成功。

用法：
    python3 scripts/xs_check.py 策略.xs              # 檢查 .xs 檔
    python3 scripts/xs_check.py 說明.md              # 檢查 Markdown 內所有 ```xs／```delphi 區塊
    python3 scripts/xs_check.py - < code.xs          # 從標準輸入讀
    python3 scripts/xs_check.py --no-style 官方.xs   # 不檢查本 skill 命名規範（檢查官方或他人程式碼時）
結束碼：有 ERROR 或 STYLE 回傳 1，否則 0。
"""
import glob
import io
import os
import re
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XSHELP_DIR = os.path.join(SKILL_DIR, "references", "xshelp")
PRESET_FUNC = os.path.join(SKILL_DIR, "references", "preset", "函數.md")

BANNED = {
    "marketposition": "XS 沒有 MarketPosition，改用 Position",
    "newday": "NewDay 不在官方函數清單，每日歸零用 IsFirstCall(\"Date\")",
    "isfirstbar": "IsFirstBar 不在官方函數清單；每日歸零用 IsFirstCall(\"Date\")，當日首根 K 用 IsSessionFirstBar",
    "barssinceentry": "XS 沒有 BarsSinceEntry，改用 GetBarOffset(FilledEntryDate, FilledEntryTime)",
    "entryprice": "XS 沒有 EntryPrice，改用 FilledAvgPrice",
    "exitprice": "XS 沒有 ExitPrice，最近一筆成交價用 FilledRecordPrice(FilledRecordCount)",
    "minval": "XS 的 input 不支援 MINVAL，改在主體做條件檢查",
    "setplotcolor": "XS 沒有 SetPlotColor（腳本不能設繪圖顏色），要分色請拆成兩個 Plot 序列，顏色在繪圖設定調整",
}
DECL_KEYWORDS = {"input", "inputs", "var", "vars", "variable", "variables", "array", "arrays", "group"}
# 欄位字串所在的引數位置：名稱含 Symbol 的版本第 1 個引數是商品代碼
FIELD_FUNCS = {
    "getfield": 0, "getfielddate": 0, "getfieldpublishdate": 0, "getfieldstartoffset": 0,
    "getfieldfiscalq": 0, "getfieldfiscaly": 0, "checkfield": 0, "issupportfield": 0,
    "getquote": 0, "getsymbolinfo": 0,
    "getsymbolfield": 1, "getsymbolfielddate": 1, "getsymbolfieldtime": 1,
    "getsymbolfieldstartoffset": 1, "checksymbolfield": 1, "issupportsymbolfield": 1,
}
FIELD_SECTIONS = ("選股欄位", "資料欄位", "報價欄位", "屬性欄位")
FOREIGN = [
    (r"\b(strategy|ta|request|math)\.\w+", "PineScript 語法殘留，XS 沒有這種命名空間前綴"),
    (r"&&|\|\|", "XS 的邏輯運算子是 and / or，沒有 && / ||"),
    (r"(?<![A-Za-z0-9_])of\s*\"", "of 是忽略字（編譯時略過），不能指定商品；跨商品用 GetSymbolField(\"代碼\", \"欄位\")"),
]
RELATIVE_ORDERS = ("buy", "sell", "short", "cover")
LITERAL = re.compile(r'^\s*(-?\d+(\.\d+)?|"[^"]*"|true|false|'
                     r'(numeric|string|truefalse)(series|simple|ref|array)?|group)\s*$', re.I)
IDENT = r"[A-Za-z_][A-Za-z0-9_]*"


def heading_name(line):
    return line[3:].strip().split("（", 1)[0].strip()


def load_reference():
    """回傳 (已知名稱, 已知欄位)，皆為小寫集合。"""
    field_codes = set()
    with io.open(os.path.join(XSHELP_DIR, "INDEX.md"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\|\s*([^|-]+)-[^|]*\|\s*([A-Z0-9]+)\.md\s*\|", line)
            if m and m.group(1).strip() in FIELD_SECTIONS:
                field_codes.add(m.group(2))
    names, fields = set(), set()
    for path in glob.glob(os.path.join(XSHELP_DIR, "*.md")):
        code = os.path.basename(path)[:-3]
        if code in ("INDEX", "DIGEST", "ALIASES"):
            continue
        section = ""
        with io.open(path, encoding="utf-8") as f:
            for line in f:
                # GetSymbolInfo 說明內的「- 欄位：說明」清單比 ATTRFIELD 完整（含合約乘數、到期日等）
                if section == "getsymbolinfo" and line.startswith("- ") and "：" in line:
                    fields.add(line[2:].split("：", 1)[0].strip().lower())
                if not line.startswith("## "):
                    continue
                name = heading_name(line)
                section = name.lower()
                # 「IF / THEN / ELSE」「Cross Above」這類關鍵字標題拆成單字
                for word in re.findall(IDENT, name):
                    names.add(word.lower())
                names.add(name.lower())
                if code in field_codes:
                    fields.add(name.lower())
    alias_path = os.path.join(XSHELP_DIR, "ALIASES.md")
    if os.path.exists(alias_path):
        with io.open(alias_path, encoding="utf-8") as f:
            for line in f:
                cols = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cols) == 4 and cols[0] not in ("別名", "---"):
                    fields.update((cols[0].lower(), cols[1].lower()))
                    names.add(cols[0].lower())
    if os.path.exists(PRESET_FUNC):
        with io.open(PRESET_FUNC, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"## .*/([^/]+)\.xs\s*$", line)
                if m:
                    names.add(m.group(1).lower())
    return names, fields


def load_arity():
    """從官方 Preset 函數原始碼數 input 參數個數，回傳 {函數名小寫: 參數個數}。
    XS 函數的 input 沒有預設值，呼叫時必須全部傳入（陣列參數的 [X] 是大小，不算引數）。"""
    arity = {}
    if not os.path.exists(PRESET_FUNC):
        return arity
    with io.open(PRESET_FUNC, encoding="utf-8") as f:
        text = f.read()
    for m in re.finditer(r"^## [^\n]*/([^/\n]+)\.xs[ \t]*\n\s*```xs\n(.*?)\n```", text, re.M | re.S):
        code, _ = strip_code(m.group(2))
        arity[m.group(1).lower()] = sum(1 for d in declarations(code) if d[1] in ("input", "inputs"))
    return arity


def strip_code(src):
    """註解換成空白、字串內容換成空白（保留引號與換行），回傳 (清理後程式碼, [(起點, 字串內容)])。"""
    out, strings, i, n = [], [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "/" and src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif c == "{":
            j = src.find("}", i)
            j = n if j < 0 else j + 1
            out.append(re.sub(r"[^\n]", " ", src[i:j]))
            i = j
        elif c == '"':
            j = src.find('"', i + 1)
            j = n - 1 if j < 0 else j
            strings.append((i, src[i + 1:j]))
            out.append('"' + re.sub(r"[^\n]", " ", src[i + 1:j]) + '"')
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out), strings


def split_args(code, open_idx):
    """從 '(' 位置切出頂層引數的 (起點, 終點) 區間。"""
    depth, start, spans = 0, open_idx + 1, []
    for k in range(open_idx, len(code)):
        ch = code[k]
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
            if depth == 0:
                spans.append((start, k))
                return spans
        elif ch == "," and depth == 1:
            spans.append((start, k))
            start = k + 1
    return spans


def split_top(text):
    """以頂層逗號（不在 () 與 [] 內）切開，回傳 [(相對起點, 片段)]。"""
    out, depth, start = [], 0, 0
    for k, ch in enumerate(text):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == "," and depth == 0:
            out.append((start, text[start:k]))
            start = k + 1
    out.append((start, text[start:]))
    return out


def declarations(code):
    """回傳 [(位置, 宣告關鍵字, 名稱, 括號內引數清單或 None)]。"""
    decls = []
    for m in re.finditer(r"\b(%s)\s*:(?!=)" % "|".join(DECL_KEYWORDS), code, re.I):
        end = code.find(";", m.end())
        end = len(code) if end < 0 else end
        for off, item in split_top(code[m.end():end]):
            im = re.match(r"\s*(?:intrabarpersist\s+)?(%s)\s*(\[[^\]]*\])?\s*(?:\((.*)\))?\s*$" % IDENT,
                          item, re.I | re.S)
            if not im:
                continue
            args = [a for _, a in split_top(im.group(3))] if im.group(3) is not None else None
            decls.append((m.end() + off + im.start(1), m.group(1).lower(), im.group(1), args))
    return decls


def declared_names(code):
    """input/var/array 宣告區內、括號外的識別字都算宣告名稱。"""
    names, spans = set(), []
    for m in re.finditer(r"\b(%s)\s*:" % "|".join(DECL_KEYWORDS), code, re.I):
        end = code.find(";", m.end())
        end = len(code) if end < 0 else end
        spans.append((m.start(), end))
        depth = 0
        seg = code[m.end():end]
        for t in re.finditer(r"%s|[()]" % IDENT, seg):
            tok = t.group(0)
            if tok == "(":
                depth += 1
            elif tok == ")":
                depth -= 1
            elif depth == 0 and tok.lower() != "intrabarpersist":
                names.add(tok.lower())
    return names, spans


def check(src, names, fields, style=True, arity=None):
    code, strings = strip_code(src)
    string_at = {pos: s for pos, s in strings}
    issues = []

    def line_of(pos):
        return src.count("\n", 0, pos) + 1

    def add(pos, level, msg):
        issues.append((line_of(pos), level, msg))

    for m in re.finditer(r"==|!=", code):
        add(m.start(), "ERROR", f"`{m.group(0)}` 不是 XS 運算子（相等用 `=`，不等用 `<>`）")

    declared, decl_spans = declared_names(code)

    # rank 區塊（選股排名）有自己的變數範圍，各 rank 內宣告同名變數不算重複
    rank_spans = []
    for m in re.finditer(r"(?<![A-Za-z_])rank\s+%s\s+begin(?![A-Za-z0-9_])" % IDENT, code, re.I):
        depth = 0
        for t in re.finditer(r"(?<![A-Za-z_])(begin|end)(?![A-Za-z0-9_])", code[m.end() - 5:], re.I):
            depth += 1 if t.group(1).lower() == "begin" else -1
            if depth == 0:
                rank_spans.append((m.start(), m.end() - 5 + t.end()))
                break

    seen = {}
    for pos, kw, name, args in declarations(code):
        scope = next((i for i, (a, b) in enumerate(rank_spans) if a <= pos < b), -1)
        key = (scope, name.lower())
        if key in seen or (scope >= 0 and (-1, key[1]) in seen):
            add(pos, "ERROR", f"`{name}` 重複宣告（XS 不分大小寫）")
        else:
            seen[key] = pos
        if not style or kw == "group":
            continue
        if not name.startswith("_"):
            add(pos, "STYLE", f"`{name}` 缺 `_` 前綴（本 skill 規範：input/var 一律加 `_`，避開內建名稱）")
        if kw.startswith("var") and args is not None:
            if len(args) > 1:
                add(pos, "STYLE", f"var `{name}` 只能有初始值，不要帶描述文字（見 anti-patterns #2）")
            elif args and not LITERAL.match(args[0]):
                add(pos, "STYLE", f"var `{name}` 的初始值不是常數，宣告 0 再在主體賦值（見 anti-patterns #2）")

    arrays = {name.lower() for _, kw, name, _ in declarations(code) if kw.startswith("array")}
    for m in re.finditer(r"\b(%s)\s*\[\s*0\s*[\],]" % IDENT, code):
        if m.group(1).lower() in arrays:
            add(m.start(), "WARN", f"陣列 `{m.group(1)}` 用了索引 0：官方說明陣列索引從 1 到宣告大小，0 起算的迴圈會漏掉最後一格（刻意當前置值可忽略，見 anti-patterns #34）")

    for pat, msg in FOREIGN:
        for m in re.finditer(pat, code, re.I):
            add(m.start(), "ERROR", f"`{m.group(0).strip()}`：{msg}")

    def in_decl(pos):
        return any(a <= pos < b for a, b in decl_spans)

    for m in re.finditer(r"\b%s\b" % IDENT, code):
        word = m.group(0).lower()
        if word in BANNED and word not in declared:
            add(m.start(), "ERROR", f"`{m.group(0)}`：{BANNED[word]}")
        elif word.startswith("q_") and word not in fields and word not in declared:
            add(m.start(), "WARN", f"報價欄位 `{m.group(0)}` 不在 ALIASES.md")

    # 關鍵字左側只排除字母：官方程式碼有 `s1>0then` 這種數字緊貼關鍵字、仍可編譯的寫法
    depth = 0
    for m in re.finditer(r"(?<![A-Za-z_])(begin|end)(?![A-Za-z0-9_])", code, re.I):
        depth += 1 if m.group(1).lower() == "begin" else -1
        if depth < 0:
            add(m.start(), "ERROR", "多出一個 end（前面沒有對應的 begin）")
            depth = 0
    if depth > 0:
        add(len(src), "ERROR", f"有 {depth} 個 begin 沒有對應的 end")

    for m in re.finditer(r"(?<![A-Za-z_])if(?![A-Za-z0-9_])", code, re.I):
        semi = code.find(";", m.end())
        seg = code[m.end(): semi if semi >= 0 else len(code)]
        if not re.search(r"(?<![A-Za-z_])then(?![A-Za-z0-9_])", seg, re.I):
            add(m.start(), "ERROR", "if 後面到 `;` 之前找不到 then")

    for m in re.finditer(r"\b(%s)\s*\(" % IDENT, code):
        name = m.group(1)
        low = name.lower()
        if in_decl(m.start()):
            continue
        if low in RELATIVE_ORDERS and low not in declared:
            add(m.start(), "WARN", f"`{name}` 是相對加減碼（{name}(N) 以目前 Position 為基準），條件持續成立會重複下單；"
                                   "進出場請確認不是要 SetPosition(目標部位)")
        if low in FIELD_FUNCS:
            spans = split_args(code, m.end() - 1)
            idx = FIELD_FUNCS[low]
            if idx < len(spans):
                a, b = spans[idx]
                arg = code[a:b].strip()
                lit_pos = a + (len(code[a:b]) - len(code[a:b].lstrip()))
                if arg.startswith('"') and arg.endswith('"') and lit_pos in string_at:
                    field = string_at[lit_pos].strip()
                    if field and field.lower() not in fields:
                        add(m.start(), "WARN", f"{name} 的欄位 \"{field}\" 在 xshelp 鏡像與 ALIASES.md 都查不到")
        if arity and low in arity and low not in declared:
            spans = split_args(code, m.end() - 1)
            given = 0 if len(spans) == 1 and not code[spans[0][0]:spans[0][1]].strip() else len(spans)
            if spans and given != arity[low]:  # spans 為空代表括號沒閉合（殘缺程式碼），交給 begin/end 等規則
                add(m.start(), "WARN", f"`{name}` 官方定義 {arity[low]} 個參數，這裡傳了 {given} 個"
                                       "（見 references/preset/函數.md 該函數的 input）")
        numbered = re.fullmatch(r"([a-z_]+?)\d+", low)  # Plot1、OutputField1、SetOutputName2 等編號版本
        if low in names or low in declared or low in BANNED or (numbered and numbered.group(1) in names):
            continue
        add(m.start(), "WARN", f"函數 `{name}` 不在 XSHelp 鏡像／Preset 函數，也不是本腳本宣告的名稱（自訂函數請確認存在）")
    return sorted(set(issues))


def xs_blocks(md):
    """回傳 Markdown 中每個 ```xs／```xscript／```delphi 區塊的 (起始行號, 內容)。
    delphi 是本 repo 借來給 XS 上色的標籤（語法相近），一併檢查。"""
    blocks, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        if re.match(r"\s*```\s*(xs|xscript|delphi)\s*$", lines[i], re.I):
            j = i + 1
            while j < len(lines) and not re.match(r"\s*```\s*$", lines[j]):
                j += 1
            blocks.append((i + 2, "\n".join(lines[i + 1:j])))
            i = j
        i += 1
    return blocks


def main(argv):
    style = "--no-style" not in argv
    argv = [a for a in argv if a != "--no-style"]
    if not argv:
        print(__doc__)
        return 2
    names, fields = load_reference()
    arity = load_arity()
    has_error = False
    for path in argv:
        if path == "-":
            src, label = sys.stdin.read(), "<stdin>"
        else:
            with io.open(path, encoding="utf-8") as f:
                src, label = f.read(), path
        units = xs_blocks(src) if label.endswith(".md") else [(1, src)]
        for start, code in units:
            for line, level, msg in check(code, names, fields, style, arity):
                print(f"{label}:{start + line - 1}: {level}: {msg}")
                has_error = has_error or level in ("ERROR", "STYLE")
    return 1 if has_error else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
