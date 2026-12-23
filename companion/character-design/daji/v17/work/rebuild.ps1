# Make a fresh PMX, blend files and review gallery. Does not update the library.
. "$PSScriptRoot/setup.ps1"
Copy-Item ../v16/work/finalrig.pkl work/
Copy-Item ../v16/runtime/textures/*.png runtime/textures/
python work/groom.py
if($LASTEXITCODE){throw 'Hair mesh'}
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender views grayviews @('v17','clay')
Invoke-DajiBlender studio groom @('look')
Invoke-DajiBlender views old @('v16','full')
Invoke-DajiBlender views finalViews @('v17','full')
Invoke-DajiBlender movement motion @('v17','motion')
Invoke-DajiBlender verify verify @()
& ./work/boards.ps1
& ./work/package.ps1
python work/check_groom.py
if($LASTEXITCODE){throw 'Skinning'}
& ./work/film.ps1
