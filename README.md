# Quicker Master：组合动作 + 脚本动作的统一技能

把两个社区技能合并成一条完整工作流：

- **组合动作**（来自 `mckenzied3/quicker-action`）：可导入的 `*.v1.json` / `*.v2.json`，双版本模块目录、离线静态校验、106 个真实动作回归。
- **脚本动作**（来自本地 `quicker-skill`）：Roslyn v2 C# 动作，同名 `.json` + `.cs`，通过 QK 扳手一键构建/更新/发布。
- **混合**：组合动作里用 `sys:csscript` 承载重逻辑；脚本动作里用 `RunSpAsync` 复用子程序。

## 安装

### 1. 组合动作（不需要 Quicker 也能生成/校验）

需要 Windows + Python 3.8+ 标准库（生成/校验本身跨平台）。

```powershell
# 复制到任意 Agent 技能目录
py scripts\install.py --list
py scripts\install.py --target claude
py scripts\install.py --target cursor
py scripts\install.py --target agents
py scripts\install.py --dir D:\your\skills
```

装完会自动跑 examples/v1、examples/v2 与 106 个真实动作回归，失败会非 0 退出。

### 2. 脚本动作（需要 Quicker 1.45.5+ 的普通模式 v2/Roslyn + QK 扳手）

1. 在 Quicker 中安装「QK 扳手」动作：<https://getquicker.net/Sharedaction?code=f10c350a-f5cf-4726-543d-08de40f9c963>
2. 在 Quicker 里找到该动作的本地 ID，写入配置：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\set_wrench.ps1 -WrenchId <本机扳手动作ID>
```

3. 自检：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\doctor.ps1
```

## 快速开始

### 写一个组合动作（2.x）

```powershell
$QK = "D:\path\to\quicker-master"
py "$QK\scripts\qk.py" search 剪贴板
py "$QK\scripts\qk.py" show sys:notify
# 复制 templates\action.v2.json，写 动作名.v2.json
py "$QK\scripts\validate.py" 动作名.v2.json
```

### 写一个组合动作（1.x）

```powershell
py "$QK\scripts\qk.py" show sys:notify --v1
# 复制 templates\action.v1.json，写 动作名.v1.json
py "$QK\scripts\validate.py" --v1 动作名.v1.json
```

### 写一个脚本动作（1.45.5+）

```text
动作名.json + 动作名.cs + 动作名_简介.md
```

```powershell
& "$QK\scripts\build.ps1" -JsonPath "$PWD\动作名.json"
```

参考完整样例：

- `examples/script/chrome-replacer/`：Chrome 替换（进程、备份、回滚、提权）
- `examples/kimi-web-relay/`：WebView2 → OpenAI 兼容接口

## 目录

```text
SKILL.md                 主手册（Agent 读这个）
config.json              QK 扳手 ID
VERSION / manifest.json  版本与清单
data/                    1.x 123 模块、2.x 176 模块、真实动作 key 表
scripts/                 qk / validate / check_corpus / to_v1 / v1schema / build / install / doctor / paste_steps
templates/               组合动作 v1/v2、脚本动作基础/UI/Toast/子程序/Web Relay
examples/                v1(7) + v2(3) + script(1) + kimi-web-relay
references/              双版本规则、取值、模块、模式、导入、C#、子程序、内部模块、窗口、云同步
tests/                   106 个真实动作回归语料
tests/actions/           自检动作（1.x / 2.x / 混合 / 脚本）
tests/run_tests.ps1      一键检查（-Build 构建脚本动作）
```

## 测试

```powershell
# 只做静态检查，不改动 Quicker
powershell -ExecutionPolicy Bypass -File tests\run_tests.ps1

# 额外构建并运行脚本动作（会写入本机 Quicker，并校验 SHA256）
powershell -ExecutionPolicy Bypass -File tests\run_tests.ps1 -Build
```

测试动作在 `tests/actions/`，覆盖 1.x/2.x 组合动作、1.x/2.x 混合写法与脚本动作。

## 常用命令

```text
py scripts\qk.py search <词> [--v1]        # 找模块
py scripts\qk.py show <key> [--v1]         # 参数/枚举/输出
py scripts\qk.py enum <key> <param> [--v1] # 枚举候选
py scripts\qk.py diff <key>                # 1.x vs 2.x 差异
py scripts\qk.py explain <动作.json>        # 动作读成步骤树
py scripts\validate.py [--v1] <文件>        # 静态校验
py scripts\validate.py [--v1] --examples    # 校验自带样例`npy scripts\check_script_action.py --examples # 校验脚本动作 JSON + .cs
py scripts\check_corpus.py                  # 106 个真实动作回归
py scripts\to_v1.py <动作.v2.json>          # 2.x → 1.x
```

## 与两个原项目的关系

| 来源 | 合并进本技能的部分 |
| --- | --- |
| `mckenzied3/quicker-action` | 组合动作格式、1.x/2.x 目录、validate/check_corpus/qk/to_v1/v1schema、examples、106 动作语料 |
| 本地 `quicker-skill` | C# 脚本动作、QK 扳手构建、Web Relay、Toast/子程序/窗口/云同步参考、FontAwesome 图标索引 |

数据来源与许可见 `LICENSE` 与 `SKILL.md` §10。组合动作数据版权归原出处；本技能只做互操作与测试用途。
