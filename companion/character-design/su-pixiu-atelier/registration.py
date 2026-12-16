"""Small multiview geometry corrections derived from registered stage renders."""
from pathlib import Path
import json,sys
import numpy as np
import cv2
from scipy.ndimage import distance_transform_edt,gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image
from model import pmx,pixels,native
from study import matrices,material_ids
from calibrate import group

CONFIG={'front':(187,340,950,1.,0),'side':(186,467,963,1.074,-56),'back':(185,340,950,1.036,180),'face':(199,340,358+(950-215.84)*5.56,5.56,0)}
def fields(refs,folder,view):
    n,ox,oy,s,yaw=CONFIG[view]; wh=(680,680) if view=='face' else (683,1024)
    im=lambda f:np.array(Image.open(f).convert('RGB').resize(wh,Image.LANCZOS))
    actual=im(folder/(view+'-rgb.png'));target=im(next(refs.glob(f'*_{n}_*')))
    ids=np.array(Image.open(folder/(view+'-id.png')).resize(wh,Image.NEAREST))
    def mask(a):
        a=a.astype('f');g=a.min(2);m=((g<222)|((g<236)&(a.max(2)-g>17))).astype('uint8')
        if view!='face':m[970:]=0
        k,cc,stats,_=cv2.connectedComponentsWithStats(m)
        return cv2.morphologyEx(np.uint8(cc==1+np.argmax(stats[1:,4])),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    ma,mb=mask(actual),mask(target)
    h,w=ma.shape
    a=cv2.cvtColor(actual,cv2.COLOR_RGB2GRAY);b=cv2.cvtColor(target,cv2.COLOR_RGB2GRAY)
    # Include the garment's outer contour as well as local fold evidence.
    a=np.uint8(.77*a+.23*(1-ma)*245);b=np.uint8(.77*b+.23*(1-mb)*245)
    flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(a,b,None)
    flow=cv2.GaussianBlur(flow,(0,0),3.6)
    edge1=ma-cv2.erode(ma,np.ones((3,3),np.uint8));edge2=mb-cv2.erode(mb,np.ones((3,3),np.uint8))
    d,idx=distance_transform_edt(edge2==0,return_indices=True)
    ey,ex=np.where(edge1);refxy=np.array([idx[1,ey,ex],idx[0,ey,ex]]).T
    delta=(refxy-np.column_stack((ex,ey))).astype('f')
    delta*=np.minimum(1,22/np.maximum(1,np.linalg.norm(delta,axis=1)))[:,None]
    q=np.zeros((h,w,2),'f');wt=np.zeros((h,w),'f');q[ey,ex]=delta;wt[ey,ex]=1
    wgt=cv2.GaussianBlur(wt,(0,0),6.)
    rim=cv2.GaussianBlur(q,(0,0),6.)/np.maximum(.00001,wgt[:,:,None])
    k=np.clip(wgt*17,0,.91)[:,:,None]
    return ids[:,:,0],flow*(1-k)+rim*k

def correct(m,refs,maps):
    P,inv,mw=matrices(m);G=material_ids(m);names=json.loads((maps/'slots.json').read_text('utf8'))['names']
    buffers={v:fields(refs,maps,v) for v in CONFIG}
    total=np.zeros((len(P),3));counts=np.zeros(len(P));angle=np.deg2rad(56)
    for name,ids in G.items():
        g=group(name)
        if name.startswith('狐火'):g='fur'
        if g in ('skip','eye','face') or name not in names:continue
        q=P[ids];N=len(q);num=names.index(name)+1;options={}
        for view,(seg,flow) in buffers.items():
            _,ox,oy,s,yaw=CONFIG[view];a=np.deg2rad(yaw)
            xy=np.column_stack((ox+s*(q[:,0]*np.cos(a)+q[:,2]*np.sin(a)),oy+(q[:,1]-950)*s))
            px=np.rint(xy).astype('int32');px[:,0]=np.clip(px[:,0],0,seg.shape[1]-1);px[:,1]=np.clip(px[:,1],0,seg.shape[0]-1)
            ok=seg[px[:,1],px[:,0]]==num
            if ok.sum()<9:continue
            raw=flow[px[ok,1],px[ok,0]]/s
            # Extend visible local measurements into the same physical piece;
            # spatial smoothing keeps trim and its supporting fabric together.
            tree=cKDTree(q[ok]);dist,idx=tree.query(q,k=min(12,int(ok.sum())))
            w=np.exp(-np.minimum(40,dist/10.)**2);norm=w.sum(1)
            v=(raw[idx]*w[:,:,None]).sum(1)/np.maximum(norm[:,None],1e-9)
            reliability=np.exp(-np.minimum(50,dist[:,0]/32.)**2)
            options[view]=v*reliability[:,None]
        dst=np.zeros((N,3))
        f=options.get('front',np.zeros((N,2)));b=options.get('back',np.zeros((N,2)));v=options.get('side',np.zeros((N,2)))
        if g in ('hair','ear'):
            close=options.get('face',f)
            f=.32*f+.68*close
        frontward=np.clip((42-q[:,2])/94,0,1)
        if g=='fur':frontward=np.ones(N)*.93
        if g=='skin':frontward=np.maximum(frontward,.83)
        # Rear garment geometry follows the back seam of its own plate.
        if any(x in name for x in ('后裙','背腰','后襟','腕后','背身')):frontward*=.10
        if 'back' not in options:frontward[:]=1
        if 'front' not in options:frontward[:]=0
        dst[:,0]=(frontward*f[:,0]-(1-frontward)*b[:,0])*.65
        dst[:,1]=((frontward*f[:,1]+(1-frontward)*b[:,1])*.81+.19*v[:,1])*.65
        dst[:,2]=(dst[:,0]*np.cos(angle)-v[:,0])/np.sin(angle)*.65
        bound=8 if g in ('hair','ear','skin') else 17
        dst=np.clip(dst,-bound,bound)
        if g=='skin':dst*=.21
        if g in ('hair','ear'):dst*=.48
        if g=='fur':dst*=.75
        total[ids]+=dst;counts[ids]+=1
    total/=np.maximum(1,counts[:,None])
    # Thin jewellery, seams, isolated submeshes and bones inherit the smooth
    # displacement of their nearest measured supporting surface.
    ok=counts>0;tree=cKDTree(P[ok]);miss=np.flatnonzero(~ok)
    dist,k=tree.query(P[miss],k=5);w=np.exp(-np.minimum(30,dist/5)**2)
    inferred=(total[ok][k]*w[:,:,None]).sum(1)/np.maximum(w.sum(1)[:,None],1e-8)
    eligible=(P[miss,1]>264)&(dist[:,0]<6)
    total[miss[eligible]]=inferred[eligible]*.80
    old=np.array([v.co for v in m.vertices]);d=total*[.02825,-.02825,.02825]
    out=old+np.einsum('nij,nj->ni',inv[mw],d)
    for v,c in zip(m.vertices,out.tolist()):v.co=c
    for b in m.bones:
        if not b.name.startswith(('尾','裾')):continue
        xy=pixels(b.location);dist,k=tree.query(xy,k=9)
        if dist[0]<18:b.location=(np.array(b.location)+np.median(total[ok][k],0)*[.02825,-.02825,.02825]).tolist()
    return np.linalg.norm(total,axis=1).mean()
