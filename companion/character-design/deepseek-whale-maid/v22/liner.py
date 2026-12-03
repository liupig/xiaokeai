"""Tailor a continuous, bifurcated matte jersey lining on the V21 bind mesh."""
from pathlib import Path
import importlib.util, struct, zlib
import bpy, bmesh
import numpy as np
from mathutils import Vector

out=Path(__file__).resolve().parent
root=out.parent
spec=importlib.util.spec_from_file_location('pmx',root.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
pmx=importlib.util.module_from_spec(spec);spec.loader.exec_module(pmx)
baseline=pmx.load(str(next((root/'v21/runtime').glob('*.pmx'))))
rig=bpy.data.objects['小可爱 · 原始骨架']
body=bpy.data.objects['小可爱 · 原始身体及表情']
hem,waist=.900,1.199
bm=bmesh.new()
deform=bm.verts.layers.deform.verify()
by_coord={}
part=bpy.data.objects.new('V22 · 连裆分腿裙内胆',bpy.data.meshes.new('内胆纸样'))
bpy.context.collection.objects.link(part)
group_ids={}
start=0
for material in baseline.materials:
    count=material.vertex_count//3
    if material.name=='Down_Skin':
        source_faces=baseline.faces[start:start+count]
        break
    start+=count

def fitted_vertex(index):
    v=baseline.vertices[index]
    key=tuple(round(v.co[i]*.08,6) for i in (0,2,1))
    if key in by_coord:return by_coord[key]
    pt=bm.verts.new(key);by_coord[key]=pt
    w=v.weight
    weights=[1.] if len(w.bones)==1 else [w.weights[0],1.-w.weights[0]] if len(w.bones)==2 else w.weights
    for bone,weight in zip(w.bones,weights):
        if weight<=0:continue
        name=baseline.bones[bone].name
        if name not in group_ids:group_ids[name]=part.vertex_groups.new(name=name).index
        pt[deform][group_ids[name]]=weight
    return pt

for f in source_faces:
    z=[baseline.vertices[i].co[1]*.08 for i in f]
    if max(z)<hem-.02 or min(z)>waist+.02:continue
    corners=[fitted_vertex(i) for i in f]
    if len(set(corners))==3 and bm.faces.get(corners) is None:bm.faces.new(corners)

# Cross-sections split triangles and interpolate the original deform weights.
# All sections belong to one garment, including the bridge between the thighs.
for level in (hem,waist,hem+.003,hem+.012,hem+.014,waist-.019):
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        plane_co=(0,0,level),plane_no=(0,0,1),dist=1.e-7,
        clear_inner=level==hem,clear_outer=level==waist)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000003)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
flank=max(bm.verts,key=lambda v:v.co.x)
if flank.normal.x<0:
    bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.normal_update()

for v in bm.verts:
    x,y,z=v.co
    # More ease over the seat and outside thigh, less at the waistband and inseam.
    side=min(1.,abs(x)/.052)
    ease=.0028+.0040*side*min(1.,max(0.,(waist-z)/.055))
    v.co+=v.normal*ease
    if z<hem+.017:v.co.z=z
    if z>waist-.023:v.co.z=z
    # Tuck the upper lining underneath the narrow seam of the outer skirt.
    taper=np.clip((v.co.z-1.065)/.086,0.,1.)
    taper=taper*taper*(3.-2.*taper)
    v.co.x*=1.-.21*taper
    v.co.y=.020+(v.co.y-.020)*(1.-.25*taper)

def material(name,linear,roughness):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*linear,1);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*linear,1)
    shader.inputs['Roughness'].default_value=roughness
    shader.inputs['Specular IOR Level'].default_value=.25
    part.data.materials.append(mat)
    return mat

jersey=material('靛蓝 · 裙内哑光针织',(.025,.033,.080),.86)
material('靛蓝 · 双折裤脚',(.020,.026,.060),.87)
material('墨蓝 · 同色缝线',(.030,.039,.082),.89)

# A small seamless knit repeat is packed into the source and referenced by PMX.
size=128
y,x=np.indices((size,size));phase=2*np.pi*(x/16+.14*np.cos(2*np.pi*y/16))
grain=1.8*np.cos(phase*2)+1.2*np.cos(2*np.pi*y/8)*np.sin(phase)
rgb=np.uint8(np.clip(np.array([39,46,74])[None,None,:]+grain[:,:,None],0,255))
def chunk(tag,payload):
    return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in rgb)))+chunk(b'IEND',b'')
im=bpy.data.images.new('靛蓝双面针织',width=size,height=size)
im.filepath='//内胆针织.png';im.pack(data=png,data_len=len(png));im.source='FILE'
tex=jersey.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im
jersey.node_tree.links.new(tex.outputs['Color'],jersey.node_tree.nodes['Principled BSDF'].inputs['Base Color'])

# In the V21 side projection the skirt, a hand and lace were painted onto
# the first 60 texel rows of the tail. Recover its hidden root from adjacent
# blue scales, retaining the original UVs, silhouette and distal tail.
tail=bpy.data.objects['21_Whale_tail']
tail_material=tail.material_slots[0].material
tail_node=tail_material.node_tree.nodes.get('mmd_base_tex')
if tail_node is None:
    bs=next(n for n in tail_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    tail_node=bs.inputs['Base Color'].links[0].from_node
old=tail_node.image
tw,th=old.size
assert (tw,th)==(97,200)
pixels=np.empty((th,tw,4),np.float32);old.pixels.foreach_get(pixels.ravel())
srgb=pixels[::-1,:,:3]
linear=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
for y in range(82):
    t=np.clip((y-62)/20,0,1);t=t*t*(3-2*t)
    scaled=linear[82+y]* (.52+.39*y/82)
    linear[y]=(1-t)*scaled + t*linear[y]
rgb=np.uint8(np.rint(np.clip(np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055),0,1)*255))
rgb[82:]=np.rint(srgb[82:]*255).astype('uint8')
tail_png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',tw,th,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in rgb)))+chunk(b'IEND',b'')
repair=bpy.data.images.new('裙内鲸尾 · 靛蓝鳞纹',width=tw,height=th)
repair.filepath='//裙内鲸尾.png';repair.pack(data=tail_png,data_len=len(tail_png));repair.source='FILE';tail_node.image=repair
for f in bm.faces:
    z=f.calc_center_median().z
    f.material_index=2 if hem+.012<=z<hem+.014 else 1 if z<hem+.012 or z>waist-.019 else 0
    f.smooth=True

# Fold the three cut edges toward the inside, closing the visible lip of each cuff.
boundary=[e for e in bm.edges if e.is_boundary]
assert boundary and all(all(abs(v.co.z-hem)<.00002 or abs(v.co.z-waist)<.00002 for v in e.verts) for e in boundary)
bm.normal_update()
ring={v for e in boundary for v in e.verts}
inner={}
for v in ring:
    edge=v.co.z
    a=bm.verts.new(v.co-v.normal*.0045+Vector((0,0,.001 if edge<1 else -.001)))
    for g,w in v[deform].items():a[deform][g]=w
    inner[v]=a
for e in boundary:
    loop=e.link_loops[0];v=loop.vert;w=loop.link_loop_next.vert
    f=bm.faces.new((w,v,inner[v],inner[w]));f.material_index=1;f.smooth=True
uv=bm.loops.layers.uv.verify()
bm.normal_update()
for f in bm.faces:
    axis=max(range(3),key=lambda a:abs(f.normal[a]))
    u,v={0:(1,2),1:(0,2),2:(0,1)}[axis]
    for loop in f.loops:loop[uv].uv=(loop.vert.co[u]*11,loop.vert.co[v]*11)
bm.to_mesh(part.data);bm.free();part.data.update()
part.modifiers.new('随骨盆和左右大腿活动','ARMATURE').object=rig

# Under the opaque fabric, suppress only the hidden donor surface. Keep an
# overlap at waist and cuffs so grazing views see a continuous garment opening.
ng=bpy.data.node_groups.new('V22 · 内胆内侧遮挡','GeometryNodeTree')
for d in ('INPUT','OUTPUT'):ng.interface.new_socket(name='Geometry',in_out=d,socket_type='NodeSocketGeometry')
n,L=ng.nodes,ng.links
xyz=n.new('ShaderNodeSeparateXYZ');L.new(n.new('GeometryNodeInputPosition').outputs[0],xyz.inputs[0])
def limit(op,level):
    a=n.new('ShaderNodeMath');a.operation=op;a.inputs[1].default_value=level;L.new(xyz.outputs['Z'],a.inputs[0]);return a.outputs[0]
def both(a,b):
    c=n.new('FunctionNodeBooleanMath');c.operation='AND';L.new(a,c.inputs[0]);L.new(b,c.inputs[1]);return c.outputs[0]
skin=n.new('GeometryNodeMaterialSelection');skin.inputs['Material'].default_value=body.data.materials['Down_Skin']
cut=n.new('GeometryNodeDeleteGeometry');cut.domain='FACE'
L.new(both(skin.outputs[0],both(limit('GREATER_THAN',hem+.028),limit('LESS_THAN',waist-.028))),cut.inputs['Selection'])
L.new(n.new('NodeGroupInput').outputs[0],cut.inputs['Geometry']);L.new(cut.outputs[0],n.new('NodeGroupOutput').inputs[0])
mod=body.modifiers.new('V22 · 安全裤着装遮罩','NODES');mod.node_group=ng
body.modifiers.move(len(body.modifiers)-1,list(body.modifiers).index(next(m for m in body.modifiers if m.type=='ARMATURE')))
bpy.context.scene['眉眼版本']='V22 · 连腰分腿安全内胆'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'深蓝鲸女仆·安全内胆.blend'),compress=True)
print('Lining mesh',len(part.data.vertices),len(part.data.polygons),'weighted groups',list(group_ids),flush=True)
