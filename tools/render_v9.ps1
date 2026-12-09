# tools/render_v9.ps1 - Phase 9 final lyric re-split end-to-end delivery
#   1) AfterFX.exe -r  -> ae_project/dadadada_deepseek_v9.aep
#   2) aerender.exe    -> ProRes temp mov
#   3) ffmpeg -map 0:v:0 -map 1:a:0 -dn -map_metadata -1 -> out/dadadada_deepseek_v9_1080p.mp4
# usage: powershell -ExecutionPolicy Bypass -File tools\render_v9.ps1 [-Start 0] [-End 5245] [-Test]
#        [-SkipAep] [-SkipRender]
param(
    [int]$Start = 0,
    [int]$End = 5245,
    [string]$AeDir = $env:AE_DIR,
    [switch]$Test,
    [switch]$SkipAep,
    [switch]$SkipRender
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $AeDir) {
    $candidates = @(
        'C:\Program Files\Adobe\Adobe After Effects 2022\Support Files',
        'C:\Program Files\Adobe\Adobe After Effects 2023\Support Files',
        'C:\Program Files\Adobe\Adobe After Effects 2024\Support Files',
        'C:\Program Files\Adobe\Adobe After Effects 2025\Support Files'
    )
    $AeDir = ($candidates | Where-Object { Test-Path (Join-Path $_ 'AfterFX.exe') } | Select-Object -First 1)
}
if (-not $AeDir -or -not (Test-Path (Join-Path $AeDir 'AfterFX.exe'))) {
    throw "Adobe After Effects not found. Pass -AeDir '<Support Files path>' or set env AE_DIR."
}
$afterfx = Join-Path $AeDir 'AfterFX.exe'
$ae = Join-Path $AeDir 'aerender.exe'
$jsx = Join-Path $root 'ae_project\build_dadadada_aep_v9.jsx'
$aep = Join-Path $root 'ae_project\dadadada_deepseek_v9.aep'
$ffmpegCmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
$ffmpeg = if ($env:FFMPEG_PATH) { $env:FFMPEG_PATH } elseif ($ffmpegCmd) { $ffmpegCmd.Source } else { throw "ffmpeg not found in PATH. Install ffmpeg or set env FFMPEG_PATH." }
$outDir = Join-Path $root 'out'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$tmp = if ($Test) { Join-Path $outDir 'test_render_v9.mov' } else { Join-Path $outDir '_tmp_render_v9.mov' }
$finalName = if ($Test) { 'test_v9_1080p.mp4' } else { 'dadadada_deepseek_v9_1080p.mp4' }
$final = Join-Path $outDir $finalName
$buildLog = Join-Path $root 'ae_project\build_log_v9.txt'

# ------------------------------------------------------------------ 1) rebuild the AEP
if (-not $SkipAep) {
    Get-Process AfterFX, aerender -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    if (Test-Path $buildLog) { Remove-Item $buildLog -Force }
    if (Test-Path $aep) { Remove-Item $aep -Force }
    $sw0 = [Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $afterfx -ArgumentList @('-r', $jsx) -PassThru
    try { $p | Wait-Process -Timeout 1200 } catch { Write-Host "AfterFX still running after 1200s" }
    # the jsx ends with app.quit(); wait for the file to be flushed either way
    for ($i = 0; $i -lt 90; $i++) {
        if ((Test-Path $aep) -and ((Get-Item $aep).Length -gt 1MB)) { break }
        Start-Sleep -Seconds 2
    }
    $sw0.Stop()
    Get-Process AfterFX -ErrorAction SilentlyContinue | Stop-Process -Force
    if (-not (Test-Path $aep)) { throw "AfterFX did not save $aep (see $buildLog)" }
    Write-Host ("AEP built in {0:N1}s -> {1} ({2:N0} bytes)" -f $sw0.Elapsed.TotalSeconds, $aep, (Get-Item $aep).Length)
    if (Test-Path $buildLog) { Get-Content $buildLog | Select-Object -Last 12 }
}
if (-not (Test-Path $aep)) { throw "missing aep $aep" }

# ------------------------------------------------------------------ 2) aerender
if (-not $SkipRender) {
    if (Test-Path $tmp) { Remove-Item $tmp -Force }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $prevEA = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $ae -project $aep -comp "Dadadada_DeepSeek_v9_Main" -s $Start -e $End -output $tmp 2>&1 |
        Tee-Object -FilePath (Join-Path $outDir 'aerender_v9_log.txt')
    $aeCode = $LASTEXITCODE
    $ErrorActionPreference = $prevEA
    $sw.Stop()
    Write-Host ("aerender exit={0} elapsed={1:N1}s" -f $aeCode, $sw.Elapsed.TotalSeconds)
    if (-not (Test-Path $tmp)) { throw "render produced nothing" }
    Write-Host ("render bytes = {0:N0}" -f (Get-Item $tmp).Length)
}

$verifyOnly = $false
if (-not (Test-Path $tmp)) {
    if ($SkipRender -and (Test-Path $final)) {
        $verifyOnly = $true
        Write-Host "verify-only run: re-asserting the existing $final"
    } else {
        throw "no rendered mov at $tmp"
    }
}

# ------------------------------------------------------------------ 3) mux + verify
if (-not $verifyOnly) {
    & $ffmpeg -y -v error -i $tmp -i (Join-Path $root 'source\audio.wav') `
        -map 0:v:0 -map 1:a:0 -dn -map_metadata -1 `
        -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -r 24 `
        -c:a aac -b:a 192k -movflags +faststart -shortest $final
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg mux failed" }
    Write-Host "muxed -> out\$finalName"
    Remove-Item $tmp -Force
    Write-Host "_tmp_render_v9.mov removed"
}
if (Test-Path $tmp) { throw "temporary mov still present at $tmp" }

$ffprobe = Join-Path (Split-Path $ffmpeg) 'ffprobe.exe'
if (Test-Path $ffprobe) {
    $vjson = & $ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames,width,height,r_frame_rate,codec_name,pix_fmt -of json $final
    $ajson = & $ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of json $final
    $sjson = & $ffprobe -v error -show_entries stream=index,codec_type,codec_name -of json $final
    $fjson = & $ffprobe -v error -show_entries format=nb_streams,duration,size -of json $final
    Write-Host "VIDEO: $vjson"
    Write-Host "AUDIO: $ajson"
    Write-Host "FORMAT: $fjson"

    # ---------------------------------------------------------- hard assertions
    $v = ($vjson | ConvertFrom-Json).streams[0]
    $st = ($sjson | ConvertFrom-Json).streams
    $fm = ($fjson | ConvertFrom-Json).format
    $types = @($st | ForEach-Object { $_.codec_type })
    if ([int]$fm.nb_streams -ne 2) { throw "nb_streams != 2 ($($fm.nb_streams))" }
    if ($types[0] -ne 'video' -or $types[1] -ne 'audio') { throw "stream order/typing wrong: $($types -join ',')" }
    if ([int]$v.nb_read_frames -ne 5246) { throw "nb_read_frames != 5246 ($($v.nb_read_frames))" }
    if ([int]$v.width -ne 1920 -or [int]$v.height -ne 1080) { throw "resolution != 1920x1080" }
    if ($v.r_frame_rate -ne '24/1') { throw "fps != 24/1 ($($v.r_frame_rate))" }
    if ($v.codec_name -ne 'h264') { throw "video codec != h264" }
    if ((($ajson | ConvertFrom-Json).streams[0]).codec_name -ne 'aac') { throw "audio codec != aac" }
    Write-Host ("ASSERTIONS PASSED: 2 streams (h264+aac) / {0} frames / {1}x{2} / {3} / {4:N1}s" -f `
        $v.nb_read_frames, $v.width, $v.height, $v.r_frame_rate, [double]$fm.duration)
    Write-Host "VERIFY OK -> out\$finalName"
    exit 0
} else {
    throw "ffprobe missing - cannot assert the deliverable"
}
