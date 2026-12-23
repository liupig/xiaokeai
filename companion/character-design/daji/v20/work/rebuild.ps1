# V20. Rebuild from the last approved costume. Does not change the local card.
. "$PSScriptRoot/setup.ps1"
Copy-Item ../v19/work/finalrig.pkl work/
Copy-Item ../v19/runtime/textures/*.png runtime/textures/
python work/locks.py
if($LASTEXITCODE){throw 'New guides'}
python work/continuity.py
if($LASTEXITCODE){throw 'Protected groups'}
Invoke-DajiBlender studio finalClay @('gray')
Invoke-DajiBlender views clayViews @('v20','clay')
Invoke-DajiBlender fiber bake @()
Invoke-DajiBlender studio finalHair @('look')
Invoke-DajiBlender views before @('v19','base')
Invoke-DajiBlender views color @('v20','review')
Invoke-DajiBlender movement pose @('v20','motion')
Invoke-DajiBlender verify validate @()
& ./work/boards.ps1
& ./work/package.ps1
python work/weigh.py
if($LASTEXITCODE){throw 'PMX hair weights'}
& ./work/film.ps1
