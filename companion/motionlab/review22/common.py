"""Read-only input inventory and common PMX coordinate system."""
import sys,json,hashlib
from pathlib import Path
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent/'review21'))
from style import *
import bones
from scipy.ndimage import median_filter,minimum_filter1d
from scipy.interpolate import PchipInterpolator
from shoe import clearance, lowest
from feet import sole,windows
from polish import limit,resolve
from refine import foot_room,steer_knees
from contact import protect
RUN=DIR.parent/'out/v22'
DEST=DIR.parents[1]/'artifacts/舞蹈关节精修-22'
(RUN/'clips').mkdir(exist_ok=True,parents=True)
(RUN/'tracks').mkdir(exist_ok=True)
(RUN/'qa').mkdir(exist_ok=True)
def inventory():
    items=[]
    for batch in (20,19,17,13):
        src=next(DEST.parent.glob('*-'+str(batch)))
        for a in json.loads((next(src.rglob('片单.json'))).read_bytes()):
            key=len(items)+1
            ix=a.get('take',a['id'])
            v=batch if batch!=17 else (15 if ix<=6 else 14 if ix==7 else 16)
            old=src/a['file']
            if key==1:
                old=OUT/'舞蹈VMD/极乐净土·V21.vmd'
                a['hash']=json.loads((OUT/'审片素材/片单.json').read_bytes())[0]['hash']
            items.append(dict(a,old=old,id=key,key=f'{key:03}',batch=21 if key==1 else batch,
                take=ix,track=v,source=a.get('source',''),upper=a.get('upper',False),
                orig=a['file'],offset=a.get('offset',0.)))
    return {a['id']:a for a in items}
items=inventory()
bones.catalog[:]=list(items.values())

def decode_take(c,new=False):
    path=RUN/'clips'/f"{c['id']}.vmd" if new else c['old']
    if not new and hashlib.sha256(path.read_bytes()).hexdigest()!=c['hash']:raise RuntimeError(path)
    return decode(c['id'],path)
def observation(c):
    if c['batch']==13:return None
    v=c['track'];ix=c['take']
    folder=RUN.parent/f'v{v}'
    if v!=14:folder=folder/str(ix)
    x=np.load(folder/'rt.npy').astype(float)
    cfg={} if v==14 else json.loads((DIR.parent/f'review{v}/takes.json').read_bytes())[str(ix)]
    if cfg.get('rear') or (v==19 and ix in (1,3)):x[:,:,0]*=-1
    if v==20 and ix==5:
        swap=(np.arange(len(x))<9.33*15)&(x[:,5,0]>x[:,6,0])
        src=np.arange(133)
        for a,b in [(5,6),(7,8),(9,10),(11,12),(13,14),(15,16),(17,20),(18,21),(19,22)]+[(i,i+21) for i in range(91,112)]:
            src[a],src[b]=b,a
        x[swap]=x[swap][:,src]
    t=np.arange(len(x))/(30 if v==14 else 15)+(6. if v==14 else 0)
    target=c['offset']+np.arange(c['frames']+1)/30
    if c.get('warp'):
        target=c['offset']+np.r_[c['warp'][:c['frames']],c['warp'][-1]]/30
    valid=np.isfinite(x).all(axis=(1,2))&(x[:,5:13,2].mean(axis=1)>1.95)
    for left,right in cfg.get('bridge',[]):valid&=(t<left)|(t>right)
    a=PchipInterpolator(t[valid],x[valid],axis=0)(target.clip(t[valid][0],t[valid][-1]))
    weights=np.interp(target,t,valid.astype(float))
    for ct in cfg.get('cuts',[]):weights*=ease((abs(target-ct)-.06)/.18)
    a[:,:,2]*=weights[:,None]
    a[:,:,1]*=-1
    # Normalize shoulder to hip height after removing image translation.
    span=norm(a[:,5:7,:2].mean(1)-a[:,11:13,:2].mean(1))
    size=np.percentile(span,76)
    a[:,:,:2]/=size
    a[:,:,:2]=smooth(median_filter(a[:,:,:2],size=(3,1,1)),.72)
    return a
def limit_angle(r,cap):
    return R.from_rotvec(bounded(r.as_rotvec(),cap))
def frames(q,p):
    labels=['腰','頭','上半身2']+[s+k for s in sides for k in ['腕','ひじ','手首','足','ひざ','足首','つま先']+[d+'指先' for d in digits]+keys]
    return fk(q,p,labels)
def stamp(x):return np.round(np.asarray(x),2).tolist()
if __name__=='__main__':
 for i,c in items.items():
    q,p,_=decode_take(c)
    pos,w=frames(q,p)
    a=observation(c)
    tips=clearance(pos,w)
    st=[]
    if a is not None:
        for j,s in enumerate(sides):
            yt=a[:,10-j,:2]-a[:,8-j,:2]
            pt=(pos[s+'手首']-pos[s+'ひじ'])[:,:2]
            st.append(np.median(dot(unit(yt),unit(pt))))
    print(i,c['title'],len(p),round(tips.min()*1000),round((tips.min(1)>.035).mean()*100),stamp(st),flush=True)
