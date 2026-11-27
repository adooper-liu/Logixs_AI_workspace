$ErrorActionPreference = 'SilentlyContinue'
$log = 'D:\Logixs_AI_workspace\_scan\full_scan.log'
Set-Content -Path $log -Value ("=== 全盘统计 $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===") -Encoding UTF8
function L($m) { Add-Content -Path $log -Value $m -Encoding UTF8 }

# 包含 System 属性文件，跳过重解析点（junction/symlink 防重复计数）
$opts = New-Object System.IO.EnumerationOptions
$opts.IgnoreInaccessible = $true
$opts.RecurseSubdirectories = $true
$opts.AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint

function Measure-Dir([string]$path) {
    $sum = [long]0; $cnt = 0
    try {
        foreach ($f in [System.IO.Directory]::EnumerateFiles($path, '*', $opts)) {
            try { $fi = New-Object System.IO.FileInfo $f; $sum += $fi.Length; $cnt++ } catch {}
        }
    } catch {}
    return [pscustomobject]@{ Bytes = $sum; Files = $cnt }
}

$grand = [long]0
$rows = @()
foreach ($d in [System.IO.Directory]::EnumerateDirectories('C:\', '*', [System.IO.EnumerationOptions]@{ IgnoreInaccessible = $true; AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint })) {
    $r = Measure-Dir $d
    $grand += $r.Bytes
    $rows += [pscustomobject]@{ Path = $d; GB = [math]::Round($r.Bytes/1GB,2); Files = $r.Files }
    L ('  {0,-32} {1,8:N2} GB  ({2} files)' -f $d, ($r.Bytes/1GB), $r.Files)
}
# 根目录零散文件（含 pagefile 等 System 文件）
$loose = Measure-Dir 'C:\'
L ('  {0,-32} {1,8:N2} GB  ({2} files)' -f '(根目录文件)', ($loose.Bytes/1GB), $loose.Files)
$grand += $loose.Bytes

$d = Get-PSDrive C
L ('---- 文件合计: {0:N2} GB' -f ($grand/1GB))
L ('---- NTFS 已用: {0:N2} GB   空闲: {1:N2} GB' -f ($d.Used/1GB), ($d.Free/1GB))
L ('---- 差额(卷影+MFT+元数据): {0:N2} GB' -f (($d.Used - $grand)/1GB))
L 'DONE'
