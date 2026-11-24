param(
  [string]$Exe = 'C:\Program Files\Adobe\Adobe Illustrator 2026\Support Files\Contents\Windows\Illustrator.exe',
  [string]$LogDir = 'D:\Logix _aii\logs'
)

$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$log = Join-Path $LogDir 'illustrator-keepalive.log'

function Write-Log([string]$msg) {
  $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'), $msg
  Add-Content -Path $log -Value $line -Encoding utf8
}

Write-Log "start; exe=$Exe exists=$(Test-Path $Exe)"

if (-not (Get-Process -Name Illustrator -ErrorAction SilentlyContinue)) {
  try {
    $p = Start-Process -FilePath $Exe -PassThru
    Write-Log "Start-Process ok pid=$($p.Id)"
  } catch {
    Write-Log "Start-Process FAILED: $($_.Exception.Message)"
  }
} else {
  Write-Log 'Illustrator already running'
}

$ticks = 0
while ($true) {
  Start-Sleep -Seconds 5
  $ticks++
  $proc = Get-Process -Name Illustrator -ErrorAction SilentlyContinue
  if (-not $proc) {
    Write-Log "Illustrator NOT running (tick $ticks) - exiting"
    break
  }
  if ($ticks % 12 -eq 0) {
    Write-Log ("alive pid={0} title='{1}' mem={2:N0}MB" -f $proc.Id, $proc.MainWindowTitle, ($proc.WorkingSet64 / 1MB))
  }
}
