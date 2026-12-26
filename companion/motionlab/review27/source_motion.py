"""Camera-height-normalised references aligned to the 30 Hz local VMD."""
from studio import *
from common import *
from scipy.ndimage import uniform_filter1d as avg,gaussian_filter1d as g,maximum_filter1d as high,minimum_filter1d as low
from scipy.signal import find_peaks
C=select(22)
def observations():
    pose=np.fromfile(prior/'审片素材/轨迹/source022.bin',dtype='<i2').reshape(-1,65,3).astype(float)/[1e4,1e4,100.]
    assert len(pose)==C['frames']+1
    return pose
def ref():
    a=observations()
    h=a[:,[12,11],:2];k=a[:,[14,13],:2];f=a[:,[16,15],:2];t=(a[:,[20,17],:2]+a[:,[21,18],:2])/2
    b=a[:,[22,19],:2]
    torso=norm(h.mean(1)-a[:,[5,6],:2].mean(1))
    height=high(g(torso,4),51)
    scale0=g(np.clip(height,.06,.24),12)/.434
    keys=[h,k,f,t,b]
    D=np.stack(keys,2)
    quality=np.minimum.reduce([a[:,[12,11],2],a[:,[14,13],2],a[:,[16,15],2],a[:,[22,19],2],a[:,[20,17],2]])
    return D,quality,scale0
def prepare():
    q,p,info=decode_take(C);z,w=frames(q,p)
    data={}
    for k in ('足','ひざ','足首','つま先'):
        data[k]=np.stack([z[s+k] for s in sides],axis=1)
    data['soles']=np.stack([z[s+'足首'][:,None]+sole(w[s+'足首']) for s in sides],axis=1)
    data['clear']=clearance(z,w)
    data['fwd']=w['センター'].apply([0.,0.,1.])
    data['rot']=np.stack([w[s+'足首'].apply([0.,0.,1.]) for s in sides],1)
    data['bend']=np.array([np.degrees(q[s+'ひざ'].magnitude()) for s in sides]).T
    np.savez(DIR27/'data/motion.npz',**data)
def motion():return dict(np.load(DIR27/'data/motion.npz'))
def ranges(x,n=15):return high(x,n,axis=0)-low(x,n,axis=0)
def scan():
    raw,conf,size=ref();x=motion()
    u=g(raw,1.25,axis=0);h,k,f,t,b=u.transpose(2,0,1,3);center=(t+b)*.5
    stride=(x['soles'].mean(2))
    kneeDrift=ranges(k[:,:,0],18)/size[:,None]
    relative=ranges(k[:,:,0]-center[:,:,0],18)/size[:,None]
    kneez=ranges(k[:,:,0]-.5*(f[:,:,0]+h[:,:,0]),18)/size[:,None]
    footDrift=norm(ranges(center,18)*[1,1.45])/size[:,None]
    model=ranges(x['ひざ'][:,:,0]-stride[:,:,0],18)
    slide=norm(ranges(stride,18)[:,:,[0,2]])
    cand=(relative+.47*kneez-.8*footDrift)*np.minimum(1,conf/2.5)
    for host in [cand.min(1),cand.max(1)]:
        peaks=find_peaks(host,distance=36)[0];peaks=peaks[np.argsort(-host[peaks])[:28]]
        for i in sorted(peaks):
            print(f'{i/30:6.2f}',*((' '.join(f'{int(round(t*100)):3}' for t in a[i])) for a in [relative,footDrift,model,slide,x['clear']]),round(x['fwd'][i,2],1),flush=True)
        print('----')
if __name__=='__main__':prepare();scan()
