from pathlib import Path
import sys,pickle,importlib.util
import numpy as np
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pmx',root.parents[2]/'tools/mmd_tools/core/pmx/__init__.py')
pmx=importlib.util.module_from_spec(spec);sys.modules['pmx']=pmx;spec.loader.exec_module(pmx)
work=root/'work';out=root/'runtime';rev=root/'review'
def load(name):return pickle.load(open(work/name,'rb'))
def dump(a,name):pickle.dump(a,open(work/name,'wb'),protocol=4)
def prep():
 m=load('base.pkl')
 ids,ix=np.unique(m.faces,return_inverse=True);m.faces=ix.reshape(-1,3).tolist()
 m.vertices=[m.vertices[i] for i in ids];im={i:j for j,i in enumerate(ids)}
 for morph in m.morphs:
  morph.offsets=[x for x in morph.offsets if x.index in im]
  for x in morph.offsets:x.index=int(im[x.index])
 dump(m,'core.pkl')
 print(len(ids),sorted(set(i for v in m.vertices for i in v.weight.bones)))
 for i,b in enumerate(m.bones):
  if 166<=i<=207 or 867<=i<=876 or i in (112,113,114): print(i,b.name,b.parent,np.round(b.location,2))
 p=np.array([v.co for v in m.vertices])
 for y in np.arange(0,22.4,.25):
  q=p[(abs(p[:,1]-y)<.13)&(abs(p[:,0])<2.0)]
  if len(q): print(round(y,2),np.round([max(q[:,0]),min(q[:,2]),max(q[:,2])],2))
 print(vars(m.vertices[0].weight),vars(m.bones[42]),vars(m.display[0]) if hasattr(m,'display') else vars(m).keys())
if __name__=='__main__':prep()
