---
name: quicker-master
description: 统一的 Quicker 动作开发技能。既能生成可导入 Quicker 1.x/2.x 的组合动作 JSON（内置双版本模块目录、离线静态校验、106 个真实动作回归），也能生成 Quicker 2.x Roslyn C# 脚本动作并通过 QK 扳手一键构建/更新/发布，还覆盖两者的混合写法。用于写、改、审、迁移、交付 Quicker 动作。
whenToUse: 用户要写/改/审一个 Quicker 动作或组合动作；把“选中文字搜一下”“批量打开网址”“Chrome 替换”这类需求变成可导入的动作文件；要写复杂 C# 逻辑并直接部署到本机 Quicker；排查动作 JSON 导入失败、参数被回落、模块在旧版本不存在、1.x/2.x 格式不兼容等问题。
---

# Quicker Master：组合动作 + 脚本动作

本技能合并了两条路线，产物都是能在 Windows 上的 Quicker 里运行的动作：

| 路线 | 产物 | 适用客户端 | 交付方式 |
| --- | --- | --- | --- |
| **A 组合动作** | `动作名.v1.json` / `动作名.v2.json`（单文件） | 1.x（1.4x）与 2.x（2.3.x） | 手动导入，先静态校验 |
| **B 脚本动作** | `动作名.json` + `动作名.cs` + `动作名_简介.md` | Quicker 1.45.5+（普通模式 v2 / Roslyn；已验证 1.45.5） | QK 扳手一键构建，直接进本机 Quicker |
| **C 混合** | A 里放 `sys:csscript`，或 B 里调子程序 | A 看版本，B 需 1.45.5+ | 同上，按主路线交付 |

> 只生成/校验 JSON 时任何系统都行；**导入、构建、运行必须在装了 Quicker 的 Windows 上**。

## 0. 先选路线（不要跳过）

```text
需要兼容 Quicker 1.4x？ ──是──> A 组合动作（1.x 方言），脚本动作不支持 1.x
        │否
        ▼
逻辑很重（网络/文件/算法/UI/WebView2）？ ──是──> B 脚本动作（C#，1.45.5+）
        │否                              或 C：A 里用 sys:csscript 承载重逻辑
        ▼
多步骤、以现成模块为主、要给别人导入？ ──是──> A 组合动作（2.x）
        │否
        ▼
需要自动构建/发布/更新简介？ ──是──> B 脚本动作 + QK 扳手
```

选型细节与场景对照见 `references/routing.md`；混合写法见 `references/hybrid.md`。

## 1. 目录与环境

```text
$QK = 本文件（SKILL.md）所在目录
```

| 路径 | 内容 |
| --- | --- |
| `config.json` | `wrench_action_id`：本机「QK 扳手」动作 ID（路线 B 用） |
| `data/catalog-v1.json` | 1.x 模块参数表（126 个，含真实动作补全） |
| `data/catalog.json` | 2.x 模块参数表（176 个） |
| `data/v1-known-keys.json` | 105 个真实 1.x 动作里出现过的 key |
| `data/v1-observed.json` | 文档漏项、真实动作用过的参数 |
| `scripts/qk.py` | 查目录/解释动作：`categories/list/search/show/enum/diff/explain/keys/vars` |
| `scripts/validate.py` | 静态校验：默认 2.x；`--v1` 校 1.x；`--strict` / `--all-warnings` |
| `scripts/check_corpus.py` | 106 个真实动作回归（105 个库动作 + 1 个 507 步大动作） |
| `scripts/to_v1.py` | 2.x 动作 → 1.x（整动作 / qka / steps） |
| `scripts/v1schema.py` | 1.x 构造器：`ACTION/VARIABLE/STEP/SUBPROGRAM/CALL` |
| `scripts/build.ps1` | 路线 B：调用 QK 扳手**本地构建**并解析结果 |
| `scripts/set_wrench.ps1` | 把本机 QK 扳手 ID 写进 `config.json` |
| `scripts/doctor.ps1` | 环境自检（Quicker/Python/扳手/资产/示例） |
| `scripts/check_script_action.py` | 脚本动作静态检查（JSON + 同名 `.cs`、`Exec` 签名、变量引用） |
| `scripts/paste_steps.ps1` | Windows：读写 `quicker-action-steps` 剪贴板格式 |
| `scripts/export_fontawesome_icons.ps1` · `search_fontawesome_icons.ps1` | 导出/搜索本机 FontAwesome 图标 |
| `scripts/install.py` · `build_bundle.py` | 安装到各 Agent 技能目录 / 打包分发 |
| `templates/action.v1.json` · `action.v2.json` | 组合动作骨架 |
| `templates/basic_action.json` · `ui_action.cs` · `toast_notification_action.*` · `sync_subprogram_action.cs` · `web_relay_action.*` | 脚本动作骨架 |
| `examples/v1/`（7 个） · `examples/v2/`（3 个） | 通过校验的组合动作 |
| `examples/script/chrome-replacer/` | 通过真实项目验证的脚本动作 |
| `examples/kimi-web-relay/` | WebView2 → OpenAI 兼容接口的脚本动作 |
| `references/` | 两套手册合并，见 §9 |
| `tests/*.json.gz` | 回归语料 |
| `tests/run_tests.ps1` | 一键跑测试动作 + 样例 + 语料（`-Build` 才会构建脚本动作） |
| `tests/actions/` | 5 个自检动作（1.x/2.x/混合/脚本） |

依赖：
- **路线 A**：Python 3.8+ 标准库即可（无 Python 也能照模板手写、按 §7 清单人工核对）。
- **路线 B**：Windows + Quicker 2.x + 已安装「QK 扳手」动作。
- Windows 上把 `python3` 换成 `py`（或 `python`）。

首次使用建议先跑：

```powershell
powershell -ExecutionPolicy Bypass -File "$QK\scripts\doctor.ps1"
```

## 2. 路线 A：组合动作（1.x / 2.x）

### 2.1 先定版本

| 客户端 | 方言 | 产物 | 关键结构 |
| --- | --- | --- | --- |
| **1.4x（1.x 线）** | 1.x | `动作名.v1.json` 或 `.qka` | `ActionType: 24` + **字符串化** `Data` |
| 2.x（2.0 线，2.3.x） | 2.x | `动作名.v2.json` | `OperationType: "xAction"` + `OperationPayload` |

两者互不兼容：1.x 读不了 2.x 的 `OperationPayload`；2.x 能读 1.x 文件但不是反过来。**不知道版本就先问，别默认。**
1.x 全规则见 `references/v1-145.md`。

### 2.2 查模块（1.x 必须带 `--v1`）

```powershell
py "$QK\scripts\qk.py" search 剪贴板 --v1
py "$QK\scripts\qk.py" show sys:notify --v1        # 参数 key / 类型 / 默认值 / 枚举
py "$QK\scripts\qk.py" enum sys:notify style --v1
py "$QK\scripts\qk.py" diff sys:each               # 1.x vs 2.x 参数差异
py "$QK\scripts\qk.py" explain 现有动作.json        # 把已导出的动作读成步骤树
```

### 2.3 写 JSON

- 复制 `templates/action.v1.json` 或 `action.v2.json`；1.x **34 个外层字段一个都别省**。
- 分支只挂 `sys:if`（`IfSteps` + `ElseSteps`）和 `sys:simpleIf` / `sys:each` / `sys:repeat` / `sys:group`（只有 `IfSteps`）。
- 变量类型号见 §5；所有 `{变量}`、`VarKey`、输出目标都必须先在 `Variables` 里声明。
- 1.x 菜单文本放 `ContextMenuData`，点击参数进内置变量 `quicker_in_param`。
- 子程序用 `sys:subprogram`：本地用名字，公共/跨动作用 `@@<SharedId>@<版本>@<名字>`；入参/出参由变量上的 `IsInput`/`IsOutput` 决定。

取值规则（详见 `references/values.md`）：

| 想要 | 写法 |
| --- | --- |
| 把变量原样交给模块 | `{"VarKey": "listVar", "Value": null}` |
| 固定文本/数字/枚举 | `{"VarKey": null, "Value": "普通文本"}`、`{"Value": "300"}`、`{"Value": "BottomCenter"}` |
| 布尔 | 1.x：`"1"/"0"`；2.x：`"true"/"false"` |
| 拼文本 | `{"Value": "$$你好，{name}！"}` |
| 比较/计算 | `{"Value": "$= {count} > 0 && !string.IsNullOrEmpty({name})"}` |

`$$` / `$=` 必须写在整段最前面；枚举用 `value`（`Success`）而不是显示名（`成功`）。
1.x 不要用 `{变量.UrlEncode()}` 这类方法链，编码走 `sys:stringProcess`。

### 2.4 校验（必须 0 error）

```powershell
py "$QK\scripts\validate.py" --v1 动作名.v1.json
py "$QK\scripts\validate.py" --v1 --examples
py "$QK\scripts\validate.py" --examples
py "$QK\scripts\validate.py" --v1 --all-warnings 动作名.v1.json
py "$QK\scripts\check_corpus.py"            # 改过校验规则时必须 106/106
```

三层可信度：**静态契约** → **106 个真实动作回归** → **真机试跑**（只有你能做）。

本技能自带测试动作，改完技能或交付前先跑（默认不改动 Quicker）：

```powershell
powershell -ExecutionPolicy Bypass -File "$QK\tests\run_tests.ps1"
# 需要真正构建并运行脚本动作时（会写入本机 Quicker）：
powershell -ExecutionPolicy Bypass -File "$QK\tests\run_tests.ps1" -Build
```

### 2.5 导入与核对

| 入口 | 路径 | 适用 |
| --- | --- | --- |
| 整动作导入（推荐） | 动作面板空白处右键 → 导入动作 | 1.x 整动作文件 |
| 场景导入 | 动作面板 → 右键场景标签 → 导入动作到此场景 | 2.x 正式动作 |
| 暂存区导入 | 暂存区 → ＋ → 从文件导入动作 → 试运行 → 保留到场景 | 2.x 未验证的新动作 |
| 编辑器导入 | 组合动作编辑器右上角菜单 → 导入动作定义 | `.qka` / 覆盖当前正文 |

导入后必做：打开编辑器核对步骤/变量/分支 → `F6` 运行或 `F5` 调试 → 看「最近运行」每步输入输出。
详细报错对照见 `references/import-and-verify.md`。

### 2.6 2.x → 1.x

```powershell
py "$QK\scripts\to_v1.py" 动作.v2.json              # → 动作.v1.json
py "$QK\scripts\to_v1.py" 动作.v2.json --mode qka   # → 动作.qka
py "$QK\scripts\to_v1.py" 动作.v2.json --mode steps # → 动作.steps.json
```

转换会做布尔 `true/false → 1/0`、补 1.x 变量字段、丢弃 1.x 没有的参数（逐条列出）。**转换后必须再跑 `validate.py --v1`。**

## 3. 路线 B：脚本动作（C#，Quicker 1.45.5+ / 2.x）

### 3.1 三个文件，同一基准名

| 文件 | 作用 |
| --- | --- |
| `动作名.json` | 元数据：`ActionId`（留空自动生成）、`Title`、`Variables`、`Icon`、`Menus`、`References` |
| `动作名.cs` | 纯逻辑，入口保持顶层 `Exec`（不要 `namespace`；`class` 尽量避免） |
| `动作名_简介.md` | 线上简介，`update` 时上传 |

构建器在 **JSON 与 C# 同名同目录** 时，会自动把 `.cs` 填入动作主步骤，所以 JSON 里**不要写 Steps**。
新动作的 `ActionId` 必须与「QK 扳手」ID 区分，避免改到扳手本身。

JSON 示例：

```json
{
  "ActionId": "",
  "SharedActionId": "00000000-0000-0000-0000-000000000000",
  "Title": "动作标题",
  "Description": "本地描述",
  "Keywords": "标签1,标签2",
  "ChangeLog": "v1.0.0 初始化",
  "ShareUrl": "",
  "Icon": "fa:Solid_Robot:#0080FF",
  "Variables": [
    { "Type": 0, "Key": "input_var", "DefaultValue": "", "IsInput": true, "Desc": "输入" }
  ],
  "Menus": { "config": "[fa:Regular_Sun]设置" },
  "References": [ "Microsoft.Web.WebView2.Wpf.dll" ]
}
```

自动注入变量（无需手动定义）：`text`、`rtn`、`errMessage`、`menuKey`、`silent`。

### 3.2 C# 规则

- 入口必须是 `public static string Exec(Quicker.Public.IStepContext context)`（或 `void` / `async Task<string>`）。
- 顶层入口不要包 `namespace`；`Exec` 保持顶层。复杂 UI 样例里偶有辅助 `class`（如 WinForms 窗口），静态检查默认只 warn，`--strict` 才报错；能用顶层代码就不要加。
- 只用 `context.GetVarValue("变量名")` / `context.SetVarValue("变量名", 值)`。
- **不存在** `LogMsg` / `LogException` / `ShowMessage`；提示用 `MessageBox` 或返回错误字符串。
- 操作 WPF 对象必须包在 `Application.Current.Dispatcher.Invoke(() => { ... })`。
- 重逻辑放 `Task.Run`，UI 更新回 `Dispatcher`；剪贴板/COM 需要 STA 线程。
- 第三方 DLL 用 `//css_reference DLL路径;`；Quicker 默认带 `Newtonsoft.Json`。
- 调用子程序用 `context.RunSpAsync`；同步 `Exec` 里等待异步任务必须用 `DispatcherFrame` 消息泵，**不要 `.GetAwaiter().GetResult()` 直接阻塞**（会死锁）。模板见 `templates/sync_subprogram_action.cs`。

参考：`references/quicker_development_guide.md`、`references/calling_subprograms.md`、`references/internal_modules.md`、`references/window_guidelines.md`。

### 3.3 构建 / 运行 / 发布

先确认 `config.json` 的扳手 ID 与本机「QK 扳手」一致；不一致就写入：

```powershell
powershell -ExecutionPolicy Bypass -File "$QK\scripts\set_wrench.ps1" -WrenchId <本机扳手动作ID>
```

构建前先做静态检查（同名 `.cs`、`Exec` 签名、变量引用、`namespace`/`class`）：

```powershell
py "$QK\scripts\check_script_action.py" "D:\path\动作名.json"
py "$QK\scripts\check_script_action.py" --examples
```

```powershell
# 本地构建（同步返回编译结果，必须看结果）
& "$QK\scripts\build.ps1" -JsonPath "D:\path\动作名.json"

# 运行刚构建的动作
& "C:\Program Files\Quicker\QuickerStarter.exe" -c120 "runaction:<动作ID>" | Out-String

# 更新线上简介（自动找 动作名_简介.md > 动作名.md）
& "C:\Program Files\Quicker\QuickerStarter.exe" -c120 "runaction:<扳手ID>?action=update&filePath=$([System.Net.WebUtility]::UrlEncode('D:\path\动作名.json'))" | Out-String

# 首次发布 / 更新分享（依赖扳手版本与账号权限；不可用时改走动作库手动分享）
& "C:\Program Files\Quicker\QuickerStarter.exe" -c120 "runaction:<扳手ID>?action=publish&filePath=$([System.Net.WebUtility]::UrlEncode('D:\path\动作名.json'))" | Out-String
```

`-JsonPath` 必须是**绝对路径**。

## 4. 路线 C：混合写法

**主流程用组合动作，重逻辑用 `sys:csscript`**（推荐给需要导入分发、又要复杂逻辑的场景）：

- 1.x：`mode` 选 `normal_roslyn`，脚本放 `script`，首行写 `//.cs`；额外入参走 `paramValue`，建议同时写 `waitMs`。
- 2.x：`mode` 选 `normal_roslyn`，完整 `Exec(context)` 放 `script`，首行写 `//.cs`；低权限场景放 `scriptForLp`。
- `Exec` 的返回值接 **`rtn`**；`resp` 是脚本输出文本。接线错了会表现为“脚本成功但没有结果”。
- C# 片段仍遵守 §3.2；用 `context.GetVarValue/SetVarValue` 与前后步骤交换数据。

**脚本动作调子程序**：把 OCR、文件对话框、内部 Toast 等不稳定/内部能力封装成子程序，用 `RunSpAsync` 调度；同步 `Exec` 用 `DispatcherFrame` 等待。完整代码见 `references/hybrid.md`。

选择原则：要跨 1.x、要给别人导入、步骤以模块为主 → 组合动作；要复杂算法/网络/WebView2/UI、且只在本机 2.x 用 → 脚本动作；两者都要 → 混合。

## 5. 变量类型号

`0 文本`、`1 数字`、`2 布尔`、`3 图片`、`4 列表`、`6 日期时间`、`10 词典`、`12 整数`、`13 表格`、`98 动态对象`、`99 任意`。

## 6. 1.x 与 2.x 的致命差异

| 项 | 1.x | 2.x |
| --- | --- | --- |
| 布尔 | `"1"/"0"` | `"true"/"false"`（也认 1/0） |
| 提示消息位置 | `style`：`Default`(底部) / `Style2`(右侧) | `placement`：`BottomCenter` / `TopRight` … |
| 外层格式 | `ActionType:24` + `Data` 字符串 | `OperationType:"xAction"` + `OperationPayload` |
| 变量字段 | 14 个字段 | 常用 `Key/Type/DefaultValue/Desc` |
| 输出参数 | 普遍带 `errMessage` | 只写需要的 |
| 插值方法链 | 不支持 | 支持 `{变量.UrlEncode()}` |
| 独有的 56 个模块 | 不存在（如 `sys:aiChat`、`sys:reactui`、`sys:screenCapturePro`） | 存在 |

其余参数差异用 `qk.py diff <key>` 现查，别凭印象。

## 7. 交付前统一清单

- [ ] 选型正确：老 1.4x 只走组合动作；脚本动作确认客户端有普通模式 v2 (Roslyn)（1.45.5 已验证）。
- [ ] 组合动作：`validate.py`（1.x 加 `--v1`）退出码 0，无 error。
- [ ] 改过校验规则时 `check_corpus.py` 仍是 106/106。
- [ ] 每个 `StepRunnerKey`、参数 key、输出 key 都在对应版本目录里。
- [ ] 布尔符合版本文言（1/0 或 true/false）；枚举用 `value`。
- [ ] 所有 `{变量}` / `VarKey` / 输出目标都已声明。
- [ ] 分支只挂在 If/Loop 模块；1.x `Data` 是字符串、时间戳是 ISO 8601。
- [ ] 有菜单就必须在动作里判断 `quicker_in_param`（校验器会 warn）。
- [ ] 混合：`sys:csscript` 首行有 `//.cs`；`Exec` 返回值接 `rtn` 而不是 `resp`；低权限用 `scriptForLp`。
- [ ] 调子程序：名字在 `SubPrograms` 里，`var:` 入参/出参与 `IsInput`/`IsOutput` 一致。
- [ ] 脚本动作：JSON 与 `.cs` 同名同目录；`check_script_action.py` 通过；`Exec` 返回类型正确；UI 有 Dispatcher 保护。
- [ ] 构建结果已查看（不是“发出命令就算成功”）。
- [ ] 失败路径有兜底（`stopIfFail: 0` + 判断 `isSuccess`）。
- [ ] 没有写死本机绝对路径、账号、token。
- [ ] 交付话术含导入/构建路径与“未真机验证”的说明。

## 8. 需求 → 模块速配

| 需求 | 组合动作模块 | 脚本动作 |
| --- | --- | --- |
| 拿选中文字 / 剪贴板 | `sys:getSelectedText` / `sys:getClipboardText` | `AppHelper.GetSelectedText` / `Clipboard` |
| 文本变换、编码、截取 | `sys:stringProcess`、`sys:strReplace`、`sys:regexExtract` | `System.Text.RegularExpressions` |
| 拼长文本 | `sys:formatString` | 字符串插值 |
| 正则 / JSON 取值 | `sys:regexExtract`、`sys:jsonExtract` | `Newtonsoft.Json` |
| 提示 / 确认 / 输入 / 表单 | `sys:notify`、`sys:MsgBox`、`sys:userInput`、`sys:form` | `MessageBox` / 内部模块 |
| 让用户从列表选 | `sys:select`、`sys:showmenu` | `SelectOperationWindow` |
| 打开网址 / 跑程序 | `sys:openUrl`、`sys:run` | `Process.Start` |
| 键鼠 / 控件自动化 | `sys:sendKeys`、`sys:keyInput`、`sys:mouse`、`sys:uiautomation` | 互操作 |
| 文件读写 / 批量改名 | `sys:readFile`、`sys:WriteTextFile`、`sys:fileOperation`、`sys:pathExtraction` | `System.IO` |
| 网络请求 / 下载 | `sys:http`、`sys:download` | `HttpClient` |
| 记住设置 | `sys:stateStorage` | 注册表 / 状态接口 |
| 循环 / 分支 / 容错 | `sys:each`、`sys:repeat`、`sys:if`、`sys:simpleIf`、`sys:group(skipErr)` | C# 控制流 |
| 复杂算法 | `sys:csscript`（最后手段） | 原生 C# |

## 9. 参考索引

| 文件 | 内容 |
| --- | --- |
| `references/routing.md` | 路线选择与场景对照（本技能新增） |
| `references/hybrid.md` | 组合动作 + C#、脚本动作 + 子程序（本技能新增） |
| `references/v1-145.md` | 1.45.5 整动作字段、方言差分、三条导入路径 |
| `references/wire-format.md` | 2.x ActionItem2 全字段、参数模式、子程序、校验边界 |
| `references/values.md` | `$$` / `$=` 规则、执行顺序、常见坑 |
| `references/modules.md` | 2.x 176 模块速查 + 常用模块参数表 |
| `references/patterns.md` | 13 组可抄写法（1.x 方言） |
| `references/v1-menu-and-params.md` | 1.x `quicker_in_param`、右键菜单语法 |
| `references/import-and-verify.md` | 导入路径、导入行为、试跑调试、报错对照 |
| `references/quicker_development_guide.md` | C# 脚本动作完整开发指南 |
| `references/calling_subprograms.md` | `RunSpAsync` 与防死锁 |
| `references/internal_modules.md` | Toast / WindowsToast / SelectOperationWindow / GetSelectedText |
| `references/window_guidelines.md` | 窗口激活、前置与交互完整性 |
| `references/cloud_sync_guide.md` | 云同步配置与数据隔离 |
| `references/publishing_workflow.md` | 发布流程 |
| `references/reflection_discovery_experience.md` | 反射发现内部 API 的经验 |
| `references/quicker_fontawesome_icons.md` · `.csv` | 图标命名、搜索、完整索引 |

## 10. 已知边界

- 不生成触发器、动作页/场景、右键菜单之外的关联配置。
- 静态校验只保证契约（模块 key、参数 key、枚举、变量引用、子程序签名），不保证参数语义；正则、路径、网络、权限要在 Quicker 里 `F6` 跑。
- 1.x 目录来自社区文档镜像，漏项记在 `data/v1-observed.json`；10 个模块参数未收录，只能人工核。
- 脚本动作依赖普通模式 v2 (Roslyn)；1.45.5 已验证，老的 1.4x 版本未验证，可能不可用。
- 发布/更新简介依赖 QK 扳手版本与账号权限；不可用时走动作库手动分享。
- `data/` 与 `tests/` 的原始数据版权归原出处，本技能仅做互操作与测试用途（见 `LICENSE`）。
