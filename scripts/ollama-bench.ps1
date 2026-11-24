param(
  [string]$Model = 'qwen3.5:9b',
  [int]$Ctx = 16384,
  [int]$Predict = 256,
  [int]$FillerTimes = 40,
  [string]$Base = 'http://127.0.0.1:11434',
  [string]$Tag = ''
)

$ErrorActionPreference = 'Stop'
$filler = ('短视频带货的核心是选品、脚本节奏和完播率三者匹配。' * $FillerTimes)
$body = @{
  model   = $Model
  stream  = $false
  options = @{ num_ctx = $Ctx; num_predict = $Predict; temperature = 0.3 }
  messages = @(
    @{ role = 'system'; content = '你是资深短视频运营，回答简洁、结论先行。' },
    @{ role = 'user';   content = "背景资料：$filler`n`n请用三句话总结上述资料，并给出一条可执行的选题建议。" }
  )
} | ConvertTo-Json -Depth 8

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$r = Invoke-RestMethod -Uri "$Base/api/chat" -Method Post -Body $body -ContentType 'application/json' -TimeoutSec 600
$wall = $sw.Elapsed.TotalSeconds

$peCount = [double]$r.prompt_eval_count
$peDur   = [double]$r.prompt_eval_duration / 1e9
$evCount = [double]$r.eval_count
$evDur   = [double]$r.eval_duration / 1e9
$loadDur = [double]$r.load_duration / 1e9

$prefill = if ($peDur -gt 0) { $peCount / $peDur } else { 0 }
$decode  = if ($evDur -gt 0) { $evCount / $evDur } else { 0 }

$label = if ($Tag) { $Tag } else { "$Model ctx=$Ctx" }
[pscustomobject]@{
  Tag           = $label
  ctx           = $Ctx
  prompt_tokens = [int]$peCount
  prefill_tok_s = [math]::Round($prefill, 1)
  gen_tokens    = [int]$evCount
  decode_tok_s  = [math]::Round($decode, 2)
  load_s        = [math]::Round($loadDur, 2)
  wall_s        = [math]::Round($wall, 1)
} | Format-List
