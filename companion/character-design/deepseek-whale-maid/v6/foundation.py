from pathlib import Path
import math, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
body=bpy.data.objects['小可爱 · 原始身体及表情']
rig=bpy.data.objects['小可爱 · 原始骨架']
scene=bpy.context.scene

def coordinates(mesh):
    v=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    return v

def socket_group(name):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree')
    for io in ['INPUT','OUTPUT']:
        g.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    return g,g.nodes.new('NodeGroupInput'),g.nodes.new('NodeGroupOutput')

def foundation_display():
    study=body.copy();study.name='试衣底模 · 小可爱';scene.collection.objects.link(study)
    g,ins,out=socket_group('底模检查 · 收起长发');n=g.nodes;link=g.links.new
    index=n.new('GeometryNodeInputMaterialIndex')
    compare=n.new('FunctionNodeCompare');compare.data_type='INT';compare.operation='GREATER_EQUAL'
    link(index.outputs[0],compare.inputs[2]);compare.inputs[3].default_value=92
    until=n.new('FunctionNodeCompare');until.data_type='INT';until.operation='LESS_THAN'
    link(index.outputs[0],until.inputs[2]);until.inputs[3].default_value=103
    both=n.new('FunctionNodeBooleanMath');both.operation='AND'
    link(compare.outputs[0],both.inputs[0]);link(until.outputs[0],both.inputs[1])
    delete=n.new('GeometryNodeDeleteGeometry');delete.domain='FACE'
    link(ins.outputs[0],delete.inputs[0]);link(both.outputs[0],delete.inputs['Selection'])
    link(delete.outputs[0],out.inputs[0])
    mod=study.modifiers.new('试衣盘发','NODES');mod.node_group=g
    m=bpy.data.materials.new('烟蓝 · 哑光试衣连体服');m.use_nodes=True
    n=m.node_tree.nodes;wire=m.node_tree.links.new;bs=n['Principled BSDF']
    bs.inputs['Roughness'].default_value=.71
    m.diffuse_color=(.12,.175,.245,1)
    attr=n.new('ShaderNodeAttribute');attr.attribute_name='makeup_rest'
    axes=n.new('ShaderNodeSeparateXYZ');wire(attr.outputs['Vector'],axes.inputs[0])
    def op(kind,a,b=0):
        v=n.new('ShaderNodeMath');v.operation=kind
        for socket,val in zip(v.inputs,(a,b)):
            if isinstance(val,(float,int)):socket.default_value=val
            else:wire(val,socket)
        return v.outputs[0]
    x=op('ABSOLUTE',axes.outputs['X']);z=axes.outputs['Z']
    # Cut a mildly scooped neckline and armholes on the actual donor skin.
    # Rest-position coordinates keep the fitting jersey attached during poses.
    neck=op('SUBTRACT',op('ADD',1.492,op('MINIMUM',op('MULTIPLY',x,.46),.041)),z)
    arm=op('SUBTRACT',op('ADD',.096,op('MULTIPLY',op('MAXIMUM',op('SUBTRACT',1.512,z),0),.45)),x)
    arms=op('MAXIMUM',arm,op('SUBTRACT',1.285,z))
    # The donor arm is extended in bind space, including below waist height.
    arms=op('MINIMUM',arms,op('SUBTRACT',.235,x))
    edge=op('MINIMUM',op('MINIMUM',arms,neck),op('SUBTRACT',z,.136))
    def blend(shader_input,lo,hi,at,width):
        fac=n.new('ShaderNodeMapRange');fac.clamp=True;wire(edge,fac.inputs[0])
        fac.inputs['From Min'].default_value=at;fac.inputs['From Max'].default_value=at+width
        mix=n.new('ShaderNodeMixRGB');wire(fac.outputs[0],mix.inputs[0])
        for socket,val in zip(mix.inputs[1:],(lo,hi)):
            if isinstance(val,tuple):socket.default_value=(*val,1)
            else:wire(val,socket)
        if shader_input:wire(mix.outputs[0],shader_input)
        return mix.outputs[0]
    bind=blend(None,(.67,.445,.426),(.29,.379,.46),0,.0012)
    blend(bs.inputs['Base Color'],bind,(.12,.175,.245),.004,.0015)
    for i in (30,38,70):
        slot=study.material_slots[i];slot.link='OBJECT';slot.material=m
    cap=bpy.data.materials.new('盘发 · 靛蓝发底');cap.use_nodes=True
    cap.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.047,.054,.17,1)
    cap.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.46
    study.material_slots[103].link='OBJECT';study.material_slots[103].material=cap
    # Dress shoes use the donor's heeled stance. On the fitting form let the
    # heel come down around the ball of the same foot, fading up the shin.
    arch,ai,ao=socket_group('试衣站姿 · 落跟');n=arch.nodes;wire=arch.links.new
    pos=n.new('GeometryNodeInputPosition');xyz=n.new('ShaderNodeSeparateXYZ');wire(pos.outputs[0],xyz.inputs[0])
    def mathnode(op,a,b):
        node=n.new('ShaderNodeMath');node.operation=op
        for s,val in zip(node.inputs,(a,b)):
            if isinstance(val,(int,float)):s.default_value=val
            else:wire(val,s)
        return node.outputs[0]
    y=mathnode('MULTIPLY',mathnode('SUBTRACT',xyz.outputs[1],.012),1/.107)
    sole=n.new('ShaderNodeValToRGB');ramp=sole.color_ramp;ramp.interpolation='B_SPLINE'
    ramp.elements[0].color=(0,0,0,1);ramp.elements[1].color=(.073,.073,.073,1)
    for t,h in [(.11,.0002),(.22,.006),(.34,.019),(.45,.030),(.56,.040),(.67,.055),(.78,.063),(.90,.069)]:
        el=ramp.elements.new(t);el.color=(h,h,h,1)
    wire(y,sole.inputs[0])
    low=n.new('ShaderNodeMapRange');low.clamp=True;low.interpolation_type='SMOOTHERSTEP'
    wire(xyz.outputs[2],low.inputs[0])
    for j,val in enumerate((.103,.37,1,0),1):low.inputs[j].default_value=val
    dz=mathnode('MULTIPLY',mathnode('MULTIPLY',sole.outputs[0],-1),low.outputs[0])
    vec=n.new('ShaderNodeCombineXYZ');wire(dz,vec.inputs[2])
    mv=n.new('GeometryNodeSetPosition');wire(ai.outputs[0],mv.inputs[0]);wire(vec.outputs[0],mv.inputs['Offset']);wire(mv.outputs[0],ao.inputs[0])
    study.modifiers.new('试衣落跟','NODES').node_group=arch
    study.modifiers.move(len(study.modifiers)-1,next(i for i,m in enumerate(study.modifiers) if m.type=='ARMATURE'))
    # Gather hair clear of the shoulder and keep a single clean nape silhouette.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=80,ring_count=48,location=(0,.122,1.697))
    bun=bpy.context.object;bun.name='试衣盘髻';bun.scale=(.050,.038,.048)
    bun.parent=rig;bun.parent_type='BONE';bun.parent_bone='頭'
    bpy.context.view_layer.update()
    from mathutils import Matrix
    bun.matrix_parent_inverse=(rig.matrix_world@rig.pose.bones['頭'].matrix@Matrix.Translation((0,rig.data.bones['頭'].length,0))).inverted()
    bun.data.materials.append(cap)
    for v in bun.data.vertices:
        a=math.atan2(v.co.y,v.co.x)
        r=1+.027*math.cos(12*a+3.1*v.co.z)*(1-v.co.z**2)
        v.co.x*=r;v.co.y*=r
    for face in bun.data.polygons:face.use_smooth=True
    # Continue the existing fringe over the crown into the pinned knot.
    # Its top rim was originally concealed by the broad maid headband.
    fringe=bpy.data.objects['层次刘海 · 弧面与眉峰']
    rim=np.asarray([fringe.matrix_world@v.co for v in fringe.data.vertices[:221]])
    x,y,z=rim.T
    p1=np.stack([x*1.04,y+.077,z+.009*(1-(x/.115)**2)],1)
    p2=np.stack([x*1.03,.153+0*x,z-.038],1)
    p3=np.stack([x*.34,.141+0*x,1.671+.185*(z-1.69)],1)
    t=np.linspace(0,1,62)[:,None,None];u=np.linspace(0,1,221)[None,:]
    q=(1-t)**3*rim+3*(1-t)**2*t*p1+3*(1-t)*t**2*p2+t**3*p3
    q[:,:,2]+=.0009*np.sin(t[:,:,0]*math.pi)*np.cos(119*u+5*t[:,:,0])
    ids=np.arange(62*221).reshape(62,221);faces=np.stack([ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]],-1)
    me=bpy.data.meshes.new('收拢的发顶');me.from_pydata(q.reshape(-1,3).tolist(),[],faces.reshape(-1,4).tolist());me.update()
    crown=bpy.data.objects.new('试衣盘发 · 发顶',me);scene.collection.objects.link(crown)
    crown.parent=rig;crown.parent_type='BONE';crown.parent_bone='頭';crown.matrix_parent_inverse=bun.matrix_parent_inverse.copy()
    me.materials.append(cap)
    for face in me.polygons:face.use_smooth=True
    for ob in scene.objects:
        if ob.type!='MESH':continue
        ob['试衣可见']=ob in (study,bun,crown) or ob.name.startswith(('层次刘海','摄影棚 · 接触阴影'))
        ob['着装可见']=ob not in (study,bun,crown) and not ob.hide_render
    return study

def show(mode):
    for o in scene.objects:
        if '试衣可见' in o:
            visible=o['试衣可见' if mode=='base' else '着装可见']
            o.hide_render=not visible;o.hide_set(not visible)
    bpy.context.view_layer.update()

def frame(angle,file,samples=12):
    a=math.radians(angle);cam=scene.camera
    dressed=body.visible_get();center=Vector((0,.035,.917))
    if dressed:
        # Keep the same head-to-toe scale and center the whole tail in profile.
        d=Vector((math.cos(a),math.sin(a),0));extent=[]
        for o in scene.objects:
            if o.type!='MESH' or o.hide_render or o.name.startswith('摄影棚'):continue
            ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            if o==body:continue
            extent.extend((ev.matrix_world@Vector(v)).dot(d) for v in ev.bound_box)
        if extent:center+=d*((min(extent)+max(extent))*.5-center.dot(d))
    cam.location=center+Vector((4*math.sin(a),-4*math.cos(a),0))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=1.96
    scene.render.resolution_x=620;scene.render.resolution_y=850;scene.render.resolution_percentage=100
    scene.render.engine='CYCLES';scene.cycles.samples=samples;scene.cycles.use_denoising=True
    scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def skin_tree():
    mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=coordinates(mesh)
    armgroups={g.index for g in body.vertex_groups if any(s in g.name for s in ('腕','ひじ','手首','手捩','指','手 twist'))}
    weight=np.asarray([sum(g.weight for g in pt.groups if g.group in armgroups) for pt in mesh.vertices])
    rest=mesh.attributes['makeup_rest'];r=np.empty((len(v),3),'f');rest.data.foreach_get('vector',r.ravel())
    torso=(weight<.25)&(abs(r[:,0])<np.interp(r[:,2],[1.15,1.29,1.43,1.50,1.56],[.19,.142,.135,.144,.13]))
    faces=[f.vertices[:] for f in mesh.polygons if f.material_index in (30,38,70) and torso[f.vertices[0]]]
    return BVHTree.FromPolygons(v.tolist(),faces)

def measurements(tree):
    out={}
    for z in (.99,1.04,1.10,1.15,1.20,1.24,1.27,1.30,1.34,1.38,1.41,1.45,1.48,1.51):
        q=[]
        for a in np.arange(72)*math.tau/72:
            d=Vector((math.sin(a),-math.cos(a),0));center=Vector((0,.018,z))
            pt,*_=tree.ray_cast(center+.44*d,-d,.44)
            if pt is not None:q.append(pt[:])
        if len(q)>10:
            q=np.array(q);out[str(z)]=[round(1000*k,1) for k in [np.ptp(q[:,0]),np.ptp(q[:,1]),q[:,1].min(),q[:,1].max()]]
    return out
