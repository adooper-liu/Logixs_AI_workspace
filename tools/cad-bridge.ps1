<#
  AutoCAD bridge daemon
  ---------------------
  Mirrors tools/ai-bridge.ps1 (Illustrator). Keeps AutoCAD alive, connects through COM
  (ProgID AutoCAD.Application), and executes requests dropped into
  bridge\cad\requests\*.json, writing results to bridge\cad\results\<id>.json and a
  heartbeat to bridge\cad\heartbeat.json.

  Request JSON:  { "id": "...", "action": "ping|info|stats|lisp|lispfile|sendcommand|quit",
                   "code": "<lisp source for lisp>",  "file": "<.lsp path for lispfile>",
                   "cmd": "<raw command line for sendcommand>", "max": <entity cap for stats, default 5000>,
                   "waitSec": <max seconds to wait for LISP result file, default 15> }
  Result  JSON:  { "id": "...", "ok": true|false, "result": "...", "error": "...", "ms": 123 }

  LISP result convention: before your code loads, the bridge sets the global *CB-RESULT*
  to a result file path (forward slashes). Write output there:
    (setq f (open *CB-RESULT* "w")) (write-line "answer 42" f) (close f)
  The file is read back as ANSI (system codepage) - keep LISP output ASCII-safe.

  Notes:
  - Start OUTSIDE the DSH file sandbox, in a normal PowerShell window:
      pwsh -File D:\Logixs_AI_workspace\tools\cad-bridge.ps1
  - SendCommand is queued by AutoCAD; avoid interactive commands that wait for input
    (they block the bridge until answered in the AutoCAD window).
  - quit pops a save prompt if drawings have unsaved changes - save first.
#>
param(
  [string]$Root = 'D:\Logixs_AI_workspace',
  [string]$Exe  = 'C:\Program Files\Autodesk\AutoCAD 2026\acad.exe',
  [int]$PollMs  = 600
)

$ErrorActionPreference = 'Continue'

$logs   = Join-Path $Root 'logs'
$reqDir = Join-Path $Root 'bridge\cad\requests'
$resDir = Join-Path $Root 'bridge\cad\results'
$done   = Join-Path $Root 'bridge\cad\processed'
$tmpDir = Join-Path $Root 'bridge\cad\tmp'
foreach ($d in @($logs, $reqDir, $resDir, $done, $tmpDir)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

$logFile = Join-Path $logs 'cad-bridge.log'
function Write-Log([string]$m) {
  Add-Content -Path $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) -Encoding utf8
}

# LISP-safe path: forward slashes
function Lsp-Path([string]$p) { return $p -replace '\\', '/' }

function Ensure-Acad {
  if (-not (Get-Process -Name acad -ErrorAction SilentlyContinue)) {
    Write-Log 'launching AutoCAD'
    try { Start-Process -FilePath $Exe | Out-Null } catch { Write-Log "launch failed: $($_.Exception.Message)" }
    for ($i = 0; $i -lt 120; $i++) {
      Start-Sleep -Milliseconds 1000
      if (Get-Process -Name acad -ErrorAction SilentlyContinue) { break }
    }
    Start-Sleep -Seconds 10
  }
}

function Connect-Acad {
  try { return (New-Object -ComObject 'AutoCAD.Application') }
  catch { Write-Log "COM connect failed: $($_.Exception.Message)"; return $null }
}

function Get-ActiveDoc { try { return $acad.ActiveDocument } catch { return $null } }

function Invoke-Lisp([string]$LspPath, [string]$OutPath, [double]$WaitSec) {
  if (-not (Get-ActiveDoc)) { throw 'no drawing open' }
  if (Test-Path -LiteralPath $OutPath) { Remove-Item -LiteralPath $OutPath -Force }
  $cmd = '(setq *CB-RESULT* "{0}") (load "{1}") ' -f (Lsp-Path $OutPath), (Lsp-Path $LspPath)
  $acad.ActiveDocument.SendCommand($cmd + "`n")
  $deadline = (Get-Date).AddSeconds($WaitSec)
  while (-not (Test-Path -LiteralPath $OutPath)) {
    if ((Get-Date) -gt $deadline) {
      return 'sent (no result file within wait window - LISP did not write *CB-RESULT*)'
    }
    Start-Sleep -Milliseconds 250
  }
  Start-Sleep -Milliseconds 200
  $txt = [System.IO.File]::ReadAllText($OutPath, [System.Text.Encoding]::Default)
  return $txt.TrimEnd()
}

function Do-Stats([int]$Max) {
  $doc = Get-ActiveDoc
  if (-not $doc) { throw 'no drawing open' }
  $ms = $doc.ModelSpace
  $total = $ms.Count
  $scan = [Math]::Min($total, $Max)
  $byType = @{}
  $texts = New-Object System.Collections.Generic.List[string]
  for ($i = 0; $i -lt $scan; $i++) {
    $e = $ms.Item($i)
    $t = [string]$e.ObjectName
    if ($byType.ContainsKey($t)) { $byType[$t]++ } else { $byType[$t] = 1 }
    if (($t -eq 'AcDbText' -or $t -eq 'AcDbMText') -and $texts.Count -lt 200) {
      $s = [string]$e.TextString
      if ($s.Length -gt 120) { $s = $s.Substring(0, 120) }
      $texts.Add($s)
    }
  }
  $layers = @()
  for ($i = 0; $i -lt $doc.Layers.Count; $i++) { $layers += [string]$doc.Layers.Item($i).Name }
  try { $path = [string]$doc.FullName } catch { $path = '' }
  $byTypeObj = [ordered]@{}
  foreach ($k in ($byType.Keys | Sort-Object)) { $byTypeObj[$k] = $byType[$k] }
  return ([ordered]@{
    doc = $doc.Name; path = $path; totalEntities = $total; scanned = $scan
    byType = $byTypeObj; texts = $texts; layers = $layers
  } | ConvertTo-Json -Depth 6 -Compress)
}

Write-Log '=== cad-bridge starting ==='
Ensure-Acad
$acad = Connect-Acad
if ($acad) {
  try { $acad.Visible = $true } catch {}
  Write-Log ("connected: version={0} caption={1} docs={2}" -f $acad.Version, $acad.Caption, $acad.Documents.Count)
} else {
  Write-Log 'no connection yet, retrying in loop'
}

$heartbeat = Join-Path $Root 'bridge\cad\heartbeat.json'
$seq = 0

while ($true) {
  $seq++

  if (-not $acad) {
    Start-Sleep -Seconds 2
    Ensure-Acad
    $acad = Connect-Acad
    if ($acad) { try { $acad.Visible = $true } catch {}; Write-Log 'reconnected' }
    continue
  }

  # heartbeat every ~5s so the client can tell the daemon is alive
  if ($seq % 8 -eq 0) {
    $acadPid = (Get-Process -Name acad -ErrorAction SilentlyContinue | Select-Object -First 1).Id
    $hb = [ordered]@{
      ts       = (Get-Date).ToString('o')
      bridgePid = $PID
      acadPid  = $acadPid
      version  = $acad.Version
      docs     = $acad.Documents.Count
    } | ConvertTo-Json -Compress
    Set-Content -Path $heartbeat -Value $hb -Encoding utf8
  }

  $reqs = Get-ChildItem -Path $reqDir -Filter '*.json' -ErrorAction SilentlyContinue | Sort-Object Name
  foreach ($f in $reqs) {
    $id = $null
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $ok = $true; $result = $null; $errorMsg = $null
    try {
      $req = Get-Content -Path $f.FullName -Raw -Encoding utf8 | ConvertFrom-Json
      $id = [string]$req.id
      switch ([string]$req.action) {
        'ping' {
          $result = "AutoCAD $($acad.Version) | caption=$($acad.Caption) | docs=$($acad.Documents.Count) | pid=$((Get-Process -Name acad -ErrorAction SilentlyContinue | Select-Object -First 1).Id)"
        }
        'info' {
          $docs = @()
          for ($i = 0; $i -lt $acad.Documents.Count; $i++) {
            $d = $acad.Documents.Item($i)
            try { $path = [string]$d.FullName } catch { $path = '' }
            $docs += [ordered]@{ index = $i; name = $d.Name; path = $path; active = $d.Active }
          }
          $result = ([ordered]@{ version = $acad.Version; caption = $acad.Caption; documents = $docs } | ConvertTo-Json -Depth 6 -Compress)
        }
        'stats' {
          $max = 5000; if ($req.max) { $max = [int]$req.max }
          $result = Do-Stats $max
        }
        'lisp' {
          $code = [string]$req.code
          if (-not $code) { throw 'action lisp needs code' }
          $lspPath = Join-Path $tmpDir ($id + '.lsp')
          # UTF-8 without BOM: Set-Content utf8 adds a BOM on Windows PowerShell 5, which breaks (load ...)
          [System.IO.File]::WriteAllText($lspPath, $code, (New-Object System.Text.UTF8Encoding($false)))
          $waitSec = 15; if ($req.waitSec) { $waitSec = [double]$req.waitSec }
          $result = Invoke-Lisp $lspPath (Join-Path $resDir ($id + '.out')) $waitSec
          Remove-Item -Path $lspPath -Force -ErrorAction SilentlyContinue
        }
        'lispfile' {
          $file = [string]$req.file
          if (-not (Test-Path -LiteralPath $file)) { throw "lsp file not found: $file" }
          $waitSec = 15; if ($req.waitSec) { $waitSec = [double]$req.waitSec }
          $result = Invoke-Lisp ((Resolve-Path -LiteralPath $file).Path) (Join-Path $resDir ($id + '.out')) $waitSec
        }
        'sendcommand' {
          $cmd = [string]$req.cmd
          if (-not $cmd) { throw 'action sendcommand needs cmd' }
          $doc = Get-ActiveDoc
          if (-not $doc) { throw 'no drawing open' }
          $doc.SendCommand($cmd)
          $result = 'sent'
        }
        'quit' {
          $acad.Quit()
          $result = 'quit'
          $acad = $null
        }
        default { throw "unknown action: $($req.action)" }
      }
    } catch {
      $ok = $false
      $errorMsg = $_.Exception.Message
      if ($_.Exception.InnerException) { $errorMsg += ' <- ' + $_.Exception.InnerException.Message }
    }
    $sw.Stop()

    $resObj = [ordered]@{
      id      = $id
      ok      = $ok
      result  = $result
      error   = $errorMsg
      ms      = [int]$sw.ElapsedMilliseconds
      at      = (Get-Date).ToString('o')
    }
    $outFile = Join-Path $resDir ("{0}.json" -f $id)
    try { Set-Content -Path $outFile -Value ($resObj | ConvertTo-Json -Depth 6) -Encoding utf8 } catch { Write-Log "result write failed: $($_.Exception.Message)" }
    try { Move-Item -Path $f.FullName -Destination (Join-Path $done $f.Name) -Force } catch { Remove-Item $f.FullName -Force -ErrorAction SilentlyContinue }
    Write-Log ("req {0} action={1} ok={2} ms={3} {4}" -f $id, $req.action, $ok, $sw.ElapsedMilliseconds, $(if ($errorMsg) { "err=$errorMsg" } else { '' }))
  }

  Start-Sleep -Milliseconds $PollMs
}
