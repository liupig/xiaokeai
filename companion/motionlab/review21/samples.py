"""Full-resolution PMX samples. The video and music tracks are never used."""
import sys
from pathlib import Path
sys.path.insert(1,str(Path(__file__).resolve().parent.parent/'review20'))
from bones import *
HERE=Path(__file__).resolve().parent
WORK=HERE.parent/'out/v21'
OUT=HERE.parents[1]/'artifacts/极乐净土关节精修-21'
sides="右左"
digits="親人中薬小"
keys=[d+'指'+j for d in digits for j in ('０１２' if d=='親' else '１２３')]
def load(name):
    file=WORK/'renders'/name/'facts.json'
    cache=file.with_suffix('.npz')
    if not cache.exists() or file.stat().st_mtime>cache.stat().st_mtime:
        d=json.loads(file.read_bytes())
        job=d['job']
        np.savez(cache,sha=d['hash'],pts=job['points'],local=job['joints'],global_=job['world'],
                 p=np.array(d['trace']).reshape(-1,len(job['points']),3),q=np.array(d['angles']).reshape(-1,len(job['joints']),4),
                 w=np.array(d['worlds']).reshape(-1,len(job['world']),4))
    with np.load(cache) as z:
        p=dict(zip(z['pts'],z['p'].swapaxes(0,1)))
        q={s:R.from_quat(v) for s,v in zip(z['local'],z['q'].swapaxes(0,1))}
        w={s:R.from_quat(v) for s,v in zip(z['global_'],z['w'].swapaxes(0,1))}
        return p,q,w,str(z['sha'])
def shorthand(p,q):
    return np.column_stack([q[p+k].as_rotvec() for k in keys])
def combine(p,name):
    return np.stack([p[s+name] for s in sides],axis=1)
def hand_local(p,w,s):
    return np.stack([w[s+'手首'].inv().apply(p[s+d+'指先']-p[s+'手首']) for d in digits],axis=1)
def band(x):
    return np.round(np.percentile(x,[5,50,95]),2)
def turn_speed(r):return np.degrees((r[1:]*r[:-1].inv()).magnitude())
