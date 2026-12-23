# Local rebuild only. Production library import is separate.
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work/temp,runtime/textures,review |Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path
$env:PYTHONUTF8='1'
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Assert-DajiBuild { if($LASTEXITCODE -ne 0){throw "Build exited with $LASTEXITCODE"} }
Copy-Item ../v6/work/finalrig.pkl work

Copy-Item ../v6/runtime/textures/*.png runtime/textures
python work/sculpt7.py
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
foreach($v in 'v6','v7'){
 $pass=if($v -eq 'v6'){'base'}else{'look'}
 foreach($mode in 'clay',$pass){
  & $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/turn.py -- $v $mode
  Assert-DajiBuild
 }
}
& ./work/sheets.ps1
