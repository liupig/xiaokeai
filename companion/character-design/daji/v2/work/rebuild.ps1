# Local rebuild. All derived files are written inside daji/v2.
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8='1'
New-Item -ItemType Directory -Force work/temp,runtime/textures,review | Out-Null
$env:TEMP=$env:TMP=$env:TMPDIR=(Resolve-Path work/temp).Path
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Assert-StepPassed {if ($LASTEXITCODE -ne 0) {throw "Process exited with $LASTEXITCODE"}}
foreach ($name in 'cache','common','shape','body') {python "work/$name.py"; Assert-StepPassed}
Copy-Item work/gray.dat work/refined.dat
& $bl -b -t 8 --factory-startup --python-exit-code 1 -P work/studio.py -- gray
Assert-StepPassed
python work/design.py paint hair tresses suit jewels veil brocade tail motion refine atelier
Assert-StepPassed
& $bl -b -t 8 --factory-startup --python-exit-code 1 -P work/studio.py -- gray
Assert-StepPassed
Copy-Item work/finalshots.py work/shots.py
& $bl -b -t 8 --factory-startup --python-exit-code 1 -P work/studio.py -- look
Assert-StepPassed
foreach ($name in 'polish','verify','lightproof') {
 & $bl -b -t 8 --factory-startup --python-exit-code 1 -P "work/$name.py"
 Assert-StepPassed
}
python work/export.py
Assert-StepPassed
python ../../skill-kit/xiaokeai-character-studio/scripts/audit_pmx_zip.py Daji-PMX.zip > review/audit.json
Assert-StepPassed
../../../backend/.venv/Scripts/python.exe work/test_import.py > review/import.txt
Assert-StepPassed
python work/check.py
Assert-StepPassed
if (!(Test-Path work/node_modules/playwright-core)) {npm ci --prefix work --cache work/npm-cache --no-audit --no-fund; Assert-StepPassed}
node work/stage.mjs > review/stage.log
Assert-StepPassed
python work/plates.py
Assert-StepPassed
python work/contact.py
Assert-StepPassed
python work/gallery.py
Assert-StepPassed
python work/validate.py
Assert-StepPassed
