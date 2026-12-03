"""Bind reference-matched silks and refine the drape in posed garment space."""
from pathlib import Path
import json
import bpy
import numpy as np

here=Path(__file__).resolve().parent
scene=bpy.context.scene
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def finish(obj,label,rough,spec,sheen,metal=0):
    items=[obj.material_slots[0].material]
    if obj.get('固定裙头材质'): items.append(obj['固定裙头材质'])
    for m in items:
        tree=m.node_tree
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        for node in list(tree.nodes):
            if node!=bs and node.type!='OUTPUT_MATERIAL': tree.nodes.remove(node)
        color,detail=[bpy.data.images.load(str(here/(label+suffix+'.png')),check_existing=True) for suffix in ('','-织纹')]
        detail.colorspace_settings.name='Non-Color'
        for image in [color,detail]:
            if not image.packed_file:image.pack()
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=color
        tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        channels=tree.nodes.new('ShaderNodeSeparateColor')
        img=tree.nodes.new('ShaderNodeTexImage');img.image=detail
        tree.links.new(img.outputs['Color'],channels.inputs[0])
        for pin,socket,val in [('Green','Roughness',rough),('Blue','Metallic',metal)]:
            mult=tree.nodes.new('ShaderNodeMath');mult.operation='MULTIPLY'
            tree.links.new(channels.outputs[pin],mult.inputs[0]);mult.inputs[1].default_value=val
            tree.links.new(mult.outputs[0],bs.inputs[socket])
        bs.inputs['Sheen Weight'].default_value=sheen
        bs.inputs['Specular IOR Level'].default_value=spec
        anisotropy=next((p for p in bs.inputs if p.name in ('Anisotropic IOR Level','Anisotropic Weight')),None)
        if anisotropy is not None:anisotropy.default_value=.36
        bs.inputs['Roughness'].default_value=rough*.65
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.0001
        tree.links.new(channels.outputs['Red'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        m['woven_detail']=detail
        m['woven_finish']=json.dumps(dict(roughness=rough,metalness=metal,bump=.00012,
            anisotropy=.34,sheen=sheen,sheenTint='#b5a4ce',sheenRough=.60,
            specular=spec,coat=.008,coatRough=.58,env=.24,fill=.012))

def add_drape(o,delta):
    arm=next(m.object for m in o.modifiers if m.type=='ARMATURE')
    groups=[g.name for g in o.vertex_groups]
    matrices=np.array([(arm.matrix_world@arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted()@arm.matrix_world.inverted()@o.matrix_world).to_3x3() for n in groups])
    w=np.zeros((len(o.data.vertices),len(groups)))
    for vert in o.data.vertices:
        for g in vert.groups:w[vert.index,g.group]=g.weight
    m=np.einsum('ng,gij->nij',w,matrices)
    offset=np.linalg.solve(m,delta.reshape(-1,3,1))[:,:,0]
    pos=np.empty(offset.shape,'f')
    o.data.vertices.foreach_get('co',pos.ravel())
    o.data.vertices.foreach_set('co',(pos+offset).astype('f').ravel());o.data.update()

def posed(obj,rows,cols):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array([e.matrix_world@v.co for v in e.data.vertices]).reshape(rows,cols,3)

def unit(v):
    return v/np.maximum(1e-9,np.linalg.norm(v,axis=-1,keepdims=True))

apron=bpy.data.objects['04_绣鲸围裙']
t,s=np.meshgrid(np.linspace(0,1,110),np.linspace(-1,1,161),indexing='ij')
d=t*(.120+.102*np.sqrt(np.maximum(0,1-s*s)))
pin=(1-s*s)*smooth(t/.10)*smooth((1-t)/.18)
free=smooth((1-np.abs(s))/.25)
fold=np.zeros(s.shape)
for sag,width,height in [(.029,.007,.0034),(.056,.013,.0044),(.091,.022,.0035)]:
    center=.008+sag*(1-s*s)+.003*s
    fold+=height*np.exp(-((d-center)/width)**2)
fold+=.0045*np.exp(-((np.abs(s)-.86+.30*t)/.081)**2)*np.sin(np.pi*t)**1.4
delta=np.zeros((*s.shape,3));delta[:,:,1]=-fold*free*pin
add_drape(apron,delta)
finish(apron,'鲸纹围裙',.84,.32,.12)
lace=bpy.data.objects['05_围裙抽褶']
finish(lace,'围裙荷叶',.85,.26,.13)
finish(bpy.data.objects['02_钟形外裙'],'靛蓝绣缎',.80,.34,.15,.43)

for inner in (False,True):
    obj=bpy.data.objects['03_褶衬裙 · '+('里褶' if inner else '面褶')]
    attr=obj.data.color_attributes.get('面料明暗')
    if attr:obj.data.color_attributes.remove(attr)
    # Let each layer turn independently away from the upper stitch line.
    a=np.linspace(-np.pi,np.pi,561)[:,None]
    w=np.r_[np.linspace(0,1,19),1.,.986,.960][None,:]
    wave=np.cos(43*a+.83*np.sin(6*a)+.52*np.sin(11*a)+.9*w+(1.55 if inner else 0))
    major=14*a+.55*np.sin(3*a+.7)+.37*np.sin(5*a-1.1)+.24
    r=(.003*wave+.006*(.85 if inner else 1))*w**1.5
    height=(.0027*wave-.0053*np.cos(major-.58))*w**1.75
    base=posed(obj,561,22)
    p=base+np.stack([np.sin(a)*r,-np.cos(a)*r,height],-1)
    # Turn the cut edge around its true local tangent, including fold valleys.
    tangent=unit(np.gradient(p[:,18],axis=0))
    down=p[:,18]-p[:,17]
    down=unit(down-(tangent*down).sum(axis=-1,keepdims=True)*tangent)
    inward=unit(np.cross(tangent,down))
    radial=np.column_stack([np.sin(a[:,0]),-np.cos(a[:,0]),np.zeros(len(a))])
    inward*=np.where((inward*radial).sum(axis=1)>0,-1,1)[:,None]
    for j,ang in enumerate(np.arange(1,4)*np.pi/3,19):
        p[:,j]=p[:,18]+(.00075 if inner else .001)*(down*np.sin(ang)+inward*(1-np.cos(ang)))
    add_drape(obj,p-base)
    finish(obj,'淡紫内衬' if inner else '月白外衬',.88,.28,.11)

sash=bpy.data.objects['珍珠缎 · 褶腰带']
mat=sash.material_slots[0].material.copy()
mat.name='珍珠腰带 · 横裁缎'
sash.data.materials[0]=mat
uv=sash.data.uv_layers.active or sash.data.uv_layers.new(name='横裁丝缎')
ids=np.array([l.vertex_index for l in sash.data.loops])
v,u=np.divmod(ids,132)
uv.data.foreach_set('uv',np.stack([u/131,1-v/29],-1).astype('f').ravel())
finish(sash,'珍珠腰缎',.83,.32,.14)
for side in (-1,1):
    obj=bpy.data.objects['腰侧 · 折缎结 '+str(side)]
    t,u=np.meshgrid(np.linspace(0,1,60),np.linspace(0,1,63),indexing='ij')
    delta=np.stack([side*.009*t,-.018*t-.002*np.cos(2*np.pi*u)*np.sin(np.pi*t),
                    .002*t+.0043*t*np.sin(2*np.pi*u)],-1)
    add_drape(obj,delta)
    obj.data.materials[0]=obj.material_slots[0].material.copy()
    obj.data.materials[0].name='腰结 · 折光缎 '+str(side)
    uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name='折缎')
    ids=np.array([l.vertex_index for l in obj.data.loops])
    row,col=np.divmod(ids,63)
    uv.data.foreach_set('uv',np.stack([col/62,1-row/59],-1).astype('f').ravel())
    finish(obj,'腰侧缎结',.83,.32,.14)
finish(bpy.data.objects['分段灯笼袖 R'],'靛青袖缎',.80,.33,.17)
hub=np.array([.188,-.077,1.069])
across=np.array([.80,.60,0.]);out=np.array([.60,-.80,0.]);up=np.array([0.,0.,1.])
t,u=np.meshgrid(np.linspace(0,1,42),np.linspace(0,1,28),indexing='ij')
phi=2*np.pi*(u-.5)
for o in [o for o in scene.objects if not o.hide_render and o.name.startswith('16_金边裙结')]:
    side=-1 if '_L' in o.name else 1
    tail=o.name.endswith('1')
    if tail:
        x=side*(.002+(.012 if side<0 else .046)*t)+(u-.5)*(.009+.006*t)
        h=-.002-(.063 if side<0 else .054)*t+.003*(u-.5)
        depth=.005+.041*t+.002*np.sin(np.pi*u)
    else:
        x=side*(.002+.048*t-.005*t**5*(1-np.cos(phi)))
        h=.003+.015*t-(.003+.013*t**.8)*np.sin(phi)
        depth=.005+.002*np.sin(np.pi*t)+(.002+.005*t)*np.cos(phi)
    new=hub+x[:,:,None]*across+h[:,:,None]*up+depth[:,:,None]*out
    if o.name.endswith('L0'):
        knot=o.copy();knot.data=o.data.copy();o.users_collection[0].objects.link(knot)
        knot.name='16_裙结 · 中央束袢'
        lat=np.pi*(t-.5)*.995
        target=(hub+out*.010+up*.002+(.0075*np.cos(lat)*np.cos(phi))[:,:,None]*across
                +(.0048*np.cos(lat)*np.sin(phi))[:,:,None]*out+(.006*np.sin(lat))[:,:,None]*up)
        add_drape(knot,target-posed(knot,42,28))
    add_drape(o,new-posed(o,42,28))
    finish(o,'金缎垂带' if tail else '金缎袢',.80,.33,.15,.48)
scene['眉眼版本']='V27 · 设定缎面光泽与垂褶'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·设定缎面.blend'),compress=True)
