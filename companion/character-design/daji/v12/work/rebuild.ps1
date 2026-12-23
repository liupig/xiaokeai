# Rebuild from the local V11 source. Does not modify any live card.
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
Copy-Item ../v11/work/finalrig.pkl work
Copy-Item ../v11/runtime/textures/*.png runtime/textures
Copy-Item ../v11/review/v11-*.png review
Copy-Item ../v11/review/*-reference.png review

Invoke-DajiBlender fixed base @('v11','look')
python work/portrait.py refined.dat
if($LASTEXITCODE){throw "sculpt"}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender turn grayImages @('v12','clay')
python work/portrait.py look.dat
if($LASTEXITCODE){throw 'face'}

Invoke-DajiBlender shade_neck neck @()
Invoke-DajiBlender studio look @('look')
Invoke-DajiBlender fit fit @('v12','look')
Invoke-DajiBlender gaze gaze @('v12','look')
Invoke-DajiBlender fixed lookImages @('v12','look')
Invoke-DajiBlender turn study @('v12','study')
Invoke-DajiBlender turn hero @('v12','look')
Invoke-DajiBlender verify verify @()
Invoke-DajiBlender tilt up11 @('v11','look')
Invoke-DajiBlender tilt up12 @('v12','look')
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
python work/pmx_match.py
Assert-DajiBuild
python work/profile_check.py
Assert-DajiBuild
python work/check_lip_pmx.py
Assert-DajiBuild
foreach($name in 'three','side','stage','match','sixty','left','clay45','clay-talk','clay-light'){ Copy-Item "../v11/review/v11-$name.png" review }
& ./work/sheets.ps1
Invoke-DajiBlender orbit orbit @()
ffmpeg -y -v error -framerate 24 -start_number 0 -i 'work/temp/orbit/f%03d.png' -an -vf "tpad=start_duration=0.5:stop_duration=1:start_mode=clone:stop_mode=clone,format=yuv420p" -c:v libx264 -crf 15 -preset fast -movflags +faststart review/Daji-V12-chin.mp4
if($LASTEXITCODE){throw 'Encoding failed'}
ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of default=nw=1 review/Daji-V12-chin.mp4
ffmpeg -v error -i review/Daji-V12-chin.mp4 -f null -
if($LASTEXITCODE){throw 'Decoding failed'}
& ./work/compare.ps1
