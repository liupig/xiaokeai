# Build from the preceding local V12 source. Never update a live character here.
$ErrorActionPreference='Stop';Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work/temp,runtime/textures,review |Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path;$env:PYTHONUTF8='1'
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Invoke-DajiBlender([string]$script,[string]$log,[string[]]$options){
 & $bl -b -t 8 --factory-startup --python-exit-code 1 -P "work/$script.py" -- @options *> "work/$log.log"
 if($LASTEXITCODE -ne 0){Get-Content "work/$log.log" -Tail 15;throw $log}
 Write-Output "$log complete"
}

Copy-Item ../v12/work/finalrig.pkl work/
Copy-Item ../v12/runtime/textures/*.png runtime/textures
Copy-Item ../v12/review/*-reference.png,../v12/review/v12-fixed*.png,../v12/review/v12-tilt*.png review/
python work/skin_field.py
if($LASTEXITCODE){throw 'Skin field generation failed'}
Invoke-DajiBlender bake bake @()
Invoke-DajiBlender studio studio @('look')
Invoke-DajiBlender verify verify @()
Invoke-DajiBlender fixed fixed @('v13','look')
Invoke-DajiBlender tilt tilt @('v13','look')
Invoke-DajiBlender relight relight @('v13','look')
Invoke-DajiBlender relight baseline @('v12','look')
Invoke-DajiBlender gaze gaze @('v13','look')
python work/seams.py
if($LASTEXITCODE){throw 'Seam comparison failed'}
& ./work/package.ps1
& ./work/sheets.ps1
Invoke-DajiBlender orbit orbit @()
& ./work/video.ps1
