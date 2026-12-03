from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parent
canvas=Image.new('RGB',(1016,742),'#262c3c')
draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
for row,(angle,view) in enumerate([(0,'正面'),(90,'侧面')]):
    for col,(file,label) in enumerate([(root/f'上衣设定{view}.jpg','输入设定'),(root/f'dressed-upper-{angle}.png','模型实渲')]):
        image=Image.open(file).convert('RGBA').resize((494,322),Image.LANCZOS)
        panel=Image.new('RGB',image.size,'#737b95')
        panel.paste(image,mask=image.getchannel('A'))
        x=9+col*504;y=8+row*369
        draw.text((x+3,y+1),view+'  ·  '+label,font=font,fill='#f2f3fa')
        canvas.paste(panel,(x,y+33))
canvas.save(root/'上衣正侧对照.jpg',quality=94,subsampling=0)
