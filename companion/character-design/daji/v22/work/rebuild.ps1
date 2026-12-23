# Rebuild locally without changing the installed card.
. "$PSScriptRoot/setup.ps1"
function Assert-DajiProcess([string]$name){if($LASTEXITCODE){throw "$name failed ($LASTEXITCODE)"}}
Copy-Item ../v21/runtime/textures/*.png runtime/textures/
python work/fit.py
Assert-DajiProcess 'fit'
Invoke-DajiBlender studio finalClay @('gray')
Invoke-DajiBlender studio finalLook @('look')
Invoke-DajiBlender verify verify @()
& ./work/package.ps1
foreach($v in 'v21','v22'){
 node --max-old-space-size=6400 work/motions.cjs $v 2>"work/temp/$v-vmd.log"
 Assert-DajiProcess "clips $v"
 python work/measure.py $v >"work/$v-metrics.log"
 Assert-DajiProcess "measure $v"
 Invoke-DajiBlender joints "joints-$v" @($v,'joint')
 Invoke-DajiBlender overview "overview-$v" @($v,'joint')
}
node --max-old-space-size=6400 work/physics.cjs >work/ear-regression.log
Assert-DajiProcess 'physics'
& ./work/boards.ps1
python work/validate.py
Assert-DajiProcess 'validation'
