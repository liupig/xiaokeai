# Local rebuild only. Production library import is separate.
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work/temp,runtime/textures,review |Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path
$env:PYTHONUTF8='1'
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Assert-DajiBuild { if($LASTEXITCODE -ne 0){throw "Build exited with $LASTEXITCODE"} }
Copy-Item ../v7/work/finalrig.pkl work

Copy-Item ../v7/runtime/textures/*.png runtime/textures
python work/cache37.py
Assert-DajiBuild
& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/studio.py -- native
Assert-DajiBuild
& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/turn.py -- v37 draft
Assert-DajiBuild
python work/sculpt8.py
Assert-DajiBuild
& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/studio.py -- gray
Assert-DajiBuild

& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/studio.py -- look
Assert-DajiBuild
python work/export.py
Assert-DajiBuild
python ../../skill-kit/xiaokeai-character-studio/scripts/audit_pmx_zip.py Daji-PMX.zip >review/audit.json
Assert-DajiBuild
../../../backend/.venv/Scripts/python.exe work/test_import.py >review/import.txt
Assert-DajiBuild
python work/check.py
Assert-DajiBuild
& $bl -b --factory-startup --python-exit-code 1 -P work/verify.py
Assert-DajiBuild
python work/alignment.py
Assert-DajiBuild
foreach($v in 'v7','v8'){
 $pass=if($v -eq 'v7'){'base'}else{'look'}
 foreach($mode in 'clay',$pass){
  & $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/turn.py -- $v $mode
  Assert-DajiBuild
 }
}
& ./work/sheets.ps1

& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/orbit.py *>work/orbit.log
Assert-DajiBuild
ffmpeg -y -v error -framerate 24 -start_number 0 -i 'work/temp/orbit/f%03d.png' -an -vf "tpad=start_duration=0.5:stop_duration=1.25:start_mode=clone:stop_mode=clone,format=yuv420p" -c:v libx264 -crf 15 -preset fast -movflags +faststart review/Daji-V8-profile.mp4
Assert-DajiBuild
ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of default=nw=1 review/Daji-V8-profile.mp4
