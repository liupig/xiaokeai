from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
scene=bpy.context.scene
body=bpy.data.objects['小可爱 · 原始身体及表情']
rig=bpy.data.objects['小可爱 · 原始骨架']
outfit=bpy.data.collections['深蓝鲸 · 饰件与衣装']

def material(name,rgb,rough=.48,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*rgb,1)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    return m,b

def texture(m,filename):
    t=m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(root/filename),check_existing=True)
    t.image.pack();return t

def assign(idx,m):
    slot=body.material_slots[idx];slot.link='OBJECT';slot.material=m

def meshcoords(ob):
    p=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',p.ravel());return p

def writecoords(ob,p):
    ob.data.vertices.foreach_set('co',np.ascontiguousarray(p,dtype='f').ravel());ob.data.update()

# Carry neutral head coordinates through the same smile and skinning as the source.
ng=bpy.data.node_groups.new('上妆坐标 · 表情前','GeometryNodeTree')
for d in ('INPUT','OUTPUT'):ng.interface.new_socket(name='Geometry',in_out=d,socket_type='NodeSocketGeometry')
n=ng.nodes;wire=ng.links.new
attr=n.new('GeometryNodeStoreNamedAttribute');attr.domain='POINT';attr.data_type='FLOAT_VECTOR'
attr.inputs['Name'].default_value='makeup_rest'
wire(n.new('GeometryNodeInputPosition').outputs[0],attr.inputs['Value'])
wire(n.new('NodeGroupInput').outputs[0],attr.inputs['Geometry'])
wire(attr.outputs[0],n.new('NodeGroupOutput').inputs[0])
mod=body.modifiers.new('原脸随动妆面','NODES');mod.node_group=ng
body.modifiers.move(len(body.modifiers)-1,0)

def cosmetics(name,filename,rough):
    m,b=material(name,(.5,.4,.4),rough)
    n=m.node_tree.nodes;link=m.node_tree.links.new
    at=n.new('ShaderNodeAttribute');at.attribute_name='makeup_rest'
    sep=n.new('ShaderNodeSeparateXYZ');link(at.outputs['Vector'],sep.inputs[0])
    uv=n.new('ShaderNodeCombineXYZ')
    for index,dest,scale,bias in [(0,0,1/.16,.5),(2,1,1/.185,-1.565/.185)]:
        f=n.new('ShaderNodeMath');f.operation='MULTIPLY_ADD';link(sep.outputs[index],f.inputs[0])
        f.inputs[1].default_value=scale;f.inputs[2].default_value=bias;link(f.outputs[0],uv.inputs[dest])
    t=texture(m,filename);t.extension='EXTEND';link(uv.outputs[0],t.inputs[0])
    link(t.outputs[0],b.inputs['Base Color'])
    return m,b

skin,b=cosmetics('原脸 · 颊红及唇晕','face-porcelain.png',.53)
b.inputs['Subsurface Weight'].default_value=.055;b.inputs['Subsurface Scale'].default_value=.004
assign(0,skin)
eye,b=cosmetics('虹膜 · 钴蓝与水蓝','eyes-sclera-iris.png',.42)
b.inputs['Specular IOR Level'].default_value=.20
assign(5,eye);assign(10,eye)
clear=bpy.data.materials.new('原妆叠层透明');clear.use_nodes=True
clear.node_tree.links.new(clear.node_tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],clear.node_tree.nodes['Material Output'].inputs[0])
for idx in (1,6):assign(idx,clear)
for idx in (11,12):assign(idx,eye)
for i,col in [(3,(.062,.044,.085)),(4,(.047,.028,.049)),(8,(.26,.070,.08))]:
    orig=body.material_slots[i].material
    m,b=material('细眉睫唇 '+str(i),col,.66)
    src=orig.node_tree.nodes.get('mmd_base_tex')
    if src and src.image:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=src.image
        m.node_tree.links.new(t.outputs['Alpha'],b.inputs['Alpha'])
    assign(i,m)
for idx,color in [(2,(.26,.049,.064)),(7,(.55,.15,.19)),(9,(.89,.78,.72))]:
    assign(idx,material('微笑口腔 '+str(idx),color,.5)[0])

# Fit the chest in continuous radial sections. Fit to the skin envelope around
# the whole torso, then relax across adjacent rings to remove scan stair-steps.
shirt=bpy.data.objects['03_Bodice']
p=meshcoords(shirt)
ids=np.empty(len(shirt.data.loops),'i');shirt.data.loops.foreach_get('vertex_index',ids)
uvs=np.empty((len(ids),2),'f');shirt.data.uv_layers.active.data.foreach_get('uv',uvs.ravel())
uv=np.zeros((len(p),2));uv[ids]=uvs
theta=(uv[:,0]-.5)*2*np.pi
mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],[f.vertices[:] for f in mesh.polygons if f.material_index in (30,70)])
angles=np.arange(120)*2*np.pi/120-np.pi
zs=np.linspace(p[:,2].min(),p[:,2].max(),115)
radial=np.zeros((len(zs),len(angles)))
for row,z in enumerate(zs):
    side=np.interp(z,[1.16,1.24,1.30,1.36,1.415,1.45,1.49,1.52,1.56,1.58],
                    [.095,.093,.089,.101,.127,.129,.119,.099,.042,.037])
    yc=np.interp(z,[1.16,1.30,1.415,1.49,1.55,1.58],[.015,.015,.006,.014,.021,.024])
    depth=np.interp(z,[1.16,1.30,1.37,1.423,1.465,1.5,1.55,1.58],[.076,.075,.1,.127,.104,.084,.043,.037])
    for j,a in enumerate(angles):
        s,c=math.sin(a),math.cos(a)
        d=Vector((s,-c,0));start=Vector((0,yc,float(z)))
        expected=1/math.sqrt((s/side)**2+(c/depth)**2)
        hit,*_=tree.ray_cast(start,d,expected+.035)
        distance=(hit-start).length if hit is not None else expected-.004
        radial[row,j]=max(expected*.93, min(distance+.005,expected+.023))
raw=radial.copy()
for _ in range(12):
    pad=np.pad(radial,((1,1),(0,0)),mode='edge')
    radial=.40*radial+.17*(pad[:-2]+pad[2:])+.13*(np.roll(radial,-1,axis=1)+np.roll(radial,1,axis=1))
z=p[:,2];row=np.clip(np.rint((z-zs[0])/(zs[-1]-zs[0])*(len(zs)-1)).astype(int),0,len(zs)-1)
col=np.round((theta+np.pi)/(2*np.pi)*len(angles)).astype(int)%len(angles)
radius=radial[row,col]+.002
front=np.maximum(0,np.cos(theta))
bust=np.clip((z-1.32)/.038,0,1)*np.clip((1.55-z)/.040,0,1)
radius+=.0016*(.5+.5*np.cos(np.sin(theta)*54))**5*bust*front**2
p[:,0]=radius*np.sin(theta);p[:,1]=np.interp(z,[1.16,1.30,1.415,1.49,1.55,1.58],[.015,.015,.006,.014,.021,.024])-radius*np.cos(theta)
# A narrow yoke runs continuously into the standing collar. Gradually
# move the last rings onto the neck so the shoulder caps stay open.
lift=np.clip((uv[:,1]-.855)/.145,0,1)**1.45
p[:,2]+=lift*(.028+.012*np.cos(theta)**2)
p[:,0]*=1-.62*lift;p[:,1]=p[:,1]*(1-.58*lift)+.038*.58*lift
for j,(x,y,h) in enumerate(p):
    c=math.cos(theta[j])
    if c<.15 or abs(x)>.12:continue
    hit,*_=tree.ray_cast((x,-.6,h),(0,1,0))
    if hit is not None and hit.y<.035:
        p[j,1]=min(y,hit.y-.0055)
writecoords(shirt,p)
shirt.modifiers['胸廓衣面细修'].iterations=2
vest,b=material('绀蓝马甲与并褶胸襟',(.1,.1,.2),.58)
tx=texture(vest,'fitted-bib.png');vest.node_tree.links.new(tx.outputs[0],b.inputs['Base Color'])
b.inputs['Sheen Weight'].default_value=.12
shirt.data.materials[0]=vest
surface=BVHTree.FromPolygons([v.co for v in shirt.data.vertices],[f.vertices[:] for f in shirt.data.polygons])
def garment_front(x,z,fallback):
    hit,*_=surface.ray_cast((x,-.5,z),(0,1,0))
    return hit.y if hit is not None else fallback

for ob in outfit.objects:
    if ob.hide_render or ob.type!='MESH':continue
    if ob.name.startswith('缝制金纽'):
        # The bead mesh is in its local coordinates; its origin is bone-parented.
        pt=ob.matrix_world.translation
        center=meshcoords(ob).mean(0)
        projected=ob.matrix_world@Vector(center)
        world_delta=Vector((0,garment_front(projected.x,projected.z,projected.y)-.003-projected.y,0))
        writecoords(ob,meshcoords(ob)+np.array(ob.matrix_world.to_3x3().inverted()@world_delta))
    if ob.name.startswith(('肩褶细滚边','扇形肩褶前片')):
        q=meshcoords(ob).reshape(68,-1,3)
        for row in q:
            x,y,z=row[0];row[:,1]+=garment_front(x,z,y)-y-.003
        writecoords(ob,q.reshape(-1,3))
    if ob.name.startswith('领结燕尾'):
        q=meshcoords(ob)
        for pt in q:pt[1]=min(pt[1],garment_front(pt[0],pt[2],pt[1])-.004)
        writecoords(ob,q)

pearl,b=material('珍珠灰紫腰结',(.58,.50,.64),.43)
b.inputs['Sheen Weight'].default_value=.22
satin,b=material('泡袖 · 深群青缎',(.042,.031,.14),.45)
b.inputs['Sheen Weight'].default_value=.19;b.inputs['Anisotropic'].default_value=.24
hair,b=material('海蓝色顺纹卷发',(.08,.12,.3),.44)
t=texture(hair,'waterfall-silk.png');hair.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
b.inputs['Anisotropic'].default_value=.31

for ob in outfit.objects:
    if ob.hide_render or ob.type!='MESH' or not ob.data.materials:continue
    if ob.name.startswith(('25_','26_')):ob.data.materials[0]=pearl
    if ob.name.startswith(('外层轻卷','深海波浪','鬓角细束')):ob.data.materials[0]=hair
    if ob.name.startswith('10_'):
        ob.data.materials[0]=satin
        q=meshcoords(ob);z=q[:,2].copy()
        for h in np.unique(z.round(5)):
            group=abs(z-h)<.0000051
            xy=q[group,:2];mid=(xy.max(0)+xy.min(0))/2
            phi=np.arctan2(xy[:,1]-mid[1],xy[:,0]-mid[0])
            factor=1+.21*np.exp(-((h-1.391)/.033)**2)-.09*np.exp(-((h-1.343)/.013)**2)
            wave=.048*np.cos(phi*9+z[group]*29)*np.exp(-((h-1.386)/.058)**2)
            q[group,:2]=mid+(xy-mid)*(factor+wave[:,None])
        writecoords(ob,q)
    if ob.name.startswith(('04_','05_','24_','21_','22_')):
        for m in ob.data.materials:
            if not m or not m.use_nodes:continue
            for b in m.node_tree.nodes:
                if b.type!='BSDF_PRINCIPLED' or b.get('whale_rebalanced'):continue
                b['whale_rebalanced']=True;b.inputs['Emission Strength'].default_value=.045
                b.inputs['Roughness'].default_value=.51 if ob.name.startswith(('04_','05_','24_')) else .38
                b.inputs['Specular IOR Level'].default_value=.24
                color=b.inputs['Base Color']
                if color.links and ob.name.startswith(('04_','05_','24_')):
                    source=color.links[0].from_socket;mix=m.node_tree.nodes.new('ShaderNodeMixRGB')
                    mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
                    mix.inputs[2].default_value=(.78,.73,.79,1)
                    m.node_tree.links.new(source,mix.inputs[1]);m.node_tree.links.new(mix.outputs[0],color)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.48
for name,location,energy,size,tint in [('Area',(-1.35,-2.1,3.10),80,1.65,(1,.94,.94)),('Area.001',(1.2,-1.5,1.85),32,1.8,(.85,.89,1)),('Area.002',(.74,1.05,2.67),41,1.30,(.74,.83,1))]:
    lamp=bpy.data.objects[name];lamp.location=location;lamp.data.energy=energy;lamp.data.size=size;lamp.data.color=tint
    lamp.rotation_euler=(Vector((0,0,1.35))-lamp.location).to_track_quat('-Z','Y').to_euler()
scene.cycles.samples=24
exec(compile((root/'silhouette.py').read_text(encoding='utf-8'),str(root/'silhouette.py'),'exec'))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·眼妆与衣装.blend'),compress=True)
