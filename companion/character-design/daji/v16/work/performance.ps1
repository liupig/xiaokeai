$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
ffmpeg -y -v error -framerate 24 -start_number 0 -i 'work/temp/performance/f%03d.png' -frames:v 128 -an -vf "format=yuv420p" -c:v libx264 -crf 14 -preset fast -movflags +faststart review/Daji-V16-expression.mp4
if($LASTEXITCODE){throw 'Expression video encoding failed'}
ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of default=nw=1 review/Daji-V16-expression.mp4
ffmpeg -v error -i review/Daji-V16-expression.mp4 -f null -
if($LASTEXITCODE){throw 'Expression video decoding failed'}
