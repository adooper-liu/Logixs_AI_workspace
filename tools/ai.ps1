<#
  Illustrator bridge client
  -------------------------
  Sends one request to the running bridge daemon and prints the result.

  Examples:
    pwsh -File .\tools\ai.ps1 -Action ping
    pwsh -File .\tools\ai.ps1 -Action info
    pwsh -File .\tools\ai.ps1 -Code 'app.documents.length'
    pwsh -File .\tools\ai.ps1 -JsxFile .\work\demo.jsx
#>
param(
  [string]$Code,
  [string]$JsxFile,
  [ValidateSet('jsx', 'ping', 'info', 'quit')]
  [string]$Action,
  [string]$Root = 'D:\Logix _aii',
  [int]$TimeoutSec = 180
)

$ErrorActionPreference = 'Stop'

$reqDir = Join-Path $Root 'bridge\requests'
$resDir = Join-Path $Root 'bridge\results'
New-Item -ItemType Directory -Force -Path $reqDir, $resDir | Out-Null

if (-not $Action) {
  $Action = if ($JsxFile) { 'jsx' } elseif ($Code) { 'jsx' } else { 'ping' }
}

$id = 'r' + (Get-Date -Format 'yyyyMMddHHmmssfff') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 6))
$req = [ordered]@{ id = $id; action = $Action }

if ($Action -eq 'jsx') {
  if ($JsxFile) {
    $full = (Resolve-Path -LiteralPath $JsxFile).Path
    $req['file'] = $full
  } elseif ($Code) {
    $req['code'] = $Code
  } else {
    throw 'action jsx needs -Code or -JsxFile'
  }
}

$reqPath = Join-Path $reqDir ($id + '.json')
Set-Content -Path $reqPath -Value ($req | ConvertTo-Json -Compress) -Encoding utf8

$resPath = Join-Path $resDir ($id + '.json')
$deadline = (Get-Date).AddSeconds($TimeoutSec)
while (-not (Test-Path -LiteralPath $resPath)) {
  if ((Get-Date) -gt $deadline) {
    Remove-Item -LiteralPath $reqPath -Force -ErrorAction SilentlyContinue
    throw "timeout after ${TimeoutSec}s waiting for bridge result ($id)"
  }
  Start-Sleep -Milliseconds 250
}

$res = Get-Content -LiteralPath $resPath -Raw -Encoding utf8 | ConvertFrom-Json
Remove-Item -LiteralPath $resPath -Force -ErrorAction SilentlyContinue

if ($res.ok) {
  if ($null -ne $res.result) { Write-Output ([string]$res.result) }
  exit 0
} else {
  Write-Error ("bridge error: " + $res.error)
  exit 1
}
