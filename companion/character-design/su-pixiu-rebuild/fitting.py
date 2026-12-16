"""Fit the V37 figure to the standing plate; draw cloth in the relaxed pose."""
import json
from functools import lru_cache
import numpy as np
from scipy.spatial.transform import Rotation
from model import BASE, UNIT, pixels, native, unit


def leg_shift(x,y):
    side=np.where(x>0,1.,-1.)
    left=np.interp(y,[445,480,545,660,785,881,950],[0,0,4,9,32,58,60])
    right=np.interp(y,[445,480,545,660,785,881,950],[0,0,0,6,10,11,12])
    return np.where(side>0,left,right)


def fit_figure(st):
    for name in ('Down_Skin','Down_Nail'):
        for j in np.unique(st.faces[name][0]):
            v=st.model.vertices[j];p=pixels(v.co)
            p[0]+=leg_shift(p[0],p[1]);v.co=native(p).tolist()
    for b in st.model.bones:
        if b.name[0:1] not in ('左','右'):continue
        p=pixels(b.location)
        if p[1]>445:
            p[0]+=leg_shift(1 if b.name.startswith('左') else -1,p[1])
            b.location=native(p).tolist()
    # Lower the bust apex into the scalloped neckline; preserve shoulders and neck.
    for name in ('Up_Skin','QingyiTorso'):
        for j in np.unique(st.faces[name][0]):
            v=st.model.vertices[j];p=pixels(v.co);x,y,z=p
            w=np.clip((61-abs(x))/15,0,1)*np.clip((17-z)/26,0,1)
            p[1]+=12*np.exp(-((y-307)/24)**2)*w
            v.co=native(p).tolist()


class DressedPose:
    def __init__(self,st):
        self.st=st
        self.pose=json.loads((BASE/'preview-pose.json').read_text('utf8'))

    @lru_cache(None)
    def posed(self,i):
        b=self.st.model.bones[i]
        parent=b.parent
        rest=np.asarray(b.location)
        offset=rest-(np.asarray(self.st.model.bones[parent].location) if parent>=0 else 0)
        delta,q,_=self.pose.get(b.name,([0]*3,[0,0,0,1],None))
        flip=np.diag([1.,1.,-1.])
        local=np.eye(4);local[:3,:3]=flip@Rotation.from_quat(q).as_matrix()@flip
        local[:3,3]=offset+flip@delta
        return (self.posed(parent) if parent>=0 else np.eye(4))@local

    @lru_cache(None)
    def skin(self,i):
        m=self.posed(i).copy()
        m[:3,3]-=m[:3,:3]@np.asarray(self.st.model.bones[i].location)
        return m

    def to_bind(self,first):
        batch=self.st.model.vertices[first:]
        transforms=[]
        for vert in batch:
            w=vert.weight
            if w.type==0:result=self.skin(w.bones[0])
            else:
                values=w.weights if len(w.bones)!=2 else (w.weights[0],1-w.weights[0])
                result=sum(weight*self.skin(bone) for bone,weight in zip(w.bones,values) if weight)
            transforms.append(result)
        matrices=np.asarray(transforms)
        xyz=np.array([v.co for v in batch]);norm=np.array([v.normal for v in batch])
        xyz=np.linalg.solve(matrices[:,:3,:3],(xyz-matrices[:,:3,3])[:,:,None])[:,:,0]
        norm=unit(np.einsum('nji,nj->ni',matrices[:,:3,:3],norm))
        for v,co,no in zip(batch,xyz.tolist(),norm.tolist()):v.co,v.normal=co,no
