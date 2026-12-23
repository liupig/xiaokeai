"""Neutral previews at a fixed camera distance for the actual shape variants."""
import sys,bpy,pickle
from pathlib import Path
import numpy as np
work=Path(__file__).resolve().parent
look=sys.argv[-1]=='look'
sys.argv[-2:]=['v9','look' if look else 'clay']
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
for tag in (['F'] if '--last' in sys.argv else ['V9basis','A','B','C','D','E','F']):
 if tag!='V9basis':
  for name,(p,n) in pickle.load(open(work/(tag+'.dat'),'rb')).items():
   # All variants share V9 topology. Replace only the chin of the
   # actual Blender mesh and its neutral basis in the study scene.
   o=bpy.data.objects[name];me=o.data;v=me.vertices
   co=np.empty(len(v)*3,'f');v.foreach_get('co',co)
   co=co.reshape(-1,3);xyz=co.copy()
   region=co[:,2]<.08*(20.46-(449.7-344)/130)
   xyz[region]=p[region][:,[0,2,1]]*.08
   v.foreach_set('co',xyz.ravel())
   if me.shape_keys:me.shape_keys.key_blocks[0].data.foreach_set('co',xyz.ravel())
   me.update();me.normals_split_custom_set_from_vertices(n[:,[0,2,1]].tolist())
   o.update_tag()
  bpy.context.view_layer.update()
 for a in ([45,78,90,0] if not look else [0,45,68,86,90]):
  take(('color' if look else 'plain')+str(a),a,2.46 if look else 1.69,528,560,20.12 if look else 19.885,-.78 if look else -.94,pitch=2 if look else 0,count=10 if look else 7)
