# 常见写法（1.x 方言，照抄改参数即可）

> 本文件的片段按 **1.45.x（1.x 线）** 写：布尔 `"1"/"0"`、参数条目 `{"VarKey": null, "Value": "…"}`、
> `sys:notify` 用 `style`。**2.x 差异**：布尔改 `"true"/"false"`、`style`→`placement`（`BottomCenter`/`TopRight`…）、
> 参数条目可只写一个键、`sys:group` 有 `isSuccess`/`errorMessage` 输出。
> 每个片段都能放进 `Data` 的 `Steps`；变量名按需改，但要在 `Variables` 里声明。

## 1. 线性管道：取 → 处理 → 写回

```json
[
  { "StepRunnerKey": "sys:getSelectedText",
    "InputParams": { "format": { "VarKey": null, "Value": "UnicodeText" },
                     "stopIfFail": { "VarKey": null, "Value": "0" } },
    "OutputParams": { "output": "src", "isSuccess": "got" } },
  { "StepRunnerKey": "sys:stringProcess",
    "InputParams": { "data": { "VarKey": "src", "Value": null },
                     "method": { "VarKey": null, "Value": "toUpper" } },
    "OutputParams": { "output": "dst" } },
  { "StepRunnerKey": "sys:outputText",
    "InputParams": { "content": { "VarKey": "dst", "Value": null },
                     "method": { "VarKey": null, "Value": "paste" } },
    "OutputParams": {} }
]
```

## 2. 自己处理失败，别让动作中断

`stopIfFail: 0` + 判断 `isSuccess`，是替代“弹错误框”的标准做法：

```json
{ "StepRunnerKey": "sys:readFile",
  "InputParams": { "path": { "VarKey": null, "Value": "D:\\data\\cfg.txt" },
                   "type": { "VarKey": null, "Value": "text" },
                   "stopIfFail": { "VarKey": null, "Value": "0" } },
  "OutputParams": { "txt": "cfg", "isSuccess": "readOk" } }
```

后面用 `sys:if` 判 `{readOk}`，失败分支里自己提示。

## 3. 分支：if / else / else-if 链

`sys:if` 两条腿；多路分支用 `sys:simpleIf` 顺序串（只有 `IfSteps`）：

```json
{
  "StepRunnerKey": "sys:simpleIf",
  "InputParams": { "condition": { "VarKey": null, "Value": "$= {index} == 1" } },
  "OutputParams": {},
  "IfSteps": [ { "StepRunnerKey": "sys:notify",
                 "InputParams": { "type": { "Value": "Info" }, "style": { "Value": "Default" },
                                  "msg": { "Value": "第一条" } },
                 "OutputParams": {} } ]
}
```

## 4. 遍历列表 + 提前退出

```json
{
  "StepRunnerKey": "sys:each",
  "InputParams": { "input": { "VarKey": "files", "Value": null },
                   "threadDelay": { "VarKey": null, "Value": "50" } },
  "OutputParams": { "item": "one", "count": "idx" },
  "IfSteps": [
    { "StepRunnerKey": "sys:simpleIf",
      "InputParams": { "condition": { "Value": "$= {one}.ToString().TrimEnd().EndsWith(\".tmp\")" } },
      "OutputParams": {},
      "IfSteps": [ { "StepRunnerKey": "sys:break", "InputParams": {}, "OutputParams": {} } ] },
    { "StepRunnerKey": "sys:notify",
      "InputParams": { "type": { "Value": "Info" }, "style": { "Value": "Default" },
                       "msg": { "Value": "$$第 {idx} 个：{one}" } },
      "OutputParams": {} }
  ]
}
```

`item` 是 `Any` 类型，要文本方法就先 `.ToString()`。

## 5. 重复 N 次 + 间隔

```json
{ "StepRunnerKey": "sys:repeat",
  "InputParams": { "count": { "VarKey": null, "Value": "5" },
                   "repeatDelayMs": { "VarKey": null, "Value": "500" },
                   "progressBarTitle": { "VarKey": null, "Value": "处理中" } },
  "OutputParams": { "count": "i" },
  "IfSteps": [ { "StepRunnerKey": "sys:notify",
                 "InputParams": { "type": { "Value": "Info" }, "style": { "Value": "Default" },
                                  "msg": { "Value": "$$第 {i} 轮" } },
                 "OutputParams": {} } ] }
```

## 6. 容错段：出错继续

1.x 的 `sys:group` 只有 `skipErr` 等输入，**没有** `isSuccess`/`errorMessage` 输出（那俩是 2.x）：

```json
{ "StepRunnerKey": "sys:group",
  "InputParams": { "skipErr": { "VarKey": null, "Value": "1" } },
  "OutputParams": {},
  "IfSteps": [ { "StepRunnerKey": "sys:run",
                 "InputParams": { "path": { "Value": "notepad.exe" } },
                 "OutputParams": {} } ] }
```

## 7. 用户选择驱动

`items` 每行一个，格式 `文本` 或 `显示文本|值`：

```json
{ "StepRunnerKey": "sys:select",
  "InputParams": { "type": { "Value": "single" },
                   "prompt": { "Value": "要做什么？" },
                   "items": { "Value": "复制|copy\n剪切|cut\n粘贴|paste" } },
  "OutputParams": { "textValue": "choice", "isSuccess": "picked" } }
```

## 8. HTTP 取 JSON 再取值

```json
[
  { "StepRunnerKey": "sys:http",
    "InputParams": { "url": { "Value": "https://api.example.com/v1/status" },
                     "method": { "Value": "GET" },
                     "resultType": { "Value": "Text" },
                     "stopIfFail": { "Value": "0" } },
    "OutputParams": { "content": "resp", "statusCode": "code", "isSuccess": "httpOk" } },
  { "StepRunnerKey": "sys:jsonExtract",
    "InputParams": { "data": { "VarKey": "resp", "Value": null },
                     "p0": { "Value": "data.items[0].name" },
                     "stopIfFail": { "Value": "0" } },
    "OutputParams": { "v0": "firstName" } }
]
```

## 9. 记住上次输入（动作级状态）

```json
[
  { "StepRunnerKey": "sys:stateStorage",
    "InputParams": { "type": { "Value": "readActionState" },
                     "key": { "Value": "lastKeyword" },
                     "defaultValue": { "Value": "" } },
    "OutputParams": { "value": "lastKeyword" } },
  { "StepRunnerKey": "sys:userInput",
    "InputParams": { "type": { "Value": "text" }, "prompt": { "Value": "关键词" },
                     "defaultValue": { "Value": "$${lastKeyword}" } },
    "OutputParams": { "textValue": "keyword", "isSuccess": "typed" } },
  { "StepRunnerKey": "sys:stateStorage",
    "InputParams": { "type": { "Value": "saveActionState" },
                     "key": { "Value": "lastKeyword" },
                     "value": { "VarKey": "keyword", "Value": null } },
    "OutputParams": {} }
]
```

- `readActionState`/`saveActionState` 是动作私有；跨动作共享用 `readGlobalState`/`saveGlobalState`。
- 删除状态：`value` 写 `"*NULL*"`。
- 1.x 的 `sys:stateStorage` 没有 `stopIfFail` 参数，别照 2.x 抄。

## 10. 调用子程序

```json
{ "StepRunnerKey": "sys:subprogram",
  "InputParams": { "subProgram": { "Value": "格式化日期" },
                   "var:时间": { "VarKey": "now", "Value": null } },
  "OutputParams": { "var:结果": "dateText" } }
```

`var:` 前缀用于子程序自定义的入参/出参；1.x 目录不收录子程序参数，名字必须和子程序定义一致。

## 11. 草稿技巧：注释、停用、延时

- 段落说明用 `sys:comment`（`note` 参数）。
- 暂时不跑的步骤加 `"Disabled": true`，并在 `Note` 里写原因（校验器会对“停用但没备注”warn）。
- 只想停顿：步骤级 `DelayMs` 比插一个 `sys:delay` 更轻。

## 12. 结果输出的四种档位

| 场景 | 模块 |
| --- | --- |
| 一闪而过的提示 | `sys:notify`（`type` = `Success`/`Warning`/`Error`，位置用 `style`） |
| 需要用户确认 | `sys:MsgBox`（读 `okOrYes`） |
| 长文本、可复制 | `sys:showText`（`type` = `NO_WAIT` 立即继续 / `WAIT` 等关闭） |
| 直接落到目标窗口 | `sys:outputText`（`method` = `paste` 或 `input`） |
| 写回剪贴板 | `sys:writeClipboard`（`input` 用 `VarKey`） |

## 13. 反模式

| 别这么写 | 原因 | 改成 |
| --- | --- | --- |
| 用 `sys:mouse` 点固定坐标 | 分辨率/缩放一变就废 | `sys:uiautomation` 控件定位 |
| 长逻辑全塞 `sys:csscript` | 难调试、难维护 | 原生模块优先，脚本只做算法 |
| 每步都 `MsgBox` 打点 | 打断流程 | `sys:notify`；要留痕用 `sys:WriteTextFile` 追加写文件（**1.x 没有 2.x 的 `sys:log` 模块**） |
| 用 `sys:repeat` 无限等 | 卡死无法退出 | `sys:waitWindow`/`sys:waitClipboardChange` 带超时 |
| 变量名带空格或全角符号 | 插值/表达式解析失败 | 字母+下划线，或汉字但不用符号 |
| 同一步同时写 `Value` 和 `VarKey` | 行为不确定 | 二选一（1.x 惯例：另一个写 `null`） |
| 布尔写 `"true"` | 1.x 只认 `"1"/"0"` | 统一 `"1"` / `"0"` |
| 照抄 2.x 的 `placement`/`title` | 1.x `sys:notify` 没这两个参数 | 用 `style` |
