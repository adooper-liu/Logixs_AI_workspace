# JMP COM probe: connect via JMP.Application and dump capabilities
$ErrorActionPreference = 'Continue'
$out = 'D:\Logixs_AI_workspace\logs\jmp-com-probe.txt'
function W([string]$s) { Add-Content -Path $out -Value $s -Encoding utf8 }
Set-Content -Path $out -Value "=== probe $(Get-Date -Format o) ===" -Encoding utf8

try {
  $jmp = New-Object -ComObject 'JMP.Application'
  W "CONNECT OK"
  W "Name    : $($jmp.Name)"
  W "Caption : $($jmp.Caption)"
  W "Version : $($jmp.Version)"
  W "Visible : $($jmp.Visible)"
  try { W "Docs    : $($jmp.Documents.Count)" } catch { W "Docs    : n/a ($($_.Exception.Message))" }
  W "--- JMP.Application properties/methods ---"
  try {
    $typeLib = $jmp.GetType()
    # For COM objects, enumerate via IDispatch reflection
    $idinfo = [System.Runtime.InteropServices.Marshal]::GetIDispatchForObject($jmp)
    [System.Runtime.InteropServices.Marshal]::Release($idinfo) | Out-Null
  } catch {}
  # dump what PowerShell can see
  $jmp.PSObject.Properties | Select-Object -First 60 | ForEach-Object { W ("PROP " + $_.Name + " : " + $_.TypeNameOfValue) }
  W "--- try common members ---"
  foreach ($m in @('RunScript','SubmitScript','Evaluate','GetJSL','CreateJSL','DoScript','RunJSL','Visible','Quit','Documents','Open','GetVariableValue')) {
    try { $null = $jmp.PSObject.Methods[$m]; W "MEMBER $m : $($null -ne $jmp.PSObject.Methods[$m])" } catch { W "MEMBER $m : err" }
  }
} catch {
  W "CONNECT FAILED: $($_.Exception.GetType().FullName): $($_.Exception.Message)"
}
W '=== end ==='
