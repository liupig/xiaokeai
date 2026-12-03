"""Normalize head-to-floor scale, assess silhouettes, and assemble the review renders."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
import cv2
import numpy as np
out=Path(__file__).resolve().parent
ref=np.array(Image.open(sys.argv[1]).convert('RGB'))
board=Image.new('RGB',(1640,810),(235,236,244));draw=ImageDraw.Draw(board)
font=lambda s:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
draw.text((18,10),'小可爱 · 深蓝鲸女仆     原设定与 Blender 实渲',font=font(27),fill='#242942')
def draw_panel(img,label,left,width):
    im=Image.fromarray(img);im.thumbnail((width,690),Image.LANCZOS)
    board.paste(im,(left+(width-im.width)//2,65+(690-im.height)//2))
    draw.text((left+6,765),label,font=font(19),fill='#303652')
def asrender(name):
    a=np.array(Image.open(out/(name+'.png')).convert('RGBA')).astype(float)
    m=a[:,:,3:]>127
    return np.uint8(a[:,:,:3]*m+[104,109,139]*(1-m)),m[:,:,0]
def span(mask):
    y,x=np.nonzero(mask);return [int(x.min()),int(y.min()),int(x.max()),int(y.max())]
for role,base,x0,x1,left,width in [('正面','front',225,680,12,345),('侧面','side-raised',834,1433,801,406)]:
    photo=ref[:,x0:x1]
    p=photo.astype(float)
    bg=(p[:,:5].mean(1)+p[:,-5:].mean(1))*.5
    mask=(np.linalg.norm(p-bg[:,None,:],axis=2)>34).astype('uint8')
    mask[:8]=0;mask[978:]=0
    raw,m=asrender(base)
    # Anchor camera horizontal position on the ankle midline instead of hair/fin extremes.
    def ankle_center(m0):
        xx=np.where(m0)[1]
        return (np.percentile(xx,1)+np.percentile(xx,99))*.5
    ref_c=ankle_center(mask[818:846]);model_c=ankle_center(m[800:830])
    _,y0,_,y1=span(m)
    scale=(977-10)/(y1-y0)
    M=np.array([[scale,0,ref_c-scale*model_c],[0,scale,10-scale*y0]])
    warped=cv2.warpAffine(m.astype('uint8'),M,(x1-x0,1024),flags=cv2.INTER_NEAREST)
    score=lambda a,b:float(np.logical_and(a,b).sum()/np.maximum(1,np.logical_or(a,b).sum()))
    print(base,'approx silhouette IoU',round(score(mask,warped),3),'head/hair above shoulders',round(score(mask[:185],warped[:185]),3))
    visual=cv2.warpAffine(raw,M,(x1-x0,1024),borderValue=(104,109,139))
    draw_panel(photo[5:982],'设定 · '+role,left,width)
    draw_panel(visual[5:982],'模型 · '+role+('垂尾' if base=='front' else '扬尾'),left+width+12,width)
board.save(out/'正侧设定与模型实渲.jpg',quality=94)
