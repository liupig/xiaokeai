from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
root=Path(__file__).resolve().parent
base=root.parent/'work/tmp'
tiles=[('原底模 · 正面',base/'base-old-0.png'),('修形后 · 正面',root/'base-0.png'),
       ('原底模 · 侧面',base/'base-old-90.png'),('修形后 · 侧面',root/'base-90.png')]
canvas=Image.new('RGB',(1280,555),(39,49,66))
draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
for i,(text,path) in enumerate(tiles):
    im=Image.open(path).convert('RGBA')
    im=im.crop((148 if i<2 else 184,123,472 if i<2 else 436,572))
    im.thumbnail((312,475),Image.LANCZOS)
    x=i*320;draw.text((x+14,9),text,font=font,fill='white')
    draw.rectangle((x+3,49,x+316,549),fill=(160,172,188))
    canvas.paste(im,(x+(320-im.width)//2,52+(494-im.height)//2),im)
canvas.save(root/'底模胸腰胯对照.jpg',quality=95,subsampling=0)
