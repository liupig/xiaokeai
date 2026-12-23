from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
for o in sc.objects:
 if o.type!='MESH':continue
 if o.name.startswith(('03 ','04 ','05 ','06 ','07 ','08 ')) or not (o.name.startswith(('Face_','02 Face·','Torso','Eye_','QingyiScalp'))):o.hide_render=True
 if o.name.startswith('02 Face·Tide'):o.hide_render=True
 if mode=='raw' and o.name in ('Face_','02 Face·Mandible','Torso'):
  o.data.normals_split_custom_set_from_vertices([(0.,0.,0.)]*len(o.data.vertices))
for m in bpy.data.materials:
 m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
 if not bs:continue
 for item in bs.inputs:
  for wire in list(item.links):m.node_tree.links.remove(wire)
 light={'Brow':.11,'Lash':.036,'Mink':.078,'Liner':.03,'Line':.20,'White':.73,'Iris':.106,'Mouth':.065,'Lip':.09}.get(m.name,.47)
 bs.inputs['Base Color'].default_value=(light,light,light,1)
 bs.inputs['Specular IOR Level'].default_value=.28
 bs.inputs['Roughness'].default_value=.67
 bs.inputs['Emission Strength'].default_value=0
 bs.inputs['Coat Weight'].default_value=0
for name,yaw,pitch in [('front',0,0),('half',-45,0),('side',-90,0),('low',58,-18),('high',36,16)]:
 take(mode+'-'+name,yaw,2.46,630,657,20.11,-.5,pitch,7)
