import numpy as np,json,hashlib
from pathlib import Path
a=Path("v25/work/arm-study")
f=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
log={}
for tag in ['native','v21','v22','v23','v24','v25']:
 d=json.loads((a/(tag+'.json')).read_text('utf8'))
 p=np.array([k['positions'][3:6] for k in d['frames']])
 u,e,w=p[28]
 n=lambda v:v/np.linalg.norm(v)
 bend=np.rad2deg(np.arccos(np.clip(n(e-u)@n(w-e),-1,1)))
 pp=np.fromfile(a/(tag+'-arm.bin'),np.float32).reshape(-1,20)
 faces=np.fromfile(a/(tag+'-f.bin'),np.uint32).reshape(-1,3)
 log[tag]=dict(model=d['hash'],skinGeometryWeightsAndPose=f(a/(tag+'-arm.bin')),triangles=f(a/(tag+'-f.bin')),frames=len(p),bendDegrees=float(bend),lengths=[np.linalg.norm(e-u),np.linalg.norm(w-e)],fromShoulder=(p[28]-u).tolist())
 if tag=='native':
  x=np.unique(pp[:,0]);x=x[(x>2)&(x<6)];i=np.diff(x).argmax();print("No vertices",x[i:i+2]);print('triangles crossing this range',np.sum((pp[faces,0].min(1)<=x[i])&(pp[faces,0].max(1)>=x[i+1])))
 if tag in ['native','v22','v23','v24','v25']:
  ax=n(w-u);lat=n(np.cross(ax,[0,0,1]));up=np.cross(ax,lat)
  P=pp[:,6:9]-e
  def cut(t):
   d=P@ax-t
   sel=faces[(d[faces].min(1)<0)&(d[faces].max(1)>=0)]
   l=sel.ravel();r=sel[:,[1,2,0]].ravel()
   m=(d[l]<0)!=(d[r]<0);l=l[m];r=r[m]
   v=P[l]+(P[r]-P[l])*(d[l]/(d[l]-d[r]))[:,None]
   if t==-2.45:print('Radii',tag, np.round(np.percentile(np.linalg.norm(v-t*ax,axis=1),[0,25,90,100]),3))
   return v[np.linalg.norm(v-t*ax,axis=1)<.85]
  widths={str(t):np.round(np.ptp(cut(t)@np.column_stack([lat,up]),axis=0),4).tolist() for t in ([-2.45,-2,-1.73,2,2.2] if tag=='native' else [-2.45,-2,-1.73,-1.5,-.75,0,.55,1,1.5,2,2.2])}
  log[tag]['armSectionWidthDepth']=widths
  print(tag,widths)
  if tag=='v22':p22=p.copy()
  elif tag!='native':print('motion vs v22 max diff',np.abs(p-p22).max())
 if tag.startswith('v'):
  profile=json.loads(Path(tag+'/runtime/xiaokeai-pbr.json').read_text('utf8'))
  finish=next(k for k in profile['finishes'] if 'Skin' in k['materials'])
  log[tag]['skinFinish']=finish;log[tag]['skinPNG']=f(Path(tag+'/runtime/textures/Skin.png'))
print('v24 vs v25 identical body',log['v24']==log['v25'] or {k:log['v24'][k]==v for k,v in log['v25'].items()})
print('model installed matches',f(Path('../../assets/models/Daji-PMX_25/Daji.pmx'))==log['v25']['model'])
print('materials',[(k,log[k]['skinFinish']['roughness'],log[k]['skinFinish']['specular']) for k in ('v23','v24','v25')])
Path("v25/review/arm-study/measurements.json").write_text(json.dumps(dict(clip=d['file'],sampleIndex=28,details=log),ensure_ascii=False,indent=2),encoding='utf8')
