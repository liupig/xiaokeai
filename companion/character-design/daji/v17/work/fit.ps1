. "$PSScriptRoot/setup.ps1"
python work/groom.py > work/hairMesh.log
if($LASTEXITCODE){throw 'groom'}
Invoke-DajiBlender studio groom @('look')
Invoke-DajiBlender movement quickTest @('v17','test')
Select-String '^POSE' work/quickTest.log
