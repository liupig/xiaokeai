from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
here=Path(__file__).resolve().parent
body=bpy.data.objects['小可爱 · 原始身体及表情']
palette=['c0c0c0','004422','881133','447700','ff0000','00ff00','333388','ff8800','bb6688','aa9900','0066ff','ffff00','ff00ff']
for i,col in enumerate(palette):
    m=bpy.data.materials.new('id '+str(i));m.use_nodes=True
    e=m.node_tree.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*[int(col[j:j+2],16)/255 for j in (0,2,4)],1)
    m.node_tree.links.new(e.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
    body.material_slots[i].link='OBJECT';body.material_slots[i].material=m
for o in bpy.context.scene.objects:
    if o!=body and o.type=='MESH':o.hide_render=True
sc=bpy.context.scene;cam=sc.camera
target=Vector((0,0,1.65));cam.location=target+Vector((0,-4,0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=.25;sc.render.resolution_x=520;sc.render.resolution_y=520;sc.render.resolution_percentage=100
sc.cycles.samples=1;sc.cycles.use_denoising=False;sc.render.film_transparent=True;sc.render.filepath=str(here.parent/'work/tmp/face-ids.png')
bpy.ops.render.render(write_still=True)
for o in [bpy.data.objects['03_Bodice']]:
    q=np.array([v.co[:] for v in o.data.vertices]);ids=np.array([x.vertex_index for x in o.data.loops]);a=np.zeros((len(q),2));a[ids]=[v.uv[:] for v in o.data.uv_layers.active.data]
    for j in np.linspace(0,1,11):
        b=q[abs(a[:,1]-j)<.012];print('RING',j,b.min(0),b.max(0),flush=True)
