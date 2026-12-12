from pathlib import Path
import sys,json
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from skimage.color import rgb2lab,deltaE_ciede2000
here=Path(__file__).resolve().parent;cache=here.parent/'work/v5-patterns'
ref=Image.open(sys.argv[1]).convert('RGB');src=np.asarray(ref);masks=np.load(cache/'masks.npz')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
def real(name):
    file=here/(name+'.png')
    if not name.startswith('old') and file.stat().st_mtime_ns<(here/'深蓝鲸女仆·靛蓝礼裙.blend').stat().st_mtime_ns:raise ValueError(name+' is stale')
    im=Image.open(file).convert('RGBA');bg=Image.new('RGB',im.size,(103,106,132));bg.paste(im,mask=im.getchannel('A'));return bg
stats={}
for i,(view,cx) in enumerate([('front',462),('profile',990)]):
    rect=(cx-215,131,cx+215,561)
    images=[ref.crop(rect).resize((720,720),Image.BICUBIC),real('old-'+view),real(view)]
    lab=[rgb2lab(np.asarray(im,dtype='f')/255) for im in images];ds=[deltaE_ciede2000(lab[0],f) for f in lab[1:]]
    for part in ['bodice','sleeve','apron','skirt','petticoat','belt','frill','cuff']:
        mask=np.unpackbits(masks[part+str(i)]).reshape(src.shape[:2])[rect[1]:rect[3],rect[0]:rect[2]]
        mask=cv2.resize(mask.astype('float32'),(720,720),interpolation=cv2.INTER_LINEAR)>.999
        stats[view+'/'+part]={'pixels':int(mask.sum()),'v4':round(float(np.median(ds[0][mask])),2),'v5':round(float(np.median(ds[1][mask])),2)}
    sheet=Image.new('RGB',(1808,644),(25,29,43));d=ImageDraw.Draw(sheet)
    for j,(im,label) in enumerate(zip(images,['输入设定图','上次网页模型','本轮模型实渲'])):
        x=j*604;sheet.paste(im.resize((600,600),Image.LANCZOS),(x,43));d.text((x+8,7),label,font=font,fill='white')
    sheet.save(here/('衣装对照-'+view+'.jpg'),quality=95,subsampling=0)
(here/'色差记录.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(stats,ensure_ascii=False))
