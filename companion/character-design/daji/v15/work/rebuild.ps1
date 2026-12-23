# Rebuild V15 and its review files. This does not change the local stage or character card.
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

Copy-Item ../v14/work/finalrig.pkl work/
Copy-Item ../v14/runtime/textures/*.png runtime/textures/
Copy-Item ../v14/04-head.png ./
Copy-Item ../v14/review/*-reference.png,../v14/review/v14-fixed*.png,../v14/review/v14-tilt*.png,../v14/review/v14-fit*.png,../v14/review/v14-clay-*.png,../v14/review/v14-portrait*.png,../v14/review/v14-fullface*.png,../v14/review/v14-beauty.png,../v14/review/v14-low.png,../v14/review/v14-opposite.png review/
python work/sculpt.py gray; if($LASTEXITCODE){throw 'geometry'}
Invoke-DajiBlender studio gray @('gray');Invoke-DajiBlender sculpt_views clay @('v15','clay')
python work/sculpt.py
if($LASTEXITCODE){throw 'Full sculpt'}
python work/quality.py
if($LASTEXITCODE){throw 'Geometry'}
python work/contact_check.py
if($LASTEXITCODE){throw 'Head to neck seam'}
Invoke-DajiBlender studio studioFinal @('look')
Invoke-DajiBlender fixed fixedFinal @('v15','look')
Invoke-DajiBlender fit fitFinal @('v15','look')
Invoke-DajiBlender portraits portraitsFinal @('v15','look')
Invoke-DajiBlender tilt tiltFinal @('v15','look')
Invoke-DajiBlender relight relightFinal @('v15','look')
Invoke-DajiBlender gaze gazeFinal @('v15','look')
Invoke-DajiBlender verify verifyFinal @()
python work/seams.py
if($LASTEXITCODE){throw 'Texture continuity'}
& ./work/sheets.ps1
& ./work/package.ps1
python work/trace.py pmx
if($LASTEXITCODE){throw 'PMX projection'}
& ./work/contours.ps1
Invoke-DajiBlender orbit orbitFinal @()
& ./work/video.ps1
