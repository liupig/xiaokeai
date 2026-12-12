"""Shape the donor in bind space, then fit the V5 patterns to the posed body."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from foundation import body,rig,scene,root,coordinates,socket_group,skin_tree,measurements,foundation_display,show,frame

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def sculpt():
    p=coordinates(body.data);x,y,z=p.T
    torso=smooth((1.57-z)/.13)*smooth((z-.72)/.16)*smooth((.23-abs(x))/.079)
    ribs=np.exp(-((z-1.423)/.077)**2)
    hip=np.exp(-((z-1.015)/.13)**2)
    delta=np.zeros_like(p)
    delta[:,0]=-x*torso*(.055*ribs+.067*hip)
    axis=np.interp(z,[.70,1.02,1.22,1.40,1.55],[.037,.023,.001,.014,.047])
    delta[:,1]=-(y-axis)*torso*(.155*ribs+.10*hip)
    # Thin each limb around its own joint line; leave the hands, joints and
    # facial morph vertices at their original positions.
    for lr in ('左','右'):
        for name,begin,end,amount in [('腕',.08,.96,.095),('ひじ',.04,.80,.073),('足',.08,.82,.053)]:
            b=rig.data.bones[lr+name];a=np.array(b.head_local);d=np.array(b.tail_local)-a
            t=(p-a)@d/np.dot(d,d);rad=p-a-t[:,None]*d
            size=np.linalg.norm(rad,axis=1)
            w=smooth((t-begin)/.18)*smooth((end-t)/.22)*smooth(((.112 if name=='足' else .073)-size)/.018)
            delta-=rad*(w*amount)[:,None]
    mesh=bpy.data.meshes.new('原底模身形改量');mesh.vertices.add(len(p));mesh.vertices.foreach_set('co',delta.ravel());mesh.update()
    helper=bpy.data.objects.new('身形采样 · 绑定前',mesh);scene.collection.objects.link(helper);helper.hide_render=True;helper.hide_set(True)
    g,inp,out=socket_group('小可爱 · 胸背腰胯精修');n=g.nodes;wire=g.links.new
    info=n.new('GeometryNodeObjectInfo');info.inputs['Object'].default_value=helper
    sample=n.new('GeometryNodeSampleIndex');sample.domain='POINT';sample.data_type='FLOAT_VECTOR'
    wire(info.outputs['Geometry'],sample.inputs['Geometry']);wire(n.new('GeometryNodeInputPosition').outputs[0],sample.inputs['Value'])
    wire(n.new('GeometryNodeInputIndex').outputs[0],sample.inputs['Index'])
    mv=n.new('GeometryNodeSetPosition');wire(inp.outputs[0],mv.inputs[0]);wire(sample.outputs[0],mv.inputs['Offset']);wire(mv.outputs[0],out.inputs[0])
    mod=body.modifiers.new('身形精修 · 绑定前','NODES');mod.node_group=g
    body.modifiers.move(len(body.modifiers)-1,next(i for i,m in enumerate(body.modifiers) if m.type=='ARMATURE'))
    bpy.context.view_layer.update()

def objtree(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data
    return BVHTree.FromPolygons(coordinates(m).tolist(),[f.vertices[:] for f in m.polygons])

# Contours of the original, already posed cloth and of the corrected anatomy.
heights=np.linspace(1.229,1.515,120);angles=np.arange(128)*math.tau/128
def radii(tree):
    table=np.full((len(heights),len(angles)),np.nan)
    for i,z in enumerate(heights):
        origin=Vector((0,.012,z))
        for j,a in enumerate(angles):
            d=Vector((math.sin(a),-math.cos(a),0))
            hit,*_=tree.ray_cast(origin+d*.29,-d,.29)
            if hit is not None:table[i,j]=(hit-origin).dot(d)
        ok=np.flatnonzero(np.isfinite(table[i]))
        if len(ok)>1:table[i]=np.interp(angles,angles[ok],table[i,ok],period=math.tau)
    for j in range(len(angles)):
        ok=np.flatnonzero(np.isfinite(table[:,j]));table[:,j]=np.interp(heights,heights[ok],table[ok,j])
    return table

def lookup(table,z,a):
    i=np.clip((z-heights[0])/(heights[-1]-heights[0])*(len(heights)-1),0,len(heights)-1.0001)
    j=(a%math.tau)/math.tau*len(angles);h=i.astype(int);w=j.astype(int)%len(angles);n=(w+1)%len(angles)
    u=i-h;v=j-np.floor(j)
    return (1-u)*((1-v)*table[h,w]+v*table[h,n])+u*((1-v)*table[h+1,w]+v*table[h+1,n])

def fitted_offset(q):
    x,y,z=q.T;r=np.maximum(np.hypot(x,y-.012),.001);a=np.arctan2(x,.012-y)
    # Under the bib at the sternum the cloth bridges the two bust points.
    # The hem keeps its bell silhouette, with less stand-off behind the hips.
    change=lookup(correction,z,a)*smooth((1.545-z)/.058)
    waist=lookup(correction,np.full_like(z,1.253),a)
    lo=smooth((1.239-z)/.235)
    hem=-r*(.065+.075*np.cos(a)**2)
    change=np.where(z<1.239,waist*(1-lo)+hem*lo,change)
    return np.column_stack((x/r*change,(y-.012)/r*change,np.zeros_like(r)))

def sleeve_offset(q,s):
    x,y,z=q.T
    centerx=np.interp(z,[1.012,1.10,1.20,1.30,1.38,1.43],[.284,.258,.205,.165,.155,.147])*s
    centery=np.interp(z,[1.01,1.22,1.42],[.025,.024,.025])
    t=smooth((z-1.028)/.085)
    return np.column_stack((-(x-centerx)*(.035+.12*t),-(y-centery)*(.07+.14*t),np.zeros_like(z)))

def arm_surface(side):
    me=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=coordinates(me);rest=np.empty_like(v);me.attributes['makeup_rest'].data.foreach_get('vector',rest.ravel())
    faces=[f.vertices[:] for f in me.polygons if f.material_index==30 and rest[f.vertices[0],0]*side>.115]
    return BVHTree.FromPolygons(v.tolist(),faces)

def clear_sleeve(q,side,tree,shape):
    x,y,z=q.T
    cx=side*np.interp(z,[1.012,1.10,1.20,1.30,1.38,1.43],[.284,.258,.205,.165,.155,.147])
    dx=x-cx;dy=y-.025;length=np.maximum(np.hypot(dx,dy),.0001)
    direction=np.c_[dx/length,dy/length,np.zeros_like(z)]
    gap=np.zeros(len(q))
    for i,(d,r) in enumerate(zip(direction,length)):
        center=Vector((cx[i],.025,z[i]));ray=Vector(d)
        hit,*_=tree.ray_cast(center+.117*ray,-ray,.117)
        if hit is not None:gap[i]=max(0,(hit-center).dot(ray)+.0032-r)
    floor=gap.reshape(shape);gap=floor.copy()
    for _ in range(6):
        pad=np.pad(gap,((1,1),(0,0)),mode='edge')
        gap=np.maximum(floor,(pad[:-2]+pad[2:]+np.roll(gap,1,1)+np.roll(gap,-1,1))*.25)
    return direction*gap.reshape(-1,1)

def displace(o,change):
    m=o.data;rest=coordinates(m);arm=o.modifiers[0].object
    deform=np.zeros((len(rest),3,3))
    for group in o.vertex_groups:
        b=arm.pose.bones[group.name];mat=np.asarray(b.matrix@b.bone.matrix_local.inverted())[:3,:3]
        weights=np.array([next((g.weight for g in v.groups if g.group==group.index),0) for v in m.vertices])
        deform+=weights[:,None,None]*mat
    rest+=np.linalg.solve(deform,change[:,:,None])[:,:,0]
    m.vertices.foreach_set('co',rest.ravel());m.update()

old=measurements(skin_tree());sculpt()
tree=skin_tree();new=measurements(tree)
outer=bpy.data.objects['01_胸衣'];previous=radii(objtree(outer));nude=radii(tree)
air=np.interp(heights,[1.229,1.26,1.34,1.41,1.47,1.515],[.005,.0045,.005,.006,.005,.007])[:,None]
target=nude+air
for _ in range(4):
    avg=(np.roll(target,1,1)+np.roll(target,-1,1)+np.roll(target,2,1)+np.roll(target,-2,1))/4
    target=np.maximum(nude+.0035,.43*target+.57*avg)
correction=np.clip(target-previous,-.065,.018)
parts=json.loads((root.parent/'work/v5-patterns/parts.json').read_text(encoding='utf8'))
arms={side:arm_surface(side) for side in (-1,1)}
for name,kind,binding in parts:
    o=bpy.data.objects[name];q=coordinates(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    if kind in ('sleeve','sleeve_lace','cuff'):
        side=1 if name.endswith('R') else -1
        delta=sleeve_offset(q,side)
        shape=np.load(root.parent/'work'/'v5-patterns'/(name+'.npz'))['xyz'].shape[:2]
        delta+=clear_sleeve(q+delta,side,arms[side],shape)
    elif kind in ('collar','shoulder'):
        delta=fitted_offset(q)*(.22 if kind=='shoulder' else .5)
    else:delta=fitted_offset(q)
    displace(o,delta)
for o in bpy.data.collections['靛蓝女仆 · 衣装裁片'].objects:
    if not o.name.startswith(('缝扣','领结镶石','袖扣')):continue
    q=np.asarray(o.matrix_world.translation)[None,:]
    offset=sleeve_offset(q,np.sign(q[0,0])) if o.name.startswith('袖扣') else fitted_offset(q)
    mat=o.matrix_world.copy();mat.translation+=Vector(offset[0]);o.matrix_world=mat
bpy.context.view_layer.update()
after=radii(objtree(outer))
audit={'body_before_mm':old,'body_after_mm':new,'ease_mm':{}}
for z in (1.25,1.28,1.34,1.41):
    i=abs(heights-z).argmin()
    audit['ease_mm'][str(z)]={'old_cloth_to_new_skin':np.round(1000*(previous[i]-nude[i])[[0,32,64]],1).tolist(),'new_cloth_to_new_skin':np.round(1000*(after[i]-nude[i])[[0,32,64]],1).tolist()}
(root/'section-fit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
study=foundation_display();show('base')
cam=scene.camera;cam.data.type='ORTHO';cam.data.ortho_scale=1.96
cam.location=(0,-3.965,.917);cam.rotation_euler=(math.pi/2,0,0)
scene.render.resolution_x=620;scene.render.resolution_y=850
bpy.context.view_layer.objects.active=study
for ob in bpy.context.selected_objects:ob.select_set(False)
study.select_set(True)
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·试衣底模.blend'),compress=True)
show('dressed')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·贴合衣装.blend'),compress=True,copy=True)
