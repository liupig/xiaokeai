"""Recut the blue skirt and sew a staggered ruffle to its new hem."""
import json
from pathlib import Path
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
scene = bpy.context.scene
rig = bpy.data.objects['小可爱 · 原始骨架']
outer = bpy.data.objects['02_钟形外裙']
tau = 2*np.pi

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def world(obj):
    ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array([ob.matrix_world @ v.co for v in ob.data.vertices])

def interp(rows, u):
    x=u*(rows.shape[1]-1)
    i=np.minimum(x.astype(int),rows.shape[1]-2)
    return rows[:,i]*(1-(x-i))[None,:,None]+rows[:,i+1]*(x-i)[None,:,None]

def phase(a,t):
    return 14*a+.55*np.sin(3*a+.7)+.37*np.sin(5*a-1.1)+.63*(1-t)*np.sin(2*a+.6)+.24*t

def recut(obj,points,weights,groups,uv):
    h,w=points.shape[:2]
    blend=np.array([rig.matrix_world @ rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() for n in groups])
    skin=np.einsum('hwk,kij->hwij',weights,blend)
    rest=np.linalg.solve(skin[:,:,:3,:3],(points-skin[:,:,:3,3])[...,None])[...,0]
    local=np.array(obj.matrix_world.inverted())
    rest=rest@local[:3,:3].T+local[:3,3]
    q=np.arange(h*w).reshape(h,w)
    faces=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,4)
    mesh=bpy.data.meshes.new(obj.name+' · 新裁片')
    mesh.from_pydata(rest.reshape(-1,3).tolist(),[],faces.tolist())
    mesh.materials.append(obj.material_slots[0].material)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    layer=mesh.uv_layers.new(name='裁片经纬')
    layer.data.foreach_set('uv',uv.reshape(-1,2)[faces.ravel()].astype('f').ravel())
    obj.vertex_groups.clear()
    obj.data=mesh
    for k,name in enumerate(groups):
        g=obj.vertex_groups.new(name=name)
        values=weights[:,:,k].ravel()
        full=np.flatnonzero(values>=1-1e-7)
        if len(full): g.add(full.tolist(),1,'REPLACE')
        for i in np.flatnonzero((values>1e-7)&(values<1-1e-7)):
            g.add([int(i)],float(values[i]),'REPLACE')
    obj['经向导出步幅']=2
    obj['纬向导出步幅']=1
    mesh.update()

def garment_weights(p):
    z=p[:,:,2]
    torso=smooth((z-1.058)/.177)
    legs=(1-torso)*smooth((1.175-z)/.157)
    left=smooth(.5+p[:,:,0]/.128)
    return np.stack([1-torso-legs,torso,legs*left,legs*(1-left)],-1)

groups=['下半身','上半身','左足D','右足D']
old=world(outer).reshape(125,221,3)
u=np.linspace(0,1,561)
a=(u[None,:]-.5)*tau
t=np.linspace(0,1,len(old))[:,None]
original=interp(old,u)
f=np.fft.rfft(old[:,:-1],axis=1)
f[:,6:]=0
bell=np.fft.irfft(f,n=220,axis=1)
bell=interp(np.concatenate([bell,bell[:,:1]],axis=1),u)
radial=np.stack([np.sin(a),-np.cos(a)],axis=-1)
tangent=np.stack([np.cos(a),np.sin(a)],axis=-1)
phi=phase(a,t)
opening=smooth((t-.035)/.83)
amp=(.001+.031*t**1.22)*opening*(1+.18*np.sin(3*a-1)+.10*np.cos(5*a+.4))
roll=amp*(.90*np.cos(phi)-.08*np.cos(2*phi-.45))
turn=amp*(.23*np.sin(phi+.15)-.055*np.sin(2*phi+.1))
new=bell.copy()
new[:,:,:2]+=radial*roll[:,:,None]+tangent*turn[:,:,None]
new[:,:,2]+=(.013*np.cos(phi-.58)+.003*np.sin(3*a+.2))*t**2.1
new=original+(new-original)*smooth((t-.02)/.22)[:,:,None]
# Retain the fitting surface directly under the V24 sewn-on apron.
front=smooth((np.cos(a)-.32)/.52)*smooth((.146-np.abs(new[:,:,0]))/.040)*smooth((new[:,:,2]-.994)/.038)
delta=new-original
delta[:,:,1]+=front*np.maximum(-delta[:,:,1],0)
new=original+delta
U,V=np.broadcast_arrays(u[None,:],t)
recut(outer,new,garment_weights(new),groups,np.stack([U,1-V],-1))

# The embroidery sits on the folded cloth. Add baked, directional occlusion to
# the original figured silk so the valleys remain readable in diffuse lighting.
def bind_maps(material):
    nodes=material.node_tree.nodes
    for node in nodes:
        if node.type!='TEX_IMAGE': continue
        finish=node.image.colorspace_settings.name=='Non-Color'
        image_name='锦面织纹.png' if finish else '靛蓝裙褶.png'
        im=bpy.data.images.load(str(here/image_name),check_existing=True)
        im.colorspace_settings.name='Non-Color' if finish else 'sRGB'
        if not im.packed_file: im.pack()
        node.image=im
        if finish: material['woven_detail']=im
for m in [outer.material_slots[0].material,outer['固定裙头材质']]:
    bind_maps(m)
    finish=json.loads(m['woven_finish'])
    finish.update(sheen=.16,coat=.006,roughness=.83,specular=.30,env=.24)
    m['woven_finish']=json.dumps(finish)

# Fit the four parts of the hip bow together along its mounting normal.
tree=BVHTree.FromPolygons(new.reshape(-1,3),[tuple(f.vertices) for f in outer.data.polygons])
pieces=[(o,world(o)) for o in scene.objects if not o.hide_render and o.name.startswith('16_金边裙结')]
all_points=np.concatenate([p for _,p in pieces])
normal=all_points.mean(axis=0)-[0,.025,0]
normal[2]=0
normal/=np.linalg.norm(normal)
clearance=[]
for p in all_points:
    hit=tree.ray_cast(p+normal*.20,-normal,.40)[0]
    if hit is not None: clearance.append((np.array(hit)-p)@normal)
offset=max(0,max(clearance)+.002)
print('Bow mounting clearance, outward adjustment (mm)',round(offset*1000,1),flush=True)
for obj,points in pieces:
    names=[g.name for g in obj.vertex_groups]
    weights=np.zeros((len(points),len(names)))
    for vert in obj.data.vertices:
        for g in vert.groups: weights[vert.index,g.group]=g.weight
    arm=next(m.object for m in obj.modifiers if m.type=='ARMATURE')
    bone_matrices=np.array([(arm.matrix_world @ arm.pose.bones[n].matrix @ arm.data.bones[n].matrix_local.inverted() @ arm.matrix_world.inverted() @ obj.matrix_world).to_3x3() for n in names])
    transform=np.einsum('nk,kij->nij',weights,bone_matrices)
    shift=np.linalg.solve(transform,np.broadcast_to(normal*offset,(len(points),3))[...,None])[...,0]
    pos=np.empty_like(shift,dtype='f')
    obj.data.vertices.foreach_get('co',pos.ravel())
    obj.data.vertices.foreach_set('co',(pos+shift).astype('f').ravel())
    obj.data.update()

for inner in (False,True):
    obj=bpy.data.objects['03_褶衬裙 · '+('里褶' if inner else '面褶')]
    cols=19
    # Continue around the cut edge and turn the last 2 mm under the facing.
    distance=np.r_[np.linspace(0,1,cols),1.,.986,.960][None,:]
    cols=distance.size
    ang=a.T
    # Broad waves follow the blue panel. Shorter gathered folds open below it.
    # Both cut edges share the same azimuth and the same low-frequency ripples.
    major=phi[-1,:,None]
    minor=32*ang+.38*np.sin(major-.35)+.43*np.cos(3*ang)+.46*distance+(.83 if inner else 0)
    scallop=np.cos(minor)-.13*np.cos(2*minor+.38)
    p=np.broadcast_to(new[-1,:,None,:],(len(u),cols,3)).copy()
    p[:,:,:2]-=.59*(new[-1,:,:2]-bell[-1,:,:2])[:,None,:]*smooth(distance)[:,:,None]
    radius=-.023+distance*(.034 if not inner else .015)
    radius=radius+(.013 if inner else .0148)*scallop*distance**1.3
    shift=.0028*np.sin(minor+.32)*distance**1.4
    p[:,:,:2]+=radial[0,:,None,:]*radius[:,:,None]+tangent[0,:,None,:]*shift[:,:,None]
    p[:,:,2]+=.010-distance*(.046 if not inner else .053)
    p[:,:,2]+=(.0047*scallop+.0018*np.cos(major+.3))*distance**1.38
    p[:,:,2]+=.0018*np.sin(np.pi*distance*2.5)*distance
    p[:,-3:,:2]-=radial[0,:,None,:]*np.array([.00065,.0015,.0023])[None,:,None]
    p[:,-3:,2]-=[.0009,.0014,.0014]
    D,A=np.broadcast_arrays(distance,u[:,None])
    left=smooth(.5+p[:,:,0]/.128)
    recut(obj,p,np.stack((left,1-left),-1),['左足D','右足D'],np.stack([A,1-D],-1))
    obj['经向导出步幅']=1
    valley=((1-np.cos(minor-.36))*.5)**1.45
    shade=.91-.36*valley*(.45+.55*distance)-.30*(1-distance)**2
    shade+=.052*np.exp(-((distance-.91)/.055)**2)-.025*np.exp(-((distance-.79)/.045)**2)
    shade-=.07*(1-np.cos(major+.6))*.5
    shade[:,-3:]*=[.94,.87,.80]
    rgb=shade[:,:,None]*np.array([.72,.58,.72] if not inner else [.53,.40,.56])
    rgba=np.concatenate([rgb,np.ones((len(u),cols,1))],axis=-1).astype('f')
    colors=obj.data.color_attributes.new(name='面料明暗',type='FLOAT_COLOR',domain='POINT')
    colors.data.foreach_set('color',rgba.ravel())
    # The color attribute is also visible in the source Blender garment.
    mat=obj.material_slots[0].material
    node=mat.node_tree.nodes.new('ShaderNodeVertexColor')
    node.layer_name='面料明暗'
    mat.node_tree.links.new(node.outputs['Color'],mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])

scene['眉眼版本']='V26 · 钟裙阔褶与层叠裙边'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·钟裙阔褶.blend'),compress=True)
