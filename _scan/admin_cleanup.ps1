$ErrorActionPreference = 'SilentlyContinue'
$log = 'D:\Logixs_AI_workspace\_scan\admin_cleanup.log'
Set-Content -Path $log -Value ("=== 提权清理开始 $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===") -Encoding UTF8
function L($m) { Add-Content -Path $log -Value $m -Encoding UTF8 }
function Free { [math]::Round((Get-PSDrive C).Free/1GB,2) }

$before = Free
L ("管理员: {0}" -f ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator))
L ("起始空闲: {0} GB" -f $before)

# ---- 1. 关闭休眠（同时回收 hiberfil.sys） ----
$out = powercfg /h off 2>&1
L ("powercfg /h off -> {0}" -f ($out -join ' '))
Start-Sleep -Seconds 2
L ("hiberfil.sys 仍存在: {0}" -f (Test-Path 'C:\hiberfil.sys'))

# ---- 2. 删除 燕云十六声 ----
$game = 'C:\Program Files\yysls'
if (Test-Path $game) {
    L ("删除目标: {0} (~184 GB)，开始...")
    Get-ChildItem $game -Force -ErrorAction SilentlyContinue | ForEach-Object {
        Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
    }
    Remove-Item $game -Recurse -Force -ErrorAction SilentlyContinue
    L ("游戏目录仍存在: {0}" -f (Test-Path $game))
} else {
    L "游戏目录不存在，跳过"
}

# ---- 3. 清理注册表卸载项 ----
$keys = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\yysls_launcher_uninstall',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\yysls_launcher_uninstall',
    'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\yysls_launcher_uninstall'
)
foreach ($k in $keys) {
    if (Test-Path $k) { Remove-Item $k -Recurse -Force; L ("已删注册表: {0}" -f $k) }
}

# ---- 4. 清理快捷方式 ----
$lnks = @(
    'C:\Users\adoop\Desktop\燕云十六声.lnk',
    'C:\Users\adoop\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\燕云十六声.lnk'
)
foreach ($l in $lnks) {
    if (Test-Path $l) { Remove-Item $l -Force; L ("已删快捷方式: {0}" -f $l) }
}
# 网易启动器残留壳子
foreach ($p in 'C:\Program Files\Netease','C:\Users\adoop\AppData\Local\Netease','C:\ProgramData\Netease') {
    if (Test-Path $p) { L ("保留（可能被其他网易软件共用）: {0}" -f $p) }
}

$after = Free
L ("结束空闲: {0} GB  本轮 +{1} GB" -f $after, [math]::Round($after - $before, 2))
L "DONE"
