"""Wrap the parted fringe along the temple and keep each hair UV free of skin."""
from pathlib import Path
from types import SimpleNamespace
import cv2
import numpy as np
from PIL import Image
from model import pixels,native,pmx
from study import material_ids
from drape_studies import eased


def fit(m,runtime,refs):
    g=material_ids(m);p=pixels([v.co for v in m.vertices]);change=np.zeros_like(p)
    ids=g['月银 · 中分前发'];x,y,z=p[ids].T;ax=abs(x)
    # In front this envelope follows the part and the jaw. Its outer locks
    # continue behind the eye and over the temple knot in the profile study.
    shell=17-41*np.sqrt(np.clip(1-(np.minimum(ax,37)/38)**2-((y-202)/60)**2,.025,1))
    shell+=24*eased((ax-8)/31)*eased((y-175)/38)+26*eased((ax-28)/29)
    edge=-8+.79*(ax-16)
    shell+=np.maximum(0,edge-shell)*eased((y-190)/19)*eased((ax-11)/10)
    change[ids,2]=.93*(shell-z)
    # Flat strips of the long fringe should lie over the same head envelope.
    # Keep the hair that falls beyond the jaw free to hang from its own roots.
    ids2=g['月银 · 顺丝长发'];x,y,z=p[ids2].T
    push=np.maximum(0,-6+.54*(abs(x)-17)-z)*eased((abs(x)-16)/13)*eased((y-184)/22)*(1-eased((y-223)/25))
    change[ids2,2]+=np.minimum(30,push)
    for j in np.flatnonzero(np.linalg.norm(change,axis=1)>.0001):
        m.vertices[j].co=native(p[j]+change[j]).tolist()
    shape=next(k for k in m.morphs if k.name=='ProfileStudy');existing={a.index:a for a in shape.offsets}
    for j in np.flatnonzero(abs(change[:,2])>.0001):
        rotation=.384*(1-eased((p[j,1]-236)/48))*(1-eased((abs(p[j,0])-65)/15))
        dz=change[j,2]*.02825;delta=np.array([-np.sin(rotation)*dz,0,(np.cos(rotation)-1)*dz])
        if j not in existing:
            a=pmx.VertexMorphOffset();a.index=int(j);a.offset=delta.tolist();shape.offsets.append(a)
        else:existing[j].offset=(np.asarray(existing[j].offset)+delta).tolist()
    # The earlier small pin occupied the same temple as the fully traced 196
    # ornament. Keep the waist, ankles and separate ear drops on the gold slot.
    off=0;faces=np.asarray(m.faces);new=[]
    co=np.array([v.co for v in m.vertices])
    for mat in m.materials:
        n=mat.vertex_count//3;f=faces[off:off+n];off+=n
        if mat.name=='香槟金 · 鎏线':
            c=p[f].mean(1)
            old=(abs(c[:,0])>27)&(c[:,1]>178)&(c[:,1]<220)&(c[:,2]>13)
            f=f[~old]
        if mat.name in ('月银 · 中分前发','月银 · 顺丝长发'):
            ix,local=np.unique(f,return_inverse=True);local=local.reshape(-1,3)
            points=co[f];normal=-np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
            vertex=np.zeros((len(ix),3))
            for col in local.T:np.add.at(vertex,col,normal)
            lengths=np.linalg.norm(vertex,axis=1);valid=lengths>1e-10
            for j,norm in zip(ix[valid],(vertex[valid]/lengths[valid,None]).tolist()):m.vertices[j].normal=norm
        mat.vertex_count=len(f)*3;new.extend(f.tolist())
    m.faces=new
    tex=runtime/'textures'
    def photo(n):
        return Image.open(next(refs.glob('*_'+str(n)+'_*'))).convert('RGB')
    def resize(im,size):return np.array(im.resize(size,Image.LANCZOS)).astype('f')
    def save(file,data):Image.fromarray(np.uint8(np.clip(data,0,255))).save(tex/file)
    def plate(n,box,wh,size):
        im=photo(n);sx,sy=im.width/wh[0],im.height/wh[1]
        return resize(im.crop(tuple(round(v*(sx if i%2==0 else sy)) for i,v in enumerate(box))),size)
    def repigment(name,n,box,wh,factor):
        old=Image.open(tex/name);a=np.asarray(old).astype('f');src=plate(n,box,wh,old.size)
        a[:,:,:3]=src+np.clip(a[:,:,:3]-src,-29,29)*(1-factor);save(name,a)
    repigment('inner-ear.png',197,(15,15,380,424),(400,450),.88)
    repigment('parted-silver.png',199,(32,62,650,428),(680,680),.76)
    # Restore a clean keratin colour in the side and under-coat. Photographic
    # skin or white paper between locks belongs to a different physical surface.
    raw=photo(196).resize((1360,1360),Image.LANCZOS).crop((1020,1065,1220,1270))
    from fox import fibers
    fibers(SimpleNamespace(tex=tex))
    base=np.array(Image.open(tex/'silver.png')).astype('f');res=resize(raw,(base.shape[1],base.shape[0]))
    l=res.mean(2);hi=l-cv2.GaussianBlur(l,(0,0),6)
    save('silver.png',base*.94+(.07*(l-160)+hi*.34)[:,:,None])
    f=tex/'silver-back.png';im=Image.open(f);w,h=im.size
    a=plate(184,(274,136,409,356),(683,1024),im.size)
    y,x=np.mgrid[:h,:w];y=136+220*y/h;x=274+135*x/w
    width=np.interp(y,[136,150,170,195,220,245,270,290,310,330,345,356],[7,23,29,36,35,37,38,36,29,17,5,0])
    mask=eased((width-abs(x-341))/7)*eased((29-(a[:,:,0]-a[:,:,1]))/12)*eased((238-a.mean(2))/21)
    clean=resize(raw,(w,h))
    original=np.array(im.convert('RGB')).astype('f')
    a+=np.clip(original-a,-26,26)*.35
    save('silver-back.png',a*mask[:,:,None]+clean*(1-mask[:,:,None]))
    # Only the silver fibers are present in this alpha layer.
    f=tex/'temple-silver.png';a=np.array(Image.open(f).convert('RGBA'));h,w=a.shape[:2]
    yy,xx=np.mgrid[:h,:w];xx=xx*680/w;yy=yy*680/h
    width=np.interp(yy,[235,300,350,403,469,514,549,572,680],[0,55,101,108,86,59,24,0,0])
    skin=(abs(xx-340)<width+2)&(yy>245)
    a[:,:,3]=np.where(skin,0,a[:,:,3]);Image.fromarray(a).save(f)


def temple_study(m):
    from study import morph
    groups=material_ids(m);p=pixels([v.co for v in m.vertices]);delta=np.zeros_like(p)
    for n,ids in groups.items():
        if n not in ('月银 · 中分前发','月银 · 顺丝长发','月银 · 分缝发根','月银 · 耳簇与细鬓','月银 · 后发与束绺','月银 · 贴鬓发底与披发'):continue
        x,y,z=p[ids].T
        # Plate 196 shows the temple pinned back to reveal the eye in profile.
        boundary=np.interp(y,[157,169,184,197,205,211,215,222,236,262,294,340],
                           [9,-15,-26,-24,-14,-3,7,14,14,13,19,35])
        w=eased((abs(x)-5)/14)*eased((y-161)/23)
        if n=='月银 · 中分前发':w=np.maximum(w,.85*eased((y-183)/28))
        delta[ids,2]=np.maximum(0,boundary-z)*w
        if n=='月银 · 贴鬓发底与披发':
            flow=eased((y-222)/36)*(1-eased((y-294)/35))*eased((z-12)/21)*(1-eased((z-70)/34))
            delta[ids,0]+=np.sign(x)*13*flow
    unit=np.array([.02825,-.02825,.02825]);morph(m,'TempleStudy',delta*unit)
    side=next(k for k in m.morphs if k.name=='ProfileStudy')
    existing={o.index:o for o in side.offsets}
    for i in np.flatnonzero(np.linalg.norm(delta,axis=1)>.025):
        a=.384*(1-eased((p[i,1]-236)/48));x,y,z=delta[i]
        d=.65*np.array([x*np.cos(a)-z*np.sin(a),y,z*np.cos(a)+x*np.sin(a)])*unit
        if i in existing:existing[i].offset=(np.array(existing[i].offset)+d).tolist()
        else:
            off=pmx.VertexMorphOffset();off.index=int(i);off.offset=d.tolist();side.offsets.append(off)


def under_scalp(m):
    # The donor's opaque untextured scalp extends through the temples of the
    # fitted face. Keep it as the inner skull beneath the new continuous groom.
    ids=material_ids(m)['QingyiScalp'];p=pixels([m.vertices[i].co for i in ids])
    centre=np.array([0.,202.,17.])
    for i,pt in zip(ids,native(centre+(p-centre)*[.62,.59,.70]).tolist()):m.vertices[i].co=pt
