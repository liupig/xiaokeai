# Local rebuild only. Production library import is separate.
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work/temp,runtime/textures,review |Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path
$env:PYTHONUTF8='1'
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Assert-DajiBuild { if($LASTEXITCODE -ne 0){throw "Build exited with $LASTEXITCODE"} }
foreach($i in 'core.pkl','gray.dat','rig.pkl'){
 Copy-Item "../v3/work/$i" "work/$i"
}
Copy-Item ../v3/runtime/textures/*.png runtime/textures
python work/restore4.py
Assert-DajiBuild
& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/studio.py -- gray
Assert-DajiBuild
python work/groom4.py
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
node work/motion-proof.cjs v4
Assert-DajiBuild
foreach($v in 'v3','v4'){
 & $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/compare4.py -- $v
 Assert-DajiBuild
}
& $bl -b -t 7 --factory-startup --python-exit-code 1 -P work/posed4.py
Assert-DajiBuild
& ./work/sheets.ps1
