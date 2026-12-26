"""Closed shoulder straps, underlap and optically neutral cloth charts from the front design."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.interpolate import PchipInterpolator
from PIL import Image
from model import curve,pmx
from wardrobe_patterns import normalize,sheet_path

def clean_chart(a,plate):
    h,w=a.shape[:2];sc=w/800
    points={
     193:[(104,379),(115,313),(140,309),(153,273),(173,291),(197,259),(221,256),(268,285),(290,286),(332,311),(398,378),(439,335),(492,288),(550,278),(603,246),(631,241),(653,259),(685,255),(695,309),(716,312),(712,457),(695,576),(641,609),(602,600),(563,604),(508,618),(454,649),(394,683),(334,742),(273,709),(202,675),(154,648),(123,552)],
     191:[(195,132),(245,136),(319,159),(358,174),(427,127),(489,101),(550,88),(584,91),(615,88),(598,148),(587,190),(583,248),(591,292),(621,356),(616,368),(588,368),(548,354),(502,326),(475,313),(449,335),(409,373),(364,417),(320,450),(290,460),(253,448),(211,426),(180,396),(176,366),(185,330),(206,276),(220,239),(216,199)]}[plate]
    mask=np.zeros((h,w),np.uint8);cv2.fillPoly(mask,[np.rint(np.array(points)*sc).astype('i')],1)
    r,g,b=a.astype(np.int16).transpose(2,0,1)
    good=(mask>0)&((r-g<26)&(g-b<24)&(r-g>-9)&(g>89) if plate==193 else (r>g*1.19)&(r>b*1.09))
    where=distance_transform_edt(~good,return_distances=False,return_indices=True)
    return a[tuple(where)]

def restore_straps(m,groups,ids,pose,border):
    from wardrobe_register import stage_xy,page_to_full
    tris=pose[np.concatenate([groups[i] for i in (13,15,17)])]
    a,b,c=tris[:,0],tris[:,1]-tris[:,0],tris[:,2]-tris[:,0];den=b[:,0]*c[:,1]-b[:,1]*c[:,0];den=np.where(abs(den)<1e-5,np.nan,den)
    def skin(x,y,back):
        ux=x-a[:,0];uy=y-a[:,1];u=(ux*c[:,1]-uy*c[:,0])/den;v=(b[:,0]*uy-b[:,1]*ux)/den
        inside=(u>=-.0005)&(v>=-.0005)&(u+v<=1.0005)
        z=a[:,2]+u*b[:,2]+v*c[:,2]
        if inside.any():return (np.max(z[inside])+1. if back else np.min(z[inside])-1.5)
        d=(tris.mean(1)[:,:2]-[x,y]);jj=np.argmin((d*d).sum(1));return tris[jj,:,2].mean()
    for k,side in enumerate((-1,1)):
        # Trace the thin pale strip in 193 to the neck-side edge of the shoulder.
        xf=np.array([160,174,197,221,245],float);yf=np.array([281,226,159,101,54],float)
        x0,y0=page_to_full(23,xf,yf);x0,y0=stage_xy(x0,y0);x0=side*np.abs(x0)
        edge=tris[(tris[:,:,0].min(1)<=x0[-1])&(tris[:,:,0].max(1)>=x0[-1])]
        crest=max(y0[-1]-13,edge[:,:,1].min()+1) if len(edge) else y0[-1]-4
        top=np.array([x0[-1],crest])
        front=curve(list(zip(x0,y0))+[top],np.linspace(0,1,17))
        back=curve([top,[side*31,290],[side*36,302],[side*43,316],[side*45,332]],np.linspace(0,1,16))
        path=np.vstack((front,back[1:]));zs=np.array([skin(x,y,j>=17) for j,(x,y) in enumerate(path)])
        zs[15:19]=np.linspace(zs[14],zs[19],6)[1:-1]
        line=np.column_stack((path,zs))
        border(20,2+k,line,.78,8);border(19,k,line+[side*.62,0,-.06],.18,8)

def cuff_texture(refs,runtime,m):
    from scipy.ndimage import gaussian_filter
    from wardrobe_register import stage_xy
    im=np.array(Image.open(sheet_path(refs,200)).convert('RGB').resize((1066,1600),Image.LANCZOS))
    t,u=np.meshgrid(np.linspace(0,1,620),np.linspace(0,1,620),indexing='ij');s=2*u-1
    x=(1-t)*(194-12*s)+t*(154-25*s)
    y=(1-t)*(289-4*s)+t*(371-22*s)+3*(1-s*s)
    sam=cv2.remap(im,(2*x).astype('f'),(2*y).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    r,g,b=sam.astype(float).transpose(2,0,1)
    mask=(g>130)&(r-g<43)&(r>g+2)&(b>g-35)&(b<r-4)
    near=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    sam=sam[tuple(near)].astype(float)
    # Reduce baked contact shadow; let the stage relight the satin's soft directional folds.
    val=.73*sam+.27*np.array([233,218,209]);val+=np.sin((u*3.8+.16*np.cos(t*3))*np.pi*2)[:,:,None]*2
    Image.fromarray(np.uint8(np.clip(val,0,255))).save(runtime/'textures/ivory-bell.png')

def tuck_front_lining(m,groups,components,refs,runtime):
    from wardrobe_register import stage_xy
    from model import UNIT
    tag=components(groups[27]);ix=np.unique(groups[27][tag==0]).reshape(36,89)
    t,u=np.meshgrid(np.linspace(0,1,36),np.linspace(0,1,89),indexing='ij');a=(u-.5)*2*np.pi
    # A continuous hip lining. Keep the front modesty panel under the crimson skirt and side slits.
    from wardrobe_depth import FrontDepth
    def hem(t,a):
        front=447-34*np.exp(-((66*np.abs(np.sin(a))-37.)/12.)**2)
        rear=411+9*abs(np.sin(a));w=np.clip(np.cos(a)*3,0,1)
        yy=(1-t)*(280+2*np.cos(a))+t*(front*w+rear*(1-w))
        rad=np.interp(yy,[275,285,298,306,315,326,346,375,398,436],[24,27,30.7,32.4,37.1,44.1,53,60,65,68])
        return 267+rad*np.sin(a),yy
    xf,yf=hem(t,a);x,y=stage_xy(xf,yf)
    p=np.stack((x*UNIT,(950-y)*UNIT,(8-(54+3*t)*np.cos(a))*UNIT),2)
    wrap=FrontDepth(np.array([v.co for v in m.vertices]),groups[25])
    outside=wrap.outside(p[:,:,0],p[:,:,1]);front=np.clip(np.cos(a)*8,0,1)
    influence=np.clip(1-outside/.055,0,1)*front
    deeper=np.maximum(p[:,:,2],wrap.read(p[:,:,0],p[:,:,1])+.12)
    p[:,:,2]+=influence*(deeper-p[:,:,2])
    n=normalize(np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)))
    radial=np.stack((np.sin(a),np.full_like(t,-.10),-np.cos(a)),2)
    n=np.where(((n*radial).sum(2)<0)[:,:,None],-n,n)
    for i,v,no,uv in zip(ix.ravel(),p.reshape(-1,3),n.reshape(-1,3),np.stack((u,t),2).reshape(-1,2)):
        m.vertices[i].co=v.tolist();m.vertices[i].normal=no.tolist();m.vertices[i].uv=uv.tolist()
    t2,u2=np.meshgrid(np.linspace(0,1,500),np.linspace(0,1,1000),indexing='ij');ang=(u2-.5)*2*np.pi
    xf,yf=hem(t2,ang)
    xx=(xf-266)/.18+400;yy=(yf-280)/.18+170
    art=np.array(Image.open(sheet_path(refs,191)).convert('RGB').resize((800,800),Image.LANCZOS))
    rgb=cv2.remap(art,xx.astype('f'),yy.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    R,G,B=rgb.astype(float).transpose(2,0,1)
    good=(R>1.67*G)&(B<G*1.33)&(R>B*1.35)&(xx>75)&(xx<720)&(yy>465)
    near=distance_transform_edt(~good,return_distances=False,return_indices=True);rgb=rgb[tuple(near)].astype(float)
    gain=.88+.10*np.cos(ang*3)**2+.035*np.sin(7*ang+t2*3)
    rgb=np.clip(rgb*gain[:,:,None],0,255)
    file=runtime/'textures/191-red-hip-underlap.jpg';Image.fromarray(rgb.astype('uint8')).save(file,quality=95)
    tx=pmx.Texture();tx.path=str(file);m.textures.append(tx);return len(m.textures)-1
