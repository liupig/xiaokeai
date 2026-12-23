# Rebuild V18 from the retained V17 inputs. No library writes.
. "$PSScriptRoot/setup.ps1"
Copy-Item ../v17/work/finalrig.pkl work/
Copy-Item ../v17/runtime/textures/*.png runtime/textures/
python work/atelier.py
if($LASTEXITCODE){throw 'Tailoring'}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender views grayviews @('v18','clay')
Invoke-DajiBlender silks bake @()
Invoke-DajiBlender studio color @('look')
Invoke-DajiBlender views old @('v17','base')
Invoke-DajiBlender views finalViews @('v18','review')
Invoke-DajiBlender movement motion @('v18','motion')
Invoke-DajiBlender verify verify @()
python work/continuity.py
if($LASTEXITCODE){throw 'V17 continuity'}
& ./work/boards.ps1
& ./work/package.ps1
& ./work/film.ps1
