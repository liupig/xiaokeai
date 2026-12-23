. "$PSScriptRoot/setup.ps1"
Invoke-DajiBlender turntable turntable @('v21','film')
ffmpeg -loglevel error -y -framerate 24 -i "work/temp/orbit21/f%03d.png" -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p -movflags +faststart review/Daji-V21-ears.mp4
if($LASTEXITCODE){throw 'encode'}
ffmpeg -v error -xerror -i review/Daji-V21-ears.mp4 -f null -
if($LASTEXITCODE){throw 'decode'}
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,duration -of json review/Daji-V21-ears.mp4
