"""Verify the actual upper and lower ear interfaces. Distances use the stage's .08 scale."""
import hashlib,json
from contact import *
from scipy.spatial.transform import Rotation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(key):return json.loads((rev/(key+'.json')).read_text('utf-8-sig'))
digest=sha(out/'Daji.pmx')
rt=read('check-runtime')
assert digest==rt['modelSHA256']==read('pmx-lips')['modelSHA256']==read('source-match')['PMXSHA256']
assert rt['archiveSHA256']==sha(root/'Daji-PMX.zip') and rt['installedMatches'] and not rt['invalidVertices']
assert not read('audit')['missing'] and not any(read('pmx-lips')['maxGapByShape'].values())
assert read('source-match')['checkedWeights']==rt['vertices']
for rec in read('check-blender').values():
 assert not rec['missing'] and not rec['unbound'] and rec['vertices']==rt['vertices'] and rec['triangles']==rt['faces']
A,B=load('../../v26/work/look.dat');P,D=load('look.dat')
assert pickle.dumps(B)==pickle.dumps(D) and len(A)==len(P)
assert all(sha(f)==sha(root.parent/'v26/runtime/textures'/f.name) for f in (out/'textures').glob('*.png'))
assert sha(out/'xiaokeai-pbr.json')==sha(root.parent/'v26/runtime/xiaokeai-pbr.json')
unchanged=0
for old,new in zip(A,P):
 assert old[0:2]==new[0:2]
 if new[1]!='EarSkin' and not new[0].startswith('04 Ears·'):
  assert pickle.dumps(old)==pickle.dumps(new),old[0]
  unchanged+=1
 elif new[0].startswith('04 Ears·'):
  tip=old[2][:,1]>22.50
  assert np.array_equal(new[2][tip],old[2][tip])
  assert np.array_equal(new[3],old[3]) and np.array_equal(new[5],old[5])
assert unchanged==2219
tests={};poses=[]
for key in ('physics','physics-stress'):
 run=read(key);assert run['modelSHA256']==digest and run['steps']==306 and len(run['locked'])==4
 assert max(a['peakDriftMM'] for a in run['locked'].values())<.001
 assert all(a['lastSecondPeakMM']<1.5 and 0<a['peakMM']<36 for a in run['stats'].values())
 tests[key]=dict(steps=run['steps'],locked=run['locked'])
 poses.extend(run['snaps'])
tipErr=max(max(a['pmxToBlenderTipErrorMM'].values()) for a in read('pose-match'))
assert tipErr<.04
# Test the medial pinna against the posed jaw. The skull and pinna rotate with the head.
jaw=list(P[819]);base=jaw[2];pivot=np.asarray(B[23][2])
parentWeight=np.array([dict(w).get(22,0) for w in jaw[4]])
assert all({i for i,v in row if v>1.e-6}<={22,23} for row in jaw[4])
Y=np.array([1.,1.,-1.]);samples=[]
for pose in poses:
 rot=Rotation.from_euler('YX',[pose['yaw'],pose['tilt']]).as_matrix()
 a=base-pivot
 v=base+parentWeight[:,None]*((a*Y@rot)*Y-a)
 samples.append((P[11],[None,None,v,jaw[3]]))
result={}
for s,label,j,hook in [(-1,'右',12,29),(1,'左',14,56)]:
 foot=next(k for k,r in enumerate(P) if r[0]=='04 Ears·耳底'+label)
 def inset(rows,p):
  return (outer(rows,p[:,1:],s)-abs(p[:,0]))*80
 orig=inset([A[11]],A[foot][2]);fixed=inset([P[11]],P[foot][2])
 assert np.min(orig)<0 and np.min(fixed)>2.
 lower=P[j][2][1+np.arange(9,32)*48+24]
 dl=np.array([inset(rows,lower) for rows in samples])
 assert np.min(dl)>0,dl.min()
 front=list(P[j]);front[2]=front[2][:,[2,1,0]]
 hooktip=P[hook][2][:8]
 depth=outer([front],hooktip[:,[1,0]],-1)+hooktip[:,2]
 assert depth.max()>0
 assert np.allclose(P[j+1][2][:9],P[j+1][2][-9:])
 result[label]=dict(foxBaseCount=len(orig),V26Exposed=int((orig<0).sum()),V27Exposed=int((fixed<0).sum()),foxMinLateralInsetMM=float(min(fixed)),pinnaSamples=len(lower),pinnaMinLateralInsetMM=float(dl.min()),hookReachesPinna=True)
report=dict(modelSHA256=digest,passed=True,unchangedObjects=unchanged,contact=result,physics=tests,tipErrorMM=tipErr,notes='The head and ear meshes overlap at their attachment. Lateral distances are measured along PMX X. Pinna to jaw contact sampled at 16 poses. Head-relative drift tracked every physics frame.')
(rev/'ear-contact.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(result,unchanged,tipErr)
