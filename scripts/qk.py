#!/usr/bin/env python3
"""查 Quicker 模块目录。

两套目录，按客户端版本选：
  --v1 / QK_CATALOG=v1   1.x 线（1.45.5 等）：data/catalog-v1.json（126 个模块，DocLite 镜像 + 真实动作补全）
  默认                   2.x 线：data/catalog.json（176 个模块，官方 catalog 快照）

用法:
  python3 qk.py categories [--v1]
  python3 qk.py list [--v1] [--category Flow|基础|...] [--match 关键词]
  python3 qk.py search 通知 [--v1]
  python3 qk.py show sys:notify [--v1]
  python3 qk.py enum sys:notify type [--v1]
  python3 qk.py diff sys:notify            # 1.x vs 2.x 参数差异
  python3 qk.py explain 动作.json [--v1]   # 把动作文件读成步骤树
  python3 qk.py keys [--v1]                # 只列 key
  python3 qk.py vars
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
V2_PATH = os.path.join(ROOT, "data", "catalog.json")
V1_PATH = os.path.join(ROOT, "data", "catalog-v1.json")
KNOWN_V1_PATH = os.path.join(ROOT, "data", "v1-known-keys.json")
OBSERVED_V1_PATH = os.path.join(ROOT, "data", "v1-observed.json")

VAR_TYPES = [
    (0, "Text", "文本"), (1, "Number", "数字"), (2, "Boolean", "布尔"),
    (3, "Image", "图片"), (4, "List", "列表"), (6, "DateTime", "日期时间"),
    (7, "Keyboard", "按键"), (8, "Mouse", "鼠标"), (9, "Enum", "枚举"),
    (10, "Dict", "词典"), (11, "Form", "表单"), (12, "Integer", "数字(整数)"),
    (13, "Table", "表格"), (14, "FormForDict", "词典表单"), (98, "Object", "动态对象"),
    (99, "Any", "任意"), (100, "NA", "无"), (101, "CreateVar", "创建变量"),
]


def load(v1: bool) -> dict:
    path = V1_PATH if v1 else V2_PATH
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def known_v1() -> dict:
    try:
        with open(KNOWN_V1_PATH, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def observed_v1() -> dict:
    try:
        with open(OBSERVED_V1_PATH, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def mods(cat: dict) -> list[dict]:
    return cat.get("modules", [])


def brief(m: dict, v1: bool) -> str:
    ins = ", ".join(
        f"{i['key']}:{i['type']}" for i in (m.get("inputs") or []) if not i.get("isAdvanced")
    )
    outs = ", ".join(o["key"] for o in (m.get("outputs") or []))
    cat_name = m.get("categoryName") or m.get("name") or ""
    return f"{m['key']:34s} {m['name']:16s} [{cat_name}]  in({ins})  out({outs})"


def cmd_categories(cat: dict) -> int:
    counts: dict[str, int] = {}
    for m in mods(cat):
        name = m.get("categoryName")
        if not name:
            continue
        counts[name] = counts.get(name, 0) + 1
    if not counts:
        print(f"该目录没有分类信息（1.x 目录来自文档镜像）。共 {len(mods(cat))} 个模块，用 list / search 查。")
        return 0
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"{name:14s} {n:3d}")
    print(f"-- 共 {len(mods(cat))} 个模块（部分模块无分类名，未计入）")
    return 0


def cmd_list(cat: dict, v1: bool, category: str | None, match: str | None) -> int:
    rows = mods(cat)
    if category:
        low = category.lower()
        rows = [m for m in rows if low in (m.get("category") or "").lower() or low in (m.get("categoryName") or "").lower()]
    if match:
        low = match.lower()
        rows = [m for m in rows if low in (m["key"] + m["name"] + (m.get("description") or "")).lower()]
    for m in sorted(rows, key=lambda m: m["key"]):
        print(brief(m, v1))
    print(f"-- {len(rows)} 个模块")
    return 0


def cmd_search(cat: dict, v1: bool, text: str) -> int:
    low = text.lower()
    rows = [
        m for m in mods(cat)
        if low in m["key"].lower() or low in m["name"].lower() or low in (m.get("description") or "").lower()
    ]
    for m in sorted(rows, key=lambda m: m["key"]):
        print(brief(m, v1))
        if m.get("description"):
            print(f"{'':34s} {m['description'][:110]}")
    print(f"-- {len(rows)} 个命中")
    return 0


def cmd_keys(cat: dict) -> int:
    for m in sorted(mods(cat), key=lambda m: m["key"]):
        print(f"{m['key']}\t{m['name']}")
    return 0


def cmd_show(cat: dict, keys: list[str], v1: bool) -> int:
    index = {m["key"]: m for m in mods(cat)}
    low_index = {m["key"].lower(): m for m in mods(cat)}
    kv = known_v1() if v1 else {}
    verified = kv.get("verified_in_real_actions", {})
    rc = 0
    for key in keys:
        m = index.get(key) or low_index.get(key.lower())
        if not m:
            hint = ""
            if v1:
                if key in verified:
                    hint = f"  （该 key 在 1.x 真实动作里出现过 {verified[key]} 次，但 DocLite 未收录其参数表；按模块文档手工核对）"
                elif key in (kv.get("documented_in_doclite") or []):
                    hint = "  （DocLite 有该模块）"
            print(f"!! 当前目录找不到模块 key: {key}{hint}")
            rc = 1
            continue
        print("=" * 72)
        print(f"{m['key']}  «{m['name']}»  stepType={m.get('stepType')}"
              + ("  [风险模块]" if m.get("isRisky") else "")
              + ("  1.x目录" if v1 else "  2.x目录"))
        if v1:
            print(f"  1.x 验证：真实动作中出现 {verified.get(m['key'], 0)} 次")
        if m.get("description"):
            print(f"说明: {m['description']}")
        if m.get("helpLink"):
            print(f"文档: {m['helpLink']}")
        sels = m.get("selections") or {}
        print("-- 输入参数 --")
        for i in m.get("inputs") or []:
            flag = " (高级)" if i.get("isAdvanced") else ""
            mode = i.get("variableMode")
            mode_s = f"mode={mode:14s}" if mode else ("mode=未标注        " if v1 else "")
            print(f"  {i['key']:24s} {i['type']:10s} {mode_s} default={i.get('defaultValue')!r}{flag}")
            if i.get("description"):
                print(f"      {i['description'][:300]}")
            sel = sels.get(i["key"])
            if sel and sel.get("items"):
                print("      可选值: " + ", ".join(f"{it['value']}({it['name']})" for it in sel["items"]))
        if v1:
            extra = (observed_v1().get("inputs") or {}).get(m["key"]) or []
            if extra:
                print("-- 真实动作用过、文档表没收录的参数 --")
                print("  " + ", ".join(extra) + "   （校验器按可用处理，只给 warn）")
        print("-- 输出参数 --")
        for o in m.get("outputs") or []:
            print(f"  {o['key']:24s} {o['type']:10s} {o.get('name', '')}")
        if m.get("stepType") in ("If", "Loop"):
            print("-- 分支 --  " + ("IfSteps / ElseSteps" if m.get("stepType") == "If" else "IfSteps"))
    return rc


def cmd_enum(cat: dict, key: str, param: str) -> int:
    for m in mods(cat):
        if m["key"].lower() == key.lower():
            sel = (m.get("selections") or {}).get(param)
            if not sel:
                print(f"{m['key']} 的 {param} 没有枚举候选（自由文本参数，或目录未收录）。")
                return 1
            for it in sel.get("items", []):
                print(f"  {it['value']:24s} {it['name']}")
            return 0
    print(f"找不到模块 {key}")
    return 1


def cmd_diff(key: str) -> int:
    v1 = {m["key"]: m for m in mods(load(True))}.get(key)
    v2 = {m["key"]: m for m in mods(load(False))}.get(key)
    if not v1 and not v2:
        print(f"两套目录都没有 {key}")
        return 1
    if not v1:
        print(f"{key}: 只存在于 2.x 目录（1.x 上大概率没有这个模块）")
        return 0
    if not v2:
        print(f"{key}: 只存在于 1.x 目录")
        return 0
    p1 = {p["key"]: p for p in v1["inputs"]}
    p2 = {p["key"]: p for p in v2["inputs"]}
    o1 = {o["key"] for o in v1["outputs"]}
    o2 = {o["key"] for o in v2["outputs"]}
    print(f"{key} «{v1['name']}»  1.x 参数 {len(p1)} 个 / 2.x 参数 {len(p2)} 个")
    only1, only2 = sorted(set(p1) - set(p2)), sorted(set(p2) - set(p1))
    if only1:
        print("  仅 1.x 有: " + ", ".join(only1))
    if only2:
        print("  仅 2.x 有: " + ", ".join(only2))
    for k in sorted(set(p1) & set(p2)):
        a, b = p1[k], p2[k]
        diffs = []
        if a["type"] != b["type"]:
            diffs.append(f"type {a['type']}→{b['type']}")
        if a.get("defaultValue") != b.get("defaultValue"):
            diffs.append(f"default {a.get('defaultValue')!r}→{b.get('defaultValue')!r}")
        sa = [i["value"] for i in (a.get("selections") or [])]
        sb = [i["value"] for i in (b.get("selections") or [])]
        if sa != sb:
            diffs.append(f"枚举 {sa}→{sb}")
        if diffs:
            print(f"  {k}: " + "; ".join(diffs))
    if o1 != o2:
        print(f"  输出: 仅1.x {sorted(o1-o2) or '-'} / 仅2.x {sorted(o2-o1) or '-'}")
    return 0



# ---------------- explain：把动作文件读成人话 ----------------
SKIP_PARAMS = {"stopIfFail", "Note"}


def _load_action_doc(path: str):
    """返回 (shape, payload, meta)。兼容 1.x 整动作/裸定义 与 2.x ActionItem2。"""
    with open(path, encoding="utf-8-sig") as fh:
        doc = json.load(fh)
    if isinstance(doc, dict) and isinstance(doc.get("Data"), str):
        return "1.x", json.loads(doc["Data"]), doc
    if isinstance(doc, dict) and isinstance(doc.get("OperationPayload"), dict):
        return "2.x", doc["OperationPayload"], doc
    if isinstance(doc, dict) and isinstance(doc.get("Steps"), list):
        return "1.x-定义", doc, doc
    raise SystemExit("无法识别的动作文件：既没有 Data/ActionType，也没有 OperationPayload。")


def _fmt_entry(entry) -> str:
    if not isinstance(entry, dict):
        return str(entry)
    var, val = entry.get("VarKey"), entry.get("Value")
    if var:
        return "{" + str(var) + "}" if val is None else "{%s} (Value=%r)" % (var, val)
    if val is None:
        return "null"
    text = str(val).replace("\r", "\\r").replace("\n", "\\n")
    return text if len(text) <= 70 else text[:67] + "..."


def _step_line(step: dict, depth: int, label_prefix: str, names: dict) -> list[str]:
    key = step.get("StepRunnerKey", "?")
    name = names.get(key) or names.get(key.lower())
    label = "%s %s" % (key, name) if name else key
    pad = "  " * depth
    body_pad = "  " * (depth + 1)
    parts = []
    for pk, pv in (step.get("InputParams") or {}).items():
        if pk in SKIP_PARAMS:
            continue
        parts.append("%s=%s" % (pk, _fmt_entry(pv)))
        if len(parts) >= 3:
            break
    outs = [k for k, v in (step.get("OutputParams") or {}).items() if v]
    lines = [f"{pad}{label_prefix}{label}"]
    if parts:
        lines.append(body_pad + "  " + "  ".join(parts))
    if outs:
        lines.append(body_pad + "  → " + ", ".join(
            "%s→%s" % (k, step["OutputParams"][k]) for k in outs))
    flags = []
    if step.get("Disabled"):
        flags.append("已停用")
    if step.get("DelayMs"):
        flags.append("后延 %sms" % step["DelayMs"])
    note = (step.get("Note") or "").strip()
    if note:
        flags.append(note.splitlines()[0][:50])
    if flags:
        lines.append(body_pad + "  # " + " · ".join(flags))
    for branch, mark in (("IfSteps", "如果"), ("ElseSteps", "否则")):
        children = step.get(branch)
        if not children:
            continue
        lines.append(body_pad + f"[{mark}]")
        for ch in children:
            if isinstance(ch, dict):
                lines.extend(_step_line(ch, depth + 2, "- ", names))
            else:
                lines.append("  " * (depth + 2) + "- <非法步骤>")
    return lines


def cmd_explain(path: str, edition: str | None) -> int:
    shape, payload, meta = _load_action_doc(path)
    v1 = (edition == "v1") if edition else shape.startswith("1.x")
    names = {m["key"]: m["name"] for m in mods(load(v1))}
    title = meta.get("Title") or (meta.get("Presentation") or {}).get("Title") or os.path.basename(path)
    steps = payload.get("Steps") or []
    variables = payload.get("Variables") or []
    action_type = meta.get("ActionType")
    print(f"== {title}")
    print(f"   文件: {os.path.basename(path)}   形态: {shape}"
          + (f"   ActionType: {action_type}" if action_type is not None else ""))
    print(f"   顶层步骤: {len(steps)}   变量: {len(variables)}")
    ins = [v.get("Key") for v in variables if isinstance(v, dict) and v.get("IsInput")]
    if ins:
        print(f"   输入变量: {', '.join(str(k) for k in ins)}")
    print()
    for i, step in enumerate(steps):
        if isinstance(step, dict):
            print("\n".join(_step_line(step, 0, f"{i:02d}. ", names)))
        else:
            print(f"{i:02d}. <非法步骤>")
    counts: dict[str, int] = {}
    def walk(st):
        for s in st or []:
            if not isinstance(s, dict):
                continue
            counts[s.get("StepRunnerKey", "?")] = counts.get(s.get("StepRunnerKey", "?"), 0) + 1
            walk(s.get("IfSteps")); walk(s.get("ElseSteps"))
    walk(steps)
    total = sum(counts.values())
    print(f"\n-- 共 {total} 步（含嵌套），用到 {len(counts)} 种模块")
    unknown = [k for k in counts if k not in names]
    if unknown:
        print("   目录里查不到的模块: " + ", ".join(sorted(unknown)))
    if v1:
        known = known_v1().get("verified_in_real_actions", {})
        rare = [k for k in counts if k in names and known.get(k, 0) == 0]
        if rare:
            print("   未在真实 1.x 动作中出现过的模块（参数请人工核对）: " + ", ".join(sorted(rare)))
    return 0


def cmd_vars() -> int:
    for num, name, cn in VAR_TYPES:
        print(f"  {num:3d}  {name:14s} {cn}")
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    v1 = "--v1" in argv or os.environ.get("QK_CATALOG") == "v1"
    argv = [a for a in argv if a != "--v1"]
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]

    if cmd == "vars":
        return cmd_vars()
    if cmd == "diff":
        if not rest:
            print("用法: qk.py diff <模块key>")
            return 2
        return cmd_diff(rest[0])
    if cmd == "explain":
        if not rest:
            print("用法: qk.py explain <动作文件.json> [--v1|--v2]")
            return 2
        edition = "v1" if v1 else ("v2" if "--v2" in argv else None)
        return cmd_explain(rest[0], edition)

    cat = load(v1)
    if cmd == "categories":
        return cmd_categories(cat)
    if cmd == "list":
        category = match = None
        it = iter(rest)
        for token in it:
            if token == "--category":
                category = next(it, None)
            else:
                match = token
        return cmd_list(cat, v1, category, match)
    if cmd == "search":
        if not rest:
            print("需要关键词")
            return 2
        return cmd_search(cat, v1, " ".join(rest))
    if cmd == "show":
        if not rest:
            print("需要至少一个模块 key")
            return 2
        return cmd_show(cat, rest, v1)
    if cmd == "enum":
        if len(rest) < 2:
            print("用法: qk.py enum <模块key> <参数key>")
            return 2
        return cmd_enum(cat, rest[0], rest[1])
    if cmd == "keys":
        return cmd_keys(cat)
    print(f"未知子命令 {cmd}")
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
