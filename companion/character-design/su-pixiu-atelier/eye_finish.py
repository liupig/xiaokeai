"""Complete the eye socket behind the movable iris and transfer its detail pigment."""
import json
from pathlib import Path
from collections import defaultdict
from copy import deepcopy
import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from model import Studio,param,pixels,pmx
from study import material_ids


def close_lids(m):
    ids=material_ids(m)['肌肤 · 眼球巩膜']
    p=pixels([m.vertices[j].co for j in ids])
    screen=(335-68*31/5.56+31*abs(p[:,0]))*.5
    closed=np.interp(screen,[47,72,90,125,160,187,216,244,269,291,315],
                     [210,204,200,201,202,199,194,186,175,163,157])
    y=215.84-5/5.56+(2*closed-355)/31
    for key in m.morphs:
        if key.name not in ('まばたき','ウィンク','ウィンク右','笑い'):continue
        use=np.ones(len(p),bool)
        if key.name=='ウィンク':use=p[:,0]>0
        if key.name=='ウィンク右':use=p[:,0]<0
        # The V37 upper and lower lids meet on a bowed, asymmetric line.
        # Withdraw the auxiliary socket beneath that line as each eye closes.
        factor=.99 if key.name!='笑い' else .94
        delta=np.column_stack((np.zeros(len(p)),-(y-p[:,1])*factor*.02825,np.full(len(p),.072)))
        for j,d in zip(ids[use],delta[use].tolist()):
            off=pmx.VertexMorphOffset();off.index=int(j);off.offset=d;key.offsets.append(off)


def finish_eye(m,runtime,refs):
    groups=material_ids(m);xyz=pixels([v.co for v in m.vertices])
    st=Studio.__new__(Studio);st.model=m;st.tex=runtime/'textures'
    st.bones={b.name:i for i,b in enumerate(m.bones)}
    st.mats={};st.faces=defaultdict(list);st.textures={Path(t.path).name:i for i,t in enumerate(m.textures)}
    art=np.asarray(Image.open(next(refs.glob('*_198_*'))).convert('RGB').resize((1360,1360),Image.LANCZOS))
    # Author the full socket, including its area hidden by the iris and lids.
    y,x=np.mgrid[:256,:640].astype('f');u=x/639;v=y/255
    sx=(63+187*u)*4;sy=(197-34*u+20*(v-.5))*4
    left=cv2.remap(art,np.minimum(sx,110*4).astype('f'),sy.astype('f'),cv2.INTER_LINEAR)
    right=cv2.remap(art,np.maximum(sx,216*4).astype('f'),sy.astype('f'),cv2.INTER_LINEAR)
    mix=np.clip((u-.34)/.35,0,1)[:,:,None]
    sclera=left*(1-mix)+right*mix
    sclera=.64*sclera+.36*np.array([215,190,183])+4*np.cos((u-.5)*np.pi)[:,:,None]
    Image.fromarray(np.uint8(np.clip(sclera,0,255))).save(st.tex/'orbital-sclera.png')
    mat=st.material('肌肤 · 眼球巩膜','orbital-sclera.png',gloss=.11)
    first=len(m.vertices);source=[];distances=[]
    for sign in (-1,1):
        t,u=param(28,57);x=sign*(2.3+20.3*u)
        y=209.7+11.8*t-.095*(abs(x)-12.2)
        # Anterior globe behind the articulated iris. Its periphery curves
        # back beneath the orbital rim and stays inside the closed eyelids.
        z=-8.8+.025*(abs(x)-8.)**2+.066*(y-215.)**2
        p=np.stack((x,y,z),2)
        # Eyeball orientation is driven by the eye bone. The socket backing
        # follows the head, including all whole-head study movements.
        st.grid(mat,p,np.stack((u,t),2),'頭',[0,0,-1])
        orbit=groups['Face_Eyewhite'];orbit=orbit[sign*xyz[orbit,0]>0]
        tree=cKDTree(xyz[orbit,:2]);dist,ind=tree.query(p[:,:,:2].reshape(-1,2),k=4)
        source.extend(orbit[ind]);distances.extend(dist)
    faces=np.concatenate(st.faces[mat]);new=st.mats[mat];new.vertex_count=len(faces)*3
    m.faces.extend(faces.tolist());m.materials.append(new)
    weights=1/np.maximum(np.array(distances),.08)**2
    weights/=weights.sum(1)[:,None];source=np.array(source)
    for shape in m.morphs:
        if shape.name not in ('ProfileStudy','RearStudy'):continue
        old=np.zeros((first,3))
        for off in shape.offsets:old[off.index]=off.offset
        change=(old[source]*weights[:,:,None]).sum(1)
        for j in np.flatnonzero(np.linalg.norm(change,axis=1)>.0001):
            off=pmx.VertexMorphOffset();off.index=first+int(j);off.offset=change[j].tolist();shape.offsets.append(off)
    data=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))
    data['finishes'].append(dict(materials=[mat],map='',tint=[.89,.85,.85],fill=.13,roughness=.37,metalness=0.,bump=0.,
                           anisotropy=0.,sheen=.02,sheenTint='#e2c2bd',sheenRough=.65,coat=.10,coatRough=.3,specular=.31,env=.26,film=0))
    (runtime/'xiaokeai-pbr.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    name=st.tex/'eye-portrait.png';base=np.array(Image.open(name).convert('RGB').resize((1480,296),Image.LANCZOS)).astype('f')
    Y,X=np.mgrid[:296,:1480].astype('f');xx=X/4;yy=Y/4
    for centre,mirror in ((90.8,-1),(274.1,1)):
        dx=(xx-centre)/22.6;dy=(yy-34.3)/20.7
        radial=np.hypot(dx,dy);sx=(162+45*dx*mirror)*4;sy=(174+43*dy)*4
        pigment=cv2.remap(art,sx.astype('f'),sy.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        w=np.clip((1.05-radial)/.17,0,1)[:,:,None]
        base=base*(1-w)+pigment*w
    Image.fromarray(np.uint8(np.clip(base,0,255))).save(name)
    close_lids(m)
