# Rebuild V14 locally, with its comparison frames and import checks. Never modifies the character library.
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work/temp,runtime/textures,review | Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path;$env:PYTHONUTF8='1'
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Invoke-DajiBlender([string]$script,[string]$log,[string[]]$options){
 & $bl -b -t 8 --factory-startup --python-exit-code 1 -P "work/$script.py" -- @options *> "work/$log.log"
 if($LASTEXITCODE -ne 0){Get-Content "work/$log.log" -Tail 15;throw $log}
 Write-Output "$log complete"
}

Copy-Item ../v13/work/finalrig.pkl work/
Copy-Item ../v13/runtime/textures/*.png runtime/textures
Copy-Item ../v13/review/*-reference.png,../v13/review/v13-fixed*.png,../v13/review/v13-tilt*.png review/
Copy-Item ../v8/work/temp/v37.blend work/temp/v37.blend
Invoke-DajiBlender sculpt_views v37 @('v37','clay')
Invoke-DajiBlender sculpt_views base @('v13','baseline')
Invoke-DajiBlender sculpt_views raw @('v13','raw')
python work/sculpt.py gray
if($LASTEXITCODE){throw 'shape'}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender sculpt_views clay @('v14','clay')
python work/sculpt.py
if($LASTEXITCODE){throw 'shape'}
python work/skin_field.py
if($LASTEXITCODE){throw 'skin'}
Invoke-DajiBlender bake bake @()
Invoke-DajiBlender studio studio @('look')
Invoke-DajiBlender fixed fixed @('v14','look')
Invoke-DajiBlender relight relight @('v14','look')
Invoke-DajiBlender tilt tilt @('v14','look')
Invoke-DajiBlender gaze gaze @('v14','look')
Invoke-DajiBlender portraits portraits @('v14','look')
Invoke-DajiBlender fit fit @('v14','look')
Invoke-DajiBlender relight baseline @('v13','look')
Invoke-DajiBlender verify verify @()
python work/quality.py
if($LASTEXITCODE){throw 'Invalid geometry'}
python work/contact_check.py
if($LASTEXITCODE){throw 'Contact check failed'}
python work/seams.py
if($LASTEXITCODE){throw 'Texture checks failed'}
& ./work/package.ps1
& ./work/sheets.ps1
Invoke-DajiBlender orbit orbit @()
& ./work/video.ps1
