from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
canvas=Image.new('RGB',(1004,579),'#242a38')
draw=ImageDraw.Draw(canvas)
for j,(label,name) in enumerate([('单根发丝','dressed-bust-0'),('上一版','old-dressed-bust-0')]):
    im=Image.open(root/(name+'.png')).convert('RGBA')
    im=im.resize((488,520),Image.LANCZOS)
    bg=Image.new('RGB',im.size,'#9ea7b9')
    bg.paste(im,mask=im.getchannel('A'))
    x=9+498*j
    canvas.paste(bg,(x,8))
    draw.text((x+244,551),label,font=font,anchor='mm',fill='#f4f5fa')
canvas.save(root/'发型正面对照.jpg',quality=95,subsampling=0)
