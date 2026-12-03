# 环境自检：Quicker、QK 扳手、Python、数据文件、示例校验。
# 用法：powershell -ExecutionPolicy Bypass -File scripts\doctor.ps1

$ErrorActionPreference = "Continue"
$root = Split-Path $PSScriptRoot -Parent
$fail = 0

function Check($name, $ok, $detail) {
    if ($ok) { Write-Host "[OK]   $name" -ForegroundColor Green }
    else { Write-Host "[FAIL] $name  $detail" -ForegroundColor Red; $script:fail++ }
}

$quicker = "C:\Program Files\Quicker\QuickerStarter.exe"
Check "QuickerStarter.exe" (Test-Path -LiteralPath $quicker) $quicker

$proc = Get-Process -Name "Quicker" -ErrorAction SilentlyContinue
Check "Quicker 正在运行" ([bool]$proc) "请先启动 Quicker 客户端"

$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
Check "Python 3.8+" ([bool]$py) "安装 Python 或改用无 Python 的手工核对流程"

$configPath = Join-Path $root "config.json"
$wrench = $null
if (Test-Path -LiteralPath $configPath) {
    try { $wrench = (Get-Content -LiteralPath $configPath -Raw -Encoding UTF8 | ConvertFrom-Json).wrench_action_id } catch { }
}
Check "config.json 扳手 ID" ([bool]$wrench) "运行 scripts\set_wrench.ps1 -WrenchId <本机 QK 扳手动作 ID>"

foreach ($f in @("data\catalog.json", "data\catalog-v1.json", "templates\action.v1.json", "templates\action.v2.json")) {
    Check "资产 $f" (Test-Path -LiteralPath (Join-Path $root $f)) "文件缺失，重新安装技能"
}

if ($py) {
    $exe = $py.Source
    & $exe (Join-Path $root "scripts\validate.py") --v1 --examples | Out-Null
    Check "examples/v1 校验" ($LASTEXITCODE -eq 0) "运行 py scripts\validate.py --v1 --examples 查看错误"
    & $exe (Join-Path $root "scripts\validate.py") --examples | Out-Null
    Check "examples/v2 校验" ($LASTEXITCODE -eq 0) "运行 py scripts\validate.py --examples 查看错误"
    & $exe (Join-Path $root "scripts\check_corpus.py") --quiet | Out-Null
    Check "106 真实动作回归" ($LASTEXITCODE -eq 0) "运行 py scripts\check_corpus.py 查看错误"
    & $exe (Join-Path $root "scripts\check_script_action.py") --examples | Out-Null
    Check "脚本动作静态检查" ($LASTEXITCODE -eq 0) "运行 py scripts\check_script_action.py --examples 查看错误"
}

Write-Host ""
if ($fail -eq 0) { Write-Host "环境自检通过。" -ForegroundColor Green; exit 0 }
else { Write-Host "有 $fail 项未通过，按上面的提示处理。" -ForegroundColor Yellow; exit 1 }
