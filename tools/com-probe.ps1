$ErrorActionPreference = 'Stop'
$out = 'D:\Logix _aii\logs\com-probe.txt'
function W([string]$s) { Add-Content -Path $out -Value $s -Encoding utf8 }
Set-Content -Path $out -Value "=== probe $(Get-Date -Format o) ===" -Encoding utf8

try {
  $ai = New-Object -ComObject 'Illustrator.Application'
  W "CONNECT OK"
  W "Version : $($ai.Version)"
  W "Name    : $($ai.Name)"
  W "Path    : $($ai.Path)"
  W "Locale  : $($ai.Locale)"
  W "Visible : $($ai.Visible)"
  W "Docs    : $($ai.Documents.Count)"
  W "--- methods mentioning JavaScript/Script/Execute ---"
  $ai.PSObject.Methods | Where-Object { $_.Name -match 'JavaScript|Script|Execute|Run' } | ForEach-Object { W ("METHOD " + $_.Name) }
  W "--- property names (first 40) ---"
  $ai.PSObject.Properties | Select-Object -First 40 | ForEach-Object { W ("PROP " + $_.Name + " : " + $_.TypeNameOfValue) }
} catch {
  W "CONNECT FAILED: $($_.Exception.GetType().FullName): $($_.Exception.Message)"
}
W '=== end ==='
