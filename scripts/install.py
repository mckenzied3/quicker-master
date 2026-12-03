#!/usr/bin/env python3
"""把 quicker-master 技能安装到本机任意 Agent 的技能目录。

用法：
  python3 scripts/install.py --list                 # 看支持的目标
  python3 scripts/install.py --target dsh           # 装到 ~/.dsh/skills/quicker-master
  python3 scripts/install.py --target claude        # 装到 ~/.claude/skills/quicker-master
  python3 scripts/install.py --target cursor        # 装到 ~/.cursor/skills/quicker-master
  python3 scripts/install.py --target agents        # 装到 <cwd>/.agents/skills/quicker-master（项目内）
  python3 scripts/install.py --dir /path/to/skills  # 任意目录（该目录下建 quicker-master/）
  python3 scripts/install.py --target all --force   # 已存在则覆盖

安装后会跑一遍自检（examples/v1 + examples/v2 + 真实动作语料），失败会明确报错。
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
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
NAME = "quicker-master"
SKIP = {"__pycache__", ".git", "dist", ".DS_Store"}

TARGETS = {
    "dsh": ("~/.dsh/skills", "DSH / DeepSeek Harness"),
    "claude": ("~/.claude/skills", "Claude Code"),
    "cursor": ("~/.cursor/skills", "Cursor"),
    "codex": ("~/.codex/skills", "Codex CLI"),
    "agents": (".agents/skills", "项目内通用 Agent Skills 根目录（相对当前目录）"),
}


def version() -> str:
    path = os.path.join(SRC, "VERSION")
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except FileNotFoundError:
        return "unknown"


def resolve_target(target: str) -> str:
    root, _desc = TARGETS[target]
    root = os.path.expanduser(root)
    if not os.path.isabs(root):
        root = os.path.join(os.getcwd(), root)
    return os.path.join(root, NAME)


def copy_tree(dest: str, force: bool) -> None:
    if os.path.exists(dest):
        if not force:
            raise SystemExit(f"目标已存在：{dest}\n要覆盖请加 --force（会先备份成 .bak-时间戳）")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup = f"{dest}.bak-{stamp}"
        n = 0
        while os.path.exists(backup):
            n += 1
            backup = f"{dest}.bak-{stamp}-{n}"
        shutil.move(dest, backup)
        print(f"  旧版本已备份到 {backup}")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copytree(SRC, dest, ignore=shutil.ignore_patterns(*SKIP))
    print(f"  已复制 {SRC} → {dest}")


def self_check(dest: str) -> bool:
    py = sys.executable or "python3"
    checks = [
        [py, os.path.join(dest, "scripts", "validate.py"), "--v1", "--examples"],
        [py, os.path.join(dest, "scripts", "validate.py"), "--examples"],
        [py, os.path.join(dest, "scripts", "check_corpus.py"), "--quiet"],
        [py, os.path.join(dest, "scripts", "check_script_action.py"), "--examples"],
    ]
    labels = [
        "examples/v1（7 个动作）",
        "examples/v2（3 个动作）",
        "真实动作语料回归",
        "脚本动作静态检查",
    ]
    ok = True
    for label, cmd in zip(labels, checks):
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        except Exception as exc:  # noqa: BLE001
            print(f"  ✗ {label}：无法运行（{exc}）")
            return False
        out = proc.stdout or ""
        lines = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
        passed = sum(1 for ln in lines if ln.startswith("✓"))
        failed = sum(1 for ln in lines if ln.startswith("✗"))
        corpus = next((ln for ln in lines if ln.startswith("通过：")), None)
        if corpus:
            summary = corpus.replace("　", " ")
        elif passed or failed:
            summary = f"{passed} 通过 / {failed} 失败"
        else:
            summary = (proc.stderr or "").strip().splitlines()[:1] or ["无输出"]
            summary = summary[0] if isinstance(summary, list) else summary
        mark = "✓" if proc.returncode == 0 else "✗"
        print(f"  {mark} {label}：{summary}")
        if proc.returncode != 0 and out:
            for ln in lines:
                if ln.startswith("ERROR") or "error" in ln.lower():
                    print(f"      {ln[:160]}")
        ok = ok and proc.returncode == 0
    return ok


def usage_hint(dest: str) -> str:
    return f"""\
安装完成。下一步：

  1) 让 Agent 加载技能（各运行时不一样）：
     - DSH：技能目录已扫描，直接 `skill quicker-master` 或说“写个 Quicker 动作”
     - Claude Code / Cursor：`/{NAME}` 或直接描述任务，技能会按 description 自动命中
     - 其它支持 Agent Skills 的运行时：把 {dest} 放进它的 skills 根目录即可

  2) 手工跑一次（不依赖任何 Agent）：
     python3 {os.path.join(dest, "scripts", "qk.py")} show sys:notify --v1
     python3 {os.path.join(dest, "scripts", "validate.py")} --v1 你的动作.v1.json

  3) 想升级：重跑 install.py --force（旧目录会被备份）"""


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--target", choices=sorted(TARGETS), help="预置安装位置")
    ap.add_argument("--dir", help="自定义 skills 根目录（会创建 quicker-master/）")
    ap.add_argument("--force", action="store_true", help="目标存在时备份并覆盖")
    ap.add_argument("--no-check", action="store_true", help="跳过安装后自检")
    ap.add_argument("--list", action="store_true", help="列出预置目标")
    args = ap.parse_args(argv)

    if args.list or (not args.target and not args.dir):
        print(f"{NAME} v{version()}  可安装到：\n")
        for key, (root, desc) in TARGETS.items():
            print(f"  --target {key:8s} {os.path.expanduser(root):32s} {desc}")
        print(f"  --dir <任意目录>   在该目录下创建 {NAME}/")
        return 0

    dest = resolve_target(args.target) if args.target else os.path.join(
        os.path.abspath(os.path.expanduser(args.dir)), NAME)

    if os.path.realpath(dest) == os.path.realpath(SRC):
        print(f"{dest} 就是当前技能目录，无需自我覆盖。要升级请改完源码后重新打包/安装。")
        return 0

    print(f"安装 {NAME} v{version()} → {dest}")
    copy_tree(dest, args.force)

    if args.no_check:
        print("  已跳过自检（--no-check）")
    elif not self_check(dest):
        print("\n自检未通过——别急着用，把上面的输出发回来。")
        return 1

    print("\n" + usage_hint(dest))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
