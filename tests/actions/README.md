# 测试动作

这些动作用于验证 `quicker-master` 的三条路线，不依赖具体业务：

| 文件 | 路线 | 覆盖点 | 校验命令 |
| --- | --- | --- | --- |
| `01-v1-clipboard-reverse.v1.json` | A 组合动作 1.x | 1.x 外层 34 字段、布尔 `"1"/"0"`、`sys:getClipboardText` / `sys:stringProcess` / `sys:if` / `sys:notify` | `validate.py --v1` |
| `02-v2-clipboard-stats.v2.json` | A 组合动作 2.x | 2.x `OperationPayload`、布尔 `"true"/"false"`、`sys:textCounter`、`placement` | `validate.py` |
| `03-v2-hybrid-csscript.v2.json` | C 混合 2.x | `sys:csscript` + `rtn` 输出 + 变量传参 | `validate.py` |
| `04-v1-hybrid-csscript.v1.json` | C 混合 1.x | 1.x `sys:csscript` + `resp` 输出 + 1.x 布尔 | `validate.py --v1` |
| `script-selfcheck/SelfCheck.json` + `.cs` + `_简介.md` | B 脚本动作 | JSON/`.cs` 同名、`Exec(IStepContext)`、`GetVarValue`/`SetVarValue`、无 `namespace`/`class` | `check_script_action.py` |

## 一键检查（不会改动 Quicker）

```powershell
powershell -ExecutionPolicy Bypass -File ..\run_tests.ps1
```

## 构建并运行脚本动作（会写入本机 Quicker，需明确执行）

```powershell
powershell -ExecutionPolicy Bypass -File ..\run_tests.ps1 -Build
```

`-Build` 会：

1. 调用 `scripts\build.ps1` 构建 `script-selfcheck\SelfCheck.json`；
2. 用固定 ActionId `a1b2c3d4-1111-4222-8333-444455556666` 运行；
3. 读取 `%TEMP%\quicker-master-selfcheck.txt`，校验 SHA256 是否等于 `quicker-master` 的哈希。

单独运行已构建的动作：

```powershell
& "C:\Program Files\Quicker\QuickerStarter.exe" -c120 "runaction:a1b2c3d4-1111-4222-8333-444455556666" | Out-String
Get-Content "$env:TEMP\quicker-master-selfcheck.txt"
```

## 运行组合动作

1. `01` / `04`：动作面板空白处右键 → 导入动作。
2. `02` / `03`：动作面板 → 右键场景标签 → 导入动作到此场景，或暂存区导入。
3. 复制一段文字到剪贴板，运行动作，应看到反转/大写提示。

## 重新生成 1.x 样例

```powershell
py tests\actions\make_v1_actions.py
```
