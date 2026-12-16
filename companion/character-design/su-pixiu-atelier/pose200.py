"""Standing pose from plate 200. All leg changes are bone rotations on the unmodified base."""
import json
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from model import BASE
from fitting import DressedPose
from study import motion

def save_pose(model,runtime):
    bind=type('Rig',(),{'model':model})()
    pose=DressedPose(bind).pose
    names={b.name:i for i,b in enumerate(model.bones)}
    flip=np.diag([1.,1.,-1.])
    def evaluator():
        obj=DressedPose(bind);obj.pose=pose
        return obj
    def rotate(name,r):
        pose[name]=[[0,0,0],Rotation.from_matrix(flip@r@flip).as_quat().tolist(),[1,1,1]]
    for side,anx,kx,az in [('右',-.39,-.65,2.78),('左',.025,.72,.70)]:
        hip,knee,ankle=[side+s for s in ('足','ひざ','足首')]
        ids=[names[s] for s in (hip,knee,ankle)]
        base=evaluator()
        ay=base.posed(ids[2])[1,3]+(.81 if side=='右' else .03)
        def apply(v):
            rotate(hip,Rotation.from_euler('zx',[v[0],v[1]]).as_matrix())
            rotate(knee,Rotation.from_euler('zx',[0,v[2]]).as_matrix())
        def score(v):
            apply(v);p=evaluator();k,a=[p.posed(i)[:3,3] for i in ids[1:]]
            return [2*(a[0]-anx),a[1]-ay,1.5*(a[2]-az),.15*(k[0]-kx),.023*v[1]]
        fit=least_squares(score,[0,.1,-.2],bounds=([-.28,-.38,-.95],[.28,.64,0.]))
        apply(fit.x);p=evaluator();end=p.posed(ids[2])[:3,3].copy();par=model.bones[ids[2]].parent
        goal=Rotation.from_euler('x',.05 if side=='右' else -.03).as_matrix()
        rotate(ankle,p.posed(par)[:3,:3].T@goal)
        ik=side+'足ＩＫ'
        if ik in names:
            ii=names[ik];ip=model.bones[ii].parent;der=p.posed(ip)[:3,:3].T@(end-p.posed(ii)[:3,3])
            delta,q,sc=pose.get(ik,([0,0,0],[0,0,0,1],[1,1,1]));pose[ik]=[(np.array(delta)+flip@der).tolist(),q,sc]
    # MMD drives the D deformation chain by append rotation. The paused Three.js/Blender preview uses resolved FK.
    motion(runtime/'200正面设定站姿.vmd','',{k:v for k,v in pose.items() if not k.endswith('D')},True)
    for side in ('右','左'):
        for part in ('足','ひざ','足首'):pose[side+part+'D']=pose[side+part]
    (runtime/'preview-pose.json').write_text(json.dumps(pose,ensure_ascii=False),'utf8')
