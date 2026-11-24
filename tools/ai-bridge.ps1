<#
  Illustrator bridge daemon
  -------------------------
  Runs OUTSIDE the DSH file sandbox (Illustrator crashes when started inside it),
  keeps Illustrator alive, connects through COM, and executes requests dropped
  into bridge\requests\*.json, writing results to bridge\results\<id>.json.

  Request JSON:  { "id": "...", "action": "ping|info|jsx|jsxfile|quit", "code": "...", "file": "..." }
  Result  JSON:  { "id": "...", "ok": true|false, "result": "...", "error": "...", "ms": 123 }
#>
param(
  [string]$Root = 'D:\Logix _aii',
  [string]$Exe  = 'C:\Program Files\Adobe\Adobe Illustrator 2026\Support Files\Contents\Windows\Illustrator.exe',
  [int]$PollMs  = 600
)

$ErrorActionPreference = 'Continue'

$logs   = Join-Path $Root 'logs'
$reqDir = Join-Path $Root 'bridge\requests'
$resDir = Join-Path $Root 'bridge\results'
$done   = Join-Path $Root 'bridge\processed'
foreach ($d in @($logs, $reqDir, $resDir, $done)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

$logFile = Join-Path $logs 'bridge.log'
function Write-Log([string]$m) {
  Add-Content -Path $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) -Encoding utf8
}

function Ensure-Illustrator {
  if (-not (Get-Process -Name Illustrator -ErrorAction SilentlyContinue)) {
    Write-Log 'launching Illustrator'
    try { Start-Process -FilePath $Exe | Out-Null } catch { Write-Log "launch failed: $($_.Exception.Message)" }
    for ($i = 0; $i -lt 90; $i++) {
      Start-Sleep -Milliseconds 1000
      if (Get-Process -Name Illustrator -ErrorAction SilentlyContinue) { break }
    }
    Start-Sleep -Seconds 5
  }
}

function Connect-Ai {
  try { return (New-Object -ComObject 'Illustrator.Application') }
  catch { Write-Log "COM connect failed: $($_.Exception.Message)"; return $null }
}

Write-Log '=== bridge starting ==='
Ensure-Illustrator
$ai = Connect-Ai
if ($ai) {
  Write-Log ("connected: version={0} locale={1} docs={2}" -f $ai.Version, $ai.Locale, $ai.Documents.Count)
  try { $ai.UserInteractionLevel = -1; Write-Log 'UserInteractionLevel = DONTDISPLAYALERTS' } catch { Write-Log "could not set UserInteractionLevel: $($_.Exception.Message)" }
} else {
  Write-Log 'no connection yet, retrying in loop'
}

$heartbeat = Join-Path $Root 'bridge\heartbeat.json'
$seq = 0

while ($true) {
  $seq++

  if (-not $ai) {
    Start-Sleep -Seconds 2
    Ensure-Illustrator
    $ai = Connect-Ai
    if ($ai) { try { $ai.UserInteractionLevel = -1 } catch {} ; Write-Log 'reconnected' }
    continue
  }

  # heartbeat every ~5s so the client can tell the daemon is alive
  if ($seq % 8 -eq 0) {
    $ilPid = (Get-Process -Name Illustrator -ErrorAction SilentlyContinue | Select-Object -First 1).Id
    $hb = [ordered]@{
      ts       = (Get-Date).ToString('o')
      bridgePid = $PID
      ilPid    = $ilPid
      version  = $ai.Version
      docs     = $ai.Documents.Count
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
          $result = "Illustrator $($ai.Version) | locale=$($ai.Locale) | docs=$($ai.Documents.Count) | pid=$((Get-Process -Name Illustrator -ErrorAction SilentlyContinue | Select-Object -First 1).Id)"
        }
        'info' {
          $docs = @()
          for ($i = 1; $i -le $ai.Documents.Count; $i++) {
            $d = $ai.Documents.Item($i)
            $docs += [ordered]@{ index = $i; name = $d.Name; path = $d.FullName; artboards = $d.Artboards.Count }
          }
          $result = ([ordered]@{ version = $ai.Version; locale = $ai.Locale; documents = $docs } | ConvertTo-Json -Depth 6 -Compress)
        }
        'jsx' {
          $code = if ($req.file) { Get-Content -Path ([string]$req.file) -Raw -Encoding utf8 } else { [string]$req.code }
          $result = [string]$ai.DoJavaScript($code)
        }
        'jsxfile' {
          $result = [string]$ai.DoJavaScriptFile([string]$req.file)
        }
        'quit' {
          $ai.Quit()
          $result = 'quit'
          $ai = $null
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
