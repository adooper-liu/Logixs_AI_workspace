# JMP COM probe 2: late-bound member existence tests + RunScript smoke test
$ErrorActionPreference = 'Continue'
$out = 'D:\Logixs_AI_workspace\logs\jmp-com-probe2.txt'
function W([string]$s) { Add-Content -Path $out -Value $s -Encoding utf8 }
Set-Content -Path $out -Value "=== probe2 $(Get-Date -Format o) ===" -Encoding utf8

function Test-Member($Obj, [string]$Name, $Args) {
  try {
    $r = $Obj.GetType().InvokeMember($Name, [System.Reflection.BindingFlags]::InvokeMethod -bor [System.Reflection.BindingFlags]::GetProperty, $null, $Obj, $Args)
    return "OK: $r"
  } catch [System.Reflection.TargetInvocationException] {
    $inner = $_.Exception.InnerException
    $hr = ('0x{0:X8}' -f $inner.HResult)
    # 0x80020003 = DISP_E_MEMBERNOTFOUND, 0x80020006 = DISP_E_UNKNOWNNAME
    if ($hr -eq '0x80020003' -or $hr -eq '0x80020006' -or $inner.Message -match 'unknown name|member not found') { return "ABSENT" }
    return "PRESENT(err $hr`: $($inner.Message))"
  } catch {
    $hr = ('0x{0:X8}' -f $_.Exception.HResult)
    if ($hr -eq '0x80020003' -or $hr -eq '0x80020006' -or $_.Exception.Message -match 'unknown name|member not found') { return "ABSENT" }
    return "PRESENT?(err $hr`: $($_.Exception.Message))"
  }
}

try {
  $jmp = New-Object -ComObject 'JMP.Application'
  W "CONNECT OK"
  foreach ($n in @('RunScript','OpenDocument','CreateDocument','Quit','GetUniqueDocumentName','Documents','Visible','Version','Caption','Name','Interactive','GetJSLVariableValue','SetJSLVariableValue')) {
    $a = if ($n -in @('RunScript','OpenDocument','CreateDocument','GetUniqueDocumentName','GetJSLVariableValue','SetJSLVariableValue')) { @('x') } else { @() }
    W ("APP {0,-22} -> {1}" -f $n, (Test-Member $jmp $n $a))
  }
  # Documents collection
  try {
    $docs = $jmp.GetType().InvokeMember('Documents', 'GetProperty', $null, $jmp, $null)
    W "Documents collection obtained"
    foreach ($n in @('Count','Item','Open','Add')) { W ("  DOCS {0,-10} -> {1}" -f $n, (Test-Member $docs $n @('x'))) }
    try { W ("  DOCS.Count = " + $docs.Count) } catch { W ("  DOCS.Count err: " + $_.Exception.Message) }
  } catch { W "Documents property FAILED: $($_.Exception.Message)" }

  # RunScript smoke test: JSL writes a marker file (forward slashes in JSL paths)
  $marker = 'D:/Logixs_AI_workspace/logs/jmp-jsl-marker.txt'
  if (Test-Path $marker) { Remove-Item $marker -Force }
  $jsl = 'Save Text File("{0}", "hello from JSL " || Char(Today()));' -f $marker
  try {
    $jmp.RunScript($jsl) | Out-Null
    Start-Sleep -Seconds 2
    if (Test-Path $marker) { W ("RUNSCRIPT SMOKE TEST OK: " + (Get-Content $marker -Raw)) } else { W "RunScript returned but marker file missing" }
  } catch { W ("RunScript call FAILED: " + $_.Exception.Message + " | inner: " + $_.Exception.InnerException.Message) }

  # try to quit the background instance we launched
  try { $jmp.Quit() } catch { W ("Quit err: " + $_.Exception.Message) }
} catch {
  W "CONNECT FAILED: $($_.Exception.Message)"
}
W ("jmp process after probe: " + ((Get-Process -Name Jmp -ErrorAction SilentlyContinue | Measure-Object).Count))
W '=== end ==='
