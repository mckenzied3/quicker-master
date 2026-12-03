param(
    [Parameter(Mandatory=$true)]
    [string]$WrenchId
)

# 把本机「QK 扳手」动作 ID 写入技能根目录的 config.json。
# 用法：powershell -ExecutionPolicy Bypass -File scripts\set_wrench.ps1 -WrenchId <guid>

$ErrorActionPreference = "Stop"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$WrenchId = $WrenchId.Trim()
if ($WrenchId -notmatch '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$') {
    throw "WrenchId 不是合法 GUID：$WrenchId"
}

$ConfigPath = Join-Path -Path (Split-Path $PSScriptRoot -Parent) -ChildPath "config.json"
$config = @{ wrench_action_id = $WrenchId }
if (Test-Path -LiteralPath $ConfigPath) {
    try {
        $existing = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($existing) {
            foreach ($p in $existing.PSObject.Properties) { $config[$p.Name] = $p.Value }
            $config["wrench_action_id"] = $WrenchId
        }
    } catch { }
}

$json = $config | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($ConfigPath, $json + [Environment]::NewLine, $Utf8NoBom)
Write-Host "已写入 $ConfigPath" -ForegroundColor Green
Write-Host "wrench_action_id = $WrenchId"
