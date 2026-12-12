"""Crop each actual orthographic render in the same physical frame as the design."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np

here=Path(__file__).resolve().parent
original=Image.open(sys.argv[1]).convert('RGB')
cache=here/'对照';cache.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
spans={'profile':(1.674,.43),'head':(1.674,.43),'body':(1.29,.84),'front':(.918,1.98),'side':(.918,1.98),'shoes':(.108,.34),'dress':(1.103,.73)}
items=[
    ('eyes','眼睛','head',(417,97,504,136)),
    ('face','脸型与表情','head',(397,62,527,176)),
    ('profile','侧脸与鬓角','profile',(902,31,1063,179)),
    ('fringe','刘海与头饰','head',(380,25,535,155)),
    ('hair','长卷发','front',(233,134,664,424)),
    ('chest','领结与胸襟','body',(376,151,547,310)),
    ('sleeve','袖山与袖口','body',(486,219,634,427)),
    ('apron','围裙与腰封','dress',(368,288,551,461)),
    ('skirt','绣边与衬裙','dress',(304,410,623,526)),
    ('shoes','鞋楦与脚踝','shoes',(389,825,535,979)),
    ('full','正面全身','front',(231,3,685,991)),
    ('side','侧面与鱼尾','side',(820,3,1460,991))]

def region(image,rect,size):
    return image.transform(size,Image.EXTENT,tuple(rect),Image.BICUBIC,fillcolor=(101,104,131))

def composite(image):
    h=image.height;v=np.linspace(0,1,h)[:,None]
    rgb=(1-v)*[95,99,125]+v*[111,113,139]
    bg=Image.fromarray(np.tile(rgb.astype('uint8')[:,None,:],(1,image.width,1)))
    bg.paste(image,mask=image.getchannel('A'));return bg

for key,title,zone,rect in items:
    frame=here/(zone+'.png')
    if frame.stat().st_mtime_ns<(here/'深蓝鲸女仆·眼妆与衣装.blend').stat().st_mtime_ns:
        raise RuntimeError('Render the latest model before comparing '+zone)
    r=np.array(rect,float);z,span=spans[zone]
    camera_ref_x=966+(.045 if zone=='profile' else .15)/.00190 if zone in ('side','profile') else 462
    camera_ref_y=975-z/.00190
    factor=860*.00190/span
    mr=(r-[camera_ref_x,camera_ref_y,camera_ref_x,camera_ref_y])*factor+[330,430,330,430]
    # Output layout and zoom are identical across columns. Preserve aspect ratio.
    scale=min(485/(r[2]-r[0]),665/(r[3]-r[1]))
    w,h=np.maximum(1,np.rint((r[2:]-r[:2])*scale).astype(int))
    result=Image.new('RGB',(w*3+12,h+46),(28,32,48));draw=ImageDraw.Draw(result)
    old=here.parent/'work/tmp'/(zone+'.png')
    images=[region(original,r,(w,h))]+[region(composite(Image.open(f).convert('RGBA')),mr,(w,h)) for f in [old,frame]]
    for j,(im,label) in enumerate(zip(images,['输入原图','上一版实渲','本轮实渲'])):
        result.paste(im,(j*(w+6),42));draw.text((j*(w+6)+10,5),label,font=font,fill=(235,236,245))
    result.save(cache/(key+'.jpg'),quality=95,subsampling=0)
