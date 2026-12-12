"""Tailoring helpers. All pattern coordinates describe the current fitted pose."""
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from foundation import scene, coordinates, body

arm=bpy.data.objects['衣装跟随骨架']
pieces=bpy.data.collections.new('深蓝 · 上衣裁片')
scene.collection.children.link(pieces)
tau=2*np.pi

def fabric(name,rgb,rough,sheen=.12,metal=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    mat.use_nodes=True
    tree=mat.node_tree
    bs=tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Sheen Weight'].default_value=sheen
    bs.inputs['Specular IOR Level'].default_value=.27 if metal==0 else .42
    if metal==0:
        tex=tree.nodes.new('ShaderNodeTexCoord')
        noise=tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=1780
        noise.inputs['Detail'].default_value=1.4
        tree.links.new(tex.outputs['Object'],noise.inputs[0])
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.10
        bump.inputs['Distance'].default_value=.00010
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    return mat

def grid(h,w):
    return np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')

def xyz(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def weights(points,binding):
    z=points[:,2]
    if binding=='bodice':
        spine=smooth((1.35-z)/.09)
        return [('Spine',spine),('Chest',1-spine)]
    if binding.startswith('sleeve'):
        wrist=smooth((1.314-z)/.094)
        side=binding[-1]
        return [('UpperArm.'+side,1-wrist),('Forearm.'+side,wrist)]
    return [(binding,np.ones(len(z)))]

def patch(name,q,mat,binding,flip=False):
    h,w=q.shape[:2]
    inds=np.arange(h*w,dtype=np.int32).reshape(h,w)
    faces=np.stack([inds[:-1,:-1],inds[1:,:-1],inds[1:,1:],inds[:-1,1:]],-1).reshape(-1,4)
    if flip:faces=faces[:,::-1]
    points=q.reshape(-1,3)
    ws=weights(points,binding)
    skin=np.zeros((len(points),4,4))
    for bone,weight in ws:
        b=arm.pose.bones[bone]
        skin+=weight[:,None,None]*np.asarray(b.matrix@b.bone.matrix_local.inverted())
    rest=np.linalg.solve(skin[:,:3,:3],(points-skin[:,:3,3])[:,:,None])[:,:,0]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(rest.tolist(),[],faces.tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    ob=bpy.data.objects.new(name,mesh)
    pieces.objects.link(ob)
    ob['试衣可见']=False
    ob['着装可见']=True
    ob.parent=arm
    ob.data.materials.append(mat)
    for group,wt in ws:
        vgroup=ob.vertex_groups.new(name=group)
        wts=wt.round(3)
        for val in np.unique(wts):
            if val>0:vgroup.add(np.flatnonzero(wts==val).tolist(),float(val),'REPLACE')
    mod=ob.modifiers.new('衣装随动','ARMATURE')
    mod.object=arm
    return ob

def tube(name,points,radius,mat,binding):
    tangent=np.gradient(points,axis=0)
    tangent/=np.maximum(1e-9,np.linalg.norm(tangent,axis=1,keepdims=True))
    side=np.cross(tangent,[0,1,0])
    bad=np.linalg.norm(side,axis=1)<.04
    side[bad]=np.cross(tangent[bad],[1,0,0])
    side/=np.maximum(1e-9,np.linalg.norm(side,axis=1,keepdims=True))
    up=np.cross(tangent,side)
    ang=np.linspace(0,tau,10)[None,:,None]
    return patch(name,points[:,None,:]+radius*(np.cos(ang)*side[:,None,:]+np.sin(ang)*up[:,None,:]),mat,binding)

def cloth_value(ob,value):
    mat=ob.data.materials[0].copy()
    ob.data.materials[0]=mat
    nt=mat.node_tree
    bs=nt.nodes['Principled BSDF']
    base=np.array(bs.inputs['Base Color'].default_value[:3])
    rgba=np.ones((value.size,4),'f')
    rgba[:,:3]=value.reshape(-1,1)*base
    color=ob.data.color_attributes.new(name='面料明暗',type='FLOAT_COLOR',domain='POINT')
    color.data.foreach_set('color',rgba.ravel())
    read=nt.nodes.new('ShaderNodeVertexColor');read.layer_name=color.name
    nt.links.new(read.outputs['Color'],bs.inputs['Base Color'])

def interp(z,knots,values):
    # Cubic Hermite interpolation with monotone slopes.
    xs=np.asarray(knots); ys=np.asarray(values)
    sec=np.diff(ys)/np.diff(xs)
    vel=np.r_[sec[0],np.zeros(len(xs)-2),sec[-1]]
    same=sec[:-1]*sec[1:]>0
    vel[1:-1][same]=2./(1./sec[:-1][same]+1./sec[1:][same])
    j=np.clip(np.searchsorted(xs,z)-1,0,len(xs)-2)
    dx=xs[j+1]-xs[j]
    t=np.clip((z-xs[j])/dx,0,1)
    return (1-t)**2*((1+2*t)*ys[j]+t*dx*vel[j])+t*t*((3-2*t)*ys[j+1]+(t-1)*dx*vel[j+1])

def skin_bvh():
    ob=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ob.data
    v=coordinates(mesh)
    armgroups={g.index for g in body.vertex_groups if any(s in g.name for s in ('腕','ひじ','手首','手捩','指','手 twist'))}
    weight=np.array([sum(g.weight for g in pt.groups if g.group in armgroups) for pt in mesh.vertices])
    triangles=[[],[],[]]
    for f in mesh.polygons:
        i=f.vertices[0]
        if f.material_index not in (30,38,70) or not 1.0<v[i,2]<1.60:continue
        k=0 if weight[i]<.42 else 1 if v[i,0]>0 else 2
        triangles[k].append(f.vertices[:])
    points=v.tolist()
    return [BVHTree.FromPolygons(points,t) for t in triangles]

def section_table(tree,zs,angles,cx,cy,limit):
    table=np.zeros((len(zs),len(angles)))
    directions=[Vector((np.sin(a),-np.cos(a),0)) for a in angles]
    for i,z in enumerate(zs):
        c=Vector((cx[i],cy[i],z))
        for j,d in enumerate(directions):
            hit=tree.ray_cast(c+limit*d,-d,limit)[0]
            if hit is not None:table[i,j]=max(0,(hit-c).dot(d))
    return table

def periodic_sample(table,z,a,heights):
    row=np.clip((z-heights[0])*(len(heights)-1)/(heights[-1]-heights[0]),0,len(heights)-1.00001)
    col=(a%tau)*table.shape[1]/tau
    i=row.astype(int);j=col.astype(int)%table.shape[1];k=(j+1)%table.shape[1]
    u=row-i;v=col-np.floor(col)
    return (1-u)*((1-v)*table[i,j]+v*table[i,k])+u*((1-v)*table[i+1,j]+v*table[i+1,k])
