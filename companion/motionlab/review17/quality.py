"""Compare exported motion in the PMX player with V16 and the recorded 2D landmarks."""
from bones import *
from scipy.signal import find_peaks
import sys
def reference(k):
    c=catalog[k-1]
    path=WD.parent/('v14' if k==7 else 'v15' if k<=6 else 'v16')
    raw=np.load((path if k==7 else path/str(k))/'rt.npy')
    t=np.arange(c['frames']+1)+round(c['offset']*30)
    t=(t-180) if k==7 else t*.5
    t=np.minimum(t,len(raw)-1)
    j=np.minimum(t.astype(int),len(raw)-2)
    assert j.min()>=0
    r=raw[j]+(raw[j+1]-raw[j])*(t-j)[:,None,None]
    wrist=r[:,[10,9],:2]-r[:,[6,5],:2]
    ankle=r[:,[16,15],:2]-r[:,11:13,:2].mean(1)[:,None]
    y=np.concatenate([wrist,ankle],axis=1)*[1,-1]
    return y
def rel(a):
    return np.concatenate([a[:,2:4,:2]-a[:,18:20,:2],a[:,4:6,:2]-a[:,0:1,:2]],axis=1)
def velocities(x):
    v=np.gradient(smooth(x,1.62),axis=0)
    scale=np.maximum(np.percentile(norm(v),85,axis=0),1e-7)
    return np.clip(v/scale[None,:,None],-2.3,2.3)
def timing(src,x):
    u,v=velocities(src),velocities(x)
    def best(i,j):
        a=u[i:j];r=[]
        for shift in range(-6,7):
            b=v[i+shift:j+shift]
            r.append(float((a*b).sum()/np.sqrt(max(1.e-15,(a*a).sum()*(b*b).sum()))))
        return int(np.argmax(r))-6,round(max(r),4)
    lag,corr=best(6,len(x)-6)
    windows=[(*best(i,i+90),i) for i in range(6,len(x)-95,45)]
    reliable=[abs(t) for t,c,i in windows if c>.48]
    weak=[dict(start=i,stop=i+90,corr=c) for t,c,i in windows if c<=.48]
    return dict(lag=lag,corr=corr,local90=round(float(np.percentile(reliable,90)),2) if reliable else None,
                regions=len(windows),uncertain=len(weak),weak=weak,
                worst=round((min(windows,key=lambda z:z[1])[2]+45)/30,2))
def p95(x):return round(float(np.percentile(x,95)),3)
def angular_audit(path):
    """Largest local inter-frame step, including curved half-interval rotations."""
    raw=path.read_bytes()
    a=np.frombuffer(raw,offset=54,count=int.from_bytes(raw[50:54],'little'),dtype=dt)
    valid=np.flatnonzero(a['name'][1:]==a['name'][:-1])+1
    q=unit(a['q'].astype(float))
    assert np.isfinite(q).all() and np.min(norm(q))>.9999
    angles=np.rad2deg(2*np.arccos(np.clip(np.abs(dot(q[valid-1],q[valid])),0,1)))
    f=.125+.375*(a['curve'][valid,7].astype(float)+a['curve'][valid,15])/127
    angles*=np.maximum(f,1-f)
    out={}
    for key in np.unique(a['name']):
        name=key.decode('cp932')
        kind='指尖' if '指' in name else '手腕' if '手' in name else '肩肘' if name[1:] in ('肩','ひじ','腕','腕捩') else '腿脚' if name[1:] in ('足','ひざ','足首') else '躯干'
        seq=np.flatnonzero(a['name'][valid]==key)
        if not len(seq):continue
        ix=seq[np.argmax(angles[seq])]
        if kind not in out or angles[ix]>out[kind]['degrees']:
            out[kind]=dict(degrees=round(float(angles[ix]),2),bone=name,frame=int(a['t'][valid[ix]])-int(f[ix]>=.5))
    return out
def energy(a):
    r=rel(a);v=norm(np.gradient(smooth(r,1.22),axis=0))
    return smooth(np.sum(v[:,:2],axis=1)+.94*np.sum(v[:,2:],axis=1),1.18)
def metrics(k):
    c=catalog[k-1];old=np.load(WD/f'base{k}.npy')
    data=json.loads((WD/'renders'/f'stage{k}'/'facts.json').read_bytes())
    new=np.array(data['trace']).reshape(-1,28,3)
    assert old.shape==new.shape==(c['frames']+1,28,3)
    assert np.isfinite(new).all() and data['hash']==hashlib.sha256((WD/'clips'/f'{k}.vmd').read_bytes()).hexdigest()
    src=reference(k)
    x=old[:,4:6]
    mask=(np.maximum(x[1:,:,1],x[:-1,:,1])<.123)&(norm(np.diff(x,axis=0))*30<.16)
    e=energy(old)
    pk=find_peaks(e,distance=9,prominence=.18*np.percentile(e,80))[0]
    pk=pk[(pk>=5)&(pk<len(e)-5)]
    newe=energy(new)
    offsets=np.argmax(newe[pk[:,None]+np.arange(-5,6)],axis=1)-5
    stats=[]
    for a in (old,new):
        kl=norm(a[:,24]-a[:,25]);wr=norm(a[:,2]-a[:,3])
        ft=norm(a[:,[4,10],None]-a[:,None,[5,11]]).min((1,2))
        head=norm(a[:,[2,3,6,7]]-a[:,1:2]).min(1)
        def jitter(indices):return p95(norm(np.diff(a[:,indices],n=2,axis=0))*1000)
        def reach(indices,base):return p95(norm(a[:,indices]-a[:,base])*1000)
        pin=norm(np.diff(a[:,4:6,::2],axis=0))[mask]*1000
        fingers=a[:,[12,13,14,15,16,17]]-a[:,[2,3,2,3,2,3]]
        stats.append(dict(wrist=jitter([2,3]),foot=jitter([4,5]),knee=jitter([24,25]),
          fingers=p95(norm(np.diff(fingers,n=2,axis=0))*1000),armRange=reach([2,3],[18,19]),
          stepRange=reach([4,5],[0,0]),drift=round(float(pin.mean()),4),drift95=p95(pin),
          gap=[round(float(z.min()*1000),1) for z in (wr,kl,ft,head)],
          at=[int(z.argmin()) for z in (wr,kl,ft,head)],timing=timing(src,rel(a))))
    return dict(id=k,title=c['title'],frames=c['frames'],hash=data['hash'],base=stats[0],polished=stats[1],
        supportN=int(mask.sum()),peaks=len(pk),within1=int((abs(offsets)<=1).sum()),
        within2=int((abs(offsets)<=2).sum()),peakP95=p95(abs(offsets)),relative=timing(rel(old),rel(new)),
        peakChecks=[dict(frame=int(f),shift=int(n)) for f,n in zip(pk,offsets) if abs(n)>2],
        angles=angular_audit(WD/'clips'/f'{k}.vmd'))
def run():
    report=[]
    for k in list(map(int,sys.argv[1:])) or range(1,16):
        if not (WD/'renders'/f'stage{k}'/'facts.json').exists():continue
        s=metrics(k); report.append(s)
        b,v=s['base'],s['polished']
        print(k,*[str(round(v[n]/b[n],2)) for n in ['wrist','foot','fingers','drift','armRange','stepRange']],
              v['gap'],'lag',v['timing']['lag'],v['timing']['corr'],v['timing']['local90'],s['relative']['lag'],s['within1'],s['peaks'])
    if len(report)==15:(WD/'quality.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':run()
