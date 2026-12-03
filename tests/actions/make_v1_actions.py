#!/usr/bin/env python3
"""生成 1.x 组合动作测试样例（保证 34 个外层字段完整）。

用法：
  py tests/actions/make_v1_actions.py
生成：
  01-v1-clipboard-reverse.v1.json
  04-v1-hybrid-csscript.v1.json
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from v1schema import ACTION, ENTRY, STEP, VARIABLE, dump  # noqa: E402

NOTIFY = "sys:notify"


def action_clipboard_reverse() -> None:
    variables = [
        VARIABLE("inputText", 0, "剪贴板原文"),
        VARIABLE("reversed", 0, "反转后的文本"),
        VARIABLE("ok", 2, "是否读取成功", default="0"),
    ]
    steps = [
        STEP(
            "sys:getClipboardText",
            {"format": ENTRY("UnicodeText"), "stopIfFail": ENTRY("0")},
            {"output": "inputText", "isSuccess": "ok"},
        ),
        STEP(
            "sys:stringProcess",
            {"data": ENTRY(None, "inputText"), "method": ENTRY("reverse"), "stopIfFail": ENTRY("0")},
            {"output": "reversed"},
        ),
        STEP(
            "sys:if",
            {"condition": ENTRY("$= {ok} && !string.IsNullOrWhiteSpace({reversed})")},
            {},
            if_steps=[
                STEP(
                    NOTIFY,
                    {
                        "type": ENTRY("Success"),
                        "style": ENTRY("Default"),
                        "msg": ENTRY("$$原文: {inputText}\n反转: {reversed}"),
                    },
                    {},
                )
            ],
            else_steps=[
                STEP(
                    NOTIFY,
                    {
                        "type": ENTRY("Warning"),
                        "style": ENTRY("Default"),
                        "msg": ENTRY("剪贴板里没有文本"),
                    },
                    {},
                )
            ],
        ),
    ]
    doc = ACTION(
        "自检-剪贴板反转(1.x)",
        "读取剪贴板并反转文本；用于验证 1.x 组合动作格式与校验链路。",
        "fa:Light_Clipboard:#39b54d",
        variables,
        steps,
        action_id="e98aeec5-98cc-457d-82f1-4b453a4a02cd",
    )
    dump(doc, os.path.join(HERE, "01-v1-clipboard-reverse.v1.json"))


def action_hybrid_csscript() -> None:
    script = r"""//.cs
using System;
using Quicker.Public;
public static string Exec(IStepContext context)
{
    string input = context.GetVarValue("inputText") as string ?? "";
    return input.ToUpperInvariant();
}"""
    variables = [
        VARIABLE("inputText", 0, "剪贴板原文"),
        VARIABLE("upperText", 0, "大写结果"),
        VARIABLE("ok", 2, "是否读取成功", default="0"),
        VARIABLE("scriptOk", 2, "脚本是否成功", default="0"),
    ]
    steps = [
        STEP(
            "sys:getClipboardText",
            {"format": ENTRY("UnicodeText"), "stopIfFail": ENTRY("0")},
            {"output": "inputText", "isSuccess": "ok"},
        ),
        STEP(
            "sys:csscript",
            {
                "mode": ENTRY("normal_roslyn"),
                "script": ENTRY(script),
                "paramValue": ENTRY(""),
                "waitResp": ENTRY("1"),
                "waitMs": ENTRY("10000"),
                "stopIfFail": ENTRY("0"),
            },
            {"isSuccess": "scriptOk", "rtn": "upperText"},
        ),
        STEP(
            "sys:if",
            {"condition": ENTRY("$= {ok} && {scriptOk} && !string.IsNullOrWhiteSpace({upperText})")},
            {},
            if_steps=[
                STEP(
                    NOTIFY,
                    {"type": ENTRY("Success"), "style": ENTRY("Default"), "msg": ENTRY("$$大写: {upperText}")},
                    {},
                )
            ],
            else_steps=[
                STEP(
                    NOTIFY,
                    {
                        "type": ENTRY("Warning"),
                        "style": ENTRY("Default"),
                        "msg": ENTRY("没有可处理的文本或脚本失败"),
                    },
                    {},
                )
            ],
        ),
    ]
    doc = ACTION(
        "自检-1.x混合C#",
        "1.x 组合动作里用 sys:csscript 执行 C#；用于验证混合写法与 1.x 布尔方言。",
        "fa:Light_Code:#6aaded",
        variables,
        steps,
        action_id="56367a39-f010-40ba-9725-e85fffe28515",
    )
    dump(doc, os.path.join(HERE, "04-v1-hybrid-csscript.v1.json"))


if __name__ == "__main__":
    action_clipboard_reverse()
    action_hybrid_csscript()
    print("已生成 01-v1-clipboard-reverse.v1.json 与 04-v1-hybrid-csscript.v1.json")
