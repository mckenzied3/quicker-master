#!/usr/bin/env python3
"""建好空仓库后，一条命令把这套技能推上去。

前提：你已经在 GitHub / Gitee 上建好了**空仓库**（不要勾选初始化 README），
      并且本机有推送权限（SSH key 已注册，或 HTTPS 已存凭据）。

用法：
  python3 scripts/publish.py --dry-run --remote git@github.com:you/quicker-master.git
  python3 scripts/publish.py --remote git@github.com:you/quicker-master.git --email you@example.com
  python3 scripts/publish.py --remote https://gitee.com/you/quicker-master.git --skip-check

它会先跑本地 CI（编译 + 示例校验 + 语料回归），通过后才 add remote 并 push。
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def run(cmd: list[str], dry: bool, capture: bool = False) -> subprocess.CompletedProcess | None:
    print("  $ " + " ".join(cmd))
    if dry:
        return None
    return subprocess.run(cmd, cwd=REPO, text=True, capture_output=capture)


def local_ci(py: str) -> bool:
    steps = [
        [py, "-m", "compileall", "-q", "scripts"],
        [py, "scripts/validate.py", "--v1", "--examples"],
        [py, "scripts/validate.py", "--examples"],
        [py, "scripts/check_corpus.py", "--quiet"],
    ]
    for cmd in steps:
        proc = subprocess.run(cmd, cwd=REPO, text=True, capture_output=True)
        mark = "✓" if proc.returncode == 0 else "✗"
        first = (proc.stdout or proc.stderr or "").strip().splitlines()
        print(f"  {mark} {' '.join(cmd[1:])}：{first[0] if first else ''}")
        if proc.returncode != 0:
            return False
    return True


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--remote", required=True, help="空仓库地址（ssh 或 https）")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--email", help="顺便把本仓库的提交邮箱改掉（推送前生效）")
    ap.add_argument("--name", help="顺便改提交作者名")
    ap.add_argument("--skip-check", action="store_true")
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.isdir(os.path.join(REPO, ".git")):
        print("当前目录不是 git 仓库。先 `git init -b main && git add -A && git commit`。")
        return 2

    dirty = run(["git", "status", "--porcelain"], dry=False, capture=True).stdout.strip()
    if dirty and not args.allow_dirty:
        print("工作区有未提交改动，先 commit 或加 --allow-dirty：")
        print(dirty[:500])
        return 2

    if not args.skip_check:
        print("本地 CI：")
        if not local_ci(sys.executable):
            print("自检没过，先修再推。")
            return 1

    if args.name:
        run(["git", "config", "user.name", args.name], args.dry_run)
    if args.email:
        run(["git", "config", "user.email", args.email], args.dry_run)
        run(["git", "commit", "--amend", "--no-edit", "--reset-author"], args.dry_run)

    existing = run(["git", "remote"], dry=False, capture=True).stdout.split()
    if "origin" in existing:
        run(["git", "remote", "set-url", "origin", args.remote], args.dry_run)
    else:
        run(["git", "remote", "add", "origin", args.remote], args.dry_run)

    run(["git", "push", "-u", "origin", args.branch], args.dry_run)

    if args.dry_run:
        print("\n（--dry-run：以上命令均未执行）")
        return 0
    print("\n推送完成。建议随后：")
    print("  1) 仓库设置里确认默认分支 = " + args.branch)
    print("  2) 看一眼 Actions 是否 9 个矩阵任务全绿")
    print("  3) README 补上 CI 徽章：" +
          f"![](https://github.com/<owner>/<repo>/actions/workflows/ci.yml/badge.svg)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
