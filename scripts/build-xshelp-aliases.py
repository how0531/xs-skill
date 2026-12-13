# -*- coding: utf-8 -*-
"""產生 references/xshelp/ALIASES.md：欄位英文名／q_ 縮寫 → 官方中文欄位名 對照表。

資料來源：XSHelp 站內搜尋 rest API（`rest?a=` 空字串回傳全部條目）。
每筆條目的 `ename`（英文名，可用 ; 分隔多個別名）與 `abbrev`（報價欄位的 q_ 縮寫）
都是 GetField / GetQuote / GetSymbolInfo 可接受的寫法，但鏡像檔只以中文名當標題，
`grep "^## Close"` 找不到。本表補上這層對照，供 Claude 查證與 scripts/xs_check.py 使用。

用法：
    python3 scripts/build-xshelp-aliases.py                 # 線上抓 rest API
    python3 scripts/build-xshelp-aliases.py --dump all.json # 用已存的 rest API 回應
"""
import argparse
import glob
import io
import json
import os
import re
import sys
import urllib.request

BASE = "https://xshelp.xq.com.tw"
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XSHELP_DIR = os.path.join(SKILL_DIR, "references", "xshelp")
OUT = os.path.join(XSHELP_DIR, "ALIASES.md")
UA = {"User-Agent": "Mozilla/5.0 (xs-skill doc sync)"}
FIELD_FATHERS = ("報價欄位", "資料欄位", "選股欄位", "屬性欄位")


def load_entries(dump):
    if dump:
        with io.open(dump, encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(f"{BASE}/XSHelp/rest?a=", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def mirror_files():
    """鏡像標題（## 名稱（說明））→ 所在檔名，用來標註別名對應到哪個檔。"""
    where = {}
    for path in sorted(glob.glob(os.path.join(XSHELP_DIR, "*.md"))):
        code = os.path.basename(path)[:-3]
        if code in ("INDEX", "DIGEST", "ALIASES"):
            continue
        with io.open(path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("## "):
                    name = re.split(r"（", line[3:].strip(), maxsplit=1)[0].strip()
                    if code not in where.setdefault(name, []):
                        where[name].append(code)
    return where


def split_aliases(value):
    if not value or value.strip() == "None":
        return []
    return [a.strip() for a in value.split(";") if a.strip() and a.strip() != "None"]


def build_rows(entries, where):
    rows = {}  # (別名, 官方名) → (鏡像檔集合, 類別集合)；同名欄位常同時屬資料欄位與選股欄位
    for e in entries:
        father = e.get("father") or ""
        if father not in FIELD_FATHERS:
            continue
        name = (e.get("name") or "").strip()
        if not name:
            continue
        aliases = split_aliases(e.get("ename")) + split_aliases(e.get("abbrev"))
        for alias in aliases:
            if alias == name:
                continue
            codes, fathers = rows.setdefault((alias, name), (set(), set()))
            codes.update(where.get(name) or [e.get("Description") or "?"])
            fathers.add(father)
    return sorted(
        ((a, n, "、".join(sorted(c)), "、".join(f for f in FIELD_FATHERS if f in fs))
         for (a, n), (c, fs) in rows.items()),
        key=lambda r: (r[0].lower(), r[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", help="已存的 rest?a= JSON 回應路徑（不給就線上抓）")
    args = ap.parse_args()
    entries = load_entries(args.dump)
    rows = build_rows(entries, mirror_files())
    lines = [
        "# XSHelp 欄位別名對照（自動生成，禁止手改）",
        "",
        f"> 來源：{BASE}/XSHelp/rest?a= （站內搜尋 API 全部條目的 `ename` / `abbrev`）。",
        "> 重跑 `python3 scripts/build-xshelp-aliases.py` 更新。",
        "",
        "欄位字串可寫官方中文名，也可寫下表左欄的英文名或 `q_` 縮寫（例：`GetField(\"Close\")` 等同",
        "`GetField(\"收盤價\")`）。查欄位是否存在時，`grep \"^## 名稱\" references/xshelp/` 找不到，",
        "再用 `grep -n \"^| Close |\" references/xshelp/ALIASES.md` 這種寫法查本表（左欄是別名）。",
        "本 skill 的範例仍以官方中文名為準（可讀、可直接對照鏡像），別名只用於辨識他人程式碼。",
        "",
        f"共 {len(rows)} 組別名（{len({r[1] for r in rows})} 個欄位）。",
        "",
        "| 別名 | 官方名稱 | 鏡像檔 | 類別 |",
        "|---|---|---|---|",
    ]
    for alias, name, code, father in rows:
        lines.append(f"| {alias} | {name} | {code} | {father} |")
    lines.append("")
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"完成：{len(rows)} 組別名 → {OUT}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
