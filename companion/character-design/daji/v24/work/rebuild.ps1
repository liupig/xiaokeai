# Rebuild locally without changing the installed card.
. "$PSScriptRoot/setup.ps1"
function Assert-DajiProcess([string]$name){if($LASTEXITCODE){throw "$name failed ($LASTEXITCODE)"}}
Copy-Item ../v23/runtime/textures/*.png runtime/textures/
python work/fit.py
Assert-DajiProcess 'fit'
Invoke-DajiBlender studio finalClay @('gray')
Invoke-DajiBlender studio finalLook @('look')
Invoke-DajiBlender verify verify @()
& ./work/package.ps1
foreach($v in 'v23','v24'){
 node --max-old-space-size=6400 work/motions.cjs $v 2>"work/temp/$v-vmd.log"
 Assert-DajiProcess "clips $v"
 python work/measure.py $v >"work/$v-metrics.log"
 Assert-DajiProcess "measure $v"
 Invoke-DajiBlender shoulders "clay-$v" @($v,'clay')
 Invoke-DajiBlender shoulders "color-$v" @($v,'look')
}
node --max-old-space-size=6400 work/physics.cjs >work/ear-regression.log
Assert-DajiProcess 'physics'
& ./work/boards.ps1
python work/validate.py
Assert-DajiProcess 'validation'
