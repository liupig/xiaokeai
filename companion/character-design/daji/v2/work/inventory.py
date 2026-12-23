from pathlib import Path
import importlib.util
import numpy as np
root=Path(__file__).resolve().parents[1]
v37=root.parent.parent/'deepseek-whale-maid/v37/runtime'
spec=importlib.util.spec_from_file_location('pmx',root.parents[2]/'tools/mmd_tools/core/pmx/__init__.py')
pmx=importlib.util.module_from_spec(spec);spec.loader.exec_module(pmx)
model=pmx.load(str(next(v37.glob('*.pmx'))))
if __name__=='__main__':
 import pickle
 print(model.comment[:450]);p=np.array([v.co for v in model.vertices]);f=np.array(model.faces);a=0
 for i,mat in enumerate(model.materials):
  b=a+mat.vertex_count//3
  if b>a:
   v=p[f[a:b].flatten()];print(i,mat.name,b-a,mat.texture,v.min(0).round(2),v.max(0).round(2))
  a=b
 print([m.name for m in model.morphs][:100])
 print([(i,b.name,np.round(b.location,2).tolist()) for i,b in enumerate(model.bones[:95]) if '指' not in b.name])
 print(vars(model.vertices[0]),vars(model.materials[0]))
