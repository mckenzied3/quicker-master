param(
    [switch]$Build
)

# 运行 quicker-master 的测试动作与回归检查。
# 默认只做静态检查，不改动本机 Quicker；加 -Build 才会调用 QK 扳手构建 SelfCheck。

$ErrorActionPreference = "Continue"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $Utf8NoBom

$root = Split-Path $PSScriptRoot -Parent
$actions = Join-Path $PSScriptRoot "actions"
$fail = 0

$py = (Get-Command py -ErrorAction SilentlyContinue)
if (-not $py) { $py = (Get-Command python -ErrorAction SilentlyContinue) }
if (-not $py) {
    Write-Host "找不到 Python（py/python）" -ForegroundColor Red
    exit 1
}
$py = $py.Source

function Check([string]$label, [int]$code) {
    if ($code -eq 0) { Write-Host "[OK]   $label" -ForegroundColor Green }
    else { Write-Host "[FAIL] $label (exit $code)" -ForegroundColor Red; $script:fail++ }
}

Write-Host "== 1.x 组合动作 ==" -ForegroundColor Cyan
& $py "$root\scripts\validate.py" --v1 (Join-Path $actions "01-v1-clipboard-reverse.v1.json") (Join-Path $actions "04-v1-hybrid-csscript.v1.json")
Check "1.x 测试动作校验" $LASTEXITCODE

Write-Host "== 2.x 组合动作 ==" -ForegroundColor Cyan
& $py "$root\scripts\validate.py" (Join-Path $actions "02-v2-clipboard-stats.v2.json") (Join-Path $actions "03-v2-hybrid-csscript.v2.json")
Check "2.x 测试动作校验" $LASTEXITCODE

Write-Host "== 脚本动作 ==" -ForegroundColor Cyan
& $py "$root\scripts\check_script_action.py" (Join-Path $actions "script-selfcheck\SelfCheck.json")
Check "脚本动作静态检查" $LASTEXITCODE

Write-Host "== 自带样例与语料 ==" -ForegroundColor Cyan
& $py "$root\scripts\validate.py" --v1 --examples | Out-Null
Check "examples/v1" $LASTEXITCODE
& $py "$root\scripts\validate.py" --examples | Out-Null
Check "examples/v2" $LASTEXITCODE
& $py "$root\scripts\check_corpus.py" --quiet | Out-Null
Check "106 真实动作回归" $LASTEXITCODE

if ($Build) {
    Write-Host "== 构建并运行脚本动作（会写入本机 Quicker） ==" -ForegroundColor Yellow
    $selfJson = Join-Path $actions "script-selfcheck\SelfCheck.json"
    $selfAction = Get-Content -LiteralPath $selfJson -Raw -Encoding UTF8 | ConvertFrom-Json
    $actionId = $selfAction.ActionId
    if ([string]::IsNullOrWhiteSpace($actionId)) {
        Write-Host "SelfCheck.json 没有固定 ActionId，无法自动运行验证。" -ForegroundColor Red
        $script:fail++
    } else {
        $marker = Join-Path $env:TEMP "quicker-master-selfcheck.txt"
        if (Test-Path -LiteralPath $marker) { Remove-Item -LiteralPath $marker -Force }

        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root "scripts\build.ps1") -JsonPath $selfJson
        Check "构建 SelfCheck.json" $LASTEXITCODE

        if ($LASTEXITCODE -eq 0) {
            & "C:\Program Files\Quicker\QuickerStarter.exe" -c120 "runaction:$actionId" | Out-Null
            Check "运行 SelfCheck" $LASTEXITCODE
            Start-Sleep -Milliseconds 800

            if (Test-Path -LiteralPath $marker) {
                $digestLine = Get-Content -LiteralPath $marker -Encoding UTF8 | Where-Object { $_ -like "digest=*" } | Select-Object -First 1
                $actual = ($digestLine -replace '^digest=', '').Trim()
                $sha = [System.Security.Cryptography.SHA256]::Create()
                $expected = ([System.BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes("quicker-master")))).Replace("-", "").ToLower()
                if ($actual -eq $expected) { Check "SelfCheck SHA256 输出" 0 }
                else {
                    Write-Host "  期望 $expected" -ForegroundColor DarkGray
                    Write-Host "  实际 $actual" -ForegroundColor DarkGray
                    Check "SelfCheck SHA256 输出" 1
                }
            } else {
                Check "SelfCheck 输出文件" 1
            }
        }
    }
}

Write-Host ""
if ($fail -eq 0) {
    Write-Host "全部检查通过。" -ForegroundColor Green
    if (-not $Build) { Write-Host "未执行真实构建；需要时加 -Build。" -ForegroundColor DarkGray }
    exit 0
} else {
    Write-Host "有 $fail 项未通过。" -ForegroundColor Red
    exit 1
}
