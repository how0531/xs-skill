# -*- coding: utf-8 -*-
"""檢查散落在多份文件裡的計數是否與實際內容一致。

改動 anti-patterns、DIGEST、evals、xshelp 鏡像或 Preset 彙整後執行；有不一致回傳 1。

  anti-patterns 條數   實際：anti-patterns.md 的 `## N.` 標題數
  DIGEST 條數          實際：DIGEST.md 的 `- ` 條目數
  xshelp 鏡像規模      實際：.meta.json（分類數／項目數）
  Preset 支數          實際：references/preset/*.md 標題的「（N 支）」加總
  eval 數與名稱        實際：evals.json；比對 assertions.md 與 write-eval-metadata.py

用法：
    python3 scripts/check-consistency.py
"""
import ast
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 會寫到計數的手寫文件與生成器（自動生成的 examples-index.md 也列入，抓「改了生成器卻沒重跑」）
SCAN = ["SKILL.md", "README.md", "CLAUDE.md", "references/*.md", "references/script-types/*.md",
        "references/xshelp/DIGEST.md", "references/xshelp/INDEX.md", "scripts/build-examples-index.py"]
PATTERNS = {
    "anti-patterns 條數": r"(\d+) 條(?= ?❌| wrong| ?踩雷| ?常見錯誤| ?常見踩雷)",
    "DIGEST 條數": r"(\d+) 條(?=\*\*|「?限制|精讀)",
    "xshelp 分類數": r"(\d+) 分類 / \d+ 項",
    "xshelp 項目數": r"\d+ 分類 / (\d+) 項|^總計 (\d+) 項",
    # 「Preset 64 支自動交易腳本」是單一類型的支數，不算總數
    "Preset 支數": r"(\d+) [支個] ?`?\.xs|Preset (\d+) 支(?!自動交易|指標|警示|選股|函數)",
    "eval 數": r"(\d+) 個 eval",
}


def read(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def actual_counts():
    meta = json.loads(read("references/xshelp/.meta.json"))
    preset = 0
    for path in glob.glob(os.path.join(ROOT, "references", "preset", "*.md")):
        with io.open(path, encoding="utf-8") as f:
            m = re.search(r"（(\d+) 支）", f.readline())
            preset += int(m.group(1)) if m else 0
    return {
        "anti-patterns 條數": len(re.findall(r"^## \d+\.", read("references/anti-patterns.md"), re.M)),
        "DIGEST 條數": len(re.findall(r"^- ", read("references/xshelp/DIGEST.md"), re.M)),
        "xshelp 分類數": meta["categories"],
        "xshelp 項目數": meta["total"],
        "Preset 支數": preset,
        "eval 數": len(json.loads(read("evals/evals.json"))["evals"]),
    }


def eval_name_problems():
    names = [e["name"] for e in json.loads(read("evals/evals.json"))["evals"]]
    problems = []
    md = re.findall(r"^## eval-(\d+): ([\w-]+)", read("evals/assertions.md"), re.M)
    if [n for _, n in md] != names or [int(i) for i, _ in md] != list(range(len(names))):
        problems.append(f"evals/assertions.md 的 eval 編號/名稱 {md} 與 evals.json {names} 不一致")
    tree = ast.parse(read("scripts/write-eval-metadata.py"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            var = node.targets[0].id
            keys = [k.value for k in node.value.keys]
            if var in ("ASSERTIONS", "PROMPTS") and keys != names:
                problems.append(f"scripts/write-eval-metadata.py 的 {var} 鍵 {keys} 與 evals.json 不一致")
    return problems


def main():
    actual = actual_counts()
    problems = []
    files = sorted({p for pat in SCAN for p in glob.glob(os.path.join(ROOT, pat))})
    for path in files:
        rel = os.path.relpath(path, ROOT)
        with io.open(path, encoding="utf-8") as f:
            for no, line in enumerate(f, 1):
                for label, pat in PATTERNS.items():
                    for m in re.finditer(pat, line):
                        found = int(next(g for g in m.groups() if g))
                        if found != actual[label]:
                            problems.append(f"{rel}:{no}: {label} 寫 {found}，實際 {actual[label]}")
    problems += eval_name_problems()
    print("實際計數：" + "、".join(f"{k} {v}" for k, v in actual.items()))
    for p in problems:
        print("  ✗ " + p)
    print("一致" if not problems else f"共 {len(problems)} 處不一致")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
