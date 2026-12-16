"""Colour-match visible, material-consistent texels against the approved plates.

The input passes contain the UV and material ID of the posed, lit PMX itself.
Corrections are baked back into its existing UVs, and follow the animated mesh.
"""
from pathlib import Path
import argparse,json
from urllib.parse import urlparse,unquote
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

VIEWS={'front':187,'side':186,'back':185,'face':199,'bodice':193,'sash':191}
def load(path):return np.asarray(Image.open(path).convert('RGB'))
def g(a,k):return cv2.GaussianBlur(a,(0,0),k)
def group(n):
    if n=='Face_':return 'face'
    if n in ('Face_Eyelash','Face_Eyebrow','Eye_','Face_Eyewhite'):return 'eye'
    if n.startswith(('Face','Eye')):return 'skip'
    if '霜绒' in n or '狐火' in n:return 'fur'
    if '玄尖' in n:return 'ear'
    if '月银' in n or 'Scalp' in n:return 'hair'
    if '肌肤' in n or 'Skin' in n or n=='QingyiTorso':return 'skin'
    if any(q in n for q in ('绡','透纱','肩绡','袖内')):return 'gauze'
    if n=='Moon_MagnoliaSatin' or '贝母' in n or '阔袖' in n:return 'ivory'
    if any(q in n for q in ('裙','流云','鎏金','侧开','绯','腰','绛')):return 'red'
    return 'skip'

def refmask(role,view,art,xx,yy):
    r,g,b=art.transpose(2,0,1)
    mask=np.ones_like(r)
    if role=='fur':
        pale=(b-r+12)/14
        mask=np.clip(pale,0,1)*np.clip((b-g+3)/8,0,1)
        if view=='front':mask*=abs(xx-340)>np.interp(yy,[120,260,350,435,510,620,720,820],[58,69,110,143,160,146,148,112])
        elif view=='back':mask*=abs(xx-340)>np.interp(yy,[94,250,340,451,535,690,825],[52,69,110,160,175,138,110])
        elif view=='side':mask*=xx<np.interp(yy,[75,190,280,350,440,520,640,805],[390,397,364,333,308,270,258,164])
    elif role=='red':
        mask=np.clip((r-g-11)/22,0,1)*np.clip((r-b-4)/20,0,1)*np.clip((182-g)/50,0,1)
    elif role=='skin':
        mask=np.clip((r-g-10)/18,0,1)*np.clip((g-b+10)/13,0,1)*np.clip((77-r+g)/16,0,1)*np.clip((r-104)/45,0,1)
    elif role=='ivory':
        mask=np.clip((r-92)/55,0,1)*np.clip((g-93)/43,0,1)*np.clip((42-r+g)/19,0,1)
    elif role=='gauze':
        mask=np.clip((r-108)/47,0,1)*np.clip((64-r+g)/23,0,1)
    elif role=='hair':
        mask=np.clip((26-r+g)/16,0,1)*np.clip((30-r+b)/19,0,1)*np.clip((g-68)/30,0,1)
        if view=='face':mask*=((yy<227)|(abs(xx-340)>np.interp(yy,[227,325,373,470,555,680],[36,85,114,99,80,61])))
    elif role=='face':
        mask=(np.abs(xx-340)<np.interp(yy,[217,245,300,355,403,468,513,533,560],[3,40,71,104,112,87,44,14,0])).astype('f')
        for cx in (271,406):mask*=((xx-cx)/47)**2+((yy-354)/14)**2>1
        mask*=yy>226
    elif role=='eye':
        mask=((yy>301)&(yy<388)&(abs(xx-340)>22)&(abs(xx-340)<134)).astype('f')
    mask*=np.clip((243-np.min(art,axis=2))/19,0,1)
    return mask.astype('f')

def collect(refs,maps):
    slots=json.loads((maps/'slots.json').read_text('utf8'))
    received={}
    for view,index in VIEWS.items():
        if not (maps/(view+'-rgb.png')).exists():continue
        sim=load(maps/(view+'-rgb.png'));ids=load(maps/(view+'-id.png'));uv=load(maps/(view+'-uv.png')).astype('int32')
        h,w=sim.shape[:2]
        art=Image.open(next(refs.glob(f'*_{index}_*'))).convert('RGB').resize((w,h),Image.LANCZOS)
        art=np.asarray(art).astype('f');sim=sim.astype('f')
        # Limit local registration to small subpanel variations. The silhouette
        # and eye spacing remain observable and are corrected by the sculpt.
        a=cv2.cvtColor(sim.astype('uint8'),cv2.COLOR_RGB2GRAY)
        b=cv2.cvtColor(art.astype('uint8'),cv2.COLOR_RGB2GRAY)
        dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        scale=.55;small=lambda im:cv2.resize(im,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
        flow=cv2.resize(dis.calc(small(a),small(b),None),(w,h))/scale
        close=view in ('bodice','sash')
        flow=g(flow,3 if close else 4);flow*=np.minimum(1,(57 if close else 7 if view=='face' else 5)/np.maximum(np.linalg.norm(flow,axis=2),.1))[:,:,None]
        Y,X=np.mgrid[:h,:w].astype('f')
        factor=.93 if close else .63
        art=cv2.remap(art,(X+factor*flow[:,:,0]).astype('f'),(Y+factor*flow[:,:,1]).astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        xx=X*(680 if view=='face' else 683)/w;yy=Y*(680 if view=='face' else 1024)/h
        u=((uv[:,:,0]<<4)+(uv[:,:,1]>>4))/4095.
        v=(((uv[:,:,1]&15)<<8)+uv[:,:,2])/4095.
        sim_s=g(sim,1.1);ref_s=g(art,1.1)
        delta=np.clip(np.log((ref_s+13)/(sim_s+13)),-.72,.62)
        # Preserve the fine work in the close-up reference wherever it resolves
        # more embroidery or individual hairs than the uncorrected material.
        detail=np.clip(((art-g(art,2))-(sim-g(sim,2)))/137,-.10,.10)
        for k,(n,src) in enumerate(zip(slots['names'],slots['sources'])):
            role=group(n)
            if role=='skip' or not src:continue
            if close and n not in ('Moon_MagnoliaSatin','绛金 · 绕腰交襟','鎏金火纹 · 前裙主片'):continue
            if role in ('face','eye') and view!='face':continue
            if view=='face' and role not in ('eye','ear','face','hair'):continue
            pixels=(ids[:,:,0]==k+1)&(ids[:,:,1]==64)&(ids[:,:,2]==153)
            if pixels.sum()<16:continue
            bound=cv2.distanceTransform(pixels.astype('uint8'),cv2.DIST_L2,3)
            good=refmask(role,view,art,xx,yy)*np.clip(bound/(1.8 if role=='eye' else 3.2),0,1)
            weight={'face':2.7,'front':1.4,'side':.71,'back':.95,'bodice':2.2,'sash':2.2}[view]
            if role=='hair' and view=='face':weight=1.8
            mask=pixels&(good>.07)
            if not mask.any():continue
            name=unquote(Path(urlparse(src).path).name)
            received.setdefault(name,[]).append((u[mask],v[mask],weight*good[mask],(delta+(1.8 if close else .47)*detail)[mask]))
    return received

def apply(refs,maps,runtime,amount,include=None):
    all_samples=collect(refs,maps)
    changed=0
    for name,sets in all_samples.items():
        if include is not None and not include(name):continue
        file=runtime/'textures'/name;source=np.array(Image.open(file));h,w=source.shape[:2]
        if min(w,h)<10:continue
        W=min(w,920);H=min(h,1080)
        sumw=np.zeros(W*H,dtype='f');sums=np.zeros((3,W*H),dtype='f')
        for u,v,bias,change in sets:
            # UVs follow the same unflipped image convention as the PMX loader.
            q=np.clip(np.rint(v*(H-1)).astype(int),0,H-1)*W+np.clip(np.rint(u*(W-1)).astype(int),0,W-1)
            sumw+=np.bincount(q,weights=bias,minlength=W*H).astype('f')
            for c in range(3):sums[c]+=np.bincount(q,weights=bias*change[:,c],minlength=W*H).astype('f')
        total=sumw.reshape(H,W);base=sums.T.reshape(H,W,3)
        w1=g(total,1.9);w2=g(total,8.);w3=g(total,24.)
        local=g(base,1.9)/np.maximum(w1[:,:,None],.000001)
        soft=g(base,8.)/np.maximum(w2[:,:,None],.000001)
        coarse=g(base,24.)/np.maximum(w3[:,:,None],.000001)
        f=np.clip(w1/.16,0,1)[:,:,None];b=np.clip(w2/.036,0,1)[:,:,None]
        gain=local*f+(1-f)*(soft*b+coarse*(1-b))
        valid=w3>.00055
        if not valid.any():continue
        dist,near=distance_transform_edt(~valid,return_indices=True)
        # Continue the local pigment around the turn of a rounded surface.
        gain=gain[tuple(near)]*np.exp(-dist[:,:,None]/35)
        if name.startswith(('skin-','calf-','collarbones')):
            gain=np.clip(.42*gain+.58*g(gain,6),-.32,.20)
        if name.startswith(('skirt-lining','silver.','gauze.','rose-silk.')):
            gain=.58*g(gain,8)+.17*gain
        gain=cv2.resize(gain,(w,h),interpolation=cv2.INTER_LINEAR)
        source[:,:,:3]=np.uint8(np.clip((source[:,:,:3]+13.)*np.exp(amount*gain)-13,0,255))
        Image.fromarray(source).save(file)
        changed+=1
    print(changed,'calibrated textures',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('references','captures','runtime'):p.add_argument(n,type=Path)
    p.add_argument('--amount',type=float,default=.85);args=p.parse_args()
    apply(args.references,args.captures,args.runtime,args.amount)
