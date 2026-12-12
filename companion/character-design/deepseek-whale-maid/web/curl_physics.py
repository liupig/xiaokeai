"""Build Bullet guides from the authored curls and skin both groom representations."""
import base64
import copy
import numpy as np
import bpy

def family(obj):
    for prefix, label in [('长发','rear'),('外层','rear'),('鬓边','curl'),('鬓角 · 01','neck')]:
        if obj.name.startswith(prefix): return label
    return None

def paths(obj):
    xyz = np.empty((len(obj.data.curves),58,3),'f')
    obj.data.position_data.foreach_get('vector',xyz.ravel())
    matrix = np.array(obj.matrix_world)
    return xyz @ matrix[:3,:3].T + matrix[:3,3]

def features(xyz):
    rows = np.rint(np.array([.28,.51,.73,.94])*(xyz.shape[1]-1)).astype(int)
    return xyz[:,rows].reshape(len(xyz),-1)

def nearest(x, centers):
    return np.concatenate([np.argmin(((chunk[:,None]-centers)**2).sum(-1),axis=1)
                           for chunk in np.array_split(x,max(1,len(x)//700))])

class CurlPhysics:
    first = .20
    step = .18

    def __init__(self,P,model,donor,bones,matrices):
        self.head = bones['頭']
        self.groups = {}
        self.bone_ids = []
        self.names = []
        labels = []
        head_matrix = matrices[self.head]
        inverse = np.linalg.inv(head_matrix)
        def to_rest(x):
            v = x @ inverse[:3,:3].T + inverse[:3,3]
            return v[...,[0,2,1]]/.08
        # Retain the official rest placement and orientation of the body capsules.
        for original in donor.rigids:
            if original.name not in {'腰','上半身','胸','首','頭','左肩','右肩','左腕','右腕','左ひじ','右ひじ'}: continue
            r = copy.deepcopy(original)
            r.collision_group_number, r.collision_group_mask = 14, 1<<15
            model.rigids.append(r)
        def sphere(name, bone, location, dynamic, radius):
            r=P.Rigid()
            r.name=r.name_e=name
            r.bone=bone
            r.type=0
            r.size=[radius,0.,0.]
            r.location=location.tolist()
            r.rotation=[0.]*3
            r.mode=1 if dynamic else 0
            r.collision_group_number=15 if dynamic else 13
            r.collision_group_mask=1<<14 if dynamic else 0
            r.mass=.085 if dynamic else 0.
            r.velocity_attenuation=.76
            r.rotation_attenuation=.88
            r.friction=.30
            r.bounce=0.
            model.rigids.append(r)
            return len(model.rigids)-1
        objects=sorted((o for o in bpy.data.collections['靛蓝 · 单根发丝'].objects if o.type=='CURVES' and not o.hide_render),
                       key=lambda o:(not o.name.startswith('冠发'),o.name))
        for label,count in [('rear',10),('curl',8),('neck',2)]:
            members=[o for o in objects if family(o)==label]
            xyz=np.concatenate([paths(o) for o in members])
            feat=features(xyz)
            centers = [feat[0]]
            for _ in range(1,count):
                centers.append(feat[np.argmax(np.min(((feat[:,None]-centers)**2).sum(-1),axis=1))])
            for _ in range(14):
                assignment=nearest(feat,centers)
                centers=np.array([feat[assignment==i].mean(0) for i in range(count)])
            offset=len(self.names)
            self.groups[label]=(offset,centers)
            for k in range(count):
                spine=to_rest(xyz[assignment==k].mean(0))
                rows=np.rint((self.first+self.step*np.arange(5))*57).astype(int)
                points=spine[rows]
                tag=f'WH_{label}_{k:02d}'
                parent=self.head
                prev=sphere(tag+'_pin',parent,points[0],False,.04)
                chain=[]
                for j,(a,b) in enumerate(zip(points,points[1:])):
                    bone=P.Bone()
                    bone.name=bone.name_e=f'{tag}_{j}'
                    bone.location=a.tolist()
                    bone.parent=parent
                    bone.isMovable=False
                    bone.displayConnection=(b-a).tolist()
                    parent=len(model.bones)
                    bones[bone.name]=parent
                    model.bones.append(bone)
                    matrices.append(head_matrix)
                    chain.append(parent)
                    body=sphere(bone.name,parent,a*.24+b*.76,True,.13 if label!='neck' else .085)
                    joint=P.Joint()
                    joint.name=joint.name_e=bone.name
                    joint.src_rigid,joint.dest_rigid=prev,body
                    joint.location=a.tolist()
                    joint.rotation=joint.maximum_location=joint.minimum_location=joint.spring_constant=[0.]*3
                    limit=[.13,.18,.22,.25][j]
                    joint.minimum_rotation=[-limit]*3
                    joint.maximum_rotation=[limit]*3
                    joint.spring_rotation_constant=[(19.-j*3.)]*3
                    model.joints.append(joint)
                    prev=body
                self.bone_ids.append(chain)
                self.names.append([model.bones[i].name for i in chain])
        for o in objects:
            g=self.groups.get(family(o))
            labels.append(nearest(features(paths(o)),g[1])+g[0]+1 if g else np.zeros(len(o.data.curves),int))
        self.profile=dict(chains=self.names, first=self.first, step=self.step,
                          assignment=base64.b64encode(np.concatenate(labels).astype('u1').tobytes()).decode('ascii'))

    def bind_cards(self,obj,vertices,ids,weights):
        g=self.groups.get(family(obj))
        if g is None: return
        rows=46 if obj.name.startswith(('长发','外层','鬓边')) else 25
        cards=vertices.reshape(-1,rows,3,3)
        chain=np.array(self.bone_ids)[g[0]+nearest(features(cards.mean(2)),g[1])]
        chain=np.column_stack([np.full(len(cards),self.head),chain])
        t=np.clip((np.linspace(0,1,rows)-self.first)/self.step,0,4)
        lo=t.astype(int)
        hi=np.minimum(lo+1,4)
        ids[:,0]=np.repeat(chain[:,lo],3,axis=1).ravel()
        ids[:,1]=np.repeat(chain[:,hi],3,axis=1).ravel()
        weights[:,1]=np.tile(np.repeat(t-lo,3),len(cards))
        weights[:,0]=1-weights[:,1]
        # PMX exporter expects the nonzero BDEF1 weight in slot zero.
        only=weights[:,0]<1.e-7
        ids[only,0]=ids[only,1]
        weights[only,:2]=[1,0]
