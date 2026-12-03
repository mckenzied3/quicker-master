#!/usr/bin/env python3
"""1.x 动作文件的完整外层结构（按真实导出校准，2026-12 一份 1.45 动作样本）。

用法（在别的脚本里）：
    from v1schema import VARIABLE, STEP, ACTION
    doc = ACTION("动作名", "说明", "fa:Light_Bolt:#6aaded", [VARIABLE("text",0)], [STEP("sys:notify", {...})])

设计原则：**外层字段一个不省**。真实导出里这些字段都存在（Path/Data2/Data3/Children/
TemplateId/Association/UserLimitation …），补全它们可以让导入行为和自己手写的动作一致，
也避免“少字段导致编辑器回落默认值”这类玄学问题。
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import json
import uuid
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))


def now_iso() -> str:
    """1.x 导出用的时间格式：本地时区、7 位小数。"""
    return datetime.now(CST).strftime("%Y-%m-%dT%H:%M:%S.%f") + "0+08:00"


def VARIABLE(key, type_, desc="", default="", *, save_state=False, is_input=False,
             is_output=False, param_name="", group=None):
    return {
        "Key": key, "IsLocked": False, "Type": type_, "Desc": desc,
        "DefaultValue": default, "SaveState": bool(save_state),
        "IsInput": bool(is_input), "IsOutput": bool(is_output),
        "ParamName": param_name or None, "InputParamInfo": None, "OutputParamInfo": None,
        "TableDef": None, "CustomType": None, "Group": group,
    }


def ENTRY(value=None, var=None):
    """参数条目：1.x 两个键都写，另一个置 null。"""
    return {"VarKey": var, "Value": value}


def STEP(key, inputs=None, outputs=None, if_steps=None, else_steps=None, *,
         note="", disabled=False, delay_ms=0):
    return {
        "StepRunnerKey": key,
        "InputParams": inputs or {},
        "OutputParams": outputs or {},
        "IfSteps": if_steps, "ElseSteps": else_steps,
        "Note": note, "Disabled": bool(disabled), "Collapsed": False, "DelayMs": delay_ms,
    }


def ASSOCIATION():
    return {
        "MatchProcess": None, "IsImageProcessor": False, "ReturnImageFromFirstScreenShotStep": True,
        "IsTextProcessor": False, "ReturnTextFromGetSelectedTextStep": True,
        "TextMatchExpression": "", "TextMinLength": 0, "TextMaxLength": 0,
        "IsHtmlProcessor": False, "IsFileProcessor": False, "FileMinCount": 0, "FileMaxCount": 0,
        "AllowedFileExtensions": "", "RequireAllFileMatchExt": False, "SearchBoxPlaceholder": "",
        "IsWindowProcessor": False, "EnableRealtimeSearch": False, "BrowserContextMenu": None,
        "UrlPattern": "",
    }


def SUBPROGRAM(name, variables, steps, *, description="", icon=None, summary="$$",
               subprograms=None, shared_id=None, sub_id=None, is_local_edited=False):
    """子程序定义（真实导出结构）：入参/出参靠变量上的 IsInput / IsOutput 标记。"""
    return {
        "Id": sub_id or str(uuid.uuid4()),
        "Icon": icon,
        "Name": name,
        "Description": description,
        "SummaryExpression": summary,
        "CreateTimeUtc": now_iso(),
        "LastEditTimeUtc": None,
        "IsLocalEdited": bool(is_local_edited),
        "Variables": variables,
        "Steps": steps,
        "SubPrograms": subprograms,
        "TemplateId": None,
        "TemplateRevision": 0,
        "UseServerVersion": None,
        "IsProtected": None,
        "SharedId": shared_id,
        "ShareTimeUtc": None,
    }


def CALL(name, inputs=None, outputs=None, *, stop_if_fail="1", skip_debug="1", summary=""):
    """调用子程序：本地传名字，公共子程序传 @@<SharedId>@<版本>@<名字>。"""
    params = {"subProgram": ENTRY(name), "stopIfFail": ENTRY(stop_if_fail),
              "skipDebugOutput": ENTRY(skip_debug), "summary": ENTRY(summary)}
    for k, v in (inputs or {}).items():
        params["var:" + k] = v
    outs = {"isSuccess": None}
    for k, v in (outputs or {}).items():
        outs["var:" + k] = v
    return STEP("sys:subprogram", params, outs)


def ACTION(title, description, icon, variables, steps, *,
           menu="", row=0, col=0, action_id=None, limit_single_instance=True,
           summary="$$", path=None, delay_ms=0, min_quicker_version="", evaluate_variable=False,
           subprograms=None):
    payload = {
        "LimitSingleInstance": bool(limit_single_instance),
        "SummaryExpression": summary,
        "SubPrograms": subprograms if subprograms is not None else [],
        "Variables": variables,
        "Steps": steps,
    }
    return {
        "Row": row, "Col": col, "ActionType": 24,
        "Title": title, "Description": description, "Icon": icon,
        "Path": path, "DelayMs": delay_ms,
        "Data": json.dumps(payload, ensure_ascii=False),
        "Data2": None, "Data3": None,
        "Children": [],
        "Id": action_id or str(uuid.uuid4()),
        "TemplateId": None, "TemplateRevision": 0, "UseTemplate": False,
        "LastEditTimeUtc": now_iso(), "SharedActionId": None, "ShareTimeUtc": None,
        "CreateTimeUtc": now_iso(),
        "AsSubProgram": False,
        "SkipWhenStopRunningActions": False, "SkipCheckUpdate": False,
        "AutoUpdate": False, "KeepInfoWhenUpdate": False,
        "MinQuickerVersion": min_quicker_version,
        "ContextMenuData": menu,
        "AllowScrollTrigger": False,
        "EnableEvaluateVariable": bool(evaluate_variable),
        "IsTextProcessor": False, "IsImageProcessor": False,
        "Association": ASSOCIATION(),
        "DoNotClosePanel": False,
        "UserLimitation": 0,
    }


def dump(doc: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
