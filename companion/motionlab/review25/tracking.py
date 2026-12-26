"""Associate the measured 2D keypoints with one performer's torso and the independent depth track."""
from studio import *
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import median_filter
from functools import lru_cache
# Coordinates are in picture heights before any display reversal.
zones={
 1:(.10,.78,.07,.95),2:(1.08,1.74,.06,.97),6:(.04,.386,.37,.93),
 8:(.78,1.33,.10,.93),14:(.50,.95,.05,.91),18:(.045,.295,.10,.91),
 19:(.68,1.20,.06,.95),20:(.70,1.036,.23,.88),21:(.26,.49,.08,.85),
 23:(.018,.235,.45,.91),24:(.074,.301,.10,.87)
}
@lru_cache(2)
def check(i):
    c=select(i);v=c['track'];ix=c['take'];rate=30 if v==14 else 15
    folder=DIR25.parent/f'v{v}'
    if v!=14:folder=folder/str(ix)
    cfg={} if v==14 else json.loads((Path(__file__).resolve().parent.parent/f'review{v}/takes.json').read_bytes())[str(ix)]
    x=np.load(folder/'rt.npy').astype(float)
    y=np.load(folder/'mp.npy').astype(float)
    if v==14:
        x[:,:,:2]/=1080;y[:,:,:2]/=1080
    assert len(x)==len(y)
    t=np.arange(len(x))/rate+(6. if v==14 else 0)
    target=c['offset']+(np.r_[c['warp'][:c['frames']],c['warp'][-1]] if c.get('warp') else np.arange(c['frames']+1))/30
    center=x[:,[5,6,11,12],:2].mean(1)
    z=y[:,[11,12,23,24],:2].mean(1)
    a,b=center.T
    valid=(x[:,5:13,2].mean(1)>1.95)&np.isfinite(x).all((1,2))
    inrange=(t>=target[0]-.04)&(t<=target[-1]+.04)
    for l,r in cfg.get('bridge',[]):valid&=(t<l)|(t>r)
    for cut in cfg.get('cuts',[]):valid&=abs(t-cut)>.13
    if i==1:valid&=t<219.40 # the demonstration cuts to a static credit card
    if i==10:valid&=(t<65.36)|(t>66.21)
    if i==15:valid&=(t<82.02)|(t>82.82)
    lane=np.ones(len(x),bool)
    if i in zones:
        l,r,top,bottom=zones[i]
        lane=(a>l)&(a<r)&(b>top)&(b<bottom)
    if i==9:
        for l,r,k in [(48.7,81.9,.62),(114.63,129.63,.62),(171.63,191,1.16)]:
            lane&=(t<l)|(t>=r)|(abs(a-k)<.237)
    agreement=np.linalg.norm(z-center,axis=1)
    conflict=(agreement>.116)&np.isfinite(agreement)&valid&inrange
    # Ignore sharp one-frame jumps even if both sides of a hard cut have high confidence.
    jump=(np.linalg.norm(center-median_filter(center,size=(5,1)),axis=1)>.11)&valid&inrange
    other=valid&inrange&~lane
    accepted=valid&lane&~jump
    ok=accepted&np.isfinite(agreement)&(agreement<=.116)
    # Front and back are decided only by the same subject's depth, never by a neighbour's.
    active=inrange&valid
    def periods(mask):
        return [[round(float(t[l]),3),round(float(t[r-1]),3)] for l,r in state.windows(mask.astype(int))]
    report=dict(id=i,observed=int(active.sum()),mismatch=periods(other),jumps=periods(jump),disagree=periods(conflict),
        depthRejected=int((active&~ok).sum()),depthAccepted=int((inrange&ok).sum()),masked=int((inrange&~accepted).sum()),mirrorPreview=bool(c['reverse']))
    return t,x,target,accepted,ok,report
def export(i,screen):
    t,x,target,accepted,ok,report=check(i);x=x.copy()
    if i==4:
        swap=(t<9.33)&(x[:,5,0]>x[:,6,0]);src=np.arange(133)
        for a,b in [(5,6),(7,8),(9,10),(11,12),(13,14),(15,16),(17,20),(18,21),(19,22)]+[(j,j+21) for j in range(91,112)]:
            src[a],src[b]=b,a
        x[swap]=x[swap][:,src]
    x=x[:,list(range(23))+list(range(91,133))]
    ratio=screen['width']/screen['height']
    if select(i)['reverse']:x[:,:,0]=ratio-x[:,:,0]
    a=PchipInterpolator(t[accepted],x[accepted],axis=0)(np.clip(target,t[accepted][0],t[accepted][-1]))
    good=np.interp(target,t,accepted.astype(float))>.6
    a[~good,:,2]=0
    a[:,:,2][(a[:,:,0]<0)|(a[:,:,0]>ratio)|(a[:,:,1]<0)|(a[:,:,1]>1)]=0
    if select(i)['upper']:a[:,13:23,2]=0
    if i==23:
        # Front-facing reflection cannot see wrists clasped behind the waist.
        # Keep the observed shoulder / elbow path and suppress guessed fingers.
        behind=(target>=30.54)&(target<=32.57)
        a[behind,9:11,2]=0
        a[behind,23:,2]=0
    assert np.isfinite(a).all()
    np.clip(np.rint(a*[1e4,1e4,100]),-32767,32767).astype('<i2').tofile(DIR25/f'tracks/source{i:03}.bin')
    report['screen']=screen
    (DIR25/f'qa/source{i}.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
    return report
if __name__=='__main__':
    screen=json.loads((DIR25/'screen.json').read_bytes())
    for i in range(1,25):
        report=export(i,screen[str(i)]) if str(i) in screen else check(i)[-1]
        print(i,report['depthRejected'],report['mismatch'][:4],report['jumps'][:3],report['disagree'][:3],flush=True)
