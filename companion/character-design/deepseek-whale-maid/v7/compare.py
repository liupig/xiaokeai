from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
root=Path(__file__).resolve().parent
tiles=[('上一版底模','上一版正脸.png'),('新版底模','base-head-0.png'),('新版女仆着装','dressed-head-0.png')]
canvas=Image.new('RGB',(1212,498),(31,37,52))
draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
for i,(label,name) in enumerate(tiles):
    x=i*404;draw.text((x+12,8),label,font=font,fill='white')
    im=Image.open(root/name).convert('RGBA').resize((400,436),Image.LANCZOS)
    draw.rectangle((x+2,49,x+401,492),fill=(148,159,178));canvas.paste(im,(x+2,52),im)
canvas.save(root/'头脸实渲对照.jpg',quality=96,subsampling=0)
