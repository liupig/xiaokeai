"""Build the seven V24 takes with the same PMX rig and V22 contact solver.
The V22 inventory is read-only. Derivatives live under out/v24.
"""
import sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review22'))
import common as state
import polish as pl
import numpy as np
DIR24=HERE.parent/'out/v24'
state.RUN=DIR24
state.DEST=HERE.parents[1]/'artifacts/舞蹈避让精修-24'
for d in ('polished','clips','qa','tracks','renders','raw'):
    (DIR24/d).mkdir(parents=True,exist_ok=True)
state.items={}
state.bones.catalog[:]=[{} for _ in range(34)]
source=json.loads((HERE/'sources.json').read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def select(i):
    src=source[str(i)]
    j=27+i
    meta=json.loads((DIR24/str(i)/'index.json').read_bytes())[0]
    path=DIR24/'polished'/f'{i}.vmd'
    c=dict(id=j,key=f'{j:03}',old=path,hash=sha(path) if path.exists() else '',
        frames=meta['frames'],offset=meta['start']/30,upper=False,batch=24,track=24,take=i,
        title=src['title'],source='https://www.bilibili.com/video/'+src['bv']+'/',group='热门舞蹈翻跳')
    state.items[j]=state.bones.catalog[j-1]=c
    return c

# Respect identity transitions and camera cuts already bridged by the solver.
def observations(c):
    i=c['take']
    a=np.load(DIR24/str(i)/'tracked.npy').astype(float)
    assert len(a)==c['frames']+1
    cfg=json.loads((HERE/'takes.json').read_bytes())[str(i)]
    t=c['offset']+np.arange(len(a))/30
    for l,r in cfg.get('bridge',[]):a[:,:,2]*=state.ease((abs(t-(l+r)/2)-(r-l)/2)/.15)[:,None]
    for cut in cfg.get('cuts',[]):a[:,:,2]*=state.ease((abs(t-cut)-.06)/.18)[:,None]
    a[:,:,1]*=-1
    span=state.norm(a[:,5:7,:2].mean(1)-a[:,11:13,:2].mean(1))
    size=np.percentile(span,76)
    a[:,:,:2]/=size
    a[:,:,:2]=state.smooth(state.median_filter(a[:,:,:2],size=(3,1,1)),.72)
    return a
state.observation=observations
from build_all import export_motion
from finish import finish
import visual
visual.DIR=HERE
profiles=[(.99,1.,.93,.95),(.94,.99,.88,.94),(.98,.97,.86,.93),
          (.82,.98,.81,.97),(.96,1.,.92,.95),(.93,.98,.87,.94),(1.,.98,.92,.94)]
def first(i):
    j=27+i
    c=state.items[j]
    raw=DIR24/'raw'/f'{i}.vmd'
    assert sha(raw)==json.loads((DIR24/str(i)/'index.json').read_bytes())[0]['sha256']
    q,p,info=state.decode(j,raw)
    old,world=state.fk(q,p)
    q['センター']=pl.soften(q['センター'],1.33,.64)
    p=pl.flow(p,1.42,.5)
    profile=profiles[i-1]
    pl.body(j,q,p,old,world,profile)
    p=pl.legs(j,q,p,old,world,profile[3])
    pl.limit(q)
    pl.clearance(j,q,p,old)
    pl.limit(q)
    pl.resolve(q,p)
    state.protect(q,p)
    for _ in range(2):pl.resolve(q,p,True)
    c['hash']=state.save(j,q,p,info,c['old'])
    assert c['hash']==sha(c['old'])
    print(i,c['title'],'base',c['hash'][:10],flush=True)
if __name__=='__main__':
    act=sys.argv[1]
    ids=list(map(int,sys.argv[2:])) or list(range(1,8))
    for i in ids:select(i)
    if act=='render':visual.run([27+i for i in ids])
    elif act=='build':
        for i in ids:
            first(i)
            export_motion(i+27)
            finish(i+27,fresh=True)
            import shutil
            (DIR24/'pass1').mkdir(exist_ok=True)
            shutil.copyfile(DIR24/'clips'/f'{i+27}.vmd',DIR24/'pass1'/f'{i+27}.vmd')
    else:raise ValueError(act)
