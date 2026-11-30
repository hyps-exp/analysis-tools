#!/usr/bin/env python3
"""
指定ディレクトリ内に指定名のファイルがあれば、
「<名前>_ver<n+1><拡張子>」としてコピーする。
n は、すでに存在する「<名前>_ver<数字><拡張子>」の個数。

使い方:
    python copy_with_ver.py <ディレクトリ> <ファイル名>
例:
    python copy_with_ver.py ./data report.txt
    -> report_ver1.txt (2回目は report_ver2.txt ...)
"""

import argparse
import re
import shutil
import sys
from pathlib import Path


def copy_with_version(directory: Path, filename: str) -> Path | None:
    src = directory / filename
    if not src.is_file():
        print(f"ファイルが見つかりません: {src}", file=sys.stderr)
        return None

    stem, suffix = src.stem, src.suffix

    # "<stem>_ver<数字><suffix>" に一致する既存ファイルを数える
    pattern = re.compile(rf"^{re.escape(stem)}_ver\d+{re.escape(suffix)}$")
    n = sum(1 for p in directory.iterdir() if p.is_file() and pattern.match(p.name))

    # n+1 を基本とし、欠番などで衝突する場合は空くまで進める
    ver = n + 1
    dst = directory / f"{stem}_ver{ver}{suffix}"
    while dst.exists():
        ver += 1
        dst = directory / f"{stem}_ver{ver}{suffix}"

    shutil.copy2(src, dst)  # 更新日時などのメタデータも保持してコピー
    print(f"コピーしました: {src.name} -> {dst.name}")
    return dst


def main() -> None:
    parser = argparse.ArgumentParser(description="ファイルを _ver<n> 付きでコピーする")
    parser.add_argument("directory", type=Path, help="対象ディレクトリ")
    parser.add_argument("filename", help="コピー元のファイル名")
    args = parser.parse_args()

    if not args.directory.is_dir():
        sys.exit(f"ディレクトリが存在しません: {args.directory}")

    if copy_with_version(args.directory, args.filename) is None:
        sys.exit(1)


if __name__ == "__main__":
    main()
