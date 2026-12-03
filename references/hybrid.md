# 混合写法：组合动作 + C#，脚本动作 + 子程序

混合的目标是**让组合动作负责编排与分发，让 C# 负责重逻辑**，或**让脚本动作复用 Quicker 稳定模块**。不要为了混合而混合。

## 一、组合动作里放 `sys:csscript`

适用：动作整体是模块拼装、只有一小段复杂算法/网络/解析；需要单文件分发给 1.x 或 2.x 用户。

### 1.x 步骤

```json
{
  "StepRunnerKey": "sys:csscript",
  "InputParams": {
    "mode": { "VarKey": null, "Value": "normal_roslyn" },
    "script": { "VarKey": null, "Value": "//.cs\nusing System;\nusing Quicker.Public;\npublic static string Exec(IStepContext context)\n{\n    string input = context.GetVarValue(\"clipText\") as string ?? \"\";\n    context.SetVarValue(\"result\", input.ToUpperInvariant());\n    return \"OK\";\n}" },
    "paramValue": { "VarKey": null, "Value": "" },
    "waitResp": { "VarKey": null, "Value": "1" },
    "waitMs": { "VarKey": null, "Value": "10000" },
    "stopIfFail": { "VarKey": null, "Value": "0" }
  },
  "OutputParams": { "isSuccess": "scriptOk", "rtn": "scriptResp" }
}
```

- 1.x 布尔写 `"1"/"0"`。
- **首行保留 `//.cs`**：Quicker 默认模板和真实动作都这样写，外部编辑器也能识别文件类型。
- `Exec` 的返回值接 **`rtn`**；`resp` 是脚本输出文本，不要混用。
- 入参可从 `paramValue` 传，或直接在脚本里 `context.GetVarValue` 读动作变量。
- 低权限/COM 场景用 `mode: low_permission_roslyn`（或 `low_permission`），代码放 `scriptForLp`。

### 2.x 步骤

```json
{
  "StepRunnerKey": "sys:csscript",
  "InputParams": {
    "mode": { "Value": "normal_roslyn" },
    "script": { "Value": "//.cs\nusing System;\nusing Quicker.Public;\npublic static string Exec(IStepContext context)\n{\n    string input = context.GetVarValue(\"clipText\") as string ?? \"\";\n    context.SetVarValue(\"result\", input.ToUpperInvariant());\n    return \"OK\";\n}" },
    "paramValue": { "Value": "" },
    "waitResp": { "Value": "true" },
    "waitMs": { "Value": "10000" },
    "stopIfFail": { "Value": "false" }
  },
  "OutputParams": { "isSuccess": "scriptOk", "rtn": "scriptResult" }
}
```

- 2.x 布尔写 `"true"/"false"`；`script` 也可绑定变量 `{ "VarKey": "scriptCode", "Value": null }`。
- 同样保留 `//.cs` 首行；`Exec` 返回值接 `rtn`。
- 低权限场景用 `mode: low_permission_roslyn`，脚本放 `scriptForLp`；生成程序集用 `scriptForAssembly`。
- `runOnUiThread`：WPF 窗口选 `ui`；剪贴板/COM 选 `sta`；纯计算用 `background`。

### 注意

- 校验器会对 `sys:csscript` 给出三类提示：脚本缺 `//.cs` 首行、`Exec` 有 `return` 却把输出接到 `resp`、低权限模式没用 `scriptForLp`。这些不是语法校验，但都是真实动作踩过的坑。
- 校验器**不校验 C# 语法**；语法错误要到 Quicker 里运行才暴露。
- C# 片段里仍然不要写 `namespace` / 顶层 `class`（低权限/程序集模式除外）。
- 不要把大段逻辑塞进 JSON 字符串：难读、难 diff。超过约 100 行就考虑拆成脚本动作。

## 二、脚本动作调用 Quicker 子程序

适用：C# 里需要 OCR、文件对话框、内部 Toast、选择窗口等能力；把这些封装成子程序，用 `RunSpAsync` 调度。

### 异步签名（推荐）

```csharp
using System.Collections.Generic;
using System.Threading.Tasks;
using Quicker.Public;

public static async Task<string> Exec(IStepContext context)
{
    var inputs = new Dictionary<string, object>
    {
        { "input1", "你好" },
        { "imgKey", @"C:\path\to\image.png" }
    };

    var result = await context.RunSpAsync("你的子程序名称", inputs);
    if (result != null && result.ContainsKey("resultKey"))
        return "成功: " + result["resultKey"];
    return "调用完成，但没有预期输出";
}
```

### 同步 `Exec` 的安全等待（防死锁）

```csharp
using System.Collections.Generic;
using System.Windows.Threading;
using Quicker.Public;

public static string Exec(IStepContext context)
{
    var inputs = new Dictionary<string, object> { { "input1", "你好" } };

    var task = context.RunSpAsync("你的子程序名称", inputs);

    // 开局部消息泵，让出 UI 线程但代码停在这里等
    var frame = new DispatcherFrame();
    task.ContinueWith(t => frame.Continue = false);
    Dispatcher.PushFrame(frame);

    var result = task.GetAwaiter().GetResult(); // 此时安全
    return result != null && result.ContainsKey("resultKey")
        ? "成功: " + result["resultKey"]
        : "没有预期输出";
}
```

**绝对不要**在同步 `Exec` 里直接 `task.GetAwaiter().GetResult()` 或 `.Wait()`，会阻塞 WPF 主线程导致死锁。完整模板：`templates/sync_subprogram_action.cs`。

### 变量名对齐

- 字典 key = 子程序的 `IsInput` 变量名。
- 返回字典 key = 子程序的 `IsOutput` 变量名。
- 子程序名称可以是本地名字，也可以是公共子程序的 `@@<SharedId>@<版本>@<名字>`。

## 三、数据契约核对

混合写法最容易错在“两步之间的数据格式”：

| 检查项 | 组合 → C# | C# → 组合 |
| --- | --- | --- |
| 变量已声明 | `Variables` 里有 | 同左 |
| 类型匹配 | 文本/列表/对象与 `GetVarValue` 的转换一致 | `SetVarValue` 写入的类型与后续模块期望一致 |
| 空值 | C# 里判 `null`/空字符串 | 模块参数允许空值 |
| 失败 | `stopIfFail` + `isSuccess` | 返回错误字符串或写 `errMessage` |
| 线程 | UI 操作在 Dispatcher | 后台任务不直接改 WPF 对象 |

## 四、什么时候不要混合

- 目标客户端包含 1.4x，而逻辑必须用 2.x 独有模块/方法链：混合也救不了，改需求或只支持 2.x。
- 逻辑超过约 100 行 C#：直接做脚本动作，别塞进 JSON。
- 只是 2~3 个模块就能完成：纯组合动作更易校验、更易分发。
- 需要跨版本分发且用到内部反射/混淆字段：先封装成子程序，或放弃该实现。
