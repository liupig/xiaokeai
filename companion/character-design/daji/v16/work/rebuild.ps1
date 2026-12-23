# Rebuild V16 and its review files. This does not change the local stage or character card.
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

Copy-Item ../v15/work/finalrig.pkl work/
Copy-Item ../v15/runtime/textures/*.png runtime/textures/
Copy-Item ../v15/04-head.png ./
Copy-Item ../v15/review/*-reference.png,../v15/review/v15-fixed*.png,../v15/review/v15-tilt*.png,../v15/review/v15-fit*.png,../v15/review/v15-clay-*.png,../v15/review/v15-portrait*.png,../v15/review/v15-fullface*.png,../v15/review/v15-beauty.png,../v15/review/v15-low.png,../v15/review/v15-opposite.png review/
Invoke-DajiBlender expression oldMood @('v15','look')
python work/features.py gray; if($LASTEXITCODE){throw 'Gray'}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender expression expClay @('v16','clay')
Invoke-DajiBlender sculpt_views clay @('v16','clay')
python work/features.py; if($LASTEXITCODE){throw 'mesh'}
python work/quality.py; if($LASTEXITCODE){throw 'shapes'}
python work/contact_check.py; if($LASTEXITCODE){throw 'seam'}
python work/dermis.py; if($LASTEXITCODE){throw 'skin'}
Invoke-DajiBlender makeup bakeMakeup @()
Invoke-DajiBlender studio studioFinal @('look')
Invoke-DajiBlender fixed fixedFinal @('v16','look')
Invoke-DajiBlender visemes visemeFinal @('v16','look')
Invoke-DajiBlender verify checkFinal @()
Invoke-DajiBlender moonlight moonlightFinal @('v16','look')
Invoke-DajiBlender expression moodFinal @('v16','look')
& ./work/mood_panels.ps1
Invoke-DajiBlender fit fitFinal @('v16','look')
Invoke-DajiBlender portraits portraitsFinal @('v16','look')
Invoke-DajiBlender tilt tiltFinal @('v16','look')
Invoke-DajiBlender relight relightFinal @('v16','look')
Invoke-DajiBlender gaze gazeFinal @('v16','look')
python work/seams.py
if($LASTEXITCODE){throw 'seams'}
python work/contact_check.py
if($LASTEXITCODE){throw 'head/neck'}
& ./work/sheets.ps1
& ./work/package.ps1
python work/eyelid_check.py
if($LASTEXITCODE){throw 'Eyelids'}
python work/trace.py pmx
if($LASTEXITCODE){throw 'PMX projection'}
& ./work/contours.ps1
Invoke-DajiBlender performance performance @()
& ./work/performance.ps1
