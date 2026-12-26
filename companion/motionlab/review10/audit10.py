"""Per-frame geometric checks of the original, corrected and retained takes.
Distances are model millimetres. Bone locations do not certify cloth contacts.
"""
import json
import numpy as np
from scipy.spatial.transform import Rotation as R
from media10 import WD as W, BASE as cat
def data(tag):
 d=json.loads((W/'renders'/tag/'facts.json').read_bytes());j=d['job']
 p=np.array(d['trace']).reshape(len(d['trace']),-1,3)*1e3;assert np.all(np.isfinite(p))
 q=np.asarray(d['angles']).reshape(len(p),-1,4);assert np.allclose(np.linalg.norm(q,axis=2),1,atol=1e-5)
 return d,{n:p[:,i,:] for i,n in enumerate(j['points'])},{n:R.from_quat(q[:,i,:]) for i,n in enumerate(j['joints'])}
def check(k,pre,sha):
 d,p,q=data(pre+k);c=cat[k]
 assert d['hash']==sha and len(p['頭'])==c['frames']+1,k
 row=dict(key=k,frames=c['frames'],hash=sha)
 for typ,names in [('wrist',['手首']),('ankle',['足首']),('elbow',['ひじ']),('arm',['腕']),('leg',['足','ひざ'])]:
  seq=[(np.degrees(q[s+n].magnitude()),s+n)for s in '右左' for n in names]
  angles,name=max(seq,key=lambda v:v[0].max());row[typ]=[round(float(angles.max()),2),int(angles.argmax()),name]
 for typ,seq in [('rotation',[(np.degrees((r[1:]*r[:-1].inv()).magnitude()),n) for n,r in q.items()]),('travel',[(np.linalg.norm(np.diff(a,axis=0),axis=1),n) for n,a in p.items()if n.endswith(('手首','足首','頭'))]),('snap',[(np.linalg.norm(np.diff(a,n=2,axis=0),axis=1),n) for n,a in p.items()if n.endswith(('手首','足首','頭'))])]:
  a,name=max(seq,key=lambda v:v[0].max());row[typ]=[round(float(a.max()),2),int(a.argmax()),name]
 for name,seq in [('hands',[(np.linalg.norm(p['左手首']-p['右手首'],axis=1),'')]),('face',[(np.linalg.norm(p['頭']-p[s+'手首'],axis=1),s)for s in '右左']),('waist',[(np.linalg.norm(p['下半身']-p[s+'手首'],axis=1),s)for s in '右左'])]:
  a,n=min(seq,key=lambda v:v[0].min());row[name]=[round(float(a.min()),2),int(a.argmin()),n]
 return row
