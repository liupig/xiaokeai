"""Sewn cuff scrolls, bell collars and clearance underneath the crossed belt."""
from collections import defaultdict
from copy import deepcopy
import numpy as np
from scipy.interpolate import PchipInterpolator
from model import pmx,bdef
from wardrobe_patterns import normalize

def tuck(m,groups,components):
    grids=[np.unique(groups[i]).reshape(42,85) for i in (25,26)]
    geometry=np.array([v.co for v in m.vertices])
    centres=np.array([0.,.28])
    def shell(q):
        angle=(np.arctan2(q[:,0],.28-q[:,2])+np.pi*.5)%(2*np.pi)/np.pi
        which=angle>=1;u=angle%1;v=u*84;j=np.minimum(83,v.astype(int));d=v-j
        def row(t):
            a=np.where(which,grids[1][t,j],grids[0][t,j]);b=np.where(which,grids[1][t,j+1],grids[0][t,j+1])
            return geometry[a]*(1-d[:,None])+geometry[b]*d[:,None]
        upper=row(0)[:,1];lower=row(41)[:,1]
        t=np.clip((upper-q[:,1])/np.maximum(.1,upper-lower),0,1)*41
        k=np.minimum(40,t.astype(int));v=(t-k)[:,None]
        wall=row(k)*(1-v)+row(k+1)*v;return wall,lower,upper
    slots=[28,29,30,33,34,35,69,71,72,73]
    faces=[groups[i] for i in slots]
    for i,indices in [(27,[1,2,3]),(31,[1,3]),(19,[4,5,69,71]),(20,[4,5]),(22,[2,3])]:
        tags=components(groups[i]);faces.append(groups[i][np.isin(tags,indices)])
    ids=np.unique(np.concatenate(faces));q=geometry[ids].copy();wall,lo,hi=shell(q)
    radius=np.hypot(q[:,0],q[:,2]-.28);limit=np.hypot(wall[:,0],wall[:,2]-.28)-.085
    weight=np.clip((q[:,1]-lo+.43)/.43,0,1);weight=weight*weight*(3-2*weight)
    scale=1-weight*np.maximum(0,radius-limit)/np.maximum(radius,.001)
    q[:,0]*=scale;q[:,2]=.28+(q[:,2]-.28)*scale
    for i,pt in zip(ids[scale<1],q[scale<1].tolist()):m.vertices[i].co=pt
    # Slide the complete rigid gold flower along the outward ray to its new sash surface.
    tags=components(groups[19]);ids=np.unique(groups[19][np.isin(tags,range(40,48))]);anchor=np.unique(groups[19][tags==44])
    origin=geometry[anchor].mean(0,keepdims=True);wall,_,_=shell(origin)
    radial=normalize((origin[:,[0,2]]-centres));target=wall[:,[0,2]]+radial*.08
    delta=min(-.14,target[0,1]-.13-origin[0,2])
    for i in ids:
        v=m.vertices[i];v.co=(np.array(v.co)+[0,0,delta]).tolist()

def millwork(m,groups,components,register):
    cp=np.array([v.co for v in m.vertices]);cn=np.array([v.normal for v in m.vertices])
    per=components(groups[36]);metal=components(groups[19])
    def sweep(x,n,r,weights,fs):
        tangent=normalize(np.gradient(x,axis=0));axis=normalize(np.cross(tangent,n));other=normalize(np.cross(axis,tangent))
        ang=np.linspace(0,2*np.pi,7)
        no=axis[:,None]*np.cos(ang)[None,:,None]+other[:,None]*np.sin(ang)[None,:,None]
        pts=x[:,None]+no*np.broadcast_to(r,(len(x),))[:,None,None]
        start=len(m.vertices);rr,cc=pts.shape[:2]
        for j in range(rr):
            for k in range(cc):
                v=pmx.Vertex();v.co=pts[j,k].tolist();v.normal=no[j,k].tolist();v.uv=[k/(cc-1),j/(rr-1)];v.weight=weights[j];v.edge_scale=0;m.vertices.append(v)
        ids=np.arange(rr*cc).reshape(rr,cc)+start
        a,b,c,d=[q.ravel() for q in (ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:])]
        tri=np.vstack((np.stack((a,b,c),1),np.stack((a,c,d),1)));local=tri-start;q=pts.reshape(-1,3)[local];normal=no.reshape(-1,3)[local[:,0]]
        flip=np.sum(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])*normal,axis=1)>0;tri[flip]=tri[flip,::-1];fs.extend(tri.tolist())
    def material(name,part,fs,base,rough=.31):
        mat=deepcopy(base);mat.name=mat.name_e=name;mat.texture=-1
        mat.diffuse=[.47,.31,.18,1] if '铃' in name else [.62,.43,.24,1]
        register(mat,fs,part,None,dict(map='',tint=[1,1,1],roughness=rough,metalness=.66,sheen=.04,anisotropy=.47,coat=.10,specular=.33,bump=0,fill=.12))
    from fitting import DressedPose
    rig=DressedPose(type('Rig',(),{'model':m})())
    transforms={}
    def skin(index):
        w=m.vertices[index].weight
        key=(w.type,tuple(w.bones),tuple(w.weights))
        if key not in transforms:
            weights=[1.] if w.type==0 else ([w.weights[0],1-w.weights[0]] if len(w.bones)==2 else w.weights)
            transforms[key]=sum(f*rig.skin(b) for b,f in zip(w.bones,weights) if f)
        return transforms[key]
    def fitted(indices):
        return np.array([(skin(i)@np.r_[cp[i],1.])[:3] for i in indices])
    for k in (0,1):
        s='右' if k==0 else '左';grid=np.unique(groups[36][per==k]).reshape(48,55);fs=[]
        def follow(indices,radius,offset,faces):
            n=cn[indices]
            sweep(cp[indices]+n*offset,n,radius,[m.vertices[idx].weight for idx in indices],faces)
        follow(grid[-1],.007,.006,fs)
        # The second narrow gilt band keeps the same measured distance from
        # the lip even where the reverse of the bell hangs much further down.
        length=np.linalg.norm(np.diff(cp[grid],axis=0),axis=2)
        cum=np.vstack([np.zeros(grid.shape[1]),np.cumsum(length[::-1],axis=0)])
        rows=47-np.sum(cum<.163,axis=0).clip(1,15)
        j=np.arange(grid.shape[1]);lo=grid[rows,j];hi=grid[rows+1,j]
        frac=np.clip((.163-cum[46-rows,j])/np.maximum(length[rows,j],1e-7),0,1)
        n=normalize((1-frac[:,None])*cn[hi]+frac[:,None]*cn[lo])
        line=(1-frac[:,None])*cp[hi]+frac[:,None]*cp[lo]+n*.016
        sweep(line,n,.015,[m.vertices[idx].weight for idx in lo],fs)
        material(s+'袖口金线滚边',s+'象牙白阔袖',fs,m.materials[19],.38)
        for level in range(4):
            slot=37 if level%2==0 else 31
            tag=4*k+level//2 if slot==37 else 4+6*k+level//2
            panel=np.unique(groups[slot][components(groups[slot])==tag]).reshape(37,21)
            fs=[]
            # Continuous bound hem around the rounded shoulder leaf and up its
            # inside edge. The wide optical band and woven key live in its UV.
            run=np.r_[panel[::-1,-1],panel[0,:-1][::-1]]
            follow(panel[-1],.010 if level<2 else .009,.008,fs)
            follow(run,.014 if level<2 else .010,.009,fs)
            name=s+'前肩纱'+'一二三四'[level]
            mat=deepcopy(m.materials[19]);mat.name=mat.name_e=name+'·卷边'
            mat.texture=-1
            mat.diffuse=([.53,.35,.20,1] if level<2 else [.61,.43,.56,1])
            register(mat,fs,name,None,dict(map='',tint=[1,1,1],roughness=.36,
                     metalness=.42 if level<2 else .09,anisotropy=.52,sheen=.21,fill=.1))
        fs=[]
        for j in ([18,19] if k==0 else [35,36]):
            ids=np.unique(groups[19][metal==j]);p=cp[ids];mid=(p.min(0)+p.max(0))/2;rad=np.ptp(p,axis=0)*.502
            w=m.vertices[ids[0]].weight
            for lev in (-.075,.055):
                a=np.linspace(0,2*np.pi,46);x=mid+np.stack((rad[0]*np.cos(a),rad[1]*(lev+.23*np.sin(a)),rad[2]*np.sin(a)),1)
                n=normalize(x-mid);sweep(x,n,.009,[w]*len(x),fs)
        ringids=np.unique(groups[19][metal==(17 if k==0 else 34)]);rp=fitted(ringids)
        for j in ([18,19] if k==0 else [35,36]):
            vi=np.unique(groups[19][metal==j]);sphere=fitted(vi)
            # A small bent shank connects the crown of the bell to its nearest point on the wrist bangle.
            crown=np.argmax(sphere[:,1]);tip=sphere[crown];joint=np.argmin(np.linalg.norm(rp-tip,axis=1));anchor=rp[joint]
            t=np.linspace(0,1,19);line=anchor[None]*(1-t[:,None])+tip[None]*t[:,None]
            line[:,2]-=.059*np.sin(np.pi*t)
            refs=np.where(t<.45,ringids[joint],vi[crown])
            line=np.array([(np.linalg.inv(skin(i))@np.r_[p,1.])[:3] for i,p in zip(refs,line)])
            sweep(line,np.broadcast_to([0.,0.,-1.],line.shape),.023,[m.vertices[i].weight for i in refs],fs)
        material(s+'双铃合缝',s+'双铃腕链',fs,m.materials[19],.39)
