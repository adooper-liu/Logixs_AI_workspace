# 基线：把第 8 页（旋律线页）单独导出成 MP4
# 目的：拿到"原作者动画 + 音频"的基准视频，用来判断原动画与演唱的同步程度。
$ErrorActionPreference = 'Stop'

$src = 'D:\Logix_Pms\雪花带来冬天的梦（新教材）.pptx'
$work = 'D:\Logixs_AI_workspace\projects\XuehuaMelodyVideo\产出\work'
$tmpPptx = Join-Path $work 'slide8_only.pptx'
$outMp4 = Join-Path $work 'baseline_slide8.mp4'

$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open($src, $true, $false, $false)
$pres.Slides.Item(8).Copy()
$new = $ppt.Presentations.Add($false)
$new.Slides.Paste()
$new.SaveAs($tmpPptx)
Write-Output "已生成单页副本：$tmpPptx（页数 $($new.Slides.Count)）"

# UseTimingsAndNarrations=$true, DefaultSlideDuration=5, VertResolution=1080, FPS=30, Quality=85
$new.CreateVideo($outMp4, $true, 5, 1080, 30, 85)

$last = -1
while ($true) {
    $st = $new.CreateVideoStatus
    if ($st -ne $last) {
        Write-Output ("  CreateVideoStatus = {0}  大小 {1:N0} KB" -f $st, $(if (Test-Path $outMp4) { (Get-Item $outMp4).Length / 1KB } else { 0 }))
        $last = $st
    }
    if ($st -eq 3) { Write-Output '导出完成'; break }
    if ($st -eq 4) { Write-Output '导出失败'; break }
    Start-Sleep -Seconds 5
}

$new.Close()
$pres.Close()
$ppt.Quit()
Get-Item $outMp4 | Select-Object FullName, @{n='MB';e={[math]::Round($_.Length/1MB,2)}}
