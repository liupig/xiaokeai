"""Independent playback check. Pin both the VMD digest and the actual PMX sample count."""
from measure_arm import *
from finish_arms import peaks,extract
from pathlib import Path
import time
def raw_channels(file):
    raw=file.read_bytes();keys=np.frombuffer(raw,offset=54,count=int.from_bytes(raw[50:54],'little'),dtype=state.bones.dt)
    selected=[(s+k).encode('cp932') for s in sides for k in ('腕','ひじ','手捩')]
    return raw[:50]+keys[~np.isin(keys['name'],selected)].tobytes()+raw[54+keys.nbytes:]
def verify(i):
    c=select(i);qa=DIR26/'qa';file=DIR26/f'clips/{i}.vmd'
    f=read(DIR26/f'renders/v{i}/facts.json');r=read(qa/f'{i}.json')
    assert f['hash']==r['hash']==sha(file)
    assert raw_channels(c['old'])==raw_channels(file),('Unexpected channel changed',i)
    planned=np.fromfile(DIR26/f'tracks/{i:03}.bin',dtype='<i2').reshape(-1,56)[:,:48]/1000
    actual=np.array(f['trace'])
    assert planned.shape==actual.shape==(r['frames']+1,48)
    dist=norm((planned-actual).reshape(-1,3))*1000
    assert np.isfinite(dist).all() and dist.max()<2.
    q,p,_=decode_take(c,True)
    angles=np.array(f['angles']).reshape(len(p),10,4)
    errors=[]
    for j,k in enumerate(f['job']['joints']):
        a=R.from_quat(angles[:,j]);errors.append(float(np.degrees((a.inv()*q[k]).magnitude().max())))
        q[k]=a
    assert max(errors)<.13,(i,errors)
    output=dict(hash=f['hash'],samples=len(actual),maxMm=round(float(dist.max()),4),angleError=round(max(errors),5),runtime=peaks(extract(q)))
    (qa/f'pmx{i}.json').write_text(json.dumps(output,indent=1),'utf8')
    print('PMX',i,output['maxMm'],output['angleError'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):verify(i)
