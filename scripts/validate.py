#!/usr/bin/env python3
"""Quicker 动作 JSON 校验器（1.x / 2.x 双版本）。

  python3 validate.py 文件.json ...            # 2.x：ActionItem2
  python3 validate.py --v1 文件.json ...        # 1.x：整动作文件（ActionType/Data）或裸定义（qka）
  python3 validate.py --examples               # 校验 examples/v2
  python3 validate.py --v1 --examples          # 校验 examples/v1
  python3 validate.py --v1 --strict 文件.json   # 未声明变量也算 error
  python3 validate.py --v1 --all-warnings 文件  # 逐条列出所有 warning（默认按类合并）

2.x 对照 data/catalog.json（176 模块官方目录）；
1.x 对照 data/catalog-v1.json（126 模块 DocLite 镜像 + 真实动作补全）+ data/v1-known-keys.json
（105 个真实 1.x 动作里出现过的 key，参数未收录时降级为 warn）。

退出码: 0 通过（可能有 warning）；1 有 error；2 文件/参数问题。
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import glob
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CATALOG_V2 = os.path.join(ROOT, "data", "catalog.json")
CATALOG_V1 = os.path.join(ROOT, "data", "catalog-v1.json")
KNOWN_V1 = os.path.join(ROOT, "data", "v1-known-keys.json")
OBSERVED_V1 = os.path.join(ROOT, "data", "v1-observed.json")

BUILTIN_VARS = {"quicker_in_param", "_context"}
VAR_REF_RE = re.compile(r"\{([A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff]*)\}")
NAME_RE = re.compile(r"^[A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff]*$")
GUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
BRANCH_STEP_TYPES = {"If", "Loop"}
BOOL_V2 = {"true", "false", "1", "0"}
BOOL_V1 = {"1", "0"}
V1_EXTRA_OUTPUTS = {"errMessage"}
# 每个步骤都有“失败后停止”，不少 1.x 模块的文档表里没列它
UNIVERSAL_INPUTS = {"stopIfFail"}
V1_ACTION_TYPE_XACTION = 24

VAR_TYPES = {
    0: "Text", 1: "Number", 2: "Boolean", 3: "Image", 4: "List", 6: "DateTime",
    7: "Keyboard", 8: "Mouse", 9: "Enum", 10: "Dict", 11: "Form", 12: "Integer",
    13: "Table", 14: "FormForDict", 97: "Specified", 98: "Object", 99: "Any",
    100: "NA", 101: "CreateVar",
}


def _load(path: str) -> dict:
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def load_catalog(v1: bool) -> dict:
    return _load(CATALOG_V1 if v1 else CATALOG_V2)


def load_observed_v1() -> dict:
    try:
        return _load(OBSERVED_V1)
    except FileNotFoundError:
        return {}


def load_known_v1() -> dict:
    try:
        return _load(KNOWN_V1)
    except FileNotFoundError:
        return {}


def extract_template_var_refs(value: str) -> list[str]:
    if not isinstance(value, str):
        return []
    if not (value.startswith("$=") or value.startswith("$$")):
        return []
    return [m.group(1) for m in VAR_REF_RE.finditer(value[2:])]


def _iso_ok(text: str) -> bool:
    if not isinstance(text, str) or not text.strip():
        return False
    t = text.strip().replace("Z", "+00:00")
    # Python < 3.11 only accepts 3/6 fractional digits; normalize to 6 so
    # real exports like 2026-12-03T19:32:29.9902530+08:00 also validate.
    t = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], t)
    try:
        datetime.fromisoformat(t)
        return True
    except ValueError:
        return False


def validate(action: object, catalog: dict, v1: bool, strict: bool = False) -> tuple[list[str], list[str], dict]:
    """返回 (errors, warnings, info)。info 里放识别出的结构信息。"""
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {"edition": "1.x" if v1 else "2.x"}

    def fail(msg: str) -> None:
        errors.append(msg)

    def warn(msg: str) -> None:
        warnings.append(msg)

    if isinstance(action, list):
        info["shape"] = "1.x 动作列表（非组合动作定义）"
        warn("根节点是数组：这是动作列表（如子程序集合/文件夹内容），已跳过组合动作深度校验。")
        return errors, warnings, info
    if not isinstance(action, dict):
        return ["根节点必须为 JSON 对象。"], warnings, info

    known = load_known_v1() if v1 else {}
    verified = known.get("verified_in_real_actions", {})
    observed = (load_observed_v1().get("inputs") or {}) if v1 else {}

    # ---------- 解包：1.x 整动作文件 / 裸定义 / 2.x ActionItem2 ----------
    if v1:
        if "ActionType" in action or "Data" in action:
            info["shape"] = "1.x 整动作文件"
            for field in ("Id", "Title", "ActionType", "Data", "CreateTimeUtc", "LastEditTimeUtc"):
                if field not in action:
                    fail(f"1.x 动作文件缺少字段 {field}")
            at = action.get("ActionType")
            if at is not None and at != V1_ACTION_TYPE_XACTION:
                fail(f'ActionType 必须是 {V1_ACTION_TYPE_XACTION}（组合动作），当前 {at!r}')
            if "Id" in action and not GUID_RE.match(str(action["Id"])):
                fail(f"Id 必须是 GUID 字符串，当前 {action['Id']!r}")
            for field in ("CreateTimeUtc", "LastEditTimeUtc"):
                if field in action and not _iso_ok(action[field]):
                    fail(f'{field} 必须是 ISO 8601 字符串（如 "2024-05-20T12:00:00Z"），当前 {action[field]!r}')
            if not isinstance(action.get("Title"), str) or not str(action.get("Title", "")).strip():
                warn("Title 为空，导入后需要手工命名。")
            raw = action.get("Data")
            if not isinstance(raw, str):
                fail("Data 必须是「字符串化的 JSON」，不能直接放对象。")
                return errors, warnings, info
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as exc:
                fail(f"Data 里的字符串不是合法 JSON：{exc}")
                return errors, warnings, info
        else:
            info["shape"] = "1.x 动作定义（qka / 裸定义）"
            payload = action
    else:
        if action.get("OperationType") != "xAction":
            fail(f'OperationType 必须为 "xAction"，当前为 {json.dumps(action.get("OperationType"), ensure_ascii=False)}')
        payload = action.get("OperationPayload")
        info["shape"] = "2.x ActionItem2"
        if not isinstance(payload, dict):
            fail("缺少 OperationPayload 对象。")
            return errors, warnings, info
        if payload.get("PayloadType") != "xAction":
            fail(f'OperationPayload.PayloadType 必须为 "xAction"，当前为 {json.dumps(payload.get("PayloadType"), ensure_ascii=False)}')
        presentation = action.get("Presentation")
        if not isinstance(presentation, dict):
            warn("缺少 Presentation；动作标题/说明/图标会留空。")
        elif not str(presentation.get("Title") or "").strip():
            warn("Presentation.Title 为空，导入后需要手工命名。")

    if not isinstance(payload, dict):
        fail("动作定义部分必须是对象。")
        return errors, warnings, info
    if "Variables" not in payload and "Steps" not in payload:
        info["shape"] = "非组合动作定义（简单动作参数）"
        warn("没有 Variables/Steps：按简单动作参数（如 RunScriptFile/OpenUrl/RunProgram）处理，跳过深度校验。")
        return errors, warnings, info

    struct_ok = True
    if not isinstance(payload.get("Variables"), list):
        fail("Variables 必须为数组。")
        struct_ok = False
    if not isinstance(payload.get("Steps"), list):
        fail("Steps 必须为数组。")
        struct_ok = False
    if not struct_ok:
        return errors, warnings, info

    modules = {m["key"]: m for m in catalog.get("modules", [])}
    var_keys: set[str] = set()
    referenced: set[str] = set()

    # ---------- 变量 ----------
    for idx, var in enumerate(payload["Variables"]):
        if not isinstance(var, dict):
            fail(f"Variables[{idx}] 必须是对象。")
            continue
        key = var.get("Key")
        if not isinstance(key, str) or not key.strip():
            fail(f"Variables[{idx}] 缺少有效 Key。")
            continue
        if key in var_keys:
            fail(f'Variables 存在重复变量 Key: "{key}"')
            continue
        if not NAME_RE.match(key):
            warn(f'变量名 "{key}" 含非法字符；应以字母或汉字开头，只含字母/数字/下划线/汉字。')
        var_keys.add(key)
        if var.get("Type") is None:
            warn(f'变量 "{key}" 未声明 Type。')
        elif var.get("Type") not in VAR_TYPES:
            warn(f'变量 "{key}" 的 Type={var.get("Type")!r} 不在常用类型表里。')
        if "SaveState" in var and not isinstance(var["SaveState"], bool):
            warn(f'变量 "{key}" 的 SaveState 必须是 JSON 布尔值。')

    # ---------- 步骤 ----------
    # ---------- 子程序索引：Name -> 入参/出参 ----------
    sub_index: dict[str, dict] = {}

    def collect_subs(subs: object, trace: str) -> None:
        if not isinstance(subs, list):
            return
        for i, sub in enumerate(subs):
            loc = f"{trace}[{i}]"
            if not isinstance(sub, dict):
                fail(f"{loc}: 子程序必须是对象")
                continue
            name = sub.get("Name")
            vars_ = sub.get("Variables") or []
            ins = {v.get("Key") for v in vars_ if isinstance(v, dict) and v.get("IsInput")}
            outs = {v.get("Key") for v in vars_ if isinstance(v, dict) and v.get("IsOutput")}
            if not isinstance(name, str) or not name.strip():
                warn(f"{loc}: 子程序没有 Name，无法被调用")
            elif name in sub_index:
                warn(f'{loc}: 子程序重名 "{name}"（调用只按名字解析）')
            else:
                sub_index[name] = {"inputs": ins, "outputs": outs, "trace": loc}
            collect_subs(sub.get("SubPrograms"), f"{loc}.SubPrograms")

    def check_var(name: str, loc: str, scope: set[str] | None = None) -> None:
        visible = var_keys if scope is None else scope
        if name not in visible and name not in BUILTIN_VARS:
            msg = f'{loc}: 引用了未声明的变量 "{name}"'
            if strict:
                fail(msg)
            else:
                warn(msg + "（运行时该处为空；加 --strict 当 error 处理）")
        else:
            referenced.add(name)

    def walk(steps: object, trace: str, scope: set[str] | None = None) -> None:
        if not isinstance(steps, list):
            return
        for i, step in enumerate(steps):
            loc = f"{trace}[{i}]"
            if not isinstance(step, dict):
                fail(f"{loc}: 步骤必须为对象")
                continue
            mod_key = step.get("StepRunnerKey")
            mod = modules.get(mod_key) if isinstance(mod_key, str) else None

            if mod is None:
                if v1 and isinstance(mod_key, str) and mod_key in verified:
                    warn(f'{loc}: 模块 "{mod_key}" 在 1.x 真实动作中出现过，但目录未收录其参数表；参数只能按模块文档人工核对。')
                    input_defs, output_defs, selections, step_type = {}, set(), {}, "Action"
                else:
                    fail(f'{loc}: 未知 StepRunnerKey "{mod_key}"（{info["edition"]} 目录里没有）')
                    continue
            else:
                input_defs = {p["key"]: p for p in mod.get("inputs") or []}
                output_defs = {o["key"] for o in mod.get("outputs") or []}
                output_defs_norm = {str(k).rstrip(): k for k in output_defs}
                selections = mod.get("selections") or {}
                step_type = mod.get("stepType")

            inputs = step.get("InputParams") or {}
            if not isinstance(inputs, dict):
                fail(f"{loc} ({mod_key}): InputParams 必须为对象")
            else:
                for param_key, entry in inputs.items():
                    ploc = f"{loc} ({mod_key}).InputParams.{param_key}"
                    dynamic_ok = v1 and mod_key == "sys:subprogram" and str(param_key).startswith("var:")
                    universal = param_key in UNIVERSAL_INPUTS
                    if input_defs and param_key not in input_defs and not dynamic_ok and not universal:
                        if param_key in (observed.get(mod_key) or []):
                            warn(f'{ploc}: 参数未收录在 1.x 文档表里，但真实动作用过它（按可用处理）')
                        else:
                            fail(f'{ploc}: 模块 {mod_key} 不存在输入参数 "{param_key}"')
                            continue
                    if not isinstance(entry, dict):
                        fail(f'{ploc}: 参数值条目必须为对象 ({{"Value": ...}} 或 {{"VarKey": ...}})')
                        continue
                    value = entry.get("Value")
                    has_value = isinstance(value, str)
                    if "Value" in entry and value is not None and not has_value:
                        fail(f"{ploc}: Value 必须保持字符串格式（数字/布尔也写成字符串），当前 {type(value).__name__}")
                    has_var = isinstance(entry.get("VarKey"), str) and entry["VarKey"]
                    if not has_value and not has_var:
                        pdef0 = input_defs.get(param_key) or {}
                        if pdef0 and not pdef0.get("required", False):
                            warn(f"{ploc}: Value/VarKey 都为空（可选参数未使用），1.x 真实动作里常见。")
                        else:
                            fail(f"{ploc}: 必须提供 Value 或 VarKey")
                        continue
                    pdef = input_defs.get(param_key) or {}
                    mode = pdef.get("variableMode")
                    if mode == "Input" and has_var:
                        fail(f"{ploc}: 参数为 Input 模式，禁止使用 VarKey")
                    if mode == "UseVar" and has_value:
                        fail(f"{ploc}: 参数为 UseVar 模式，禁止使用字面量 Value，请改用 VarKey")
                    if has_var:
                        check_var(entry["VarKey"], ploc, scope)
                    if has_value and isinstance(value, str):
                        for ref in extract_template_var_refs(value):
                            check_var(ref, ploc, scope)
                        dynamic = value.startswith("$=") or value.startswith("$$")
                        sel = selections.get(param_key)
                        if not dynamic and pdef.get("type") == "Enum" and sel and sel.get("items"):
                            allowed = [it["value"] for it in sel["items"]]
                            if value not in allowed:
                                msg = f'{ploc}: 枚举值 "{value}" 不在目录候选里（可选：{", ".join(allowed)}）'
                                if v1:
                                    # 1.x 目录是文档镜像，枚举可能不全；真机为准
                                    warn(msg + "；1.x 目录来自文档镜像，若客户端有该项可忽略")
                                else:
                                    fail(msg)
                        if pdef.get("type") == "Boolean" and not dynamic:
                            ok = BOOL_V1 if v1 else BOOL_V2
                            if value not in ok:
                                if v1:
                                    warn(f'{ploc}: 布尔参数写的是 "{value}"；1.x 文档写法是 "1"/"0"，'
                                         "客户端两种通常都认（真实导出里可见混用），建议同一动作内统一。")
                                else:
                                    warn(f'{ploc}: 布尔参数写的是 "{value}"，2.x 通常写 "true"/"false"。')
                        if (not dynamic) and value.startswith("$") and len(value) > 1:
                            warn(f'{ploc}: 值以 "$" 开头但不是 "$="/"$$"，会被当成普通文本。')

            if v1 and mod_key == "sys:subprogram":
                target = (inputs.get("subProgram") or {}).get("Value")
                target = target if isinstance(target, str) else None
                if not target:
                    warn(f"{loc} (sys:subprogram): 没有填子程序名")
                elif target.startswith("@@"):
                    parts = target[2:].split("@")
                    if len(parts) != 3 or not GUID_RE.match(parts[0]):
                        warn(f'{loc}: 公共子程序引用格式应为 @@<SharedId>@<版本>@<名字>，当前 "{target}"')
                else:
                    sub_info = sub_index.get(target)
                    if sub_info is None:
                        warn(f'{loc}: 调用的子程序 "{target}" 不在本动作的 SubPrograms 里（可能是公共子程序或未定义）')
                    else:
                        for pk in inputs:
                            if not pk.startswith("var:"):
                                continue
                            pname = pk[4:]
                            if sub_info["inputs"] and pname not in sub_info["inputs"]:
                                warn(f'{loc}: 传参 var:{pname} 不在子程序 "{target}" 的入参里（IsInput 变量）')
                        for ok in (step.get("OutputParams") or {}):
                            if not ok.startswith("var:"):
                                continue
                            oname = ok[4:]
                            if sub_info["outputs"] and oname not in sub_info["outputs"]:
                                warn(f'{loc}: 接收 var:{oname} 不在子程序 "{target}" 的出参里（IsOutput 变量）')

            outputs = step.get("OutputParams") or {}
            if not isinstance(outputs, dict):
                fail(f"{loc} ({mod_key}): OutputParams 必须为对象")
            else:
                for out_key, var_name in outputs.items():
                    oloc = f"{loc} ({mod_key}).OutputParams.{out_key}"
                    dynamic_out = v1 and mod_key == "sys:subprogram" and str(out_key).startswith("var:")
                    missing = (output_defs and out_key not in output_defs
                               and str(out_key).rstrip() not in output_defs_norm
                               and not dynamic_out and not (v1 and out_key in V1_EXTRA_OUTPUTS))
                    if missing:
                        fail(f'{oloc}: 模块 {mod_key} 不存在输出参数 "{out_key}"')
                    if var_name is None:
                        continue
                    if not isinstance(var_name, str) or not var_name:
                        fail(f"{oloc}: 输出目标变量名必须为非空字符串或 null")
                    else:
                        check_var(var_name, oloc, scope)

            if mod_key == "sys:csscript":
                mode_entry = inputs.get("mode") if isinstance(inputs, dict) else None
                mode_val = mode_entry.get("Value") if isinstance(mode_entry, dict) else None
                script_entry = inputs.get("script") if isinstance(inputs, dict) else None
                lp_entry = inputs.get("scriptForLp") if isinstance(inputs, dict) else None
                script_val = script_entry.get("Value") if isinstance(script_entry, dict) else None
                lp_val = lp_entry.get("Value") if isinstance(lp_entry, dict) else None
                if isinstance(mode_val, str) and mode_val.startswith("low_permission") and not lp_val:
                    warn(f"{loc} (sys:csscript): mode={mode_val}，但没有用 scriptForLp 提供低权限代码。")
                chosen = lp_val if (isinstance(mode_val, str) and "low_permission" in mode_val) else script_val
                if isinstance(chosen, str):
                    probe = chosen
                    while probe.startswith("$$"):
                        probe = probe[2:]
                    if "public static" in probe and not probe.lstrip().startswith("//.cs"):
                        warn(f'{loc} (sys:csscript): 建议脚本以 "//.cs" 开头（Quicker 默认模板和真实动作都这样写）。')
                    if "return " in probe and isinstance(outputs, dict) and "resp" in outputs and "rtn" not in outputs:
                        warn(f"{loc} (sys:csscript): Exec 有 return，但输出接的是 resp；返回值通常接 rtn（resp 是脚本输出文本），请确认。")

            for branch in ("IfSteps", "ElseSteps"):
                value = step.get(branch)
                if value is None:
                    continue
                if not isinstance(value, list):
                    fail(f"{loc}: {branch} 必须为数组")
                    continue
                if step_type not in BRANCH_STEP_TYPES:
                    warn(f'{loc} ({mod_key}): {branch} 一般只有条件/循环/步骤组模块才使用。')
                walk(value, f"{loc}.{branch}", scope)

            if step.get("Disabled") is True and not str(step.get("Note") or "").strip():
                warn(f"{loc} ({mod_key}): 步骤被停用，建议在 Note 里写明原因。")
            if "DelayMs" in step and not isinstance(step["DelayMs"], (int, float)):
                fail(f"{loc} ({mod_key}): DelayMs 必须是数字。")

    collect_subs(payload.get("SubPrograms"), "SubPrograms")
    walk(payload["Steps"], "Steps")

    menu = action.get("ContextMenuData") if v1 else None
    if isinstance(menu, str) and menu.strip():
        if "quicker_in_param" not in referenced:
            warn("ContextMenuData 里定义了菜单，但动作从未引用 {quicker_in_param}：点菜单不会产生分支")

    def walk_subs(subs: object, trace: str) -> None:
        if not isinstance(subs, list):
            return
        for i, sub in enumerate(subs):
            if not isinstance(sub, dict):
                continue
            loc = f"{trace}[{i}]"
            sid = sub.get("Id")
            if sid is not None and not GUID_RE.match(str(sid)):
                warn(f"{loc}: 子程序 Id 不是 GUID")
            if "IsLocalEdited" not in sub:
                warn(f"{loc}: 缺少常见字段 IsLocalEdited（真实导出里是布尔）")
            if not isinstance(sub.get("Variables"), list):
                fail(f"{loc}: 子程序的 Variables 必须为数组")
            if not isinstance(sub.get("Steps"), list):
                fail(f"{loc}: 子程序的 Steps 必须为数组")
            else:
                own = {v.get("Key") for v in (sub.get("Variables") or []) if isinstance(v, dict)}
                walk(sub["Steps"], f"{loc}.Steps", own)
            walk_subs(sub.get("SubPrograms"), f"{loc}.SubPrograms")

    walk_subs(payload.get("SubPrograms"), "SubPrograms")

    unused = sorted(var_keys - referenced - {"quicker_in_param"})
    if unused:
        warn(f"声明但未使用的变量：{', '.join(unused)}")

    input_vars = {v.get("Key") for v in payload["Variables"]
                  if isinstance(v, dict) and v.get("IsInput")}
    dead_inputs = sorted(k for k in input_vars if isinstance(k, str) and k not in referenced)
    if dead_inputs:
        warn(f"声明为输入的变量在动作里没有被引用：{', '.join(dead_inputs)}（用户填了也不生效）")

    return errors, warnings, info


WARN_RULES = [
    (r"布尔参数写的是", "布尔参数写成 true/false（建议同一动作内统一为 1/0）"),
    (r"步骤被停用", "停用步骤没有写 Note 说明原因"),
    (r"引用了未声明的变量", "引用了未声明的变量（运行时为空）"),
    (r"枚举值 .* 不在目录候选", "枚举值不在 1.x 目录候选里（目录来自文档镜像）"),
    (r"参数未收录在 1.x 文档表里", "参数未收录进文档表，但真实动作用过（observed）"),
    (r"声明但未使用的变量", "声明但未使用的变量"),
    (r"声明的输入变量.*没有被引用", "输入变量声明了却没被引用"),
    (r"调用的子程序", "子程序调用名解析不到"),
    (r"不在子程序", "子程序 var: 入参/出参与定义不符"),
    (r"ContextMenuData", "有菜单但没判断 quicker_in_param"),
    (r"子程序", "子程序结构提示"),
]


def classify_warning(msg: str) -> str:
    for pattern, label in WARN_RULES:
        if re.search(pattern, msg):
            return label
    return msg[:60]


def report(path: str, errors: list[str], warnings: list[str], info: dict, all_warnings: bool = False) -> bool:
    name = os.path.basename(path)
    shape = f" [{info.get('shape')}]" if info.get("shape") else ""
    if errors:
        print(f"✗ {name}{shape}: {len(errors)} error / {len(warnings)} warning")
        for msg in errors:
            print(f"  ERROR  {msg}")
    else:
        suffix = f"（{len(warnings)} warning）" if warnings else ""
        print(f"✓ {name}{shape}: 通过{suffix}")
    if all_warnings:
        for msg in warnings:
            print(f"  warn   {msg}")
    else:
        groups: dict[str, list[str]] = {}
        for msg in warnings:
            groups.setdefault(classify_warning(msg), []).append(msg)
        for label, msgs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            head = f"  warn   {label} ×{len(msgs)}" if len(msgs) > 1 else f"  warn   {label}"
            print(head)
            print(f"         例: {msgs[0][:150]}")
            if len(msgs) > 1 and label != msgs[0][:60]:
                print(f"         例: {msgs[1][:150]}" if len(msgs) > 2 else "")
    return not errors


def main(argv: list[str]) -> int:
    v1 = "--v1" in argv
    strict = "--strict" in argv
    quiet = "--quiet" in argv
    all_warnings = "--all-warnings" in argv
    as_json = "--json" in argv
    want_examples = "--examples" in argv
    args = [a for a in argv if not a.startswith("--")]

    if want_examples:
        folder = os.path.join(ROOT, "examples", "v1" if v1 else "v2")
        targets = sorted(glob.glob(os.path.join(folder, "*.json")))
        if not targets:
            print(f"{folder} 下没有 JSON。")
            return 2
    elif args:
        targets = args
    else:
        print(__doc__)
        return 2

    catalog = load_catalog(v1)
    ok_all = True
    results = []
    for path in targets:
        try:
            with open(path, encoding="utf-8-sig") as fh:
                action = json.load(fh)
        except FileNotFoundError:
            print(f"找不到文件：{path}")
            return 2
        except json.JSONDecodeError as exc:
            print(f"✗ {os.path.basename(path)}: JSON 解析失败 — {exc}")
            ok_all = False
            continue
        errors, warnings, info = validate(action, catalog, v1, strict=strict)
        if as_json:
            results.append({"file": path, "ok": not errors, "shape": info.get("shape"),
                            "errors": errors, "warnings": warnings})
        elif not quiet or errors:
            ok_all = report(path, errors, warnings, info, all_warnings) and ok_all
    if as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        ok_all = all(r["ok"] for r in results)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

