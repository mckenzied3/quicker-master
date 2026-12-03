# Quicker 剪贴板步骤工具（Windows PowerShell 5.1+）
#
# 用途：读写 Quicker 的剪贴板自定义格式 "quicker-action-steps"，
#       用于「在编辑器里 Ctrl+V 直接粘贴一段步骤」。
#
# 因为该格式的字节布局没有公开文档，脚本做成两步：
#   1) 校准：先在 Quicker 动作编辑器里复制一段步骤，然后 -List / -Dump 看 Quicker 自己写进去的是什么。
#   2) 写入：把内容按同样的字节布局发回去：-Send 文件。
#
# 用法：
#   powershell -ExecutionPolicy Bypass -File paste_steps.ps1 -List
#   powershell -ExecutionPolicy Bypass -File paste_steps.ps1 -Dump -Out clip.bin
#   powershell -ExecutionPolicy Bypass -File paste_steps.ps1 -Send 我的动作.steps.json
#
# 注意：-Send 会覆盖剪贴板当前内容并清空格式列表。默认写 UTF-8 JSON + 结尾 NUL；
#       若校准发现 Quicker 用的是 UTF-16（Dump 里能看到 0x00 与字符交替），加 -Utf16。

param(
    [switch]$List,
    [switch]$Dump,
    [string]$Send,
    [string]$Out,
    [switch]$Utf16,
    [string]$FormatName = "quicker-action-steps"
)

$ErrorActionPreference = "Stop"

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public static class QkClip
{
    [DllImport("user32.dll", SetLastError = true)] public static extern bool OpenClipboard(IntPtr hWndNewOwner);
    [DllImport("user32.dll", SetLastError = true)] public static extern bool CloseClipboard();
    [DllImport("user32.dll", SetLastError = true)] public static extern bool EmptyClipboard();
    [DllImport("user32.dll", SetLastError = true)] public static extern IntPtr GetClipboardData(uint uFormat);
    [DllImport("user32.dll", SetLastError = true)] public static extern IntPtr SetClipboardData(uint uFormat, IntPtr hMem);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint RegisterClipboardFormat(string lpszFormat);
    [DllImport("user32.dll", SetLastError = true)] public static extern int GetClipboardFormatName(uint format, StringBuilder lpszFormatName, int cchMaxCount);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint EnumClipboardFormats(uint format);
    [DllImport("user32.dll", SetLastError = true)] public static extern bool IsClipboardFormatAvailable(uint format);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern IntPtr GlobalAlloc(uint uFlags, UIntPtr dwBytes);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern IntPtr GlobalLock(IntPtr hMem);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern bool GlobalUnlock(IntPtr hMem);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern UIntPtr GlobalSize(IntPtr hMem);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern IntPtr GlobalFree(IntPtr hMem);

    public const uint GMEM_MOVEABLE = 0x0002;

    public static string FormatNameOf(uint fmt)
    {
        var sb = new StringBuilder(512);
        int n = GetClipboardFormatName(fmt, sb, sb.Capacity);
        return n > 0 ? sb.ToString() : "";
    }

    public static byte[] ReadFormat(uint fmt)
    {
        IntPtr h = GetClipboardData(fmt);
        if (h == IntPtr.Zero) return null;
        UIntPtr size = GlobalSize(h);
        long len = (long)size.ToUInt64();
        if (len <= 0 || len > 32 * 1024 * 1024) return null;
        IntPtr p = GlobalLock(h);
        if (p == IntPtr.Zero) return null;
        var buf = new byte[len];
        Marshal.Copy(p, buf, 0, (int)len);
        GlobalUnlock(h);
        return buf;
    }

    public static bool WriteFormat(uint fmt, byte[] data)
    {
        IntPtr h = GlobalAlloc(GMEM_MOVEABLE, (UIntPtr)data.Length);
        if (h == IntPtr.Zero) return false;
        IntPtr p = GlobalLock(h);
        if (p == IntPtr.Zero) { GlobalFree(h); return false; }
        Marshal.Copy(data, 0, p, data.Length);
        GlobalUnlock(h);
        if (SetClipboardData(fmt, h) == IntPtr.Zero) { GlobalFree(h); return false; }
        return true;   // 成功后所有权归系统，不要 GlobalFree
    }
}
"@

function Open-Clip {
    for ($i = 0; $i -lt 10; $i++) {
        if ([QkClip]::OpenClipboard([IntPtr]::Zero)) { return }
        Start-Sleep -Milliseconds 120
    }
    throw "打开剪贴板失败（可能被其它程序占用），稍后重试。"
}

# ---------------- -List ----------------
if ($List) {
    Open-Clip
    try {
        $found = @()
        $fmt = 0
        while (($fmt = [QkClip]::EnumClipboardFormats($fmt)) -ne 0) {
            $name = [QkClip]::FormatNameOf($fmt)
            if ($name -and ($name -match 'quicker' -or $name -match 'action' -or $name -match 'step')) {
                $found += [pscustomobject]@{ Format = $fmt; Name = $name }
            }
        }
    } finally { [QkClip]::CloseClipboard() | Out-Null }

    if ($found.Count -eq 0) {
        Write-Host "没有找到 quicker 相关剪贴板格式。"
        Write-Host "→ 先在 Quicker 动作编辑器里复制一段步骤（Ctrl+C），再运行本脚本。"
    } else {
        $found | Format-Table -AutoSize
    }
    return
}

# ---------------- -Dump ----------------
if ($Dump) {
    $target = [QkClip]::RegisterClipboardFormat($FormatName)
    Open-Clip
    try {
        if (-not [QkClip]::IsClipboardFormatAvailable($target)) {
            Write-Host "剪贴板里没有格式 $FormatName。"
            Write-Host "→ 先在编辑器里复制一段步骤，再运行 -Dump。"
            return
        }
        $bytes = [QkClip]::ReadFormat($target)
    } finally { [QkClip]::CloseClipboard() | Out-Null }

    if (-not $bytes) { Write-Host "读取失败（数据为空或过大）。"; return }
    Write-Host ("格式 {0}，{1} 字节" -f $FormatName, $bytes.Length)
    $hasNul = ($bytes -contains 0)
    $utf8 = [Text.Encoding]::UTF8.GetString($bytes).TrimEnd([char]0)
    $utf16 = $null
    try { $utf16 = [Text.Encoding]::Unicode.GetString($bytes).TrimEnd([char]0) } catch { $utf16 = $null }
    Write-Host "含 0x00 字节: $hasNul"
    Write-Host "--- 按 UTF-8 解出来的前 600 字 ---"
    Write-Host $utf8.Substring(0, [Math]::Min(600, $utf8.Length))
    if ($utf16 -and ($utf16.Length -lt $utf8.Length) -and ($utf16 -match '^\s*[\{\[]')) {
        Write-Host "--- 按 UTF-16 解出来更像 JSON，前 600 字 ---"
        Write-Host $utf16.Substring(0, [Math]::Min(600, $utf16.Length))
    }
    if ($Out) {
        $outFull = if ([IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path (Get-Location).Path $Out }
        [IO.File]::WriteAllBytes($outFull, $bytes)
        Write-Host ("已保存原始字节到 {0}（可作为 -Send 的输入，逐字节回放）" -f $outFull)
    }
    return
}

# ---------------- -Send ----------------
if ($Send) {
    $path = (Resolve-Path -LiteralPath $Send).Path
    if ($path -like '*.bin') {
        $bytes = [IO.File]::ReadAllBytes($path)
        Write-Host "按原始字节发送（$($bytes.Length) 字节）"
    } else {
        $text = [IO.File]::ReadAllText($path, [Text.Encoding]::UTF8)
        if ($Utf16) {
            $bytes = [Text.Encoding]::Unicode.GetBytes($text + [char]0)
            Write-Host "按 UTF-16 + NUL 发送（$($bytes.Length) 字节）"
        } else {
            $bytes = [Text.Encoding]::UTF8.GetBytes($text + [char]0)
            Write-Host "按 UTF-8 + NUL 发送（$($bytes.Length) 字节）"
        }
    }

    $fmt = [QkClip]::RegisterClipboardFormat($FormatName)
    Open-Clip
    try {
        if (-not [QkClip]::EmptyClipboard()) { throw "清空剪贴板失败。" }
        if (-not [QkClip]::WriteFormat($fmt, $bytes)) { throw "写入剪贴板格式失败。" }
    } finally { [QkClip]::CloseClipboard() | Out-Null }

    Write-Host "已写入剪贴板格式 $FormatName。现在到 Quicker 动作编辑器里 Ctrl+V。"
    Write-Host "若要能同时粘贴到记事本，可加 -Dump 校验一遍字节是否与 Quicker 自己写入时一致。"
    return
}

Write-Host "用法：-List | -Dump [-Out clip.bin] | -Send <文件> [-Utf16]"
Write-Host "建议流程：编辑器里复制一段步骤 → -List 看格式名 → -Dump -Out clip.bin 校准 → -Send 你的文件"
