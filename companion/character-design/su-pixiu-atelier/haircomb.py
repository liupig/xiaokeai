"""The silver knot and five chased wires of the crescent hairpin in plate 196."""
from pathlib import Path
from collections import defaultdict
import json
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from model import Studio,pmx,pixels,curve,param,unit
from study import material_ids
from finish import finish


def mount(m,runtime,refs):
    groups=material_ids(m);p=pixels([v.co for v in m.vertices]);first=len(m.vertices)
    st=Studio.__new__(Studio);st.model=m;st.tex=runtime/'textures'
    st.bones={b.name:i for i,b in enumerate(m.bones)};st.textures={Path(t.path).name:i for i,t in enumerate(m.textures)}
    st.mats={};st.faces=defaultdict(list)
    silver=Image.open(next(refs.glob('*_196_*'))).convert('RGB').resize((1360,1360),Image.LANCZOS)
    silver.crop((958,1032,1270,1308)).resize((420,620),Image.LANCZOS).save(st.tex/'combed-silver.png')
    knot=st.material('月银 · 簪下交拧发束','combed-silver.png',gloss=.09)
    gold=st.material('香槟金 · 凤羽月簪',color=(.70,.47,.28),gloss=.49)
    lines=[
      [(103,116),(105,102),(108,94),(97,91),(87,83),(82,71),(83,58),(90,47),(99,40),(111,37),(122,39),(129,44)],
      [(104,115),(110,99),(121,80),(138,61),(157,49),(175,41),(195,32),(208,19),(216,0)],
      [(105,113),(119,89),(138,72),(153,65),(172,60),(190,50),(207,28),(216,0)],
      [(105,114),(119,92),(137,80),(155,74),(173,73),(189,64),(205,44),(216,0)],
      [(104,115),(115,96),(130,88),(148,84),(163,86),(176,83),(189,75),(201,72)],
      [(108,94),(98,95),(88,88),(80,78),(78,65),(80,54),(86,46),(98,40)]]
    t,u=param(68,11);tt=t[:,0]
    for sign in (-1,1):
        def loc(z,y,extra=0):
            width=33.8*np.sqrt(np.clip(1-((z-20)/54)**2-((y-200)/60)**2,.47,1))
            return np.stack((sign*(width+extra),y,z),-1)
        for j,(z0,y0,z1,y1,rad) in enumerate([(-13,177,48,198,4.1),(-14,188,50,193,3.8),(3,204,52,191,3.3),(25,203,60,195,4.0),(39,196,63,200,3.4)]):
            y=y0+(y1-y0)*tt+5*np.sin(np.pi*tt)
            z=z0+(z1-z0)*tt
            c=loc(z,y,1.9+1.7*np.sin(tt*np.pi))
            tangent=unit(np.gradient(c,axis=0));v=unit(np.cross(tangent,[sign,0,0]))
            width=.22+rad*np.sin(np.pi*tt)**.69
            ang=2*np.pi*u
            pos=c[:,None]+v[:,None]*width[:,None,None]*np.cos(ang)[:,:,None]
            pos[:,:,0]+=sign*(.56*width[:,None]*np.sin(ang))
            uv=np.stack((.1+.76*u,.02+.94*t),2)
            st.grid(knot,pos,uv,'頭',pos-c[:,None])
        for j,line in enumerate(lines):
            xy=curve(line,np.linspace(0,1,78));z=38+(xy[:,0]-103)*.275;y=200+(xy[:,1]-114)*.275
            c=loc(z,y,5.5+np.clip((z-39)/20,0,1)*2.)
            r=np.linspace(0,1,len(c));rad=(.13+.48*np.sin(np.pi*(.12+.88*r))**.82)
            if j in (0,1):rad*=1.28
            st.tube(gold,c,rad,'頭',9,width_axis=[sign,0,0],aspect=.64)
        for k in range(3):
            z=37.8+k*.46;y=199.1+k*.49;a=np.linspace(0,2*np.pi,28)
            c=loc(z+.78*np.cos(a),y+.96*np.sin(a),5.6+.27*np.cos(a))
            st.tube(gold,c,.31,'頭',7)
    recipes=[]
    for n in (knot,gold):
        f=np.concatenate(st.faces[n]);mat=st.mats[n];mat.vertex_count=len(f)*3
        m.faces.extend(f.tolist());m.materials.append(mat)
        recipes.append(dict(materials=[n],map='',tint=[.85,.80,.83] if n==knot else [1.,1.,1.],fill=.11,
                        roughness=.41,metalness=.73 if n==gold else .03,bump=0.,anisotropy=.34,sheen=.06,
                        sheenTint='#e0cdd6',sheenRough=.55,coat=.06,coatRough=.45,specular=.43,env=.54,film=0))
    finish(st,recipes);f=runtime/'xiaokeai-pbr.json';desc=json.loads(f.read_text('utf8'));desc['finishes'].extend(recipes);f.write_text(json.dumps(desc,ensure_ascii=False),'utf8')
    src=np.unique(np.concatenate([ids for n,ids in groups.items() if n.startswith(('月银','玄尖','QingyiScalp'))]))
    newp=pixels([v.co for v in m.vertices[first:]])
    d,ix=cKDTree(p[src]).query(newp,k=8);w=1/np.maximum(d,.3)**2;w/=w.sum(1)[:,None]
    for key in m.morphs:
        if key.name not in ('RearStudy','ProfileStudy'):continue
        delta=np.zeros((first,3))
        for a in key.offsets:delta[a.index]=a.offset
        vals=(delta[src[ix]]*w[:,:,None]).sum(1)
        for j in np.flatnonzero(np.linalg.norm(vals,axis=1)>.0001):
            a=pmx.VertexMorphOffset();a.index=first+int(j);a.offset=vals[j].tolist();key.offsets.append(a)
