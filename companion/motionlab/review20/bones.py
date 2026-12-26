"""Read and write the studio's lower-FK VMD files using the stage axes."""
from pathlib import Path
import numpy as np, json, hashlib
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
HERE=Path(__file__).resolve().parent
WD=HERE.parent/'out/v20'
BASE=WD/'raw'
LIB=HERE.parents[1]/'artifacts/极乐净土对齐-20'
def load_catalog():
    configs=json.loads((HERE/'sources.json').read_bytes())
    out=[]
    for k,c in configs.items():
        f=WD/k/'index.json'
        if not f.exists():out.append(c);continue
        info=json.loads(f.read_bytes())[0]
        out.append(dict(c,id=int(k),hash=info['sha256'],file=k+'.vmd',frames=info['frames'],offset=info['start']/30))
    return out
catalog=load_catalog()
points=["腰","頭","右手首","左手首","右足首","左足首","右中指２","左中指２","右ひじ","左ひじ","右足先EX","左足先EX","右人指先","左人指先","右親指先","左親指先","右小指先","左小指先","右腕","左腕","右人指１","左人指１","右小指１","左小指１","右ひざ","左ひざ","上半身2","首"]
dt=np.dtype([('name','S15'),('t','<u4'),('p','<3f'),('q','<4f'),('curve','u1',64)])
def smooth(v,s):return gaussian_filter1d(v,s,axis=0,mode='nearest')
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(1e-9,norm(x))[...,None]
def dot(x,y):return (x*y).sum(-1)
def ease(x):
    z=np.clip(x,0,1)
    return z*z*(3-2*z)
def aligned(r):
    q=r.as_quat()
    q[1:]*=np.cumprod(np.where(dot(q[:-1],q[1:])<0,-1,1))[:,None]
    return q
def rot(v):return R.from_quat(unit(v))
def mix(a,b,w):return a*R.from_rotvec((a.inv()*b).as_rotvec()*np.asarray(w)[...,None])
def decode(k,path=None):
    c=catalog[k-1]
    b=(path or BASE/c['file']).read_bytes()
    if path is None:assert hashlib.sha256(b).hexdigest()==c['hash']
    m=int.from_bytes(b[50:54],'little')
    a=np.frombuffer(b,offset=54,count=m,dtype=dt)
    keys,idx=np.unique(a['name'],return_inverse=True)
    idx=idx.reshape(-1)
    shaped=path is not None and (a['curve'][:,:4]!=a['curve'][:,4:8]).any()
    time=np.arange(c['frames']+1)
    q={}
    for i,key in enumerate(keys):
        name=key.decode('cp932')
        group=a[idx==i]
        t=group['t']
        assert t[0]==0 and t[-1]==time[-1] and np.all(np.diff(t.astype(int))>0)
        j=np.clip(np.searchsorted(t,time),1,len(t)-1)
        f=(time-t[j-1])/(t[j]-t[j-1])
        if shaped:
            # With symmetric time handles the sole intermediate frame is at u=.5.
            curve=group['curve'][j,:16].astype(float)
            frac=np.where((f==.5)[:,None],.125+.375*(curve[:,4:8]+curve[:,12:16])/127,f[:,None])
        else:frac=np.broadcast_to(f[:,None],(len(f),4))
        if name=='センター':
            p=group['p']*[1,1,-1]
            center=p[j-1]+frac[:,:3]*(p[j]-p[j-1])
        r=rot(group['q']*[-1,-1,1,1])
        q[name]=mix(r[j-1],r[j],frac[:,3])
    return q,center,(b[:50],b[54+m*dt.itemsize:],a['curve'][0])
def slopes(d):
    # Match angular speed across neighboring arcs, easing into a reversal.
    mag=norm(d); den=np.maximum(mag[1:]+mag[:-1],1e-8)
    cosine=dot(unit(d[1:]),unit(d[:-1]))
    joint=2*mag[1:]*mag[:-1]/den*np.sqrt(np.clip((1+cosine)*.5,0,1))
    joint*=ease((cosine+.96)/.94)
    speed=np.r_[mag[0],joint,mag[-1]]
    return np.clip(np.column_stack((speed[:-1],speed[1:]))/np.maximum(mag[:,None],1e-8),0,1.85)
def handles(a):
    # A 1-frame interval is held by three-stdlib. Keep even frame numbers.
    out=np.zeros((len(a),16),dtype=np.uint8)
    out[:,:8]=42;out[:,8:]=85
    r=rot(a['q'])
    for axis in range(4):
        diff=(r[:-1].inv()*r[1:]).as_rotvec() if axis==3 else np.diff(a['p'][:,axis:axis+1],axis=0)
        if np.max(abs(diff))<1e-8:continue
        s=slopes(diff)
        if axis==3:
            fast=ease((norm(diff)-.24)/.21)
            s+=fast[:,None]*(1-s)
        out[1:,4+axis]=np.rint(42*s[:,0])
        out[1:,12+axis]=np.rint(127-42*s[:,1])
    return np.concatenate([np.pad(out[:,j:],((0,0),(0,j))) for j in range(4)],axis=1)
def save(k,q,center,info,path=None):
    head,tail,curve=info
    out=[]
    for name,r in q.items():
        z=aligned(r)
        inds=np.arange(0,len(z),2) if name=='センター' or np.max(abs(z-z[0]))>1e-6 else np.array([0,len(z)-1])
        a=np.zeros(len(inds),dtype=dt)
        a['name']=name.encode('cp932')
        a['t']=inds
        a['q']=z[inds]*[-1,-1,1,1]
        if name=='センター':a['p']=center[inds]*[1,1,-1]
        assert np.isfinite(z).all() and np.isfinite(center).all()
        a['curve']=curve if name=='センター' or name[1:] in ('足','足首','ひざ') else handles(a)
        out.append(a)
    arr=np.concatenate(out)
    dest=path or WD/'clips'/f'{k}.vmd'
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(head+len(arr).to_bytes(4,'little')+arr.tobytes()+tail)
    return hashlib.sha256(dest.read_bytes()).hexdigest()

rig=json.loads((HERE/'skeleton.json').read_bytes())
offsets={n:np.array(a) for n,a in rig['offsets'].items()}
parents=rig['parents']
scale=.08
units=rig['units']
def fk(q,p,names=points):
    pos={};world={}
    def visit(n):
        if n in pos:return
        pa=parents[n]
        if not pa:
            world[n]=q[n]
            pos[n]=np.zeros_like(p)
            return
        visit(pa)
        pos[n]=pos[pa]+world[pa].apply(offsets[n]+(units*p if n=='センター' else 0))*scale
        rot=q.get(n[:-1] if n.endswith('D') else n)
        world[n]=world[pa] if rot is None else world[pa]*rot
    for n in names:visit(n)
    return pos,world
def trace(q,p):
    pos,_=fk(q,p)
    return np.stack([pos[n] for n in points],axis=1)
