"""Metric fit of the face and its expression keys to the square identity plate."""
import numpy as np
from model import pixels,native,unit
from textures import ART_Y,HEAD_Y

def portrait_space(co):
    p=pixels(co);x,y,z=p.T
    # The portrait and the standing view share their eye centres and floor.
    target_y=215.84+(np.interp(co[:,1],HEAD_Y,ART_Y)*680/940-358)/5.56
    w=np.clip((y-143)/16,0,1)*np.clip((258-y)/13,0,1)
    p[:,0]*=1-w*(1-(240*.02825*680/940)/5.56)
    p[:,1]+=w*(target_y-y)
    return native(p)

def fit(st):
    verts=st.model.vertices
    ids=set()
    for n,groups in st.faces.items():
        if n.startswith(('Face','Eye','QingyiScalp','月银','玄尖','朱砂 · 耳坠')) or n=='香槟金 · 鎏线':
            inds=np.unique(np.concatenate(groups).flatten())
            pts=pixels([verts[i].co for i in inds])
            ids.update(inds[(pts[:,1]<259)&(pts[:,1]>142)&(abs(pts[:,0])<83)])
    ids=np.array(sorted(ids))
    p=np.array([verts[j].co for j in ids]);old=dict(zip(ids,p))
    target=portrait_space(p)
    norm=np.array([verts[i].normal for i in ids])
    jac=np.stack([(portrait_space(p+v*.0002)-target)/.0002 for v in np.eye(3)],axis=2)
    n=unit(np.linalg.solve(np.swapaxes(jac,1,2),norm[...,None])[...,0])
    for i,pt,no in zip(ids,target.tolist(),n.tolist()):verts[i].co,verts[i].normal=pt,no
    for m in st.model.morphs:
        off=[o for o in m.offsets if o.index in old]
        if not off:continue
        q=np.array([old[o.index] for o in off])
        v=np.array([o.offset for o in off])
        for o,new in zip(off,(portrait_space(q+v)-portrait_space(q)).tolist()):o.offset=new
    for b in st.model.bones:
        px=pixels(b.location)
        if 151<px[1]<242 and abs(px[0])<43:b.location=portrait_space(np.array([b.location]))[0].tolist()
