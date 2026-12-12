"""Rig the existing crest fibers and their native PMX ribbons to one spring chain."""
import base64
import importlib.util
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

here=Path(__file__).resolve().parent
root=here.parent
spec=importlib.util.spec_from_file_location('pmx',root.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
pmx=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pmx)


def add_chain(model,head,points):
    chain=[]
    def body(name,bone,center,moving,j):
        rigid=pmx.Rigid()
        rigid.name=rigid.name_e=name
        rigid.bone=bone
        rigid.location=center.tolist()
        rigid.rotation=[0.]*3
        rigid.type=0
        rigid.size=[.050 if moving else .035,0.,0.]
        rigid.mode=1 if moving else 0
        rigid.collision_group_number=15 if moving else 13
        rigid.collision_group_mask=0
        rigid.mass=.15/(1+.25*j) if moving else 0.
        rigid.velocity_attenuation=.91
        rigid.rotation_attenuation=.96
        rigid.friction=.25
        rigid.bounce=0.
        model.rigids.append(rigid)
        return len(model.rigids)-1

    parent=head
    previous=body('WH_daimao_pin',head,points[0],False,0)
    for j,(start,end) in enumerate(zip(points,points[1:])):
        bone=pmx.Bone()
        bone.name=bone.name_e='WH_daimao_'+str(j)
        bone.location=start.tolist()
        bone.parent=parent
        bone.displayConnection=(end-start).tolist()
        bone.isMovable=False
        model.bones.append(bone)
        parent=len(model.bones)-1
        chain.append(parent)
        current=body(bone.name,parent,(start+end)*.5,True,j)
        rigid=model.rigids[current]
        length=np.linalg.norm(end-start)
        axis=(end-start)/length
        if axis[1]<0:
            axis=-axis
        radius,height=min(.31*length,.15),.56*length
        rigid.type=2
        rigid.size=[radius,height,0.]
        rigid.rotation=[np.arctan2(axis[2],axis[1]),0.,-np.arcsin(np.clip(axis[0],-1,1))]
        joint=pmx.Joint()
        joint.name=joint.name_e=bone.name
        joint.src_rigid,joint.dest_rigid=previous,current
        joint.location=start.tolist()
        joint.minimum_location=joint.maximum_location=joint.rotation=joint.spring_constant=[0.]*3
        limit=[.057,.080,.11,.15][j]
        joint.minimum_rotation=[-limit]*3
        joint.maximum_rotation=[limit]*3
        joint.spring_rotation_constant=[10*rigid.mass*(height*height+5*radius*radius)]*3
        model.joints.append(joint)
        previous=current
    return chain


def weight_native_cards(model,head,chain,top,first,step):
    offset=0
    for mat in model.materials:
        end=offset+mat.vertex_count//3
        if mat.name=='MoonHair_Fibres':
            faces=np.asarray(model.faces[offset:end])
            break
        offset=end
    else:
        raise ValueError('Original PMX hair cards missing')
    ids,tri=np.unique(faces,return_inverse=True)
    tri=tri.reshape(-1,3)
    a,b=tri.ravel(),np.roll(tri,1,axis=1).ravel()
    graph=coo_matrix((np.ones(len(a),bool),(a,b)),shape=(len(ids),len(ids))).tocsr()
    _,component=connected_components(graph,directed=False)
    y=np.array([model.vertices[i].co[1] for i in ids])
    crest=np.unique(component[y>top])
    assert len(crest)==9
    bones=[head,*chain]
    for idx in ids[np.isin(component,crest)]:
        vert=model.vertices[idx]
        t=np.clip((vert.uv[1]-first)/step,0,len(chain))
        lower=int(t)
        blend=t-lower
        w=pmx.BoneWeight()
        if blend<1.e-5 or 1-blend<1.e-5:
            w.type=0;w.bones=[bones[round(t)]];w.weights=[]
        else:
            w.type=1;w.bones=bones[lower:lower+2];w.weights=[1-blend]
        vert.weight=w
    return len(crest)


def build():
    runtime=here/'runtime'
    source=next((root/'v36').glob('*.zip'))
    with zipfile.ZipFile(source) as old:
        old.extractall(runtime)
        names=old.namelist()
    manifest=runtime/'xiaokeai-pbr.json'
    profile=json.loads(manifest.read_text('utf8'))
    blob=(runtime/profile['strandGroom']).read_bytes()
    _,n,rows,_,*bounds=struct.unpack_from('<4sIII7f',blob)
    q=np.frombuffer(blob,offset=44,dtype='<u2').reshape(n,rows,4)
    highest=q[:,:,1].max(1)*1./65535*bounds[4]+bounds[1]
    crest=np.flatnonzero(highest>22.88)
    assert len(crest)==100 and np.all(np.diff(crest)==1)
    points=(q[crest,:,:3].mean(axis=0)/65535*bounds[3:6]+bounds[:3])*[1,1,-1]
    physics=profile['strandPhysics']
    first,step=physics['first'],physics['step']
    knots=np.rint((first+np.arange(5)*step)*(rows-1)).astype(int)
    path=next(runtime.glob('*.pmx'))
    model=pmx.load(str(path))
    head=next(i for i,b in enumerate(model.bones) if b.name=='頭')
    chain=add_chain(model,head,points[knots])
    cards=weight_native_cards(model,head,chain,22.88,first,step)
    bone_names=[model.bones[i].name for i in chain]
    physics['chains'].append(bone_names)
    assignment=np.frombuffer(base64.b64decode(physics['assignment']),dtype='u1').copy()
    assert not np.any(assignment[crest])
    assignment[crest]=len(physics['chains'])
    physics['assignment']=base64.b64encode(assignment).decode()
    profile['cowlickMotion']={'bones':bone_names}
    pmx.save(str(path),model)
    manifest.write_text(json.dumps(profile,ensure_ascii=False),encoding='utf8')
    with zipfile.ZipFile(here/'深蓝鲸女仆·灵动呆毛-PMX.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as package:
        for name in names:
            package.write(runtime/name,name)
    print(len(crest), 'crest fibers;',cards,'native ribbons;',len(model.rigids),'bodies;',len(model.joints),'joints',flush=True)


if __name__=='__main__':
    build()
