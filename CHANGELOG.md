# 变更记录

## 1.3.1 — 真实动作语料驱动的校验修复与目录补齐

用本机导出的 230 个真实 1.x 动作（含 155 个组合动作定义）回归 `validate.py --v1`，修复误报与崩溃：

- 修复 `validate.py` 崩溃：`walk()` 里 `info = sub_index.get(target)` 覆盖了外层 `info`，遇到目录未收录的模块时抛 `UnboundLocalError`，整批校验中断
- 数组根节点（子程序集合 / 文件夹内容）识别为「动作列表」，不再直接报错
- 简单动作参数（RunScriptFile / OpenUrl / RunProgram 的配置 JSON）缺少 `Variables`/`Steps` 时按「非组合动作定义」跳过，不再报结构错误
- 可选参数写成 `{"VarKey": null, "Value": null}` 由 error 降级为 warning（真实动作里常见）
- `catalog-v1.json` 补齐（123 → 126 模块）：
  - `sys:officehelper`：输入 `waitMs`、输出 `resp`
  - `sys:userInput.helpLink`、`sys:pythonscript.pythonPath`、`sys:csscript.arg_menu`、`sys:tableoperation.sheetName`、`sys:runScript.scriptParams`
  - `sys:mouse` 的 `bmp`/`bmpVar`/`x`/`y`/`xy`/`xyForWin`/`extAction` 改为非必填（按操作类型需要）
  - 新增 `sys:chromecontrol`、`sys:translation`、`sys:textSelectTools`
- 回归：106 个语料仍 106/106，examples v1/v2 全通过，230 个真实动作 0 error

## 1.3.0 — 混合动作修复与版本纠正


- 修复 `sys:csscript` 混合模板：首行 `//.cs`、补 `paramValue`/`waitMs`、`Exec` 返回值接 `rtn` 而不是 `resp`
- 新增校验提示：缺 `//.cs`、`Exec` 有 `return` 却把输出接 `resp`、低权限模式没用 `scriptForLp`
- 修复测试动作 `03-v2-hybrid-csscript.v2.json`，重新生成 `04-v1-hybrid-csscript.v1.json`
- 测试动作 01/04 固定 `ActionId`，重复导入会覆盖同一动作，便于回归
- 纠正“脚本动作仅 2.x”的说法：本机 Quicker 1.45.5 已验证脚本动作可构建运行；老 1.4x 未验证
- 版本提升到 1.3.0

## 1.2.0 — 测试动作与脚本动作静态检查

- 新增 `scripts/check_script_action.py`：检查 JSON + 同名 `.cs`、`Exec` 签名、`namespace`/`class`、变量引用、`Menus`/`menuKey`
- 新增 `tests/actions/`：1.x/2.x 组合动作、1.x/2.x 混合写法、C# 脚本动作自检样例
- 新增 `tests/run_tests.ps1`：一键跑测试动作 + 示例 + 语料；`-Build` 会构建、运行 SelfCheck 并校验 SHA256
- SelfCheck 使用固定 ActionId，配合 `%TEMP%\quicker-master-selfcheck.txt` 做端到端验证（已实测通过）
- 修正 `install.py` / `publish.py` 文档中的旧技能名，以及 `import-and-verify.md` 的版本描述
- 版本号提升到 1.2.0

## 1.1.0 — 合并版

把 `mckenzied3/quicker-action`（组合动作）与本地 `quicker-skill`（C# 脚本动作）合并为一个技能。

新增：
- 统一路由：组合动作 / 脚本动作 / 混合三条路线，见 `references/routing.md`、`references/hybrid.md`
- `scripts/build.ps1`、`scripts/set_wrench.ps1`、`scripts/doctor.ps1`：QK 扳手构建、配置、自检
- 脚本动作资产：基础/UI/Toast/子程序/Web Relay 模板；Chrome 替换与 Kimi Web Relay 样例
- FontAwesome 图标索引与内部模块/窗口/云同步参考

修复与增强：
- 修复 Python 在 Windows GBK 控制台下输出 `«»` 崩溃（统一 UTF-8 + errors=replace）
- 修复 `validate.py` 对 7 位小数时间戳（`2026-12-03T19:32:29.9902530+08:00`）误报；现在 examples/v1 全部通过
- `install.py` / `build_bundle.py` 的安装名与打包前缀改为 `quicker-master`
- `qk.py show` 等命令的 Windows 控制台中文输出正常

继承自 quicker-action 1.0.0：
- 1.x 123 / 2.x 176 双版本模块目录、105 真实动作 key、106 动作回归
- `validate.py`、`check_corpus.py`、`qk.py`、`to_v1.py`、`v1schema.py`、`paste_steps.ps1`

继承自 quicker-skill：
- Roslyn v2 C# 脚本动作、QK 扳手构建/发布/更新简介
- Web Relay、Toast、子程序、窗口、云同步经验与模板
