"""Continuous throat and auricles beneath the side hair of the V37 figure."""
from pathlib import Path
from collections import defaultdict
import json
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from model import Studio,param,pixels,native,pmx
from study import material_ids
from drape_studies import eased


def complete(m,runtime):
    g=material_ids(m);p=pixels([v.co for v in m.vertices]);first=len(p)
    st=Studio.__new__(Studio);st.model=m;st.tex=runtime/'textures'
    st.mats={};st.faces=defaultdict(list);st.bones={b.name:i for i,b in enumerate(m.bones)}
    st.textures={Path(x.path).name:i for i,x in enumerate(m.textures)}
    t,u=param(256,360);side=np.sin(np.pi*u)**2
    tone=np.array([205,162,153])+side[:,:,None]*np.array([3,3,5])
    tone-=np.exp(-((t-.18)/.24)**2)[:,:,None]*np.array([12,15,12])
    Image.fromarray(np.uint8(np.clip(tone,0,255))).save(st.tex/'nape-rose.png')
    name=st.material('肌肤 · 颈部与耳廓','nape-rose.png')
    t,u=param(41,57);a=2*np.pi*(u-.5)
    ys=[224,230,236,244,251,260,269,278,285]
    y=224+61*t;rx=np.interp(y,ys,[13,15.5,16.8,15.6,14.8,15.9,18.3,21.8,24])
    rz=np.interp(y,ys,[13.5,15.7,16.5,16.8,16.6,16.7,18,20,20])
    centre=np.interp(y,ys,[8.8,9.2,10,11.5,13.5,15,16,16,16])
    shape=np.stack((rx*np.sin(a),y,centre-rz*np.cos(a)),2)
    weights=[]
    for v in y.ravel():
        if v<254:weights.append(st.blend('頭','首',eased((v-232)/22)))
        else:weights.append(st.blend('首','上半身2',eased((v-254)/27)))
    st.grid(name,shape,np.stack((u,t),2),weights,np.stack((np.sin(a),a*0,-np.cos(a)),2))
    t,u=param(21,39);a=2*np.pi*u
    for sig in (-1,1):
        z=12.3-5.7*t*np.cos(a)+(1.4*t*np.sin(a))
        y=223+9.2*t*np.sin(a)
        x=sig*(24.2+3.5*np.exp(-((t-.75)/.15)**2)+1.3*np.sin(a)*t)
        sh=np.stack((x,y,z),2);st.grid(name,sh,np.stack((u,t),2),'頭',[sig,0,0])
        line=np.linspace(0,1,33)
        inner=np.stack((sig*(26.3+.7*np.sin(np.pi*line)),229-11*line,11+2.9*np.sin(np.pi*line)),1)
        st.tube(name,inner,.25+.49*np.sin(np.pi*line),'頭',8,width_axis=[sig,0,0])
    f=np.concatenate(st.faces[name]);mat=st.mats[name];mat.vertex_count=3*len(f);m.faces.extend(f.tolist());m.materials.append(mat)
    desc=runtime/'xiaokeai-pbr.json';d=json.loads(desc.read_text('utf8'))
    recipe=next(r.copy() for r in d['finishes'] if r['materials']==['Up_Skin']);recipe.update(materials=[name],map='',bump=0.,roughness=.8,metalness=0.)
    d['finishes'].append(recipe);desc.write_text(json.dumps(d,ensure_ascii=False),'utf8')
    # On the standing front plate the drops hang at the earlobes. Move the
    # mounts in depth with the new auricles while retaining their front outline.
    for n in ('朱砂 · 耳坠','香槟金 · 鎏线'):
        ids=g[n];x,y,z=p[ids].T
        use=ids[(abs(x)>18)&(abs(x)<34)&(y>222)&(y<256)&(abs(z)<11)]
        for i,co in zip(use,native(p[use]+[0,0,11.5]).tolist()):m.vertices[i].co=co
    newp=pixels([v.co for v in m.vertices[first:]])
    side=next(k for k in m.morphs if k.name=='ProfileStudy')
    x,y,z=newp.T;ang=np.deg2rad(22)*(1-eased((y-236)/48));new=newp.copy()
    new[:,0]=x*np.cos(ang)-(z-10)*np.sin(ang);new[:,2]=10+x*np.sin(ang)+(z-10)*np.cos(ang)
    for j,v in enumerate((new-newp)*[.02825,-.02825,.02825]):
        if np.linalg.norm(v)>.001:
            o=pmx.VertexMorphOffset();o.index=j+first;o.offset=v.tolist();side.offsets.append(o)


def pinned_hair(m):
    groups=material_ids(m);p=pixels([v.co for v in m.vertices])
    study=next(k for k in m.morphs if k.name=='TempleStudy')
    offsets={o.index:o for o in study.offsets};unit=np.array([.02825,-.02825,.02825])
    posed=p.copy()
    for i,o in offsets.items():posed[i]+=np.array(o.offset)/unit
    cap=posed[groups['月银 · 贴鬓发底与披发']];cap=cap[cap[:,0]>2];tree=cKDTree(cap[:,1:])
    def set_pose(ids,result):
        for i,d in zip(ids,(result-p[ids])*unit):
            if i in offsets:offsets[i].offset=d.tolist()
            elif np.linalg.norm(d)>.001:
                o=pmx.VertexMorphOffset();o.index=int(i);o.offset=d.tolist();study.offsets.append(o);offsets[i]=o
    for n in ('月银 · 中分前发','月银 · 顺丝长发','月银 · 耳簇与细鬓','月银 · 分缝发根'):
        ids=groups[n];q=posed[ids].copy();xx,yy,zz=q.T
        dd,ii=tree.query(q[:,1:],k=8);outer=cap[ii,0].max(1)
        take=eased((yy-165)/19)*(1-eased((yy-226)/37))*eased((zz+22)/20)*np.exp(-(dd[:,0]/6.5)**2)
        q[:,0]-=np.sign(xx)*np.maximum(0,abs(xx)-outer+1.9)*take*.95
        set_pose(ids,q)
    # Fold the wide neutral bouffant strands into the fastening. Translate
    # each cross-section uniformly so its back cannot coincide with its front.
    ids=groups['月银 · 簪下交拧发束']
    q=posed[ids].reshape(10,68,11,3).copy()
    for ring in q:
        c=ring.mean(1);local=ring-c[:,None]
        c[:,1]=198+(c[:,1]-198)*.66;c[:,2]=39+(c[:,2]-39)*.59
        dd,ii=tree.query(c[:,1:],k=8);outer=cap[ii,0].max(1)
        c[:,0]=np.sign(c[:,0])*gaussian_filter1d(outer,2)
        ring[:]=c[:,None]+local*.69
    set_pose(ids,q.reshape(-1,3))
