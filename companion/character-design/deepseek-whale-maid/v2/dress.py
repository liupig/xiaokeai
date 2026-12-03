"""Local wardrobe scene. The original mesh, shape keys and rest skeleton stay library-linked."""
import math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'qingyi/qingyi-yuexiao-strapless.blend'
GARMENTS=HERE.parent/'DeepSeek-Whale-Maid.blend'
OUT=HERE/'小可爱·深蓝鲸女仆.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
with bpy.data.libraries.load(str(BASE),link=True,relative=True) as (src,dst):
    dst.objects=[s for s in src.objects if s.endswith(('_arm','_mesh')) and 'strapless-edit' in s]
source=next(o for o in dst.objects if o.type=='MESH')
original_arm=next(o for o in dst.objects if o.type=='ARMATURE')
rig=bpy.data.objects.new('小可爱 · 原始骨架',original_arm.data)
sc.collection.objects.link(rig)
body=source.copy();body.name='小可爱 · 原始身体及表情';sc.collection.objects.link(body)
body.parent=rig;body.matrix_parent_inverse=Matrix.Identity(4)
body.animation_data_clear()
for mod in body.modifiers:
    if mod.type=='ARMATURE':mod.object=rig
body['底模']=BASE.name
bpy.context.view_layer.update()
for side,sign in [('左',1),('右',-1)]:
    def rotate(bone,angle):
        pb=rig.pose.bones[side+bone]
        rest=pb.bone.matrix_local.to_quaternion()
        axis=rest.inverted()@Vector((0,1,0))
        from mathutils import Quaternion
        pb.rotation_quaternion=Quaternion(axis,angle*sign)
    rotate('腕',math.radians(35));rotate('ひじ',math.radians(-7))
bpy.context.view_layer.update()

def color_mat(name,colour):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*colour,1)
    b.inputs['Roughness'].default_value=.55
    return m

def tint_hair(mat):
    m=color_mat('鲸蓝 · '+mat.name,(.05,.08,.3))
    nt=m.node_tree;bs=nt.nodes['Principled BSDF']
    nodes=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB']
    tex=nt.nodes.new('ShaderNodeTexImage')
    if nodes:tex.image=nodes[0].image
    ramp=nt.nodes.new('ShaderNodeValToRGB');cr=ramp.color_ramp
    for el,value,col in [(cr.elements[0],0,(.009,.012,.065)),(cr.elements[1],.82,(.24,.39,.92)),
                         (cr.elements.new(.35),.35,(.035,.051,.27)),(cr.elements.new(.57),.57,(.10,.15,.57))]:
        el.position=value;el.color=(*col,1)
    nt.links.new(tex.outputs['Color'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    nt.links.new(ramp.outputs[0],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.16
    return m

# Per-object slot overrides keep the library mesh and its original data untouched.
sys.path.insert(0,str(HERE))
from anatomy import scan,measure
torso,arms,feet=scan(body,rig)
for k,p,zs in [('torso',torso,np.arange(1.16,1.59,.02)),('arm',arms,np.arange(.85,1.51,.025)),('foot',feet,np.arange(.00,.145,.01))]:
    print('MEASURE',k,measure(p,zs).round(3).tolist(),flush=True)
print('POSE',[(s,tuple(rig.pose.bones[s].head)) for s in ['左腕','左ひじ','左手首','左中指１']],flush=True)
ids=set(range(13))|{30,31,38,39,70,103,92,93,94,95,96,99}
for i in (92,93,94,95,96,99):
    slot=body.material_slots[i];orig=slot.material;slot.link='OBJECT';slot.material=tint_hair(orig)
for i in [0,30,70]:
    slot=body.material_slots[i];orig=slot.material
    m=orig.copy();m.name='原肌理 · 柔光 '+orig.name
    bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs:
        bs.inputs['Emission Strength'].default_value=.04
        nt=m.node_tree;tex=nt.nodes.get('mmd_base_tex')
        if tex and i in (0,30):
            pigment=nt.nodes.new('ShaderNodeMixRGB');pigment.blend_type='MULTIPLY'
            pigment.inputs[0].default_value=1.;pigment.inputs[2].default_value=(.91,.82,.84,1)
            nt.links.new(tex.outputs['Color'],pigment.inputs[1]);nt.links.new(pigment.outputs[0],bs.inputs['Base Color'])
            nt.links.new(bs.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    slot.link='OBJECT';slot.material=m
slot=body.material_slots[10];old=slot.material
blueeye=color_mat('蓝瞳 · 原虹膜纹理',(.06,.15,.42));nt=blueeye.node_tree
tex=nt.nodes.new('ShaderNodeTexImage');tex.image=old.node_tree.nodes['mmd_base_tex'].image
r=nt.nodes.new('ShaderNodeValToRGB')
r.color_ramp.elements[0].color=(.008,.009,.036,1);r.color_ramp.elements[1].color=(.43,.68,1,1)
r.color_ramp.elements.new(.22).color=(.028,.067,.22,1)
nt.links.new(tex.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
slot.link='OBJECT';slot.material=blueeye
stock=color_mat('珍珠白 · 长袜',(.77,.68,.83));stock.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value=.28
nt=stock.node_tree;layer=nt.nodes.new('ShaderNodeLayerWeight')
tone=nt.nodes.new('ShaderNodeValToRGB');tone.color_ramp.elements[0].color=(.46,.36,.51,1)
tone.color_ramp.elements[1].color=(.85,.75,.86,1)
nt.links.new(layer.outputs['Facing'],tone.inputs[0]);nt.links.new(tone.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
body.material_slots[38].link='OBJECT';body.material_slots[38].material=stock

ng=bpy.data.node_groups.new('原模换装与发型调整','GeometryNodeTree')
ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
nd=ng.nodes;ln=ng.links.new
inp=nd.new('NodeGroupInput');output=nd.new('NodeGroupOutput')
index=nd.new('GeometryNodeInputMaterialIndex')
def range_mask(low,high):
    compare=nd.new('FunctionNodeCompare');compare.data_type='INT';compare.operation='GREATER_EQUAL'
    ln(index.outputs[0],compare.inputs[2]);compare.inputs[3].default_value=low
    cmp2=nd.new('FunctionNodeCompare');cmp2.data_type='INT';cmp2.operation='LESS_EQUAL'
    ln(index.outputs[0],cmp2.inputs[2]);cmp2.inputs[3].default_value=high
    op=nd.new('FunctionNodeBooleanMath');op.operation='AND';ln(compare.outputs[0],op.inputs[0]);ln(cmp2.outputs[0],op.inputs[1])
    return op.outputs[0]
def either(a,b):
    op=nd.new('FunctionNodeBooleanMath');op.operation='OR';ln(a,op.inputs[0]);ln(b,op.inputs[1]);return op.outputs[0]
hair=either(range_mask(92,96),range_mask(99,99));mask=hair
for lo,hi in [(0,12),(30,31),(38,39),(70,70),(103,103)]:mask=either(mask,range_mask(lo,hi))
invert=nd.new('FunctionNodeBooleanMath');invert.operation='NOT';ln(mask,invert.inputs[0])
delete=nd.new('GeometryNodeDeleteGeometry');delete.domain='FACE';ln(inp.outputs[0],delete.inputs[0]);ln(invert.outputs[0],delete.inputs['Selection'])
position=nd.new('GeometryNodeInputPosition');sep=nd.new('ShaderNodeSeparateXYZ');ln(position.outputs[0],sep.inputs[0])
spread=nd.new('ShaderNodeMapRange');ln(sep.outputs[2],spread.inputs[0]);spread.inputs[1].default_value=1.68;spread.inputs[2].default_value=1.10;spread.inputs[3].default_value=0;spread.inputs[4].default_value=1.55
mult=nd.new('ShaderNodeMath');mult.operation='MULTIPLY';ln(spread.outputs[0],mult.inputs[0]);ln(sep.outputs[0],mult.inputs[1])
offset=nd.new('ShaderNodeCombineXYZ');ln(mult.outputs[0],offset.inputs[0])
for axis,gain in [(1,.105),(2,-.042)]:
    m=nd.new('ShaderNodeMath');m.operation='MULTIPLY';ln(spread.outputs[0],m.inputs[0]);m.inputs[1].default_value=gain;ln(m.outputs[0],offset.inputs[axis])
setp=nd.new('GeometryNodeSetPosition');ln(delete.outputs[0],setp.inputs[0]);ln(hair,setp.inputs['Selection']);ln(offset.outputs[0],setp.inputs['Offset']);ln(setp.outputs[0],output.inputs[0])
mod=body.modifiers.new('本地衣柜','NODES');mod.node_group=ng

with bpy.data.libraries.load(str(GARMENTS),link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n[:2] in ['03','04','05','08','10','11','16','18','21','22','24','25','26']]
outfit=bpy.data.collections.new('深蓝鲸 · 饰件与衣装');sc.collection.children.link(outfit)
dressrig=bpy.data.objects.new('衣装跟随骨架',next(o for o in bpy.data.objects if o.name.startswith('Whale Maid · rig')).data.copy())
outfit.objects.link(dressrig)
def pos(name):
    return np.array(rig.pose.bones[name].head)
def dest_pos(z):
    return np.interp(z,[0,.08,.22,.50,.82,.94,1.15,1.21,1.33,1.43,1.5,1.55,1.72,1.75],
        [0,.055,.15,.50,.85,.96,1.19,1.24,1.39,1.51,1.57,1.63,1.806,1.838])
def fit(ob):
    p=np.zeros(len(ob.data.vertices)*3,'f');ob.data.vertices.foreach_get('co',p);p=p.reshape(-1,3)
    x,y,z=p.T.copy();n=int(ob.name[:2]);lr='左' if '_R' in ob.name else '右'
    p[:,2]=dest_pos(z)
    p[:,1]=y+np.interp(z,[0,.4,.9,1.2,1.45,1.6,1.75],[.021,.023,.017,.033,.043,.049,.061])
    if n in (10,11):
        s=1 if lr=='左' else -1
        profile=measure(arms,np.linspace(1.035,1.435,81))
        rings=np.round(z,5)
        for ring in np.unique(rings):
            mask=rings==ring
            zz=1.048+(ring-.994)*.95
            left,near,right,far=[np.interp(zz,profile[:,0],profile[:,i]) for i in range(1,5)]
            def wrap(vals,lo,hi,slack):
                center=(vals.min()+vals.max())/2
                return (lo+hi)/2+(vals-center)/max(.0002,np.ptp(vals)/2)*((hi-lo)/2+slack)
            flounce=np.interp(zz,[1.048,1.064,1.091,1.115,1.16,1.26,1.32,1.36,1.405,1.43],
                [.012,.006,.006,.014,.021,.012,.009,.017,.019,.006])
            p[mask,0]=s*wrap(s*x[mask],left,right,flounce)
            p[mask,1]=wrap(y[mask],near,far,flounce);p[mask,2]=zz
    elif n in (7,8):
        s=1 if lr=='左' else -1
        p[:,0]=s*.099+(x-s*.084)*1.20
        p[:,1]=y*.94+.060
        p[:,2]=np.interp(z,[.005,.047,.11,.21],[.002,.019,.073,.139])
    elif n in (18,19,27,16):
        p[:,0]=x*.89;p[:,1]=y*.91+.056
        p[:,2]=1.807+(z-1.71)*.89
        if n==19:
            p[:,0]*=1.09;p[:,1]+=.014+(.019*(np.abs(x)/.11)**2);p[:,2]+=.012
    elif n==3:
        profile=measure(torso,np.linspace(1.24,1.58,76))
        rings=np.round(z,5)
        for ring in np.unique(rings):
            k=rings==ring;zz=p[k,2].mean()
            w=np.interp(zz,[1.16,1.24,1.29,1.34,1.39,1.44,1.48,1.505,1.535,1.56,1.58],
                      [.083,.087,.085,.094,.115,.125,.122,.103,.076,.038,.035])
            xx=x[k]/max(.0001,np.max(np.abs(x[k])))*w
            ymin,ymax=y[k].min(),y[k].max()
            ca=(2*y[k]-ymin-ymax)/max(.0001,ymax-ymin)
            band=torso[np.abs(torso[:,2]-zz)<.014]
            if len(band)<8:band=torso[np.argsort(abs(torso[:,2]-zz))[:100]]
            levels=np.linspace(0,w,49);near=[];far=[]
            for col in levels:
                strip=band[np.argsort(abs(band[:,0]-col))[:max(5,len(band)//24)]]
                near.append(strip[:,1].min()-.007);far.append(strip[:,1].max()+.007)
            # Smoothly close the side seam outside the body.
            near=np.interp(abs(xx),levels,near);far=np.interp(abs(xx),levels,far)
            yc=(near+far)/2
            p[k,1]=yc+np.sign(ca)*(far-near)*.5*np.minimum(1,abs(ca)*4.6)
            p[k,0]=xx
    elif n in (4,5,24,25,26):
        factor=np.interp(z,[.80,1.05,1.215],[1.02,1.08,1.04])
        depth=np.interp(z,[.80,1.00,1.12,1.215],[1.03,1.05,.91,.66])
        p[:,0]=x*factor;p[:,1]=(y+.031)*depth+.002
        p[:,1]+=.030*np.clip((1.17-z)/.25,0,1)*np.clip(-y/.19,0,1)
    elif n in (21,22):
        p[:,1]+=.089*np.clip((y-.05)/.65,0,1)
        if n==22:p[:,2]+=.040*np.clip((z-.71)/.29,0,1)
    ob.data.vertices.foreach_set('co',p.ravel());ob.data.update()
    if n in (21,22):
        ob.shape_key_add(name='侧设定 · 扬尾')
        key=ob.shape_key_add(name='正设定 · 垂尾')
        uv=ob.data.uv_layers.active
        vs=np.empty(len(ob.data.loops),'i');ob.data.loops.foreach_get('vertex_index',vs)
        uvs=np.empty(len(vs)*2,'f');uv.data.foreach_get('uv',uvs)
        t=np.zeros(len(p));t[vs]=1-uvs.reshape(-1,2)[:,1]
        circular=np.zeros(len(p));circular[vs]=uvs.reshape(-1,2)[:,0]*2*math.pi
        new=p.copy()
        for ti in np.unique(np.round(t,5)):
            mask=np.abs(t-ti)<.000006;section=p[mask];mid=(section.max(0)+section.min(0))/2
            if n==21:
                center=np.array([0,.03+.45*ti,.978-.365*ti])
                new[mask]=center+(section-mid)*[1,.85,.85]
            else:
                sign=-1 if ob.name.endswith('_0') else 1
                center=np.array([sign*.185*np.sin(ti*np.pi/2),.48+.13*ti,.613-.247*ti])
                new[mask]=center+(section-mid)*[1.02,.77,1.]
                width=.058*np.sin(ti*np.pi)**.80+.005*(1-ti)
                new[mask,0]=sign*(.188*ti**1.16+width*np.sin(circular[mask]))
                new[mask,1]=center[1]+(.002+.005*np.sin(ti*np.pi))*np.cos(circular[mask])
        key.data.foreach_set('co',new.ravel());key.value=1.
        driver=key.driver_add('value').driver;driver.type='AVERAGE'
        var=driver.variables.new();var.type='SINGLE_PROP';var.targets[0].id=rig;var.targets[0].data_path='["尾姿"]'
rig['尾姿']=1.
rig.id_properties_ui('尾姿').update(min=0,max=1,description='0 扬尾（侧设定），1 垂尾（正设定）')
for ob in dst.objects:
    outfit.objects.link(ob);ob.parent=dressrig;ob.matrix_parent_inverse=Matrix.Identity(4)
    for m in ob.modifiers:
        if m.type=='ARMATURE':m.object=dressrig
    fit(ob)
    if ob.name.startswith('03'):
        tex=next(n for n in ob.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
        h,w=384,1024;v,u=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')
        ang=(u-.5)*2*math.pi
        border=np.interp(v,[0,.30,.40,.55,.8,1],[.66,.65,.74,1.01,.89,.73])
        panel=np.clip((border-abs(ang))*48,0,1)*np.clip((v-.39)*100,0,1)
        rib=(.5+.5*np.cos(ang*63))**8
        navy=np.array([.241,.234,.49])*(.83+.20*np.cos(ang*8)**2)[...,None]
        silk=np.array([.91,.86,.95])*(.91+.07*rib+.025*np.cos(ang*31))[...,None]
        rgb=navy*(1-panel[...,None])+silk*panel[...,None]
        stripe=np.exp(-(ang/.03)**2)*panel
        rgb=rgb*(1-.16*stripe[...,None])
        im=bpy.data.images.new('珠白细褶与靛蓝侧片',width=w,height=h)
        im.pixels.foreach_set(np.dstack([rgb,np.ones((h,w))]).astype('f').ravel());im.pack();tex.image=im
        bs=ob.data.materials[0].node_tree.nodes['Principled BSDF'];bs.inputs['Emission Strength'].default_value=.13
from atelier import tailor
tailor(outfit,rig,torso,feet)
# New garments follow delta motion from this fitted pose on the original skeleton.
bpy.context.view_layer.update()
for pb in dressrig.pose.bones:
    name=pb.name
    suffix='左' if name.endswith('.R') else '右'
    target={'Pelvis':'下半身','Spine':'上半身','Chest':'上半身2','Neck':'首','Head':'頭'}.get(name)
    for prefix,b in [('Clavicle','肩'),('UpperArm','腕'),('Forearm','ひじ'),('Hand','手首'),('Thigh','足'),('Shin','ひざ'),('Foot','足首')]:
        if name.startswith(prefix+'.'):target=suffix+b
    if not target:continue
    constraint=pb.constraints.new('CHILD_OF');constraint.target=rig;constraint.subtarget=target
    constraint.inverse_matrix=rig.pose.bones[target].matrix.inverted()
    # CHILD_OF on every bone would accumulate ancestor transforms. Use independent garment controls.
bpy.context.view_layer.objects.active=dressrig;dressrig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for eb in dressrig.data.edit_bones:
    if not eb.name.startswith('Tail.'):
        eb.use_connect=False;eb.parent=None
bpy.ops.object.mode_set(mode='OBJECT')
for arm in (rig,dressrig):arm.hide_render=True;arm.data.display_type='STICK'
sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=True
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.60,.63,.76,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.80
sc.view_settings.view_transform='Standard'
def point(ob,at):ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
for at,energy in [((-2,-3,3.6),130),((2,-1,2),50),((0,2,3),67)]:
    bpy.ops.object.light_add(type='AREA',location=at);o=bpy.context.object;o.data.energy=energy;o.data.shape='DISK';o.data.size=3;point(o,(0,0,1))
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.97;sc.camera=cam
def camera(angle):
    t=math.radians(angle);y=.17*abs(math.sin(t))
    cam.location=(4*math.sin(t),y-4*math.cos(t),.916);point(cam,(0,y,.916))
sc.render.resolution_x=760;sc.render.resolution_y=960;sc.render.resolution_percentage=100
sc.render.film_transparent=True
camera(0)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
for lib in bpy.data.libraries:lib.filepath=bpy.path.relpath(bpy.path.abspath(lib.filepath),start=str(HERE))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True,relative_remap=False)
# Evaluate the saved dependency graph as the recipient will open it.
bpy.ops.wm.open_mainfile(filepath=str(OUT))
sc=bpy.context.scene;cam=sc.camera;rig=bpy.data.objects['小可爱 · 原始骨架']
assert bpy.data.objects['小可爱 · 原始身体及表情'].data.library and rig.data.library
sc.cycles.samples=16
for name,angle in [('front',0),('side',90),('quarter',30),('side-raised',90)]:
    if name=='side-raised':
        rig['尾姿']=0.;rig.update_tag();bpy.context.view_layer.update()
    camera(angle);sc.render.filepath=str(HERE/(name+'.png'));bpy.ops.render.render(write_still=True)
