# Run with PowerShell 7 from the project. Building never changes the local character card.
. "$PSScriptRoot/setup.ps1"
function Assert-DajiStep([string]$Step) {
 if ($LASTEXITCODE -ne 0) { throw "$Step stopped with exit code $LASTEXITCODE" }
}
Copy-Item -Path '../v25/runtime/textures/*.png' -Destination runtime/textures -Force
node --max-old-space-size=6400 work/motions.cjs v25 2>work/temp/v25-vmd.log
Assert-DajiStep 'V25 stage sampling'
python work/fit.py
Assert-DajiStep 'Mesh and weights'
Invoke-DajiBlender studio gray @('gray')
Invoke-DajiBlender bake skin @()
Invoke-DajiBlender studio look @('look')
Invoke-DajiBlender verify verify @()
& ./work/package.ps1
node --max-old-space-size=6400 work/motions.cjs v26 2>work/temp/v26-vmd.log
Assert-DajiStep 'V26 stage sampling'
node --max-old-space-size=6400 work/physics.cjs *>work/physics.log
Assert-DajiStep 'MMD physics'
foreach ($model in 'v25','v26') {
 Invoke-DajiBlender arms "clay-$model" @($model,'clay')
 Invoke-DajiBlender arms "look-$model" @($model,'look')
}
python work/quality.py --all v25 v26
Assert-DajiStep 'Arm motion'
& ./work/boards.ps1
python work/validate.py
Assert-DajiStep 'Delivery validation'
