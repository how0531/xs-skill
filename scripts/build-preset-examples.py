# -*- coding: utf-8 -*-
"""
把官方 XScript_Preset（https://github.com/sysjust-xq/XScript_Preset）的 .xs 原始碼
依腳本類型彙整成 references/preset/<類型>.md，供 Claude 用 grep 找官方寫法。

用法：
    git clone --depth 1 https://github.com/sysjust-xq/XScript_Preset /tmp/XScript_Preset
    python3 scripts/build-preset-examples.py /tmp/XScript_Preset

產出檔為自動生成，禁止手改；官方更新後重 clone 再重跑即可。
每支腳本一個 `## <類型>/<子目錄>/<檔名>.xs` 標題，方便 `grep -n "^## .*MACD" references/preset/`。
"""
import subprocess
import sys
from pathlib import Path

CATEGORIES = ['函數', '指標', '自動交易', '警示', '選股']
OUT_DIR = Path('references/preset')


def git_info(repo: Path) -> tuple[str, str, str]:
    """回傳 (短 hash, 日期, 提交訊息)；不是 git checkout 時回傳 unknown。"""
    try:
        out = subprocess.run(
            ['git', '-C', str(repo), 'log', '-1', '--format=%h|%ad|%s', '--date=short'],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        commit, date, subject = out.split('|', 2)
        return commit, date, subject
    except (subprocess.CalledProcessError, FileNotFoundError, ValueError) as exc:
        print(f'警告：讀不到 git 版本資訊（{exc}），標頭將寫 unknown', file=sys.stderr)
        return 'unknown', 'unknown', 'unknown'


def build(repo: Path) -> None:
    missing = [c for c in CATEGORIES if not (repo / c).is_dir()]
    if missing:
        sys.exit(f'錯誤：{repo} 不是 XScript_Preset checkout，缺少目錄：{"、".join(missing)}')

    commit, date, subject = git_info(repo)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total = 0

    for cat in CATEGORIES:
        files = sorted((repo / cat).rglob('*.xs'), key=lambda p: p.relative_to(repo).as_posix())
        lines = [
            f'# 官方 XScript_Preset 系統腳本：{cat}（{len(files)} 支）',
            '',
            '> **自動生成，禁止手改**：由 `scripts/build-preset-examples.py` 產生。',
            f'> 來源：<https://github.com/sysjust-xq/XScript_Preset> commit `{commit}`（{date}，{subject}）。',
            '> 用法：先 `grep -n "^## .*關鍵字" references/preset/` 定位，再 Read 該段行號區間；**禁止整檔 Read**。',
            '> 這些是官方原始碼，風格（大小寫、無 `_` 前綴、`value1` 暫存）不代表本 skill 的命名規範，'
            '只拿來參考函數用法、欄位名稱與演算法。',
            '',
        ]
        for f in files:
            rel = f.relative_to(repo).as_posix()
            code = f.read_text(encoding='utf-8-sig').replace('\r\n', '\n').rstrip()
            if '```' in code:
                sys.exit(f'錯誤：{rel} 含 ``` 會破壞 Markdown 區塊，請改生成器處理')
            lines += [f'## {rel}', '', '```xs', code, '```', '']
        out = OUT_DIR / f'{cat}.md'
        out.write_text('\n'.join(lines), encoding='utf-8')
        print(f'Wrote {out} ({len(files)} 支, {out.stat().st_size // 1024} KB)')
        total += len(files)

    print(f'合計 {total} 支 .xs（Preset {commit}）')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('用法：python3 scripts/build-preset-examples.py <XScript_Preset checkout 路徑>')
    build(Path(sys.argv[1]))
