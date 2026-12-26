$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8='1'
New-Item -ItemType Directory -Force work/temp,runtime/textures,review | Out-Null
$env:TMP=$env:TEMP=$env:TMPDIR=(Resolve-Path work/temp).Path
$bl=(Resolve-Path ../../../tools/blender/*/blender.exe).Path
function Invoke-DajiBlender([string]$script,[string]$log,[string[]]$options){
 & $bl -b -t 8 --factory-startup --python-exit-code 1 -P "work/$script.py" -- @options *> "work/$log.log"
 if($LASTEXITCODE){Get-Content "work/$log.log" -Tail 15;throw $log}
 Write-Output "$log complete"
}
$env:OPENBLAS_NUM_THREADS="1"
