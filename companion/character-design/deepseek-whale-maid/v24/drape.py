"""Re-cut the V23 apron and distribute the bend across the dressed waist."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
scene = bpy.context.scene
donor = bpy.data.objects['小可爱 · 原始骨架']
names = ['下半身','上半身','左足D','右足D']
matrices = np.array([donor.matrix_world @ donor.pose.bones[n].matrix @ donor.data.bones[n].matrix_local.inverted() for n in names])

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def positions(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array([e.matrix_world @ v.co for v in e.data.vertices])

def tree(o):
    return BVHTree.FromPolygons(positions(o),[tuple(f.vertices) for f in o.data.polygons])

def front(surface, p, fallback):
    hit=surface.ray_cast((p[0],-.65,p[2]),(0,1,0))[0]
    return hit.y if hit is not None else fallback

def rebind(o, p, w, bone_names=names):
    assert np.allclose(w.sum(axis=1),1.) and w.min()>-1e-6
    bone_matrices=matrices if bone_names is names else np.array([
        donor.matrix_world @ donor.pose.bones[n].matrix @ donor.data.bones[n].matrix_local.inverted()
        for n in bone_names])
    m=np.einsum('nk,kij->nij',w,bone_matrices)
    rest=np.linalg.solve(m[:,:3,:3],(p-m[:,:3,3])[:,:,None])[:,:,0]
    local=np.array(o.matrix_world.inverted())
    o.data.vertices.foreach_set('co',(rest@local[:3,:3].T+local[:3,3]).astype('f').ravel())
    o.vertex_groups.clear()
    for i,n in enumerate(bone_names):
        if not np.any(w[:,i]):continue
        g=o.vertex_groups.new(name=n)
        full=np.flatnonzero(w[:,i]==1)
        if len(full):g.add(full.tolist(),1.,'REPLACE')
        for row in np.flatnonzero((w[:,i]>0)&(w[:,i]<1)):
            g.add([int(row)],float(w[row,i]),'REPLACE')
    next(m for m in o.modifiers if m.type=='ARMATURE').object=donor
    o.data.update()

def textile(o, filename, roughness):
    im=bpy.data.images.load(str(here.parent/'work/tmp'/filename))
    im.pack()
    for mat in (o.material_slots[0].material,o['固定裙头材质']):
        nodes=mat.node_tree.nodes
        bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        tex=next(n for n in nodes if n.type=='TEX_IMAGE')
        tex.image=im
        mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=roughness

sash=bpy.data.objects['珍珠缎 · 褶腰带']
belt=tree(sash)
skirt=bpy.data.objects['02_钟形外裙']
shell=tree(skirt)
apron=bpy.data.objects['04_绣鲸围裙']
lace=bpy.data.objects['05_围裙抽褶']
p=positions(apron).reshape(110,161,3)
v,u=np.meshgrid(np.linspace(0,1,len(p)),np.linspace(-1,1,p.shape[1]),indexing='ij')
p[:,:,0]=(.069+.031*np.sin(v*np.pi/2))*u
p[:,:,2]=1.247-v*(.120+.102*np.sqrt(np.maximum(0,1-u*u)))
depth=np.array([front(shell,q,q[1]+.004) for q in p.reshape(-1,3)]).reshape(v.shape)
top=np.array([front(belt,q,q[1]-.002)+.002 for q in p[0]])
# Bridge small flutes in the blue fabric with a gently curved satin surface.
basis=np.stack((np.ones_like(u[0]),u[0]**2,u[0]**4),axis=1)
base=(basis@np.linalg.lstsq(basis,depth.T,rcond=None)[0]).T
clearance=np.maximum(0,(base-depth).max(axis=1))+.0045
clearance=np.convolve(np.pad(clearance,(3,3),mode='edge'),np.ones(7)/7,mode='valid')
base-=clearance[:,None]
drop=1.247-p[:,:,2]
sag=.005+.035*(1-u*u)
gather=(.0055*np.exp(-((drop-sag)/.009)**2)+.0026*np.exp(-((drop-1.76*sag-.009)/.014)**2))*(1-.75*u**4)
free=smooth((drop-.005)/.028)
p[:,:,1]=top[None,:]*(1-free)+(base-gather)*free

# Give the edging real folds. Its inner allowance follows the same continuous
# seam as the panel and its outer edge rolls softly back toward the skirt.
border=np.concatenate((p[:,0],p[-1,1:],p[-2::-1,-1]))
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(border,axis=0),axis=1))]
length=np.linspace(0,arc[-1],290)
edge=np.stack([np.interp(length,arc,border[:,k]) for k in range(3)],axis=1)
direction=np.gradient(edge[:,[0,2]],axis=0)
direction/=np.linalg.norm(direction,axis=1)[:,None]
normal=direction[:,[1,0]]*[1,-1]
w=np.linspace(0,1,22)[None,:]
t=length[:,None]/arc[-1]
phase=2*np.pi*(24*t+.14*np.sin(4*np.pi*t)+.06*w)
width=.025*(.78+.22*np.sin(np.pi*t)**.6)*(.14+.86*smooth(np.minimum(t,1-t)*arc[-1]/.033))
span=-.0028+(width+.0028)*w + .0018*np.cos(phase)*w*w
frill=np.tile(edge[:,None,:],(1,w.size,1))
frill[:,:,0]+=span*normal[:,None,0]
frill[:,:,2]+=span*normal[:,None,1]
shoulder=np.array([front(shell,q,q[1]+.006) for q in frill.reshape(-1,3)]).reshape(frill.shape[:2])
slope=.45*np.sign(edge[:,0])*normal[:,0]+.36*normal[:,1]
frill[:,:,1]=edge[:,None,1]+.001+span*slope[:,None]
frill[:,:,1]-=width/.025*(.006*(.5+.5*np.cos(phase))*w+.0024*np.sin(w*np.pi))
visible=smooth((1.242-frill[:,:,2])/.017)
frill[:,:,1]+=visible*np.minimum(0,shoulder-.0028-frill[:,:,1])
lace['经向导出步幅']=1
textile(apron,'drape-satin.png',.53)
textile(lace,'drape-gather.png',.60)

def skirt_weights(points):
    z=points[:,2]
    sewn=smooth((z-1.058)/.177)
    legs=(1-sewn)*smooth((1.175-z)/.157)
    left=smooth(.5+points[:,0]/.128)
    return np.column_stack((1-sewn-legs,sewn,legs*left,legs*(1-left)))

ribbons=[o for o in scene.objects if not o.hide_render and o.name.startswith('12_后腰垂带')]
for o,points in [(apron,p.reshape(-1,3)),(lace,frill.reshape(-1,3))]+[(o,positions(o)) for o in [skirt,*ribbons]]:
    rebind(o,points,skirt_weights(points))

# Carry the enclosed part of the lining along with the outer fabric over the
# hip. The bifurcated cuffs keep the original donor thigh and twist weights.
liner=bpy.data.objects['V22 · 连裆分腿裙内胆']
points=positions(liner)
original=[g.name for g in liner.vertex_groups]
all_names=list(dict.fromkeys(original+names))
w=np.zeros((len(points),len(all_names)))
for vertex in liner.data.vertices:
    for assignment in vertex.groups:
        w[vertex.index,assignment.group]=assignment.weight
blend=smooth((points[:,2]-1.018)/.057)
hip_band=points.copy()
hip_band[:,2]+=.017
w*=1-blend[:,None]
w[:,[all_names.index(n) for n in names]]+=skirt_weights(hip_band)*blend[:,None]
radial=points[:,:2]-[0,.025]
radial/=np.maximum(.001,np.linalg.norm(radial,axis=1,keepdims=True))
points[:,:2]-=.003*radial*(blend*smooth((points[:,2]-1.018)/.052))[:,None]
smallest=np.argsort(-w,axis=1)[:,4:]
np.put_along_axis(w,smallest,0.,axis=1)
w/=w.sum(axis=1)[:,None]
rebind(liner,points,w,all_names)

# Hide the donor bust insert only beneath the fully closed blue corset.
body=bpy.data.objects['小可爱 · 原始身体及表情']
ng=bpy.data.node_groups.new('腰片内侧 · 底模遮挡','GeometryNodeTree')
for io in ('INPUT','OUTPUT'):
    ng.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
nodes,links=ng.nodes,ng.links
mat=nodes.new('GeometryNodeMaterialSelection');mat.inputs['Material'].default_value=body.data.materials['QingyiTorso']
xyz=nodes.new('ShaderNodeSeparateXYZ');links.new(nodes.new('GeometryNodeInputPosition').outputs[0],xyz.inputs[0])
below=nodes.new('ShaderNodeMath');below.operation='LESS_THAN';below.inputs[1].default_value=1.356
links.new(xyz.outputs['Z'],below.inputs[0])
both=nodes.new('FunctionNodeBooleanMath');both.operation='AND'
links.new(mat.outputs[0],both.inputs[0]);links.new(below.outputs[0],both.inputs[1])
cut=nodes.new('GeometryNodeDeleteGeometry');cut.domain='FACE'
links.new(both.outputs[0],cut.inputs['Selection']);links.new(nodes.new('NodeGroupInput').outputs[0],cut.inputs[0])
links.new(cut.outputs[0],nodes.new('NodeGroupOutput').inputs[0])
mask=body.modifiers.new('V24 · 闭合腰片内侧','NODES');mask.node_group=ng
body.modifiers.move(len(body.modifiers)-1,list(body.modifiers).index(next(m for m in body.modifiers if m.type=='ARMATURE')))

# Conventional PMX skinning is continuous on its own. In Xiaokeai the dynamic
# thigh support fades into the same surface before reaching the sewn waist.
profile=json.loads(scene['动态裙摆'])
profile['sewnPanels']=[o.material_slots[0].material.name for o in (apron,lace,skirt,*ribbons)]
profile['materials']=[m for m in profile['materials'] if m not in profile['sewnPanels']]
scene['动态裙摆']=json.dumps(profile,ensure_ascii=False)

scene['眉眼版本']='V24 · 缎面围裙与连续腰褶'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·垂褶围裙.blend'),compress=True)
