# Regenerate files locally. Card changes are kept in the separate installer.
. "$PSScriptRoot/setup.ps1"
function Assert-DajiStep([string]$name){if($LASTEXITCODE){throw "$name failed ($LASTEXITCODE)"}}
Copy-Item ../v24/runtime/textures/*.png runtime/textures/
Copy-Item ../v16/review/front-reference.png,../v15/review/side-reference.png review/
python work/subset.py
Assert-DajiStep 'previous face'
python work/fit.py
Assert-DajiStep 'fit'
Invoke-DajiBlender portraits baseclay @('v24','trial')
Invoke-DajiBlender portraits angles4 @('v25','trial')
Invoke-DajiBlender studio finalClay @('gray')
Invoke-DajiBlender portraits baseskin @('v24','study')
Invoke-DajiBlender corner_material baked @()
Invoke-DajiBlender portraits refinedskin @('v25','study')
Invoke-DajiBlender studio finalLook @('look')
Invoke-DajiBlender verify verify @()
& ./work/package.ps1
foreach($tag in 'v24','v25'){
 Invoke-DajiBlender portraits "model-$tag" @($tag,'look')
 node --max-old-space-size=6400 work/motions.cjs $tag 2>"work/temp/$tag-vmd.log"
 Assert-DajiStep "motion $tag"
}
node --max-old-space-size=6400 work/physics.cjs >work/physics.log
Assert-DajiStep 'physics'
& ./work/boards.ps1
python work/validate.py
Assert-DajiStep 'validation'
