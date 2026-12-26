"""Read-only inputs from the two distinct review catalogs; one PMX coordinate system."""
import sys,json,hashlib,shutil,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review22'))
import common as state
sys.path.insert(0,str(HERE))
DIR27=HERE.parent/'out/v27'
state.RUN=DIR27
state.DEST=HERE.parents[1]/'artifacts/科目三膝步精修-27'
for name in ('clips','qa','tracks','renders','data','temp'):
    (DIR27/name).mkdir(parents=True,exist_ok=True)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def read(x):return json.loads(x.read_bytes())
catalog=[]
for version in (25,24):
    lib=state.DEST.parent/f'舞蹈避让精修-{version}'
    for entry in read(lib/'审片素材/片单.json'):
        i=len(catalog)+1
        c=state.items.setdefault(i,dict(entry,track=24,take=entry['id']))
        c.update(id=i,key=f'{i:03}',old=lib/entry['file'],hash=entry['hash'],reverse=entry.get('reverse',False),
                 version=version,local=entry['key'],lib=lib)
        assert c['frames']==entry['frames']
        catalog.append(entry)
assert len(catalog)==34
state.bones.catalog[:]=list(state.items.values())
def select(i):return state.items[i]
previous=state.observation
def observations(c):
    if c['version']==25:return previous(c)
    i=c['take']
    a=np.load(DIR27.parent/'v24'/str(i)/'tracked.npy').astype(float)
    assert len(a)==c['frames']+1
    cfg=json.loads((HERE.parent/'review24/takes.json').read_bytes())[str(i)]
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
prior=state.DEST.parent/'舞蹈转臂精修-26'
catalog=read(prior/'审片素材/片单.json')
for i,c in state.items.items():
    entry=catalog[i-1]
    c.update(old=prior/entry['file'],hash=entry['hash'],lib=prior)
import visual
visual.DIR=HERE
