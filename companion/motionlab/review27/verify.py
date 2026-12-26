"""Independent playback check. Pin both the VMD digest and the actual PMX sample count."""
from knees import *
from pathlib import Path
import time
def raw_channels(file):
    raw=file.read_bytes();keys=np.frombuffer(raw,offset=54,count=int.from_bytes(raw[50:54],'little'),dtype=state.bones.dt)
    selected=[(s+k).encode('cp932') for s in sides for k in ('足','ひざ','足首')]+['センター'.encode('cp932')]
    return raw[:50]+keys[~np.isin(keys['name'],selected)].tobytes()+raw[54+keys.nbytes:]
def verify(i):
    c=select(i);qa=DIR27/'qa';file=DIR27/f'clips/{i}.vmd'
    f=read(DIR27/f'renders/v{i}/facts.json');r=read(qa/f'{i}.json')
    assert f['hash']==r['hash']==sha(file)
    assert raw_channels(c['old'])==raw_channels(file),('Unexpected channel changed',i)
    planned=np.fromfile(DIR27/f'tracks/{i:03}.bin',dtype='<i2').reshape(-1,56)[:,:48]/1000
    q,p,_=decode_take(c,True)
    z,w=frames(q,p)
    planned=np.concatenate([planned]+[z[s+k] for k in ('ひざ','足') for s in sides],axis=1)
    actual=np.array(f['trace'])
    assert planned.shape==actual.shape==(r['frames']+1,60)
    dist=norm((planned-actual).reshape(-1,3))*1000
    assert np.isfinite(dist).all() and dist.max()<2.
    angles=np.array(f['angles']).reshape(len(p),6,4)
    errors=[]
    for j,k in enumerate(f['job']['joints']):
        a=R.from_quat(angles[:,j]);errors.append(float(np.degrees((a.inv()*q[k]).magnitude().max())))
        q[k]=a
    assert max(errors)<.13,(i,errors)
    oldq,oldp,_=decode_take(c)
    untouched=~np.load(DIR27/'data/active.npy')
    assert np.allclose(oldp[:,::2],p[:,::2]) and np.max((oldq['センター'].inv()*q['センター']).magnitude())<1e-6
    base,_=frames(oldq,oldp)
    fixed=float(max(norm(z[k][untouched]-base[k][untouched]).max() for k in z))
    assert fixed<.0001 and r['after']['minimum']>=0 and r['after']['under']==0
    changes=[]
    locked={}
    # Independently measure horizontal excursion in the actual player's
    # ankle and toe tracks. There are four 3D points per frame.
    endpoints=actual.reshape(len(actual),-1,3)[:,[2,3,8,9],::2]
    for section,h in zip(read(qa/'stance.json'),holds,strict=True):
        t=np.arange(len(actual))/30
        ids=(t>=h.start)&(t<=h.end)
        assert section['name']==h.title and section['after']['footSpan']<=section['before']['footSpan']+.1
        assert section['after']['minGap']>12
        if not any(h.pitch):
            error=float(norm(np.ptp(endpoints[ids],axis=0)).max()*1000)
            assert error<.12,(h.title,error)
            locked[h.title]=round(error,4)
        if h.mode=='pulse':
            span=np.ptp(actual[ids,51]-actual[ids,48])*100
            assert abs(span-section['after']['kneeGap'])<.1 and span>28
            # The smaller gap is the inward beat. Confirm three distinct
            # outside beats in the actual runtime, at the intended frames.
            gaps=actual[:,51]-actual[:,48]
            for tt in beats[2:8,0]:
                a=round(tt*30)
                assert (gaps[a]>.53 if tt in beats[2:8:2,0] else gaps[a]<.32)
        changes.append(section['name'])
    output=dict(hash=f['hash'],samples=len(actual),maxMm=round(float(dist.max()),4),angleError=round(max(errors),5),minShoeMm=r['after']['minimum'],outsideMaxMm=round(fixed*1000,5),ankleToeSpanMm=locked,changes=changes)
    (qa/f'pmx{i}.json').write_text(json.dumps(output,indent=1),'utf8')
    print('PMX',i,output['maxMm'],output['angleError'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):verify(i)
