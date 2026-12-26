from fit import *
def check(id,tag='final',debug=False):
 s='右' if id==91 else '左';h=Skin(s)
 start,stop=(25,112) if id==91 else (62,136)
 data=frames(id,tag)
 gaps=[];lippts=[];faces=[];angles=[];dist=[];wrists=[]
 regions=arr([i[1:4] for i in rig['mesh'] if i[0]=='Face_'])*80-rest['頭']
 for f in range(start,stop):
  a=data[f];p=a['pose'];c=pos(a['cup']);r=rot(a['cup'])
  v,M=h.measured(a);g=gap(v)
  gaps.append(h.gaps(g))
  lip=pos(p['頭'])+rot(p['頭']).apply([0,-16,70])
  pt=r.inv().apply(lip-c)
  lippts.append(pt);dist.append(np.hypot(np.hypot(pt[0],pt[2])-45.45,pt[1]-65)-1.24)
  face=r.inv().apply(rot(p['頭']).apply(regions)+pos(p['頭'])-c)
  faces.append(np.maximum(gap(face),face[:,1]-66.25).min())
  wrist=R.from_quat(p[s+'手首'][3:7]);twist=R.from_quat(p[s+'手捩'][3:7])
  angles.append(np.degrees([wrist.magnitude(),twist.magnitude()]))
  wrists.append(M[0,:,3])
  if debug and f in (25,32,40,48,53,62,67,70,77,82,90,98,103,110,124,135):
   print(f,'min',g.min().round(1),'wr',M[0,:,3].round(1),'lips',pt.round(1),'face',round(faces[-1],1),'angles',angles[-1].round(1))
 g=arr(gaps)
 print(id,tag,'contact min',g.min().round(2),'max',g.max().round(2),'fingertip gaps',g[:,3::3].min(0).round(2),'wrist drift',np.ptp(arr(wrists),axis=0).round(3))
 print('face',np.min(faces).round(3),np.argmin(faces)+start,'lip to rim',np.min(dist).round(2),np.argmin(dist)+start,'angle max',arr(angles).max(0).round(1))
 for n in [s+'腕',s+'ひじ',s+'手捩',*hand(s)]:
  r=R.from_quat([a['pose'][n][3:7] for a in data]);step=np.degrees((r[1:]*r[:-1].inv()).magnitude())
  if step.max()>7 or n in [s+'腕',s+'ひじ',s+'手首',s+'手捩']:print(n,step.max().round(2),step.argmax(),end=' / ')
 print()
 if tag=='final':
  samples=[(i,x['skin']) for i,x in enumerate(data) if x.get('skin')]
  assert [i for i,_ in samples]==list(range(start,stop))
  points=[v for _,row in samples for k,v in row.items() if k!='face']
  assert min(points)>0 and np.min(faces)>0
  assert np.ptp(arr(wrists),axis=0).max()<.1 and np.min(dist)<2.
  for i,row in samples:
   if start+7<=i<stop-7:
    for k in ['親指２','人指３','中指３','薬指３','小指３']:
     assert 0<row[k]<1.5,(i,k,row[k])
  print('Verified real PMX surface samples:',len(samples),'minimum grip clearance (mm)',round(min(points),3))
if __name__=='__main__':
 import sys
 for i in [91,123]:check(i,*sys.argv[1:])
