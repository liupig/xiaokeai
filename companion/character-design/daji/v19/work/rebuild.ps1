# Rebuild V19 from the retained V17 pattern and V18 rig. No library writes.
. "$PSScriptRoot/setup.ps1"
Copy-Item ../v18/work/finalrig.pkl work/
Copy-Item ../v18/runtime/textures/*.png runtime/textures/
python work/atelier.py
if($LASTEXITCODE){throw 'Tailoring'}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender views grayviews @('v19','clay')
Invoke-DajiBlender textile bake @()
Invoke-DajiBlender studio color @('look')
Invoke-DajiBlender views old @('v18','base')
Invoke-DajiBlender views finalViews @('v19','review')
Invoke-DajiBlender movement motion @('v19','motion')
Invoke-DajiBlender verify verify @()
python work/continuity.py
if($LASTEXITCODE){throw 'V18 continuity'}
Invoke-DajiBlender views plainOld @('v18','cut')
Invoke-DajiBlender views plainNew @('v19','cut')
& ./work/boards.ps1
& ./work/package.ps1
& ./work/film.ps1
