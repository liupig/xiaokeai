$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
ffmpeg -y -v error -framerate 24 -start_number 0 -i 'work/temp/orbit/f%03d.png' -an -vf "tpad=start_duration=0.5:stop_duration=1:start_mode=clone:stop_mode=clone,format=yuv420p" -c:v libx264 -crf 15 -preset fast -movflags +faststart review/Daji-V13-chin.mp4
if($LASTEXITCODE){throw 'Encoding failed'}
ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of default=nw=1 review/Daji-V13-chin.mp4
ffmpeg -v error -i review/Daji-V13-chin.mp4 -f null -
if($LASTEXITCODE){throw 'Decoding failed'}
& ./work/compare.ps1
