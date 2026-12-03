#!/usr/bin/env python3
"""静态检查 Quicker 2.x 脚本动作（JSON + 同名 .cs）。

用法:
  py scripts/check_script_action.py 动作.json
  py scripts/check_script_action.py --examples
  py scripts/check_script_action.py --strict 动作.json
  py scripts/check_script_action.py 目录

检查项:
  - JSON 语法、Title/Icon/Variables 基本完整性
  - 同名 .cs 是否存在
  - 顶层 Exec(IStepContext) 签名
  - namespace / class（class 默认 warn，--strict 报 error）
  - GetVarValue / SetVarValue 引用的变量是否已声明或属于自动变量
  - 声明了 Menus 但代码没读 menuKey（warn）
退出码: 0 通过（可能有 warning）；1 有 error；2 文件/参数问题。
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

AUTO_VARS = {"text", "rtn", "errMessage", "menuKey", "silent", "quicker_in_param", "_context"}
VAR_TYPES = {0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 97, 98, 99, 100, 101}
EXEC_RE = re.compile(
    r"public\s+static\s+(?:async\s+)?"
    r"(?:Task\s*<[^>]+>|string|void|int|bool|object|double|long)\s+"
    r"Exec\s*\(\s*(?:Quicker\.Public\.)?IStepContext\s+\w+"
)
VAR_REF_RE = re.compile(r'(?:GetVarValue|SetVarValue)\s*\(\s*"([^"]+)"')
NAMESPACE_RE = re.compile(r"^\s*namespace\s+[A-Za-z_]", re.MULTILINE)
CLASS_RE = re.compile(
    r"^\s*(?:public\s+|internal\s+|private\s+|protected\s+)?"
    r"(?:static\s+|abstract\s+|sealed\s+|partial\s+)*class\s+[A-Za-z_]",
    re.MULTILINE,
)
MENU_READ_RE = re.compile(r'GetVarValue\s*\(\s*"menuKey"\s*\)')


def check_file(path: str, strict: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    try:
        with open(path, encoding="utf-8-sig") as fh:
            obj = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        return [f"JSON 读取失败：{exc}"], []

    if not isinstance(obj, dict):
        return ["根节点必须是对象"], []

    if not isinstance(obj.get("Title"), str) or not obj.get("Title", "").strip():
        errors.append("Title 为空")
    if not isinstance(obj.get("Icon"), str) or not obj.get("Icon", "").strip():
        warnings.append("Icon 为空")
    if "ActionId" not in obj:
        warnings.append("缺少 ActionId（构建器可自动生成，但建议显式保留空字符串）")

    variables = obj.get("Variables")
    keys: set[str] = set()
    if not isinstance(variables, list):
        errors.append("Variables 必须是数组")
        variables = []
    seen: set[str] = set()
    for i, v in enumerate(variables):
        if not isinstance(v, dict):
            errors.append(f"Variables[{i}] 必须是对象")
            continue
        key = v.get("Key")
        if not isinstance(key, str) or not key.strip():
            errors.append(f"Variables[{i}].Key 为空")
            continue
        if key in seen:
            errors.append(f"变量重名：{key}")
        seen.add(key)
        keys.add(key)
        t = v.get("Type")
        if t not in VAR_TYPES:
            warnings.append(f"变量 {key} 的 Type={t!r} 不在常见类型里")

    cs_path = os.path.splitext(path)[0] + ".cs"
    if not os.path.isfile(cs_path):
        errors.append(f"缺少同名 .cs：{os.path.basename(cs_path)}")
        return errors, warnings

    try:
        with open(cs_path, encoding="utf-8-sig") as fh:
            code = fh.read()
    except Exception as exc:  # noqa: BLE001
        return errors + [f".cs 读取失败：{exc}"], warnings

    if NAMESPACE_RE.search(code):
        errors.append("包含 namespace 定义（脚本动作入口应保持顶层）")
    if CLASS_RE.search(code):
        msg = "包含 class 定义（能用顶层代码就不要加；复杂 UI 辅助类请确认确实需要）"
        (errors if strict else warnings).append(msg)
    if not EXEC_RE.search(code):
        errors.append("未找到 public static Exec(IStepContext context) 签名")

    refs = set(VAR_REF_RE.findall(code))
    undeclared = sorted(refs - keys - AUTO_VARS)
    if undeclared:
        msg = "引用了未在 Variables 声明的变量：" + ", ".join(undeclared)
        (errors if strict else warnings).append(msg)

    if obj.get("Menus") and not MENU_READ_RE.search(code):
        warnings.append("声明了 Menus，但代码没有读取 menuKey")

    if obj.get("References") is not None and not isinstance(obj.get("References"), list):
        errors.append("References 必须是数组")

    return errors, warnings


def iter_example_files() -> list[str]:
    files: list[str] = []
    for base in (os.path.join(ROOT, "examples"), os.path.join(ROOT, "tests", "actions")):
        for path in glob.glob(os.path.join(base, "**", "*.json"), recursive=True):
            if os.path.isfile(os.path.splitext(path)[0] + ".cs"):
                files.append(path)
    return sorted(set(files))


def collect_paths(args: list[str]) -> list[str]:
    files: list[str] = []
    for item in args:
        if os.path.isdir(item):
            for path in glob.glob(os.path.join(item, "**", "*.json"), recursive=True):
                if os.path.isfile(os.path.splitext(path)[0] + ".cs"):
                    files.append(path)
        else:
            files.append(item)
    return sorted(set(files))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="检查 Quicker 2.x 脚本动作 JSON + 同名 .cs")
    ap.add_argument("paths", nargs="*", help="JSON 文件或目录")
    ap.add_argument("--examples", action="store_true", help="检查 examples/ 与 tests/actions/ 下的脚本动作")
    ap.add_argument("--strict", action="store_true", help="把 warning（class、未声明变量）也当 error")
    args = ap.parse_args(argv)

    files = iter_example_files() if args.examples else collect_paths(args.paths)
    if not files:
        print("没有找到脚本动作（需要同名 .json + .cs）。")
        return 2

    total_err = 0
    for path in files:
        errors, warnings = check_file(path, args.strict)
        rel = os.path.relpath(path, ROOT)
        if errors:
            print(f"✗ {rel}: {len(errors)} error / {len(warnings)} warning")
            for e in errors:
                print(f"  ERROR  {e}")
        else:
            print(f"✓ {rel}: 通过" + (f"（{len(warnings)} warning）" if warnings else ""))
        for w in warnings:
            print(f"  WARN   {w}")
        total_err += len(errors)

    print(f"\n脚本动作：{len(files)} 个文件 | error {total_err}")
    return 0 if total_err == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
