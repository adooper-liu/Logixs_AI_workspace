<#
  AutoCAD bridge client
  ---------------------
  Sends one request to the running cad-bridge daemon and prints the result.

  Examples:
    pwsh -File .\tools\cad.ps1 -Action ping
    pwsh -File .\tools\cad.ps1 -Action info
    pwsh -File .\tools\cad.ps1 -Action stats
    pwsh -File .\tools\cad.ps1 -Action lisp -Code '(setq f (open *CB-RESULT* "w")) (write-line (getvar "ACADVER") f) (close f)'
    pwsh -File .\tools\cad.ps1 -Action lispfile -LspFile .\work\cad-probe.lsp
    pwsh -File .\tools\cad.ps1 -Action sendcommand -Cmd 'ZOOM E '
#>
param(
  [string]$Code,
  [string]$LspFile,
  [string]$Cmd,
  [ValidateSet('lisp', 'lispfile', 'sendcommand', 'ping', 'info', 'stats', 'quit')]
  [string]$Action,
  [string]$Root = 'D:\Logixs_AI_workspace',
  [int]$TimeoutSec = 180
)

$ErrorActionPreference = 'Stop'

$reqDir = Join-Path $Root 'bridge\cad\requests'
$resDir = Join-Path $Root 'bridge\cad\results'
New-Item -ItemType Directory -Force -Path $reqDir, $resDir | Out-Null

if (-not $Action) {
  $Action = if ($LspFile) { 'lispfile' } elseif ($Code) { 'lisp' } elseif ($Cmd) { 'sendcommand' } else { 'ping' }
}

$id = 'c' + (Get-Date -Format 'yyyyMMddHHmmssfff') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 6))
$req = [ordered]@{ id = $id; action = $Action }

switch ($Action) {
  'lisp' {
    if (-not $Code) { throw 'action lisp needs -Code' }
    $req['code'] = $Code
  }
  'lispfile' {
    if (-not $LspFile) { throw 'action lispfile needs -LspFile' }
    $req['file'] = (Resolve-Path -LiteralPath $LspFile).Path
  }
  'sendcommand' {
    if (-not $Cmd) { throw 'action sendcommand needs -Cmd' }
    $req['cmd'] = $Cmd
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
