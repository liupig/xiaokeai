"""Compare every source wrist and ankle against the locally rendered solo dance."""
import numpy as np,json,sys
from pathlib import Path
from scipy.ndimage import gaussian_filter1d,median_filter
from scipy.interpolate import PchipInterpolator
wd=Path(__file__).resolve().parent.parent/'out/v20'
def baseline():
    return np.asarray(json.loads((wd/'renders/default/facts.json').read_bytes())['trace']).reshape(-1,28,3)
def normalize(x):
    x=x.copy()
    x-=np.median(x,axis=0)
    x/=np.maximum(np.percentile(abs(x),80,axis=0),np.max(abs(x))*.02)
    return gaussian_filter1d(np.clip(x,-2,2),1.45,axis=0)
def descriptor(r):
    good=r[:,5:13,2].mean(1)>1.95
    xy=r[:,[10,9,8,7,16,15],:2].copy()-r[:,11:13,:2].mean(1)[:,None,:]
    xy[:, :,1]*=-1
    xy[~good]=0
    return normalize(xy)
def fromtrace(z):
    return normalize(z[:,[2,3,8,9,4,5],:2]-z[:,0:1,:2])
def compare(k):
    z=baseline()
    a=fromtrace(z[::2])
    b=descriptor(np.load(wd/str(k)/'rt.npy'))
    for mirror in [False,True]:
        y=b[:,[1,0,3,2,5,4]]*[-1,1] if mirror else b
        def lag(t,window,d):
            i=np.arange(t,t+window)
            i=i[(i+d>=0)&(i+d<len(y))&(i<len(a))]
            return np.mean(abs(a[i,:4]-y[i+d,:4]))*.80+np.mean(abs(a[i,4:]-y[i+d,4:]))*.2
        d=min(range(-150,231),key=lambda d:lag(60,len(a)-170,d))
        print(k,mirror,'global lag',d/15,'error',round(lag(60,len(a)-170,d),3))
        pairs=[]
        for t in range(0,211,10):
            u=min(range(d-16,d+17),key=lambda v:lag(t*15,120,v))
            pairs.append((t,round(u/15,2),round(lag(t*15,120,u),2)))
        print(pairs)
if __name__=='__main__':
    for arg in sys.argv[1:]:compare(int(arg))
def matching(a,b,span=11):
    """Least-cost monotone match on pose and motion, bounded local time stretch.
    a,b at 30 fps and a common coarse offset. Do not align across different bars.
    """
    from scipy.ndimage import uniform_filter1d
    n=len(a)
    dist=[]
    for shift in range(-span,span+1):
        t=np.clip(np.arange(n)+shift,0,n-1)
        e=np.minimum(abs(a-b[t]),1.5)
        d=.80*e[:,:4].mean((1,2))+.20*e[:,4:].mean((1,2))
        dist.append(uniform_filter1d(d,13)+.00091*shift**2)
    cost=np.stack(dist,axis=1)
    grid=np.arange(0,n,6)
    # No jumps and no backward steps. One frame correction per six frames.
    prev=np.zeros_like(cost[grid],dtype=int)
    score=cost[0].copy();sz=score.size
    jj=np.arange(sz)
    for i,key in enumerate(grid[1:],1):
        options=np.stack([np.r_[np.inf,score[:-1]]+.009,score,np.r_[score[1:],np.inf]+.009],axis=1)
        prev[i]=np.argmin(options,axis=1)-1
        score=cost[key]+options.min(1)
    idx=int(np.argmin(score));d=[]
    for i in range(len(grid)-1,-1,-1):
        d.append(idx-span)
        idx+=prev[i,idx]
    shift=gaussian_filter1d(np.interp(np.arange(n),grid,d[::-1]),5.)
    shift*=np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/18)
    tt=np.arange(n)+shift
    assert np.min(np.diff(tt))>.64
    return tt
def camera_angle(z):
    v=z[:,19]-z[:,18]
    return gaussian_filter1d(np.unwrap(np.arctan2(-v[:,2],v[:,0])),1.55)
