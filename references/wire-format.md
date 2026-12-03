# 动作 JSON 线格式（ActionItem2）

Quicker 2.x 的动作定义就是一个 JSON 文件（本地导出名常见 `*.v2.json`）。
`OperationType` 决定这是哪种动作；组合动作固定为 `xAction`，正文在 `OperationPayload` 里。

> 旧版 1.x 动作走 `ActionItem.Data / Data2 / Data3` 保存路径。**不要**生成那种结构，
> 2.0 客户端虽然能读 1.x 文件，但新写的一律用 ActionItem2。

## 1. 完整骨架

```json
{
  "Id": "11111111-1111-4111-8111-111111111111",
  "Presentation": {
    "Title": "动作名称",
    "Description": "动作说明",
    "Icon": "fa:Light_Bolt:#6aaded"
  },
  "OperationType": "xAction",
  "OperationPayload": {
    "PayloadType": "xAction",
    "LimitSingleInstance": true,
    "SummaryExpression": "$$",
    "SubPrograms": [],
    "Variables": [],
    "Steps": []
  },
  "Options": {
    "EnableEvaluateVariable": false,
    "LimitSingleInstance": true
  }
}
```

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `Id` | 建议 | GUID 字符串。导入时如与本机已有动作冲突，Quicker 会另生成新 Id，不会覆盖。 |
| `Presentation.Title` | 是 | 面板上显示的名字。留空会被校验器 warn。 |
| `Presentation.Description` | 否 | 动作说明，面板悬浮显示。 |
| `Presentation.Icon` | 否 | `fa:<图标名>` 或 `fa:<图标名>:#RRGGBB`，也可用 `[text:Aa:#FF0000]`、`[icon:...]`、`[url:...]` 写法（见 `use-icon-in-actions`）。 |
| `OperationType` | 是 | 固定 `"xAction"`。 |
| `OperationPayload.PayloadType` | 是 | 固定 `"xAction"`。 |
| `OperationPayload.LimitSingleInstance` | 否 | 同一动作是否只允许跑一个实例，默认 `true`。 |
| `OperationPayload.SummaryExpression` | 否 | 动作摘要，通常 `"$$"` 或 `"$$正在处理 {var}"`。 |
| `OperationPayload.SubPrograms` | 是 | 子程序数组，没有就 `[]`。 |
| `OperationPayload.Variables` | 是 | 变量声明数组，没有就 `[]`。 |
| `OperationPayload.Steps` | 是 | 步骤数组，顺序执行。 |
| `Options.EnableEvaluateVariable` | 否 | 变量值里是否再求值，默认 `false`。 |

## 2. 步骤对象

最小可用形态：

```json
{
  "StepRunnerKey": "sys:notify",
  "InputParams": { "type": { "Value": "Info" }, "msg": { "Value": "完成" } },
  "OutputParams": {}
}
```

导出文件里的完整形态（客户端写文件时会带全，读到缺省也接受）：

```json
{
  "StepRunnerKey": "sys:getClipboardText",
  "InputParams": {
    "stopIfFail": { "VarKey": null, "Value": "false" }
  },
  "OutputParams": { "isSuccess": null, "output": "clipText" },
  "IfSteps": null,
  "ElseSteps": null,
  "Note": "",
  "Disabled": false,
  "Collapsed": false,
  "DelayMs": 0
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `StepRunnerKey` | string | 模块 key，必须来自 `data/catalog.json`（如 `sys:if`、`sys:each`）。 |
| `InputParams` | object | 参数 key → 值条目。只用模块声明的 key。 |
| `OutputParams` | object | 输出 key → 目标变量名（字符串）。不需要的输出可以不写或写 `null`。 |
| `IfSteps` | array\|null | 子步骤。只有 `stepType` 为 `If` / `Loop` 的模块使用（`sys:if`、`sys:simpleIf`、`sys:each`、`sys:repeat`、`sys:group`）。 |
| `ElseSteps` | array\|null | 仅 `If` 类（`sys:if`）使用。 |
| `Note` | string | 步骤备注，等价编辑器里的步骤说明。 |
| `Disabled` | bool | `true` 表示停用、运行时跳过。**JSON 布尔**，不是字符串。 |
| `Collapsed` | bool | 仅界面折叠状态，可省略。 |
| `DelayMs` | int | 本步完成后的等待毫秒。也可以显式插一个 `sys:delay`。 |

## 3. 参数值条目

三种写法，语义完全不同，别混：

| 写法 | JSON | 语义 | 允许的参数模式 |
| --- | --- | --- | --- |
| 直接绑变量 | `{ "VarKey": "clipText" }` | 把变量实体交给模块，保留列表/图片/对象原始类型 | `UseVar`、`UseVarOrInput` |
| 字面量 | `{ "Value": "普通文本" }` | 原文，不解析 `{}` | `Input`、`UseVarOrInput` |
| 插值 | `{ "Value": "$$你好，{name}" }` | 变量文本值替换进模板，结果是文本 | `Input`、`UseVarOrInput` |
| 表达式 | `{ "Value": "$= {count} > 0" }` | 按 C# 表达式求值，可返回任意类型 | `Input`、`UseVarOrInput` |

规则：

- 同一参数不要同时写 `Value` 和 `VarKey`。
- `variableMode == "Input"` 的参数只能用 `Value`（例：`sys:notify.type`、`sys:getSelectedText.format`、`sys:stateStorage.key`）。
- `variableMode == "UseVar"` 的参数只能用 `VarKey`（例：`sys:writeClipboard.input`、`sys:writeClipboard.imageVar`）。
- `variableMode == "UseVarOrInput"` 两者都行（例：`sys:notify.msg`、`sys:openUrl.url`）。
- 数字、布尔、枚举一律**写成字符串**：`{ "Value": "300" }`、`{ "Value": "false" }`、`{ "Value": "BottomCenter" }`。
  布尔也接受 `"1"` / `"0"`。
- 枚举参数必须使用 `selections` 里的 `value`（不是显示名）：`Success` 而不是 `成功`。
  用 `python3 scripts/qk.py show <key>` 查全部候选。
- 表达式/插值里的 `{xxx}` 必须是已声明变量；`{quicker_in_param}`、`{_context}` 是内置变量，可直接用。

## 4. 变量声明

```json
{ "Key": "clipText", "Type": 0, "DefaultValue": "" }
```

- `Key`：变量名。以字母或汉字开头，只含字母/数字/下划线/汉字；不要用空格和 `{}[]().` 等符号。
- `Type`：数值类型号（见下表）。写成字符串也可被接受，但建议用数值。
- `DefaultValue`：字符串形式的初值，可省略；布尔写 `"false"`，数字写 `"0"`。
- `Desc`：备注，可选。

| 类型 | 数值 | 类型 | 数值 |
| --- | ---: | --- | ---: |
| Text 文本 | 0 | Dict 词典 | 10 |
| Number 数字 | 1 | Form 表单 | 11 |
| Boolean 布尔 | 2 | Integer 数字(整数) | 12 |
| Image 图片 | 3 | Table 表格 | 13 |
| List 列表 | 4 | FormForDict 词典表单 | 14 |
| DateTime 日期时间 | 6 | Object 动态对象 | 98 |
| Keyboard 按键 | 7 | Any 任意 | 99 |
| Mouse 鼠标 | 8 | NA 无 | 100 |
| Enum 枚举 | 9 | CreateVar 创建变量 | 101 |

## 5. 分支与循环

```json
{
  "StepRunnerKey": "sys:if",
  "InputParams": { "condition": { "Value": "$= {ok}" } },
  "OutputParams": {},
  "IfSteps": [ { "StepRunnerKey": "sys:notify", "InputParams": { "msg": { "Value": "是" } }, "OutputParams": {} } ],
  "ElseSteps": [ { "StepRunnerKey": "sys:notify", "InputParams": { "msg": { "Value": "否" } }, "OutputParams": {} } ]
}
```

- `sys:if` → `IfSteps` + `ElseSteps`；`sys:simpleIf` → 只有 `IfSteps`（用来串 else-if 链）。
- `sys:each` / `sys:repeat` / `sys:group` → 循环体放 `IfSteps`，没有 `ElseSteps`。
- 循环体内用 `sys:break` / `sys:continue`；动作结束用 `sys:stop`（`method` 选 `return` 可带返回值）。

## 6. 子程序

`SubPrograms` 是动作内部子程序定义数组，元素至少有 `Key`（或 `Name`）与 `Steps`；
调用用 `sys:subprogram`：

```json
{
  "StepRunnerKey": "sys:subprogram",
  "InputParams": {
    "subProgram": { "Value": "子程序名" },
    "var:入参名": { "Value": "值" }
  },
  "OutputParams": { "var:出参名": "resultVar" }
}
```

- 子程序自定义的入参/出参在 JSON 里用 `var:<参数名>` 作为 key，这一点和普通模块不同。
- `data/catalog.json` 只覆盖内置模块，管不到子程序自定义参数；子程序相关结构改完必须真机打开编辑器确认。
- 能用 `sys:group` 表达的分段，不要为了“看起来整齐”硬造子程序。

## 7. 校验器管不到的部分

`scripts/validate.py` 只做静态契约校验（模块 key / 参数 key / 模式 / 枚举 / 变量引用）。
以下必须真机确认：

- 参数语义（路径是否存在、正则是否写对、HTTP 是否能连通）。
- 子程序、右键菜单、运行选项等 catalog 未覆盖的结构。
- 停用步骤、延时、并发表现。
- 图标是否在该客户端版本可用。
