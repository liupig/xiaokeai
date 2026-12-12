"""Compose reference elevations and renders with a common pixel-to-height scale."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

source,cache,out=map(Path,sys.argv[1:])
sheet=Image.open(source).convert('RGB')
board=Image.new('RGB',(1664,818),(240,241,247))
draw=ImageDraw.Draw(board)
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
draw.text((26,16),'DeepSeek 大肥鱼  /  角色模型对照',font=font(28),fill=(34,39,61))
def panel(image,box,label,ref=False):
    x,y,w,h=box
    tile=Image.new('RGBA',(w,h),(106,112,142,255))
    if ref:
        image=image.convert('RGBA')
    image.thumbnail((w,h),Image.LANCZOS)
    tile.alpha_composite(image,((w-image.width)//2,h-image.height))
    board.paste(tile.convert('RGB'),(x,y))
    draw.text((x+5,y+h+10),label,font=font(20),fill=(47,55,76))
for x,left,right,label in [(16,223,687,'原设定 · 正面'),(792,835,1428,'原设定 · 侧面')]:
    image=sheet.crop((left,6,right,982))
    panel(image,(x,78,360 if x==16 else 425,677),label,True)
for x,name,w,label in [(386,'front',390,'模型实渲 · 正面'),(1227,'side',421,'模型实渲 · 侧面')]:
    image=Image.open(cache/(name+'.png')).convert('RGBA')
    bbox=image.getchannel('A').getbbox()
    image=image.crop((bbox[0]-4,bbox[1]-4,bbox[2]+4,bbox[3]+4))
    panel(image,(x,78,w,677),label)
board.save(out/'正侧面模型对照.png')
im=Image.open(cache/'reimport.png').convert('RGBA')
bg=Image.new('RGBA',im.size,(104,111,142,255));bg.alpha_composite(im)
bg.convert('RGB').save(out/'GLB回导实渲.png')
