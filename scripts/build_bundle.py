#!/usr/bin/env python3
"""把技能打包成可分发 zip（解压即得 quicker-master/ 目录）。

  python3 scripts/build_bundle.py            # 输出 dist/quicker-master-v<VERSION>.zip
  python3 scripts/build_bundle.py --sign     # 同时写 SHA256SUMS

zip 里固定是 quicker-master/... 前缀，所以接收方 `unzip` 到任意 skills 根目录即可。
排除：__pycache__、dist、.git、.DS_Store、*.bak*。
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import argparse
import hashlib
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
NAME = "quicker-master"
SKIP_DIRS = {"__pycache__", ".git", "dist", "node_modules"}
SKIP_FILES = {".DS_Store"}


def version() -> str:
    with open(os.path.join(SRC, "VERSION"), encoding="utf-8") as fh:
        return fh.read().strip()


def iter_files():
    for root, dirs, files in os.walk(SRC):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            if fn in SKIP_FILES or ".bak" in fn:
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, SRC)
            yield full, rel


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sign", action="store_true", help="同时输出 SHA256SUMS")
    ap.add_argument("-o", "--output", help="输出 zip 路径")
    args = ap.parse_args(argv)

    ver = version()
    dist = os.path.join(SRC, "dist")
    os.makedirs(dist, exist_ok=True)
    out = args.output or os.path.join(dist, f"{NAME}-v{ver}.zip")

    files = list(iter_files())
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for full, rel in files:
            info = zipfile.ZipInfo(f"{NAME}/{rel.replace(os.sep, '/')}")
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o644 & 0xFFFF) << 16
            with open(full, "rb") as fh:
                zf.writestr(info, fh.read())

    size = os.path.getsize(out)
    digest = hashlib.sha256(open(out, "rb").read()).hexdigest()
    print(f"已打包 {len(files)} 个文件 → {out}")
    print(f"大小 {size / 1024:.1f} KB  sha256 {digest}")

    if args.sign:
        sums = os.path.join(dist, "SHA256SUMS")
        with open(sums, "w", encoding="utf-8") as fh:
            fh.write(f"{digest}  {os.path.basename(out)}\n")
        print(f"校验和 → {sums}")

    print(f"\n分发：把 {os.path.basename(out)} 发给对方，`unzip` 到 skills 根目录，")
    print("      或 `python3 quicker-master/scripts/install.py --dir <skills根目录>`。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
