param([string]$Root = 'C:\', [int]$Depth = 1, [string]$Out = '')

$opts = New-Object System.IO.EnumerationOptions
$opts.IgnoreInaccessible = $true
$opts.RecurseSubdirectories = $true
$opts.AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint -bor [System.IO.FileAttributes]::System

function Get-DirSize([string]$path) {
    $sum = [long]0
    $cnt = 0
    try {
        foreach ($f in [System.IO.Directory]::EnumerateFiles($path, '*', $opts)) {
            try { $sum += (New-Object System.IO.FileInfo $f).Length; $cnt++ } catch {}
        }
    } catch {}
    return [pscustomobject]@{ Bytes = $sum; Files = $cnt }
}

$results = New-Object System.Collections.Generic.List[object]
$dirs = [System.IO.Directory]::EnumerateDirectories($Root, '*', [System.IO.EnumerationOptions]@{ IgnoreInaccessible = $true; AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint })
foreach ($d in $dirs) {
    $r = Get-DirSize $d
    $results.Add([pscustomobject]@{
        Path = $d
        GB   = [math]::Round($r.Bytes / 1GB, 2)
        Files = $r.Files
    })
    Write-Host ("done: {0}  {1} GB" -f $d, [math]::Round($r.Bytes / 1GB, 2))
}
# top-level loose files
$loose = [long]0
foreach ($f in [System.IO.Directory]::EnumerateFiles($Root, '*', [System.IO.EnumerationOptions]@{ IgnoreInaccessible = $true; AttributesToSkip = 'None' })) {
    try { $loose += (New-Object System.IO.FileInfo $f).Length } catch {}
}
$results.Add([pscustomobject]@{ Path = '(C:\ 根目录零散文件)'; GB = [math]::Round($loose / 1GB, 2); Files = 0 })

$results | Sort-Object GB -Descending | Format-Table -AutoSize
if ($Out) { $results | Sort-Object GB -Descending | Export-Csv -NoTypeInformation -Encoding UTF8 $Out }
