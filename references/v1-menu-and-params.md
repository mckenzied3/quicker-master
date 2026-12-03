# 1.x 的“给动作传参”与右键菜单

写动作时最常缺的一块：**动作怎么接收外部输入**。1.x 有三条独立通道，别混着用。

## 1. `quicker_in_param`（内置变量，右键菜单/外部调用都用它）

动作被“带参数”启动时，参数值就在内置变量 `quicker_in_param` 里。**不用声明**，直接引用：

```json
{"Value": "$= string.Equals(\"\" + {quicker_in_param}, \"restore\", StringComparison.OrdinalIgnoreCase)"}
```

- 没有传参时它是空/`null`，所以拼 `"" + {quicker_in_param}` 再比较，别直接 `.ToLower()`。
- 校验器把 `quicker_in_param`、`_context` 当作内置变量，不要求声明。

## 2. 右键菜单：菜单项就是“带参启动”

菜单文本落在动作文件的 **`ContextMenuData`** 字段里——编辑器「选项」区域编辑的就是它，所以既能手填，也能随动作文件一起分发（真实导出取证：`"ContextMenuData": "[fa:Light_Cog:#FF0000]设置|settings"`）。

点菜单时 Quicker 运行动作，并把参数值传给内置变量 `quicker_in_param`。

格式（`菜单外观|参数值`，每行一项）：

```text
//// 注释行，四个斜线开头会被忽略
[fa:Light_Flag]普通菜单项|_qk_menu_normal
[fa:Light_Cog:#FF0000]还原备份|restore
----
[fa:Light_Wrench]危险操作(tooltip文字)|_qk_menu_danger
```

| 元素 | 写法 |
| --- | --- |
| 图标 | `[fa:图标名]`，要指定颜色用 `[fa:图标名:#RRGGBB]`，可省略 |
| 标题 | 竖线前的纯文本 |
| Tooltip | 标题后的 `(内容)` |
| 参数值 | 竖线后的内容，就是这个菜单项传进 `quicker_in_param` 的值 |
| 分割线 | 单独一行 `----` |
| 子菜单 | 用**空格或 tab 缩进**表示层级（1.36.7+，同一级要按列对齐；不要空格和 tab 混用） |

实践建议：

- 参数值起个统一前缀（如 `_qk_menu_`），避免和正常传参撞车。
- 想要“还原”这类二次确认操作，参数值就用 `restore` 这种短标识，动作里用 `StringComparison.OrdinalIgnoreCase` 比较。
- **调试**：按住**右侧 Shift** 点击菜单项 = 调试运行；或在另一个动作里用 `运行或停止动作` 指定参数值启动它。

动态菜单（菜单项随状态变化）用 `sys:stateStorage` 的 `UpdateContextMenu`，把菜单文本写进 `actionContextMenu` 参数。

## 3. `text` 变量（约定俗成的“动作参数入口”）

很多动作约定用名为 `text` 的变量接收“选中文本 / 搜索框输入 / 动作参数”。它不是内置的，是社区惯例：

- 从搜索框或动作按钮带参启动时，文本参数会落到这个变量（是否自动落取决于动作的传参设置）。
- 自定义时：把 `text` 声明成变量，动作开头判断它是否为空即可。
- 在 Chrome替换 那个例子里，`text` 被当作“直接传安装目录”的通道，`appDir` 优先、`text` 次之、再退默认值。

## 3.5 调用公共子程序

子程序也能带参启动，但它不是菜单通道——`sys:subprogram` 的 `subProgram` 写名字即可；
调用**动作库里安装的公共子程序**时写成 `@@<SharedId>@<版本号>@<名字>`：

```json
"subProgram": { "Value": "@@5d5c208b-f8b6-4471-65ad-08dc3bf00da0@0@交互_时间窗口2" }
```

入参/出参继续用 `var:<名字>`；这些名字来自子程序自己的变量表（`IsInput` / `IsOutput`）。

## 4. 三条通道怎么选

| 场景 | 用哪个 | 理由 |
| --- | --- | --- |
| 右键菜单的多个模式 | `quicker_in_param` | 菜单参数天然进这里 |
| 让用户填一个值再运行 | 声明 `IsInput` 的变量 | 编辑器里能改初值，也方便别人用 |
| 接收选中文本 / 搜索框输入 | `text`（约定） | 和其它动作、搜索框传参兼容 |
| 记住上次的值 | `sys:stateStorage`（`readActionState`/`saveActionState`） | 跨运行保存，不污染参数 |

## 5. 传目录/路径这类“可选输入”的稳妥写法

不要指望用户一定填对，按优先级回退，并且**每次都显式判空**：

```text
appDir 非空        → 用它
text 里有 \ 或 /   → 当目录用
否则              → 默认安装目录
```

对应表达式（注意 `\` 在 C# 字符串里要写成 `"\\"`，在 JSON 里就成了 `"\\\\"`）：

```json
{"Value": "$= !string.IsNullOrWhiteSpace({text}) && ({text}.Contains(\"\\\\\") || {text}.Contains(\"/\"))"}
```

## 6. 常见坑

| 现象 | 原因 |
| --- | --- |
| 菜单点了没反应 | 动作里没判断 `quicker_in_param`，或者菜单参数值写在了“标题”侧（`validate.py` 会对“有菜单但从不引用 quicker_in_param”给 warn） |
| 菜单项不显示 | 菜单文本写在变量备注里了；应该在“选项”区域的右键菜单输入框 |
| 子菜单错乱 | 缩进混用了空格和 tab，或同级没对齐 |
| 用户填了变量但没生效 | 变量没声明 `IsInput`，或动作里根本没引用（`validate.py` 会给 warn） |
| `quicker_in_param` 比较总为假 | 直接对 `null` 调了 `.ToLower()`；先拼 `"" +` 再比 |

## 7. 出处

- [为动作设计自定义右键菜单](https://getquicker.net/KC/Help/Doc/action-custom-context-menu)（1.x 官方文档：格式、缩进子菜单、`quicker_in_param`、右侧 Shift 调试）
- [复杂动作的编程约定](https://getquicker.net/KC/Help/Doc/standard)
- [为动作传递参数](https://getquicker.net/KC/Help/Doc/quicker_in_param)
