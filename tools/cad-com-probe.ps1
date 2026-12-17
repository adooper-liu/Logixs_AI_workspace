$ErrorActionPreference = 'Stop'
$out = 'D:\Logixs_AI_workspace\logs\cad-com-probe.txt'
function W([string]$s) { Add-Content -Path $out -Value $s -Encoding utf8 }
Set-Content -Path $out -Value "=== probe $(Get-Date -Format o) ===" -Encoding utf8

try {
  $acad = New-Object -ComObject 'AutoCAD.Application'
  W "CONNECT OK"
  W "Version : $($acad.Version)"
  W "Name    : $($acad.Name)"
  W "Caption : $($acad.Caption)"
  W "Visible : $($acad.Visible)"
  W "Docs    : $($acad.Documents.Count)"
  W "--- property names (first 40) ---"
  $acad.PSObject.Properties | Select-Object -First 40 | ForEach-Object { W ("PROP " + $_.Name + " : " + $_.TypeNameOfValue) }
} catch {
  W "CONNECT FAILED: $($_.Exception.GetType().FullName): $($_.Exception.Message)"
}
W '=== end ==='
