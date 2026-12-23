# Rebuild from the approved local V9 source. Does not modify any live card.
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work/temp,runtime/textures,review |Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path
$env:PYTHONUTF8='1'
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Invoke-DajiBlender([string]$script,[string]$log,[string[]]$options){
 & $bl -b -t 7 --factory-startup --python-exit-code 1 -P "work/$script.py" -- @options *> "work/$log.log"
 if($LASTEXITCODE -ne 0){Get-Content "work/$log.log" -Tail 15;throw $log}
 Write-Output "$log complete"
}
Copy-Item ../v9/work/finalrig.pkl work
Copy-Item ../v9/runtime/textures/*.png runtime/textures
python work/chin.py studies refined.dat
if($LASTEXITCODE){throw 'Studies failed'}
Invoke-DajiBlender studies studies @('test','clay')
Invoke-DajiBlender studies tone @('test','look')
python work/chin.py F
if($LASTEXITCODE){throw 'Sculpt failed'}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender turn clay @('v10','clay')
Invoke-DajiBlender turn old @('v9','study')
Invoke-DajiBlender studio look @('look')
Invoke-DajiBlender turn study @('v10','study')
Invoke-DajiBlender turn hero @('v10','look')
Invoke-DajiBlender verify verify @()
Invoke-DajiBlender tilt raised @('test','look')
function Assert-DajiBuild { if($LASTEXITCODE -ne 0){throw "Build exited with $LASTEXITCODE"} }
python work/export.py
Assert-DajiBuild
python ../../skill-kit/xiaokeai-character-studio/scripts/audit_pmx_zip.py Daji-PMX.zip >review/audit.json
Assert-DajiBuild
../../../backend/.venv/Scripts/python.exe work/test_import.py >review/import.txt
Assert-DajiBuild
python work/check.py
Assert-DajiBuild
python work/alignment.py
Assert-DajiBuild
python work/check_lip_pmx.py
Assert-DajiBuild
foreach($name in 'three','side','stage','match','sixty','left','clay45','clay-talk','clay-light'){ Copy-Item "../v9/review/v9-$name.png" review }
& ./work/sheets.ps1
Invoke-DajiBlender orbit orbit @()
ffmpeg -y -v error -framerate 24 -start_number 0 -i 'work/temp/orbit/f%03d.png' -an -vf "tpad=start_duration=0.5:stop_duration=1:start_mode=clone:stop_mode=clone,format=yuv420p" -c:v libx264 -crf 15 -preset fast -movflags +faststart review/Daji-V10-chin.mp4
if($LASTEXITCODE){throw 'Encoding failed'}
ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of default=nw=1 review/Daji-V10-chin.mp4
ffmpeg -v error -i review/Daji-V10-chin.mp4 -f null -
if($LASTEXITCODE){throw 'Decoding failed'}
& ./work/compare.ps1
