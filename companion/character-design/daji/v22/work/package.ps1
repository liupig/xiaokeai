$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8='1'
function Assert-DajiBuild { if($LASTEXITCODE){throw "Package check exited with $LASTEXITCODE"} }
python work/export.py
Assert-DajiBuild
python ../../skill-kit/xiaokeai-character-studio/scripts/audit_pmx_zip.py Daji-PMX.zip > review/audit.json
Assert-DajiBuild
../../../backend/.venv/Scripts/python.exe work/test_import.py > review/import.txt
Assert-DajiBuild
python work/check.py
Assert-DajiBuild
python work/pmx_match.py
Assert-DajiBuild
python work/check_lip_pmx.py
Assert-DajiBuild
