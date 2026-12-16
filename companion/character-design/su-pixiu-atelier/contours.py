"""Transfer the measured silhouette residual into the skinned geometry of each pose."""
import json
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter1d
from scipy.spatial import cKDTree
from study import matrices,material_ids
from registration import CONFIG
from model import pmx
from drape_studies import eased

UNIT=np.array([.02825,-.02825,.02825])

def mask(a):
    a=a.astype(float);lo=a.min(2)
    v=np.uint8((lo<223)|((lo<237)&(a.max(2)-lo>16)))
    if v.shape[0]>900:v[970:]=0
    _,c,s,_=cv2.connectedComponentsWithStats(v)
    return cv2.morphologyEx(np.uint8(c==1+np.argmax(s[1:,4])),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))

def correspondence(maps,refs,view):
    n=CONFIG[view][0];sz=(680,680) if view=='face' else (683,1024)
    def read(im):return np.asarray(Image.open(im).convert('RGB').resize(sz,Image.LANCZOS))
    a=read(maps/(view+'-rgb.png'));b=read(next(refs.glob(f'*_{n}_*')))
    ma=mask(a);mb=mask(b);kernel=np.ones((3,3),np.uint8)
    ga=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY);gb=cv2.cvtColor(b,cv2.COLOR_RGB2GRAY)
    mix=lambda im,m:np.uint8(.52*im+.48*(1-m)*248)
    flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(mix(ga,ma),mix(gb,mb),None)
    flow=cv2.GaussianBlur(flow,(0,0),4.5)
    edge=lambda x:x-cv2.erode(x,kernel)
    e1,e2=edge(ma),edge(mb);sy,sx=np.where(e1);dy,dx=np.where(e2)
    tree=cKDTree(np.column_stack((dx,dy)))
    cur=np.column_stack((sx,sy));lead=flow[sy,sx]
    # Match curved tips along their measured motion and distribute the reverse
    # matches as well, so a missing outer wisp can expand the undercoat.
    _,i=tree.query(cur+.65*lead);target=np.column_stack((dx,dy))
    shift=target[i]-cur;rev=cKDTree(cur);_,j=rev.query(target)
    limit=lambda d,maxlen:d*np.minimum(1,maxlen/np.maximum(np.linalg.norm(d,axis=1),.01))[:,None]
    shape=(*ma.shape,);w=np.zeros(shape,'f');field=np.zeros((*shape,2),'f')
    np.add.at(w,(sy,sx),1);np.add.at(field,(sy,sx),limit(shift,30))
    np.add.at(w,(sy[j],sx[j]),.44);np.add.at(field,(sy[j],sx[j]),.44*limit(target-cur[j],30))
    sm=lambda a:cv2.GaussianBlur(a,(0,0),3.8)
    rim=sm(field)/np.maximum(sm(w)[:,:,None],1e-8)
    dist,near=distance_transform_edt(e1==0,return_indices=True)
    rim=rim[tuple(near)];fade=np.exp(-dist**2/(2*14.**2))[:,:,None]
    flow=np.clip(flow,-14,14)
    return .92*rim*fade+.20*flow*(1-fade)*np.exp(-dist[:,:,None]/49)

def screen(p,view):
    _,ox,oy,s,yaw=CONFIG[view];a=np.deg2rad(yaw)
    return np.column_stack((ox+s*(p[:,0]*np.cos(a)+p[:,2]*np.sin(a)),oy+s*(p[:,1]-950)))

def pull(p,view,field):
    xy=np.rint(screen(p,view)).astype(int);h,w=field.shape[:2]
    move=field[np.clip(xy[:,1],0,h-1),np.clip(xy[:,0],0,w-1)]
    _,_,_,s,yaw=CONFIG[view];ang=np.deg2rad(yaw)
    return np.column_stack((move[:,0]*np.cos(ang),move[:,1],move[:,0]*np.sin(ang)))/s

def leading_leg(p,groups):
    from sweep import C,S
    from scipy.ndimage import maximum_filter,gaussian_filter
    view=screen(p,'side');D=p@np.array([-S,0,-C])
    garment=np.unique(np.concatenate([ids for n,ids in groups.items() if any(k in n for k in ('裙','缎','纱','开衩','绡'))]))
    depth=np.full((1024,683),-600,dtype='f')
    x,y=np.rint(view[garment]).astype(int).T
    np.maximum.at(depth,(np.clip(y,0,1023),np.clip(x,0,682)),D[garment])
    depth=gaussian_filter(maximum_filter(depth,size=23),4.)
    ids=next(ix for n,ix in groups.items() if '右腿与足背' in n)
    ids=ids[view[ids,1]>506];a=view[ids].copy()
    ys=[520,550,600,650,700,750,800,850,890,920,938,950,962]
    centres=[492,494,492,484,474,464,455,449,441,445,455,469,487]
    widths=[13,19,31,33,28,30,33,37,39,45,59,52,19]
    src=[];width=[];advance=[]
    for h,c in zip(ys,centres):
        hit=np.where(abs(a[:,1]-h)<12)[0]
        if not len(hit):hit=np.argsort(abs(a[:,1]-h))[:10]
        l,r=np.percentile(a[hit,0],[3,97]);src.append((l+r)/2);width.append(max(4,r-l))
        advance.append(np.clip(depth[int(h),int(c)]+8-np.percentile(D[ids[hit]],85),0,78))
    y=a[:,1];src=np.interp(y,ys,src);ww=np.clip(np.interp(y,ys,widths)/np.interp(y,ys,width),.73,1.4)
    new=np.interp(y,ys,centres)+(a[:,0]-src)*ww
    fade=eased((y-508)/85);offset=(new-a[:,0])*fade/1.074
    adv=np.interp(y,ys,gaussian_filter1d(advance,1))*fade
    delta=np.column_stack((offset*C-adv*S,offset*0,-offset*S-adv*C))
    old=p[ids].copy();p[ids]+=delta
    tree=cKDTree(old)
    for n in ('香槟金 · 鎏线','月白 · 珠面','Down_Nail'):
        if n not in groups:continue
        ix=groups[n];ix=ix[(p[ix,0]<4)&(p[ix,1]>809)]
        if len(ix):
            dist,k=tree.query(p[ix]);p[ix]+=delta[k]*np.exp(-(dist[:,None]/17)**2)

def fit(m,refs,maps,adjust_leg=True):
    P,inv,rows=matrices(m);T=np.linalg.inv(inv);groups=material_ids(m)
    fields={n:correspondence(maps,refs,n) for n in CONFIG}
    f=pull(P,'front',fields['front'])
    head=np.unique(np.concatenate([ids for n,ids in groups.items() if n.startswith(('月银','玄尖','Face','Eye','朱砂 · 耳坠'))]))
    face=pull(P[head],'face',fields['face']);q=screen(P[head],'face')
    # The isolated portrait ends at the chin. Keep the neck and nape that
    # connect the head to the animated body of the standing plates.
    face*= (1-eased((q[:,1]-470)/111))[:,None];f[head]=.94*face+.06*f[head]
    neutral=.87*f
    for name,view in [('RearStudy','back'),('ProfileStudy','side')]:
        key=next(k for k in m.morphs if k.name==name);loc=np.zeros_like(P)
        for off in key.offsets:loc[off.index]=off.offset
        posed=P+np.einsum('nij,nj->ni',T[rows],loc)/UNIT
        moved=posed+.90*pull(posed,view,fields[view])
        if view=='side' and adjust_leg:leading_leg(moved,groups)
        change=loc+np.einsum('nij,nj->ni',inv[rows],(moved-posed-neutral)*UNIT)
        key.offsets=[]
        for i in np.flatnonzero(np.linalg.norm(change,axis=1)>.0010):
            o=pmx.VertexMorphOffset();o.index=int(i);o.offset=change[i].tolist();key.offsets.append(o)
    base=np.array([v.co for v in m.vertices])+np.einsum('nij,nj->ni',inv[rows],neutral*UNIT)
    for v,row in zip(m.vertices,base.tolist()):v.co=row
