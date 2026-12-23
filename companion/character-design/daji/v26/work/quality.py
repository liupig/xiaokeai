from localarms import *
def assess(tag,full=False):
 A,B=load('temp/'+tag+'.dat');p,f,w,uv,n=A[0][2:7]
 clips=info(tag if full and (work/'temp'/(tag+'-clips.json')).is_file() else 'v25')['clips']
 landmarks=[('idle',0),('idle',212),('raise',13),('raise',24),('raise',28),('raise',31),('raise',39),('raise',49),('raise',55),('raise',61),('hello',40),('wave',8),('clap',6),('cross',0),('heart',4)]
 frames=[];names=[]
 for key,k in ([(key,i) for key,act in clips.items() for i in range(len(act['frames']))] if full else landmarks):
  frames.append(clips[key]['frames'][k]);names.append(key+str(k))
 ref=load('temp/v25.dat')[0][0][2]
 x,y,z=ref.T
 dp=np.stack((abs(x),y,z),1)
 l=np.linalg.norm(dp-B[78][2],axis=1)
 masks={'cap':(l<1.68)&(abs(x)>.87)&(y>16.35),'elbow':np.linalg.norm(dp-B[83][2],axis=1)<.87,'forearm':(abs(x)>2.56)&(y>13.2)&(y<14.7),'wrist':np.linalg.norm(dp-B[88][2],axis=1)<.85}
 take=[];report={}
 for name,mask in masks.items():
  ix,fi=np.unique(f[mask[f].all(1)],return_inverse=True);fi=fi.reshape(-1,3)
  edges=np.unique(np.sort(np.vstack([fi[:,[0,1]],fi[:,[1,2]],fi[:,[2,0]]]),axis=1),axis=0)
  i,j=edges.T;keep=np.linalg.norm(ref[ix[i]]-ref[ix[j]],axis=1)>.008;i=i[keep];j=j[keep]
  le=np.linalg.norm(p[ix[i]]-p[ix[j]],axis=1)
  rn=np.cross(p[ix[fi[:,1]]]-p[ix[fi[:,0]]],p[ix[fi[:,2]]]-p[ix[fi[:,0]]])
  area=np.linalg.norm(rn,axis=1)
  high=[];fold=[];pctl=[];low=[];rate=[]
  for start in range(0,len(frames),20):
   sm,D,R=skin(p,w,B,frames[start:start+20]);pos=sm(ix)
   ratio=np.linalg.norm(pos[:,i]-pos[:,j],axis=2)/le
   high.extend(ratio.max(1));low.extend(ratio.min(1));pctl.extend(np.percentile(ratio,99,axis=1));rate.extend((ratio>1.75).sum(1))
   face=np.cross(pos[:,fi[:,1]]-pos[:,fi[:,0]],pos[:,fi[:,2]]-pos[:,fi[:,0]])
   if True:
    nb=np.zeros_like(pos)
    Y=np.array([1.,1.,-1.])
    bones=np.zeros((len(ix),len(B)))
    for jj,m in enumerate(ix):
     for b,t in w[m]:bones[jj,b]=t
    for b in np.where(bones.sum(0)>0)[0]:
     j0=np.where(bones[:,b]>0)[0]
     nb[:,j0]+=(n[ix[j0]]*Y@R[:,b].transpose(0,2,1))*Y*bones[j0,b][None,:,None]
    bad=(face*(nb[:,fi[:,0]]+nb[:,fi[:,1]]+nb[:,fi[:,2]])).sum(2)<0
    fold.extend(bad.sum(1))
  score=dict(peakRatio=round(float(max(high)),4),worst=names[np.argmax(high)],p99max=round(float(max(pctl)),4),over175=int(sum(rate)),minRatio=round(float(min(low)),4),n=len(i),triangles=len(fi),opposingFaces=int(sum(fold)) if fold else None,maxOpposed=int(max(fold)) if fold else None)
  if fold:score['mostOpposed']=names[np.argmax(fold)];score['countsByPose']={nm:int(b) for nm,b in zip(names,fold) if b}
  report[name]=score;print(tag,name,{k:v for k,v in score.items() if k!='countsByPose'},flush=True)
  if not full and name=='cap':print('samples',[(nm,round(float(h),2),int(b)) for nm,h,b in zip(names,high,fold)])
 return report
if __name__=='__main__':
 for tag in sys.argv[1:]:
  if tag.startswith('--'):continue
  result=assess(tag,'--all' in sys.argv)
  if '--all' in sys.argv:(rev/(tag+'-arms.json')).write_text(json.dumps(result,indent=2),'utf8')
