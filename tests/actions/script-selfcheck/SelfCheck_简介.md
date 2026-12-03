# 自检 C# 脚本动作

用于验证脚本动作的完整链路：JSON 元数据 + 同名 `.cs` + QK 扳手构建。

## 功能

- 读取输入变量 `inputText`（默认 `quicker-master`）。
- 计算 UTF-8 文本的 SHA256，写入 `digest`。
- 返回值固定为 `OK`，同时把结果写入 `rtn`。
- 把 `input_b64 / digest / utc` 写到 `%TEMP%\quicker-master-selfcheck.txt`，便于命令行验证。
- 不弹窗，适合自动化构建后立刻运行。

## 构建

```powershell
& "$QK\scripts\build.ps1" -JsonPath "<本目录绝对路径>\SelfCheck.json"
```

构建成功后运行生成的动作用：

```powershell
& "C:\Program Files\Quicker\QuickerStarter.exe" -c120 "runaction:<动作ID>" | Out-String
```

## 预期

- 构建：编译通过，无 `namespace`/`class` 错误。
- 运行：`digest` 为 64 位十六进制字符串；`rtn` 以 `OK:` 开头。
