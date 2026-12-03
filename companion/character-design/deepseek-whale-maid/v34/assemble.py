"""Open the V33 authoring file, install the verified PMX overlay and its packed finish maps."""
import bpy
import importlib.util
import json
import numpy as np
from pathlib import Path

here = Path(__file__).resolve().parent
runtime = here / 'runtime'
spec = importlib.util.spec_from_file_location('pmx',here.parents[2] / 'tools/mmd_tools/core/pmx/__init__.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
model = P.load(str(next(runtime.glob('*.pmx'))))
scene = bpy.context.scene
rig = bpy.data.objects['小可爱 · 原始骨架']
body = bpy.data.objects['小可爱 · 原始身体及表情']
assert body.data.shape_keys.key_blocks.get('FaceRed')
atlas = model.materials[-1]
assert atlas.name == 'Facial'
faces = np.array(model.faces[-atlas.vertex_count//3:])
ids,local = np.unique(faces,return_inverse=True)
local = local.reshape(-1,3)
index = {v:i for i,v in enumerate(ids)}
vertices = [model.vertices[i] for i in ids]
def xyz(v):
    return np.asarray(v)[...,[0,2,1]] * .08
mesh = bpy.data.meshes.new('官方表情 · 贴花层')
mesh.from_pydata(xyz([v.co for v in vertices]).tolist(),[],local[:,::-1].tolist())
mesh.update()
coords = np.array([v.uv for v in vertices])
coords[:,1] = 1-coords[:,1]
loops = np.empty(len(mesh.loops),'i')
mesh.loops.foreach_get('vertex_index',loops)
mesh.uv_layers.new(name='官方表情 UV').data.foreach_set('uv',coords[loops].ravel())
obj = bpy.data.objects.new('大肥鱼 · 官方表情贴花',mesh)
scene.collection.objects.link(obj)
obj['官方表情层'] = True
obj.parent = rig
for j,v in enumerate(vertices):
    w = v.weight
    weights = [1] if w.type==0 else [w.weights[0],1-w.weights[0]] if w.type==1 else w.weights
    for bone,weight in zip(w.bones,weights):
        if bone>=0 and weight>0:
            name=model.bones[bone].name
            group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
            group.add([j],weight,'REPLACE')
obj.modifiers.new('随头与眼球','ARMATURE').object=rig
obj.shape_key_add(name='Basis')
for morph in model.morphs:
    if not morph.offsets or morph.type_index()!=1 or morph.offsets[0].index not in index:
        continue
    key=obj.shape_key_add(name=morph.name)
    for o in morph.offsets:
        point=key.data[index[o.index]]
        point.co=np.asarray(point.co)+xyz(o.offset)
assert len(mesh.shape_keys.key_blocks)==17

def packed(filename, data=False):
    im=bpy.data.images.load(str(filename),check_existing=True)
    if data: im.colorspace_settings.name='Non-Color'
    if not im.packed_file: im.pack()
    return im

decal=bpy.data.materials.new('官方 · 表情图集')
decal.use_nodes=True
decal['official_decal']=True
nodes=decal.node_tree.nodes
tex=nodes.new('ShaderNodeTexImage')
tex.image=packed(Path(model.textures[atlas.texture].path))
bs=nodes.get('Principled BSDF')
for out,inp in [('Color','Base Color'),('Alpha','Alpha')]:
    decal.node_tree.links.new(tex.outputs[out],bs.inputs[inp])
mesh.materials.append(decal)
profile=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))
for r in profile['finishes']:
    if not (r.get('skinScatter') or r.get('volumeCrystal') or r['map'].startswith('brushed-gold-')):
        continue
    name,=r['materials']
    m=scene['原脸微调0'] if name=='Face_' else bpy.data.materials['原肌理 · 柔光 '+name] if r.get('skinScatter') else bpy.data.materials[name]
    nodes=m.node_tree.nodes
    links=m.node_tree.links
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    detail=nodes.new('ShaderNodeTexImage')
    detail.image=packed(runtime/'textures'/('yuexiao-'+r['map']+'-finish.png'),True)
    detail.label='分区材质 · '+name
    sep=nodes.new('ShaderNodeSeparateColor')
    links.new(detail.outputs['Color'],sep.inputs[0])
    if name in ('香槟金 · 纽扣边','古金 · 珐琅扣心','孔雀蓝 · 领针'):
        # Blender's original fastener objects have no mapped UVs.
        env=nodes.new('ShaderNodeTexCoord')
        detail.projection='SPHERE'
        links.new(env.outputs['Generated'],detail.inputs['Vector'])
    def channel(output, inp, scale):
        n=nodes.new('ShaderNodeMath')
        n.operation='MULTIPLY'
        n.inputs[1].default_value=scale
        links.new(sep.outputs[output],n.inputs[0])
        links.new(n.outputs[0],bs.inputs[inp])
    channel('Green','Roughness',r['roughness'])
    if r.get('skinScatter'):
        channel('Red','Subsurface Weight',.12)
        bs.inputs['Subsurface Scale'].default_value=.0018
    elif r.get('volumeCrystal'):
        channel('Red','Transmission Weight',r['transmission'])
        bs.inputs['IOR'].default_value=1.62
        bs.inputs['Metallic'].default_value=0
    else:
        channel('Blue','Metallic',r['metalness'])
    m['surface_detail']=detail.image
    m['surface_finish']=json.dumps(r,ensure_ascii=False)

scene['官方表情贴图']=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·材质与表情.blend'),compress=True)
