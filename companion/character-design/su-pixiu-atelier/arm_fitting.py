"""Keep both arms intact and fit independently removable sleeves on the existing skeleton."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

from armhole_fit import Mannequin, ORIGIN, SC
from model import bdef, pmx


def parts(profile):
    record = profile['wardrobeParts']
    groups = {}
    for side in '左右':
        groups[side+'袖'] = [name for name, part in record.items()
                             if part['piece'].startswith(side) and
                             (part['collection']=='阔袖与袖纱' or '环肩纱' in part['piece'])]
    groups['腕饰'] = [name for name, part in record.items() if '双铃腕链' in part['piece']]
    groups['狐尾'] = [name for name, layer in profile['meshLayers'].items()
                     if layer=='狐耳狐尾' and '尾' in name]
    assert len(groups['狐尾'])==20 and all(groups.values())
    return [dict(label=label, materials=names, visible=False) for label,names in groups.items()]


def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


def free_fall(fig,side,profile):
    model=fig.m
    sleeve=[fig.slots[name] for name,part in profile['wardrobeParts'].items()
            if part['collection']=='阔袖与袖纱' and part['piece'].startswith(side)]
    ids=np.unique(np.concatenate([fig.ids[i] for i in sleeve]))
    elbow=next(i for i,b in enumerate(model.bones) if b.name==side+'ひじ')
    pose=fig.bones[elbow]
    # These hinge positions are taken from the center of the actually fitted
    # lower fabric. The bell opening itself stays on the existing arm rig.
    path=[]
    for y in (408.,467.,526.):
        cloud=fig.p[ids][np.abs(fig.p[ids,1]-y)<4]
        pt=np.median(cloud,axis=0)
        path.append(np.linalg.solve(pose[:,:3],(pt-ORIGIN)/SC-pose[:,3]))

    def rigid(name,bone,position,moving):
        r=pmx.Rigid();r.name=r.name_e=name;r.bone=bone
        r.mode=2 if moving else 0
        r.type=0;r.collision_group_number=14;r.collision_group_mask=0
        r.size=[.16,0.,0.];r.location=position.tolist();r.rotation=[0.]*3
        r.mass=.055 if moving else 0.;r.velocity_attenuation=.57;r.rotation_attenuation=.75
        r.friction=.2;r.bounce=0.
        model.rigids.append(r)
        return len(model.rigids)-1

    parent=elbow
    previous=rigid(side+'阔袖固定点',elbow,path[0],False)
    controls=[]
    for k,suffix in enumerate(('垂袖折点','垂袖自由端')):
        bone=pmx.Bone();bone.name=bone.name_e=side+suffix;bone.parent=parent
        bone.location=path[k].tolist();bone.displayConnection=(path[k+1]-path[k]).tolist()
        bone.isMovable=False;bone.transAfterPhis=True
        model.bones.append(bone);parent=len(model.bones)-1;controls.append(parent)
        current=rigid(bone.name,parent,(path[k]+path[k+1])*.5,True)
        joint=pmx.Joint();joint.name=joint.name_e=bone.name; joint.src_rigid=previous;joint.dest_rigid=current
        joint.location=path[k].tolist();joint.rotation=[0.]*3
        joint.minimum_location=joint.maximum_location=joint.spring_constant=[0.]*3
        angle=(.78,.57)[k]
        joint.minimum_rotation=[-angle,-.27,-angle];joint.maximum_rotation=[angle,.27,angle]
        joint.spring_rotation_constant=[.75,1.15,.75]
        model.joints.append(joint);previous=current
    # Transfer only forearm influence. Every skin, nail, bracelet, shoulder
    # fastening and finger keeps its original bone indices and coordinates.
    for i in ids[fig.p[ids,1]>403]:
        orig={int(b):float(w) for b,w in zip(fig.bi[i],fig.bw[i]) if w>1e-6}
        weight=orig.get(elbow,0.)
        if weight==0:continue
        y=fig.p[i,1]
        cloth=weight*smooth((y-403.)/50.)
        tip=smooth((y-455.)/51.)
        orig[elbow]-=cloth
        orig[controls[0]]=cloth*(1-tip)
        orig[controls[1]]=cloth*tip
        used=sorted(((b,w) for b,w in orig.items() if w>1e-7),key=lambda q:-q[1])[:4]
        total=sum(w for _,w in used)
        model.vertices[i].weight=bdef([b for b,_ in used],[w/total for _,w in used])


def build(source,runtime):
    if source.resolve()==runtime.resolve():raise ValueError('Separate fitting edition required')
    shutil.copytree(source,runtime,dirs_exist_ok=True)
    file=runtime/'xiaokeai-pbr.json'
    profile=json.loads(file.read_text('utf8'))
    profile['fittingParts']=parts(profile)
    fig=Mannequin(runtime)
    for side in '左右':free_fall(fig,side,profile)
    pmx.save(str(fig.path),fig.m)
    file.write_text(json.dumps(profile,ensure_ascii=False),'utf8')
    note=runtime/'角色说明.txt'
    note.write_text('苏貔貅 · 人物试装\n舞台初始露出双臂，舞台控制台可单独开关左袖、右袖、腕饰、狐尾。\n'
                    +'\n'.join(note.read_text('utf8').splitlines()[1:])+'\n','utf8')


if __name__=='__main__':
    build(*(Path(a).resolve() for a in sys.argv[1:3]))
