# Local build and review. Installing into an existing character card is separate.
. "$PSScriptRoot/setup.ps1"
function Assert-DajiEarBuild([string]$Step) {
 if ($LASTEXITCODE -ne 0) {throw "$Step stopped with exit code $LASTEXITCODE"}
}
Copy-Item -Path '../v27/runtime/textures/*.png' -Destination runtime/textures -Force
Invoke-DajiBlender pigment pigment @()
python work/sculpt.py
Assert-DajiEarBuild 'Ear fit'
Invoke-DajiBlender studio gray @('gray')
foreach ($v in 'v27','v28') {Invoke-DajiBlender ears "base-$v" @($v,'clay')}
Invoke-DajiBlender studio look @('look')
Invoke-DajiBlender verify verify @()
foreach ($v in 'v27','v28') {Invoke-DajiBlender ears "look-$v" @($v,'look')}
& ./work/package.ps1
python work/probes.py
Assert-DajiEarBuild 'Contact sample indices'
node --max-old-space-size=6400 work/physics.cjs *>work/physics.log
Assert-DajiEarBuild 'Ear physics'
node --max-old-space-size=6400 work/physics.cjs --stress *>work/stress.log
Assert-DajiEarBuild 'Ear physics with fast turns'
Invoke-DajiBlender movement movement @('v28','motion')
& ./work/boards.ps1
python work/validate.py
Assert-DajiEarBuild 'Ear attachment and asset integrity'
