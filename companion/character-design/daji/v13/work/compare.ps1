$ErrorActionPreference='Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
 $filter="[0:v][1:v]hstack=inputs=2,pad=1600:938:0:74:0x111525,drawbox=x=799:y=0:w=2:h=ih:color=0x111525:t=fill,drawtext=fontfile='C\:/Windows/Fonts/msyh.ttc':text='V12   /   修改前':fontsize=30:fontcolor=0xb6c7ec:x=30:y=21,drawtext=fontfile='C\:/Windows/Fonts/msyh.ttc':text='V13   /   肤色与下颌柔光':fontsize=30:fontcolor=0xf5ce9f:x=830:y=21,format=yuv420p"
 ffmpeg -y -v error -i ../v12/review/Daji-V12-chin.mp4 -i review/Daji-V13-chin.mp4 -filter_complex $filter -an -c:v libx264 -crf 14 -preset fast -movflags +faststart review/V12-V13.mp4
 if ($LASTEXITCODE) {throw 'Comparison failed'}
 ffmpeg -v error -i review/V12-V13.mp4 -f null -
 if ($LASTEXITCODE) {throw 'Cannot decode comparison'}
 ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of default=nw=1 review/V12-V13.mp4
 ffmpeg -v error -y -ss 2.5 -i review/V12-V13.mp4 -frames:v 1 work/temp/comparison-frame.png
} finally { Pop-Location }
