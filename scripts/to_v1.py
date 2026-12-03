#!/usr/bin/env python3
"""把 2.x ActionItem2 动作转成 1.x（1.45.x 线）可用的产物。

用法:
  python3 to_v1.py 动作.v2.json                      # 输出 动作.v1.json（整动作文件，可直接 导入动作）
  python3 to_v1.py 动作.v2.json --mode qka           # 输出 动作.qka（只含 Variables/Steps/SubPrograms）
  python3 to_v1.py 动作.v2.json --mode steps         # 输出 动作.steps.json（只含 Steps，给剪贴板工具用）
  python3 to_v1.py 动作.v2.json -o 目标文件

转换规则（1.x 方言）:
  - 布尔值 "true"/"false" → "1"/"0"
  - Variables 补齐 1.x 全字段（Desc/DefaultValue/SaveState/IsInput/.../Group）
  - 2.x 独有参数（如 sys:notify 的 placement/title）会被丢掉并写进转换报告
  - 未知模块（1.x 目录里没有、但真实动作里出现过）保留原样并提示
  - 整动作文件外层：Row/Col/ActionType(24)/Title/Description/Icon/Data(字符串)/Id/时间戳

转换完请务必再跑：
  python3 validate.py --v1 输出文件
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CATALOG_V1 = os.path.join(ROOT, "data", "catalog-v1.json")
KNOWN_V1 = os.path.join(ROOT, "data", "v1-known-keys.json")

BOOL_FIELDS = {"true": "1", "false": "0"}


def load_v1() -> tuple[dict, dict]:
    with open(CATALOG_V1, encoding="utf-8-sig") as fh:
        cat = json.load(fh)
    try:
        with open(KNOWN_V1, encoding="utf-8-sig") as fh:
            known = json.load(fh)
    except FileNotFoundError:
        known = {}
    return {m["key"]: m for m in cat.get("modules", [])}, known


def var_v1(var: dict) -> dict:
    out = {
        "Key": var.get("Key", ""),
        "Type": var.get("Type", 0),
        "Desc": var.get("Desc") or var.get("Remark") or "",
        "DefaultValue": "" if var.get("DefaultValue") is None else str(var.get("DefaultValue")),
        "SaveState": bool(var.get("SaveState", False)),
        "IsInput": bool(var.get("IsInput", False)),
        "IsOutput": bool(var.get("IsOutput", False)),
        "ParamName": var.get("ParamName") or None,
        "InputParamInfo": None,
        "OutputParamInfo": None,
        "TableDef": None,
        "CustomType": None,
        "Group": var.get("Group") or None,
    }
    return out


def convert_step(step: dict, modules: dict, known: dict, report: list[str], path: str) -> dict:
    key = step.get("StepRunnerKey")
    mod = modules.get(key)
    if mod is None:
        verified = known.get("verified_in_real_actions", {})
        if key in verified:
            report.append(f"{path}: 模块 {key} 未收录在 1.x 目录，参数原样保留（该模块在真实 1.x 动作中出现过）")
        else:
            report.append(f"{path}: !! 模块 {key} 不在 1.x 目录，也不在真实动作记录里，可能在 1.45.5 上不存在，请确认")

    params_v1 = {p["key"]: p for p in (mod or {}).get("inputs") or []}
    new_inputs: dict = {}
    for pkey, entry in (step.get("InputParams") or {}).items():
        if mod is not None and params_v1 and pkey not in params_v1:
            report.append(f"{path}: 丢弃 2.x 独有参数 {key}.{pkey}")
            continue
        if not isinstance(entry, dict):
            report.append(f"{path}: 参数 {key}.{pkey} 不是对象，跳过")
            continue
        value = entry.get("Value")
        var = entry.get("VarKey")
        if isinstance(value, str):
            ptype = (params_v1.get(pkey) or {}).get("type")
            if ptype == "Boolean" and value in BOOL_FIELDS:
                value = BOOL_FIELDS[value]
        new_inputs[pkey] = {"VarKey": var if isinstance(var, str) and var else None,
                            "Value": value if isinstance(value, str) else None}

    new_outputs = {}
    for okey, target in (step.get("OutputParams") or {}).items():
        new_outputs[okey] = target if isinstance(target, str) and target else None

    out = {
        "StepRunnerKey": key,
        "InputParams": new_inputs,
        "OutputParams": new_outputs,
        "IfSteps": [convert_step(s, modules, known, report, f"{path}.IfSteps[{i}]")
                    for i, s in enumerate(step.get("IfSteps") or [])] or None,
        "ElseSteps": [convert_step(s, modules, known, report, f"{path}.ElseSteps[{i}]")
                      for i, s in enumerate(step.get("ElseSteps") or [])] or None,
        "Note": step.get("Note") or "",
        "Disabled": bool(step.get("Disabled", False)),
        "Collapsed": bool(step.get("Collapsed", False)),
        "DelayMs": int(step.get("DelayMs") or 0),
    }
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("source")
    ap.add_argument("--mode", choices=["action", "qka", "steps"], default="action")
    ap.add_argument("-o", "--output")
    ap.add_argument("--id", default=None, help="整动作文件的 Id（默认沿用源 Id 或新生成）")
    ap.add_argument("--menu", default="", help="右键菜单文本（ContextMenuData），如 '[fa:Light_Cog]设置|settings'")
    args = ap.parse_args(argv)

    with open(args.source, encoding="utf-8-sig") as fh:
        src = json.load(fh)

    payload = src.get("OperationPayload") if isinstance(src, dict) else None
    if not isinstance(payload, dict):
        print("输入不是 2.x ActionItem2（缺少 OperationPayload）。1.x 产物请直接用 validate.py --v1 检查。")
        return 2

    modules, known = load_v1()
    report: list[str] = []

    steps = [convert_step(s, modules, known, report, f"Steps[{i}]") for i, s in enumerate(payload.get("Steps") or [])]
    variables = [var_v1(v) for v in payload.get("Variables") or []]
    def_v1 = {
        "LimitSingleInstance": bool(payload.get("LimitSingleInstance", True)),
        "Steps": steps,
        "Variables": variables,
        "SubPrograms": payload.get("SubPrograms") or [],
    }

    base = os.path.splitext(args.source)[0]
    if args.mode == "steps":
        doc = steps
        out_path = args.output or base + ".steps.json"
    elif args.mode == "qka":
        doc = def_v1
        out_path = args.output or base + ".qka"
    else:
        pres = src.get("Presentation") or {}
        aid = args.id or src.get("Id") or str(uuid.uuid4())
        from v1schema import ACTION
        doc = ACTION(
            pres.get("Title") or os.path.basename(base),
            pres.get("Description") or "",
            pres.get("Icon") or "fa:Light_Bolt:#6aaded",
            [], [],
            action_id=aid,
            limit_single_instance=bool(payload.get("LimitSingleInstance", True)),
            summary=payload.get("SummaryExpression") or "$$",
            menu=args.menu or "",
        )
        doc["Data"] = json.dumps(def_v1, ensure_ascii=False)
        out_path = args.output or base + ".v1.json"

    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"已写出 {out_path}（mode={args.mode}）")
    if report:
        print("转换报告：")
        for line in report:
            print("  " + line)
    print(f"下一步：python3 {os.path.join(HERE, 'validate.py')} --v1 {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
