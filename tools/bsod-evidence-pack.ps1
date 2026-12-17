# =============================================================================
# bsod-evidence-pack.ps1 — 蓝屏送修证据打包
# 收集：蓝屏事件时间线 / WER 蓝屏报告 / 内存诊断历史 / 硬件与内存档案 /
#       第三方内核驱动 / 崩溃转储清单，输出 报告.md + 报告.html + 报告.pdf + evidence/
# 用法（普通 PowerShell 窗口运行，脚本会自动请求管理员权限）：
#   powershell -ExecutionPolicy Bypass -File .\bsod-evidence-pack.ps1
# 可选参数：
#   -OutDir <目录>      输出位置（默认桌面）
#   -IncludeFullDump    附带 C:\Windows\MEMORY.DMP（约 3.8GB，慎用）
#   -SkipMsInfo         跳过 msinfo32 系统信息导出（省时）
# =============================================================================

param(
    [string]$OutDir = "$env:USERPROFILE\Desktop",
    [switch]$IncludeFullDump,
    [switch]$SkipMsInfo
)

$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ---- 绝对路径常量 ----
$MinidumpDir   = 'C:\Windows\Minidump'
$FullDumpFile  = 'C:\Windows\MEMORY.DMP'
$WerArchiveDir = "$env:ProgramData\Microsoft\Windows\WER\ReportArchive"
$MsInfoExe     = "$env:SystemRoot\System32\msinfo32.exe"

# ---- 管理员自提权（读 Minidump / WER 报告需要管理员） ----
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$isAdmin  = (New-Object Security.Principal.WindowsPrincipal($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    $argList = @('-ExecutionPolicy','Bypass','-NoProfile','-File',('"{0}"' -f $PSCommandPath))
    foreach ($k in $PSBoundParameters.Keys) {
        if ($PSBoundParameters[$k] -is [System.Management.Automation.SwitchParameter]) { $argList += ('-{0}' -f $k) }
        else { $argList += ('-{0}' -f $k); $argList += ('"{0}"' -f $PSBoundParameters[$k]) }
    }
    try {
        Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList ($argList -join ' ') -ErrorAction Stop
        Write-Host '>> 已请求管理员权限，请在 UAC 弹窗点「是」，新窗口会自动继续。'
    } catch {
        Write-Host '!! 无法弹出 UAC 提权窗口（可能被安全策略/沙箱拦截）。'
        Write-Host '   请手动打开一个「普通 PowerShell 窗口」，运行：'
        Write-Host ('   powershell -ExecutionPolicy Bypass -File "{0}"' -f $PSCommandPath)
    }
    exit
}

# ---- 输出目录 ----
$stamp = Get-Date -Format 'yyyyMMdd_HHmm'
$dir   = Join-Path $OutDir ('BSOD证据_{0}' -f $stamp)
$evDir = Join-Path $dir 'evidence'
New-Item -ItemType Directory -Force -Path $dir, $evDir, (Join-Path $evDir 'minidumps'), (Join-Path $evDir 'wer_reports') | Out-Null
Write-Host ">> 输出目录: $dir"

# ---- 报告数据容器 ----
$sections = New-Object System.Collections.ArrayList
function Add-Section { param([string]$Title) $s = @{Title = $Title; Items = (New-Object System.Collections.ArrayList)}; [void]$sections.Add($s); return $s }
function Add-Para     { param($s, [string]$Text) [void]$s.Items.Add(@{Type = 'p'; Text = $Text}) }
function Add-Table    { param($s, [string[]]$Head, $Rows) [void]$s.Items.Add(@{Type = 'table'; Head = $Head; Rows = $Rows}) }

# 常见蓝屏码 → 名称
$BugcheckNames = @{
 '0x1E'  = 'KMODE_EXCEPTION_NOT_HANDLED'
 '0x3B'  = 'SYSTEM_SERVICE_EXCEPTION'
 '0x7F'  = 'UNEXPECTED_KERNEL_MODE_TRAP（参数8=双重错误）'
 '0x7E'  = 'SYSTEM_THREAD_EXCEPTION_NOT_HANDLED'
 '0xE3'  = 'RESOURCE_NOT_OWNED'
 '0x139' = 'KERNEL_SECURITY_CHECK_FAILURE'
 '0x50'  = 'PAGE_FAULT_IN_NONPAGED_AREA'
 '0x0A'  = 'IRQL_NOT_LESS_OR_EQUAL'
 '0xD1'  = 'DRIVER_IRQL_NOT_LESS_OR_EQUAL'
 '0x124' = 'WHEA_UNCORRECTABLE_ERROR'
 '0x133' = 'DPC_WATCHDOG_VIOLATION'
 '0x116' = 'VIDEO_TDR_FAILURE'
 '0x9F'  = 'DRIVER_POWER_STATE_FAILURE'
 '0x1A'  = 'MEMORY_MANAGEMENT'
 '0xC2'  = 'BAD_POOL_CALLER'
 '0xC5'  = 'DRIVER_CORRUPTED_EXPOOL'
 '0x109' = 'CRITICAL_STRUCTURE_CORRUPTION'
 '0xF5'  = 'FLTMGR_FILE_SYSTEM'
 '0xEF'  = 'CRITICAL_PROCESS_DIED'
}

# ================= 1. 系统与硬件档案 =================
$cs    = Get-CimInstance Win32_ComputerSystem
$bios  = Get-CimInstance Win32_BIOS
$os    = Get-CimInstance Win32_OperatingSystem
$cpu   = Get-CimInstance Win32_Processor | Select-Object -First 1
$gpus  = Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name
$ram   = Get-CimInstance Win32_PhysicalMemory
$disks = Get-PhysicalDisk

$sec = Add-Section '一、系统与硬件档案'
$totalRamGB = [math]::Round((($ram | Measure-Object Capacity -Sum).Sum) / 1GB)
Add-Table $sec @('项目','内容') @(
    @('机型',        ('{0} {1}' -f $cs.Manufacturer, $cs.Model)),
    @('主机编号 SN', [string]$bios.SerialNumber),
    @('BIOS',        ('{0}（{1:yyyy-MM-dd}）' -f $bios.SMBIOSBIOSVersion, $bios.ReleaseDate)),
    @('CPU',         [string]$cpu.Name),
    @('显卡',        ($gpus -join '；')),
    @('操作系统',    ('{0} {1}（内部版本 {2}）' -f $os.Caption, $os.OSArchitecture, $os.BuildNumber)),
    @('物理内存总量', ('{0} GB' -f $totalRamGB)),
    @('硬盘',        (($disks | ForEach-Object { '{0}（{1}，健康状态：{2}）' -f $_.FriendlyName, $_.MediaType, $_.HealthStatus }) -join '；'))
)
$ramRows = New-Object System.Collections.ArrayList
foreach ($m in $ram) { [void]$ramRows.Add(@($m.DeviceLocator, $m.Manufacturer, $m.PartNumber.Trim(), ('{0} GB' -f [math]::Round($m.Capacity/1GB)), ('{0} MHz' -f $m.ConfiguredClockSpeed))) }
Add-Table $sec @('槽位','品牌','型号','容量','运行频率') @($ramRows)
$diskRows = New-Object System.Collections.ArrayList
foreach ($d in $disks) { [void]$diskRows.Add(@($d.FriendlyName, [string]$d.MediaType, [string]$d.HealthStatus, ('{0:N0} GB' -f ($d.Size/1GB)))) }
Add-Table $sec @('磁盘','类型','健康状态','容量') @($diskRows)

# ================= 2. 蓝屏时间线（近90天） =================
$start = (Get-Date).AddDays(-90)
$ev41  = Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; Id=41; StartTime=$start} -ErrorAction SilentlyContinue
$sec   = Add-Section '二、蓝屏/异常断电时间线（近90天）'
$tlRows = New-Object System.Collections.ArrayList
$tlData = New-Object System.Collections.ArrayList
foreach ($e in ($ev41 | Sort-Object TimeCreated -Descending)) {
    $x = [xml]$e.ToXml(); $d = @{}
    if ($x.Event.EventData) { $x.Event.EventData.Data | ForEach-Object { $d[$_.Name] = $_.'#text' } }
    $code = 0; if ($d['BugcheckCode']) { $code = [int]$d['BugcheckCode'] }
    $hex = ''; $name = ''
    if ($code -gt 0) {
        $hex = '0x{0:X2}' -f $code
        $name = $BugcheckNames[$hex]; if (-not $name) { $name = '（未收录代码）' }
    }
    $codeText = if ($hex) { '{0} {1}' -f $hex, $name } else { '—（无蓝屏码，硬断电）' }
    [void]$tlRows.Add(@($e.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss'), $codeText, [string]$d['BugcheckParameter1']))
    [void]$tlData.Add([pscustomobject]@{ 时间 = $e.TimeCreated; 蓝屏码 = $hex; 名称 = $name; 参数1 = [string]$d['BugcheckParameter1']; 参数2 = [string]$d['BugcheckParameter2'] })
}
$cnt6008 = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='EventLog'; Id=6008; StartTime=$start} -ErrorAction SilentlyContinue | Measure-Object).Count
if ($ev41) {
    $dist = ($tlData | Where-Object { $_.蓝屏码 } | Group-Object 蓝屏码 | Sort-Object Count -Descending | ForEach-Object { '{0}（{1}次）' -f $_.Name, $_.Count })
    Add-Para $sec ('近90天异常重启（Kernel-Power 41）共 {0} 次，其中带蓝屏码 {1} 次；另发生意外关机（事件6008）{2} 次。' -f ($ev41 | Measure-Object).Count, ($tlData | Where-Object { $_.蓝屏码 } | Measure-Object).Count, $cnt6008)
    if ($dist) { Add-Para $sec ('蓝屏代码分布：' + ($dist -join '，')) }
    Add-Table $sec @('发生时间','蓝屏代码','参数1') @($tlRows)
} else {
    Add-Para $sec '近90天无异常重启记录。'
}
$tlData | Export-Csv (Join-Path $evDir 'crash_events.csv') -NoTypeInformation -Encoding UTF8

# ================= 3. WER 蓝屏错误报告 =================
$wer = Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WER-SystemErrorReporting'; Id=1001; StartTime=$start} -ErrorAction SilentlyContinue | Sort-Object TimeCreated -Descending
$sec = Add-Section '三、WER 蓝屏错误报告（含转储文件位置）'
if ($wer) {
    $werRows = New-Object System.Collections.ArrayList
    $msgData = New-Object System.Collections.ArrayList
    foreach ($e in $wer) {
        $m    = [string]$e.Message
        $code = [regex]::Match($m, '0x[0-9A-Fa-f]{8,}').Value
        $dump = [regex]::Match($m, '[A-Za-z]:\\Windows\\[^\s，。；]+').Value
        $rid  = [regex]::Match($m, '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}').Value
        [void]$werRows.Add(@($e.TimeCreated.ToString('yyyy-MM-dd HH:mm'), $code, $dump, $rid))
        [void]$msgData.Add([pscustomobject]@{ 时间 = $e.TimeCreated; 完整消息 = $m })
    }
    Add-Table $sec @('时间','错误代码','转储文件','报告ID') @($werRows)
    $msgData | Export-Csv (Join-Path $evDir 'wer_bsod_messages.csv') -NoTypeInformation -Encoding UTF8
} else {
    Add-Para $sec '未找到 WER 蓝屏报告记录。'
}

# ================= 4. 内存诊断历史 =================
$mdEvents = Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-MemoryDiagnostics-Results'} -MaxEvents 10 -ErrorAction SilentlyContinue
$sec = Add-Section '四、Windows 内存诊断历史'
if ($mdEvents) {
    $mdRows = New-Object System.Collections.ArrayList
    foreach ($e in $mdEvents) { [void]$mdRows.Add(@($e.TimeCreated.ToString('yyyy-MM-dd HH:mm'), [string]$e.Message)) }
    Add-Table $sec @('时间','结果') @($mdRows)
} else {
    Add-Para $sec '未找到内存诊断记录。'
}
Add-Para $sec '注：Windows 内存诊断对 DDR5 边缘性不稳定检出率低，"未检测到错误"不能排除内存故障，建议以 MemTest86 完整 4 轮为准。'

# ================= 5. 第三方内核驱动 =================
$allDrv = Get-CimInstance Win32_PnPSignedDriver
$tp = $allDrv | Where-Object { $_.DeviceName -and $_.DriverProviderName -and ($_.DriverProviderName -notmatch '^Microsoft') } | Sort-Object DeviceName -Unique
$sec = Add-Section '五、第三方内核驱动清单（非微软）'
# 报告表格里过滤掉 Intel 芯片组总线占位项（PCI 根端口/LPC/SMBus/SPI 等，日期为 1968 的是无意义占位），完整清单仍保留在 CSV
$noisePat = 'PCI Express Root Port|LPC Controller|Shared SRAM|SMBus|SPI \(flash\)|PCIe RC'
$tpShown = $tp | Where-Object { $_.DeviceName -notmatch $noisePat }
$drvRows = New-Object System.Collections.ArrayList
foreach ($d in $tpShown) { [void]$drvRows.Add(@([string]$d.DeviceName, [string]$d.DriverVersion, $(if ($d.DriverDate) { ([datetime]$d.DriverDate).ToString('yyyy-MM-dd') } else { '' }), [string]$d.DriverProviderName)) }
Add-Table $sec @('设备','版本','日期','提供商') @($drvRows)
Add-Para $sec ('注：Intel 芯片组总线节点（PCI 根端口/LPC/SMBus 等）已从表格略去，完整 {0} 条清单见 evidence\third_party_drivers.csv。' -f $tp.Count)
$tp | Select-Object DeviceName, DriverVersion, DriverDate, DriverProviderName, InfName | Export-Csv (Join-Path $evDir 'third_party_drivers.csv') -NoTypeInformation -Encoding UTF8

# ================= 6. 崩溃转储文件 =================
$sec = Add-Section '六、崩溃转储文件'
$dumpRows = New-Object System.Collections.ArrayList
$mini = Get-ChildItem $MinidumpDir -Filter '*.dmp' -ErrorAction SilentlyContinue
foreach ($f in $mini) {
    Copy-Item $f.FullName (Join-Path $evDir 'minidumps') -Force
    [void]$dumpRows.Add(@($f.Name, ('{0:N1} MB' -f ($f.Length/1MB)), $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm'), '已拷贝至 evidence\minidumps'))
}
$full = Get-Item $FullDumpFile -ErrorAction SilentlyContinue
if ($full) {
    $note = '未拷贝（加 -IncludeFullDump 参数可附带）'
    if ($IncludeFullDump) { Copy-Item $full.FullName (Join-Path $evDir 'MEMORY.DMP') -Force; $note = '已拷贝至 evidence\' }
    [void]$dumpRows.Add(@($full.Name, ('{0:N1} GB' -f ($full.Length/1GB)), $full.LastWriteTime.ToString('yyyy-MM-dd HH:mm'), $note))
}
if ($dumpRows.Count -gt 0) { Add-Table $sec @('文件','大小','时间','说明') @($dumpRows) } else { Add-Para $sec '未找到转储文件。' }

# ================= 7. WER ReportArchive 蓝屏报告文件 =================
$sec = Add-Section '七、WER 报告文件（ReportArchive）'
$werDirs = Get-ChildItem $WerArchiveDir -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like '*BlueScreen*' -or $_.Name -like 'Kernel_*' } |
    Where-Object { $_.LastWriteTime -gt (Get-Date).AddDays(-120) } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 40
$copied = 0
foreach ($wd in $werDirs) {
    $dst = Join-Path (Join-Path $evDir 'wer_reports') $wd.Name
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    # 只拷文本类文件（.wer/.txt/.xml/.csv），跳过可能存在的 .dmp 大文件
    Get-ChildItem $wd.FullName -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.wer','.txt','.xml','.csv' } | Copy-Item -Destination $dst -Force
    $copied++
}
Add-Para $sec ('已拷贝 {0} 份蓝屏报告目录至 evidence\wer_reports（.wer 为文本文件，内含崩溃时加载的模块与调用栈，可直接查看）。' -f $copied)

# ================= 8. msinfo32 系统信息导出 =================
if (-not $SkipMsInfo) {
    if (Test-Path $MsInfoExe) {
        $nfo = Join-Path $evDir 'msinfo32.nfo'
        Write-Host '>> 导出 msinfo32 系统信息（约 20-60 秒）...'
        Start-Process $MsInfoExe -ArgumentList ('/nfo "{0}"' -f $nfo) -Wait
    }
}

# ================= 渲染 Markdown =================
$md = New-Object System.Collections.ArrayList
[void]$md.Add('# 蓝屏故障送修证据报告'); [void]$md.Add('')
[void]$md.Add(('> 生成时间：{0:yyyy-MM-dd HH:mm}　|　机型：{1} {2}　|　主机编号：{3}' -f (Get-Date), $cs.Manufacturer, $cs.Model, [string]$bios.SerialNumber)); [void]$md.Add('')
foreach ($s in $sections) {
    [void]$md.Add(('## ' + $s.Title)); [void]$md.Add('')
    foreach ($it in $s.Items) {
        if ($it.Type -eq 'p') { [void]$md.Add($it.Text); [void]$md.Add('') }
        else {
            [void]$md.Add('| ' + ($it.Head -join ' | ') + ' |')
            [void]$md.Add('|' + (($it.Head | ForEach-Object { '---' }) -join '|') + '|')
            foreach ($r in $it.Rows) { [void]$md.Add('| ' + (($r | ForEach-Object { [string]$_ }) -join ' | ') + ' |') }
            [void]$md.Add('')
        }
    }
}
$mdPath = Join-Path $dir '蓝屏证据报告.md'
($md -join "`r`n") | Out-File $mdPath -Encoding utf8

# ================= 渲染 HTML =================
function Esc([string]$t) { $t -replace '&','&amp;' -replace '<','&lt;' -replace '>','&gt;' }
$h = New-Object System.Collections.ArrayList
[void]$h.Add('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>蓝屏故障送修证据报告</title><style>')
[void]$h.Add('body{font-family:"Microsoft YaHei",sans-serif;max-width:960px;margin:24px auto;color:#222;line-height:1.6}h1{font-size:22px}h2{font-size:17px;border-bottom:2px solid #4a7de0;padding-bottom:4px;margin-top:28px}table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}th,td{border:1px solid #bbb;padding:5px 8px;text-align:left;word-break:break-all}th{background:#eef3fc}p{font-size:14px}@page{margin:18mm}')
[void]$h.Add('</style></head><body><h1>蓝屏故障送修证据报告</h1>')
[void]$h.Add(('<p>生成时间：{0:yyyy-MM-dd HH:mm}　|　机型：{1} {2}　|　主机编号：<b>{3}</b></p>' -f (Get-Date), $cs.Manufacturer, $cs.Model, [string]$bios.SerialNumber))
foreach ($s in $sections) {
    [void]$h.Add('<h2>' + (Esc $s.Title) + '</h2>')
    foreach ($it in $s.Items) {
        if ($it.Type -eq 'p') { [void]$h.Add('<p>' + (Esc $it.Text) + '</p>') }
        else {
            [void]$h.Add('<table><tr>' + (($it.Head | ForEach-Object { '<th>' + (Esc $_) + '</th>' }) -join '') + '</tr>')
            foreach ($r in $it.Rows) { [void]$h.Add('<tr>' + (($r | ForEach-Object { '<td>' + (Esc ([string]$_)) + '</td>' }) -join '') + '</tr>') }
            [void]$h.Add('</table>')
        }
    }
}
[void]$h.Add('</body></html>')
$htmlPath = Join-Path $dir '蓝屏证据报告.html'
($h -join "`r`n") | Out-File $htmlPath -Encoding utf8

# ================= PDF（Edge 无头打印） =================
$edge = @("$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe", "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$pdfPath = Join-Path $dir '蓝屏证据报告.pdf'
if ($edge) {
    Write-Host '>> 生成 PDF（Edge 无头打印）...'
    $uri = ([System.Uri]$htmlPath).AbsoluteUri
    Start-Process $edge -ArgumentList ('--headless=new --disable-gpu --print-to-pdf="{0}" "{1}"' -f $pdfPath, $uri) -Wait
}
if (-not (Test-Path $pdfPath)) { Write-Host '!! PDF 未生成：直接打开 HTML 用浏览器「打印 → 另存为 PDF」即可' }

# ================= 收尾 =================
Write-Host ''
Write-Host ('完成！证据包：{0}' -f $dir)
Write-Host ('包含：蓝屏证据报告.md / .html{0} + evidence\（事件CSV、WER报告、第三方驱动、minidumps{1}）' -f $(if (Test-Path $pdfPath) { ' / .pdf' } else { '' }), $(if ($IncludeFullDump) { '、MEMORY.DMP' } else { '（不含完整转储）' }))
Invoke-Item $dir
