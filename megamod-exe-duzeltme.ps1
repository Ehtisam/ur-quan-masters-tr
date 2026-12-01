# Fixes a MegaMod 0.8.5 bug that freezes the game on planet surface reports
# written with non-ASCII letters (Turkish, or any other UTF-8 translation).
#
# The bug: src/uqm/planets/report.c, DoDiscoveryReport() passes
# strlen(StrPtr) (bytes) to MakeReport(), which counts characters. A
# two-byte letter makes the count too large, so the report reader walks past
# the end of the text, the log fills with "Invalid UTF8 sequence" and the
# game hangs. The English text is pure ASCII, so it never shows there.
#
# The fix: both "call strlen" instructions in DoDiscoveryReport are pointed
# at utf8StringCount(), which is already in the executable and takes the
# same argument. Eight bytes change. Only the official MegaMod 0.8.5 Windows
# UrQuanMasters.exe is accepted (checked by SHA-256). A backup named
# UrQuanMasters.exe.orig is written next to it.
#
# Usage: put this file in the MegaMod folder and run
#   powershell -ExecutionPolicy Bypass -File megamod-exe-duzeltme.ps1
# or pass the path:  ... -File megamod-exe-duzeltme.ps1 "D:\Games\MegaMod\UrQuanMasters.exe"

param([string]$Exe)

$ErrorActionPreference = 'Stop'

$OrigSha256      = 'E57090D95B7303D03608879ADF2307DF9DD907295FCC0E062F74898CA3C1F325'
$ImageBase       = 0x400000
$TextVa          = 0x1000
$TextRaw         = 0x400
$StrlenThunk     = 0x59BC88
$Utf8StringCount = 0x453360
$CallSites       = @(0x55489D, 0x55494A)

function Get-CallBytes([int]$Site, [int]$Target) {
    [byte[]](@(0xE8) + [BitConverter]::GetBytes([int]($Target - ($Site + 5))))
}

function Test-Bytes([byte[]]$Data, [int]$Offset, [byte[]]$Expected) {
    for ($i = 0; $i -lt $Expected.Length; $i++) {
        if ($Data[$Offset + $i] -ne $Expected[$i]) { return $false }
    }
    $true
}

function Exit-WithPause([int]$Code) {
    if ($Host.Name -eq 'ConsoleHost' -and -not $env:CI) {
        Read-Host 'Press Enter to close' | Out-Null
    }
    exit $Code
}

if (-not $Exe) {
    $candidates = @(
        (Join-Path $PSScriptRoot 'UrQuanMasters.exe'),
        (Join-Path (Get-Location) 'UrQuanMasters.exe')
    )
    $Exe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Exe -or -not (Test-Path $Exe)) {
    Write-Host 'UrQuanMasters.exe not found. Put this script in the MegaMod folder or pass the path to the exe.'
    Exit-WithPause 1
}
$Exe = (Resolve-Path $Exe).Path

if (Get-Process -Name UrQuanMasters -ErrorAction SilentlyContinue) {
    Write-Host 'The game is running. Close it and run this script again.'
    Exit-WithPause 1
}

$data = [IO.File]::ReadAllBytes($Exe)
$offsets = $CallSites | ForEach-Object { $_ - $ImageBase - $TextVa + $TextRaw }

$alreadyPatched = $true
for ($i = 0; $i -lt $CallSites.Count; $i++) {
    if (-not (Test-Bytes $data $offsets[$i] (Get-CallBytes $CallSites[$i] $Utf8StringCount))) {
        $alreadyPatched = $false
    }
}
if ($alreadyPatched) {
    Write-Host "Already fixed: $Exe"
    Exit-WithPause 0
}

$hash = (Get-FileHash -Algorithm SHA256 -Path $Exe).Hash
if ($hash -ne $OrigSha256) {
    Write-Host 'This UrQuanMasters.exe is not the MegaMod 0.8.5 Windows release. Nothing was changed.'
    Exit-WithPause 1
}

for ($i = 0; $i -lt $CallSites.Count; $i++) {
    if (-not (Test-Bytes $data $offsets[$i] (Get-CallBytes $CallSites[$i] $StrlenThunk))) {
        Write-Host 'Unexpected bytes in UrQuanMasters.exe. Nothing was changed.'
        Exit-WithPause 1
    }
    $new = Get-CallBytes $CallSites[$i] $Utf8StringCount
    [Array]::Copy($new, 0, $data, $offsets[$i], $new.Length)
}

$backup = "$Exe.orig"
try {
    if (-not (Test-Path $backup)) { Copy-Item -LiteralPath $Exe -Destination $backup }
    [IO.File]::WriteAllBytes($Exe, $data)
} catch [UnauthorizedAccessException] {
    Write-Host 'No permission to write in the MegaMod folder. Run PowerShell as administrator and try again.'
    Exit-WithPause 1
}

Write-Host "Fixed: $Exe"
Write-Host "Backup: $backup"
Exit-WithPause 0
