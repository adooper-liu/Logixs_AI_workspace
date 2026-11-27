$ErrorActionPreference = 'SilentlyContinue'
$log = 'D:\Logixs_AI_workspace\_scan\admin_audit.log'
Set-Content -Path $log -Value ("=== 提权审计 $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===") -Encoding UTF8
function L($m) { Add-Content -Path $log -Value $m -Encoding UTF8 }

function DirSize($p) {
    if (-not (Test-Path $p)) { return 'not-exist' }
    $s = (Get-ChildItem $p -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    return ('{0:N2} GB' -f ($s/1GB))
}

L '---- 1. 系统还原 / 卷影副本 ----'
$vs = vssadmin list shadowstorage 2>&1
foreach ($line in $vs) { L ('  ' + $line) }
L ('  卷影副本数量: ' + (@(vssadmin list shadows 2>&1 | Select-String '卷影副本 ID|Shadow Copy ID').Count))

L '---- 2. System Volume Information ----'
L ('  ' + (DirSize 'C:\System Volume Information'))

L '---- 3. WindowsApps（ACL 受限）----'
L ('  ' + (DirSize 'C:\Program Files\WindowsApps'))

L '---- 4. 其他 ACL 受限/易漏目录 ----'
foreach ($p in 'C:\Windows\CSC','C:\Windows\LiveKernelReports','C:\Windows\Minidump','C:\Windows\ServiceProfiles','C:\Windows\Panther','C:\Windows\Temp','C:\ProgramData\Microsoft\Windows\WER','C:\Users\All Users','C:\$Recycle.Bin') {
    L ('  {0,-45} {1}' -f $p, (DirSize $p))
}

L '---- 5. 实际磁盘占用对比 ----'
$d = Get-PSDrive C
L ('  Used: {0:N2} GB   Free: {1:N2} GB' -f ($d.Used/1GB), ($d.Free/1GB))
L 'DONE'
