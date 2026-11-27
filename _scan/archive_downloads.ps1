$ErrorActionPreference = 'SilentlyContinue'
$src = 'C:\Users\adoop\Downloads'
$dst = 'D:\_Downloads_Archive\2026-11-25'
New-Item -ItemType Directory -Path $dst -Force | Out-Null

$moved = @()
$freed = 0

# 规则：顶层 ≥200MB 的安装包/压缩包，排除今天在用的 Minitab
$files = Get-ChildItem $src -File -Force |
    Where-Object { $_.Length -ge 200MB -and $_.Extension -match '^\.(exe|zip|msi|whl|apk|iso|7z|rar)$' -and $_.Name -notmatch 'Minitab' }

foreach ($f in $files) {
    $gb = [math]::Round($f.Length/1GB, 2)
    try {
        Move-Item $f.FullName (Join-Path $dst $f.Name) -Force -ErrorAction Stop
        $moved += [pscustomobject]@{ 文件 = $f.Name; GB = $gb }
        $freed += $f.Length
    } catch { Write-Output ("移动失败: {0} -> {1}" -f $f.Name, $_.Exception.Message) }
}

# 已解压且对应的安装包也归档的大目录
foreach ($d in 'PS2026','ollama-windows-amd64','Persepolis') {
    $p = Join-Path $src $d
    if (Test-Path $p) {
        $s = (Get-ChildItem $p -Recurse -File -Force | Measure-Object Length -Sum).Sum
        try {
            Move-Item $p (Join-Path $dst $d) -Force -ErrorAction Stop
            $moved += [pscustomobject]@{ 文件 = "$d\ (目录)"; GB = [math]::Round($s/1GB,2) }
            $freed += $s
        } catch { Write-Output ("移动失败: {0} -> {1}" -f $d, $_.Exception.Message) }
    }
}

$moved | Sort-Object GB -Descending | Format-Table -AutoSize
Write-Output ("---- 归档 {0} 项，共 {1} GB -> {2}" -f $moved.Count, [math]::Round($freed/1GB,2), $dst)
Write-Output ("---- C 盘空闲: {0} GB" -f [math]::Round((Get-PSDrive C).Free/1GB,2))
Write-Output ("---- Downloads 剩余: {0} GB" -f [math]::Round((((Get-ChildItem $src -Recurse -File -Force | Measure-Object Length -Sum).Sum)/1GB),2))
