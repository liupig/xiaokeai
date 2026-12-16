"""A continuous UV-unwrapped scalp and undercoat beneath the separated locks."""
from pathlib import Path
from collections import defaultdict
import json
import numpy as np
import cv2
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter1d
from scipy.spatial import cKDTree
from model import pixels,native,param,Studio,pmx
from study import material_ids
from drape_studies import eased
from finish import finish


def complete(m,runtime,refs):
    groups=material_ids(m);p=pixels([v.co for v in m.vertices]);first=len(p)
    head=p[groups['QingyiScalp']];head=head[(head[:,1]<231)&(head[:,1]>146)]
    hphi=np.arctan2(head[:,0],-(head[:,2]-17));hr=np.hypot(head[:,0],head[:,2]-17)
    tree=cKDTree(np.column_stack((head[:,1],43*np.sin(hphi),43*np.cos(hphi))))
    def surface(t,u,sample=False):
        phi=(2*u-1)*np.pi;deg=np.abs(phi)*180/np.pi
        hem=np.interp(deg,[0,12,25,38,49,58,69,79,87,94,105,125,153,180],
                      [189,188,192,198,204,213,222,231,254,285,305,316,330,338])
        hem+=1.8*np.sin(17*phi)*eased((deg-50)/55)
        y=157+(hem-157)*t
        ys=[157,159,165,175,187,200,212,228,248,274,299,319,341]
        rx=np.interp(y,ys,[.32,14,25.5,34,38.3,39.6,39,37.4,35.7,39.5,41,36,22])
        rz=np.interp(y,ys,[.36,17.2,30,39,42.3,43.7,43,39.5,38,41,40,32,13])
        cz=np.interp(y,ys,[17,17,17,17,17,17,17,18,24,38,56,74,98])
        rad=1/np.sqrt((np.sin(phi)/rx)**2+(np.cos(phi)/rz)**2)
        if not sample:
            pts=np.stack((y,43*np.sin(phi),43*np.cos(phi)),-1).reshape(-1,3)
            dist,ii=tree.query(pts,k=5)
            desired=np.sum(hr[ii]/np.maximum(.6,dist)**2,axis=1)/np.sum(1/np.maximum(.6,dist)**2,axis=1)
            weight=eased((232-y)/19)*eased((y-157)/7)*np.exp(-(dist[:,0].reshape(y.shape)/10)**2)
            rad+=np.clip(desired.reshape(y.shape)+1.35-rad,0,8)*weight
        fiber=(.55*np.sin(23*phi+y*.042)+.24*np.sin(52*phi-y*.066))
        rad+=fiber*eased((y-157)/15)
        rad*=1-.075*(1-eased((y-160)/28))
        x=rad*np.sin(phi);z=cz-rad*np.cos(phi)
        frontal=eased((np.cos(phi)+.25)/.88)
        z+=16*frontal*eased((y-173)/27)
        y+=6.5*(1-eased((y-157)/37))
        return np.stack((x,y,z),-1),phi
    def clean_plate(n,box=None):
        im=Image.open(next(refs.glob('*_'+str(n)+'_*'))).convert('RGB')
        im=im.resize((683,1024) if n==185 else (680,680),Image.LANCZOS)
        if box:im=im.crop(box)
        a=np.array(im).astype('f');r,g,b=a.transpose(2,0,1)
        ok=(r-g<16)&(g-b<10)&(r-b<16)&(g>64)&(np.min(a,axis=2)<232)
        yy,xx=np.mgrid[:ok.shape[0],:ok.shape[1]]
        if n==199:
            face=np.interp(yy,[219,247,286,331,366,410,464,500,539,553],[2,33,65,95,112,106,87,55,13,0])
            ok&=(yy<219)|(abs(xx-340)>face+3)
        if n==196:
            edge=np.interp(yy,[100,160,220,265,310,355,410,477],[37,53,103,115,105,111,125,145])
            ok&=(yy<130)|(xx>edge)
        # The hairpin and skin are physically separate from this UV surface.
        invalid=~ok;near=distance_transform_edt(invalid,return_distances=False,return_indices=True)
        return a[tuple(near)]
    front=clean_plate(199);side=clean_plate(196,(0,0,341,478));back=clean_plate(185)
    t,u=param(1024,1536);pt,ph=surface(t,u,True);x,y,z=pt.transpose(2,0,1)
    sample=lambda a,x,y:cv2.remap(a,x.astype('f'),y.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    f=sample(front,340+5.56*x,358+(y-215.84)*5.56)
    s=sample(side,79+3.36*(z+11),226+3.36*(y-215))
    b=sample(back,340-1.036*x,950+(y-950)*1.036)
    facing=np.cos(ph)
    wf=eased((facing-.37)/.54);wb=eased((-facing-.23)/.62)
    pigment=wf[:,:,None]*f+wb[:,:,None]*b+(1-wf-wb)[:,:,None]*s
    # Continue individual strands around each turn of the cranium.
    noise=3*np.sin(844*u+4.5*np.sin(9*t+23*u))+1.9*np.sin(1753*u-8*t)
    pigment=np.clip(pigment*.94+np.array([12,10,13])+noise[:,:,None],0,255)
    tex=runtime/'textures';Image.fromarray(np.uint8(pigment)).save(tex/'silver-mantle.png')
    st=Studio.__new__(Studio);st.model=m;st.tex=tex;st.mats={};st.faces=defaultdict(list)
    st.textures={Path(t.path).name:i for i,t in enumerate(m.textures)}
    st.bones={b.name:i for i,b in enumerate(m.bones)}
    mat=st.material('月银 · 贴鬓发底与披发','silver-mantle.png',gloss=.055)
    t,u=param(93,149);pt,ph=surface(t,u)
    st.grid(mat,pt,np.stack((u,t),2),'頭',np.stack((np.sin(ph),t*0,-np.cos(ph)),2))
    faces=np.concatenate(st.faces[mat]);st.mats[mat].vertex_count=3*len(faces)
    m.faces.extend(faces.tolist());m.materials.append(st.mats[mat])
    # Fit the pin foot against the actual scalp under the silver knot.
    hemisphere=pt.reshape(-1,3);hemisphere=hemisphere[hemisphere[:,0]>2]
    side_tree=cKDTree(hemisphere[:,1:])
    for n,margin in [('香槟金 · 凤羽月簪',3.2),('月银 · 簪下交拧发束',.38)]:
        ids=groups[n];cursor=0
        loops=([(78,10)]*6+[(28,8)]*3)*2 if '凤羽' in n else [(68,11)]*10
        for number,(rows,cols) in enumerate(loops):
            ring=ids[cursor:cursor+rows*cols];cursor+=len(ring)
            q=p[ring].reshape(rows,cols,3).copy();c=q.mean(1)
            dd,ii=side_tree.query(c[:,1:],k=8);outer=np.max(hemisphere[ii,0],axis=1)
            height=margin+(.17*(number%5) if '交拧' in n else 0)
            shift=np.clip(outer+height-abs(c[:,0]),0,8)*np.exp(-(dd[:,0]/7)**2)
            q[:,:,0]+=np.sign(c[:,0,None])*gaussian_filter1d(shift,2)[:,None]
            for j,co in zip(ring,native(q.reshape(-1,3)).tolist()):m.vertices[j].co=co
        assert cursor==len(ids)
    desc_path=runtime/'xiaokeai-pbr.json';desc=json.loads(desc_path.read_text('utf8'))
    recipes=[dict(materials=[mat],map='',tint=[.88,.86,.90],fill=.17,roughness=.64,metalness=0.,bump=.0014,anisotropy=.66,
                  sheen=.24,sheenTint='#e5d9e3',sheenRough=.63,coat=.025,coatRough=.46,specular=.28,env=.27,film=0)]
    finish(st,recipes);desc['finishes'].extend(recipes);desc_path.write_text(json.dumps(desc,ensure_ascii=False),'utf8')
    near=np.unique(np.concatenate([i for n,i in groups.items() if n.startswith(('月银','QingyiScalp'))]))
    dd,ii=cKDTree(p[near]).query(pt.reshape(-1,3),k=10);w=1/np.maximum(dd,.55)**2;w/=w.sum(1)[:,None]
    for key in m.morphs:
        if key.name not in ('RearStudy','ProfileStudy'):continue
        delta=np.zeros((first,3))
        for off in key.offsets:delta[off.index]=off.offset
        vals=(delta[near[ii]]*w[:,:,None]).sum(1)
        for j in np.flatnonzero(np.linalg.norm(vals,axis=1)>.0001):
            off=pmx.VertexMorphOffset();off.index=first+j;off.offset=vals[j].tolist();key.offsets.append(off)
