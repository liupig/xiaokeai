"""Read the two shipped floor sits and their latest reviewed variants without changing them."""
from pathlib import Path
import json,sys,hashlib,subprocess,shutil
REPO=Path(__file__).resolve().parent
WORK=REPO.parent/'out/v28'
for k in ['clips','qa','tracks','renders']:(WORK/k).mkdir(exist_ok=True,parents=True)
ART=REPO.parents[1]/'artifacts/日常坐地精修-28'
PACK=REPO.parents[1]/'assets/motions/xiaokeai-original'
OLD=REPO.parent/'out/v9/build'
sys.path.insert(0,str(REPO.parent/'review20'))
from bones import R,norm,unit,dot,aligned,ease,mix,offsets,scale,units,parents,dt,np,fk
import bones
from scipy.interpolate import PchipInterpolator as Pchip
from scipy.ndimage import gaussian_filter1d as blur
def read(p):return json.loads(p.read_bytes())
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
catalog={c['key']:c for c in read(OLD/'index.json') if c['key'].lstrip('S') in ('124','264')}
installed={str(c['id']):c for c in read(PACK/'manifest.json')['motions'] if c.get('posture')=='floor'}
assert set(catalog)=={'124','264','S124','S264'} and set(installed)=={'124','264'}
keys=['124','264','S124','S264']
def original(key):
    c=catalog[key];p=OLD/c['file'];assert sha(p)==c['hash'];return p
def shipped(key):
    c=installed[key];p=PACK/c['file'];assert sha(p)==c['sha256'];return p
def sample(k,what='new'):
    return keys.index(k)+1+{'new':0,'review':4,'shipped':8}[what]
def clip(k,what='new'):return WORK/'clips'/f'{sample(k,what)}.vmd'
def readmotion(k,what='new'):
    path=original(k) if what=='review' else shipped(k) if what=='shipped' else clip(k)
    bones.catalog[0]=dict(frames=catalog[k]['frames'])
    return bones.decode(1,path)
sides='右左'
legs=[s+k for s in sides for k in ['足','ひざ','足首']]
landmarks=['腰','頭','上半身2','下半身']+[s+k for s in sides for k in ('足','ひざ','足首','つま先','腕','ひじ','手首','中指先','人指先','小指先')]
def positions(q,p):return fk(q,p,landmarks)
def shoot(which,allframes=False,queue=False,only=None,floor=True):
    jobs=[]
    for kind in which:
        for k in (keys[:2] if kind=='shipped' else keys):
            if only and k not in only:continue
            if kind=='review':shutil.copyfile(original(k),clip(k,kind))
            if kind=='shipped':shutil.copyfile(shipped(k),clip(k,kind))
            i=sample(k,kind);end=catalog[k]['frames']
            angles=[0,1.37,-.72,2.72]
            shots={}
            for f in [0,20,30,38,44,49,54,59,64,70,82,112,end//2,end-66,end-50,end-39,end-27,end-10]:
                shots[str(f)]={'a'+str(v)+'f'+str(f):[a,.81,4.42,.082,-.07,0,0,1] for v,a in enumerate(angles[:4 if f in (54,70,112,end//2) else 2])}
            jobs.append(dict(id=i,sample=i,tag='v'+str(i),at=.0001,lead=0,settle=8,shots=shots,lite=True,stop=end,floor=floor,
                             audit=False,all=allframes,points=landmarks,joints=legs,world=legs,stepSize=1,lens=[0,.86,4.17,.069,-.07],side=[1.26,.86,4.17,.069,-.07]))
    if queue:
        import time
        f=WORK/f'submit-{time.time_ns()}.json'
        dump(f.with_suffix('.tmp'),jobs);f.with_suffix('.tmp').rename(f);print(f.name);return
    subprocess.run(['node',str(REPO/'capture.cjs')],input=json.dumps(jobs).encode(),check=True)
if __name__=='__main__':shoot(sys.argv[1:])
