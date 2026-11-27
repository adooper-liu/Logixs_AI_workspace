$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'

function Free { [math]::Round((Get-PSDrive C).Free/1GB,2) }
function SizeOf($p) {
  if (-not (Test-Path $p)) { return 0 }
  [math]::Round(((Get-ChildItem $p -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum)/1GB, 2)
}

$before = Free
Write-Output ("清理前 C 盘空闲: {0} GB" -f $before)
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Output ("管理员权限: {0}" -f $isAdmin)

# 1. pip 缓存（C 盘遗留，实际 pip 已用 D:\Anaconda_envs\cache\pip）
$p = 'C:\Users\adoop\AppData\Local\pip'
if (Test-Path $p) {
  $s = SizeOf $p
  Remove-Item $p -Recurse -Force -ErrorAction SilentlyContinue
  $rest = SizeOf $p
  Write-Output ("[pip]   目标 {0} GB -> 删除后剩余 {1} GB" -f $s, $rest)
}

# 2. npm 缓存（同上，实际在 D:\Anaconda_envs\cache\npm）
$p = 'C:\Users\adoop\AppData\Local\npm-cache'
if (Test-Path $p) {
  $s = SizeOf $p
  Remove-Item $p -Recurse -Force -ErrorAction SilentlyContinue
  $rest = SizeOf $p
  Write-Output ("[npm]   目标 {0} GB -> 删除后剩余 {1} GB" -f $s, $rest)
}

# 3. uv 缓存
$p = 'C:\Users\adoop\AppData\Local\uv\cache'
if (Test-Path $p) {
  $s = SizeOf $p
  Remove-Item $p -Recurse -Force -ErrorAction SilentlyContinue
  $rest = SizeOf $p
  Write-Output ("[uv]    目标 {0} GB -> 删除后剩余 {1} GB" -f $s, $rest)
}

# 4. 用户 Temp（跳过占用中的文件）
$p = 'C:\Users\adoop\AppData\Local\Temp'
$s = SizeOf $p
$ok = 0; $fail = 0
Get-ChildItem $p -Force -ErrorAction SilentlyContinue | ForEach-Object {
  try { Remove-Item $_.FullName -Recurse -Force -ErrorAction Stop; $ok++ }
  catch { $fail++ }
}
Write-Output ("[Temp]  目标 {0} GB -> 剩余 {1} GB  (清理成功 {2} 项 / 占用跳过 {3} 项)" -f $s, (SizeOf $p), $ok, $fail)

# 5. 关闭休眠
if ($isAdmin) {
  $out = powercfg /h off 2>&1
  Write-Output ("[休眠] powercfg /h off -> {0}" -f ($out -join ' '))
} else {
  Write-Output "[休眠] 非管理员，跳过（需提权）"
}

$after = Free
Write-Output ("清理后 C 盘空闲: {0} GB  (本轮 +{1} GB)" -f $after, [math]::Round($after - $before, 2))
