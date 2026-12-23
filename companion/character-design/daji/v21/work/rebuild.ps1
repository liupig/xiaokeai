# Rebuild from Daji V20 locally. This script does not modify the active stage card.
. "$PSScriptRoot/setup.ps1"
Get-ChildItem ../v20/runtime/textures/*.png -File | Where-Object Name -ne 'Tip.png' | Copy-Item -Destination runtime/textures/
python work/cartilage.py
if($LASTEXITCODE){throw 'Ear meshes and PMX chains'}
python work/continuity.py
if($LASTEXITCODE){throw 'V20 mesh comparison'}
Invoke-DajiBlender studio finalClay @('gray')
Invoke-DajiBlender views finalShape @('v21','clay')
Invoke-DajiBlender coat bake @()
Invoke-DajiBlender studio finalLook @('look')
Invoke-DajiBlender views before @('v20','base')
Invoke-DajiBlender views finalViews @('v21','review')
Invoke-DajiBlender verify verify @()
& ./work/package.ps1
node --max-old-space-size=6400 work/physics.cjs
if($LASTEXITCODE){throw 'Head turn motion'}
node --max-old-space-size=6400 work/physics.cjs --stress
if($LASTEXITCODE){throw 'Fast turn motion'}
Invoke-DajiBlender movement pose @('v21','motion')
& ./work/boards.ps1
& ./work/film.ps1
