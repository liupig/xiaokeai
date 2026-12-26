"""V29 is isolated from the installed pack and the V28 gallery."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
V28=HERE.parent/'review28'
sys.path.insert(0,str(V28))
import studio28 as st
prior=st.ART
st.WORK=HERE.parent/'out/v29'
st.ART=prior.parent/'日常坐姿精修-29'
for d in ('clips','tracks','qa','renders'):(st.WORK/d).mkdir(exist_ok=True,parents=True)
st.REPO=st.WORK
if not (st.WORK/'rig.json').is_file():
    st.shutil.copyfile(HERE.parent/'out/v28/rig.json',st.WORK/'rig.json')
from studio28 import *
from floor28 import basis,ik,curve,progress,floor,hulls,move,changedArms
sys.path.insert(0,str(HERE))
def stage():
    code=(V28/'capture.cjs').read_text('utf-8').replace("'../out/v28'","'.'").replace("path.resolve(__dirname,'../..')","path.resolve(__dirname,'../../..')")
    (WORK/'capture.cjs').write_text(code,'utf8')
def submit(names,full=False,check=False,queue=True):
    tasks=[]
    for k in names:
        i=sample(k);end=catalog[k]['frames'];shots={}
        for t in [0,20,28,34,40,44,48,52,56,60,64,70,76,82,92,108,112,end//2,end-67,end-52,end-39,end-27,end-15]:
            for v,a in enumerate([0,1.34,-.69,2.72] if t in (44,60,82,112,end//2) else [0,1.34]):
                shots.setdefault(str(t),{})[f'a{v}f{t}']=[a,.87,4.15,.11,-.07,0,0,1]
        tasks.append(dict(id=i,sample=i,tag='v'+str(i),at=.0001,lead=0,settle=10,shots=shots,lite=True,stop=end,floor=check,
            audit=False,all=full,points=landmarks,joints=legs,world=legs,stepSize=1,lens=[0,.893,4.15,.113,-.06],side=[1.18,.893,4.15,.113,-.06]))
    if queue:
        import time
        p=WORK/f'submit-{time.time_ns()}.json';dump(p.with_suffix('.tmp'),tasks);p.with_suffix('.tmp').rename(p);print(p.name)
    else:
        stage()
        subprocess.run(['node',str(WORK/'capture.cjs')],input=json.dumps(tasks).encode(),check=True)
if __name__=='__main__':stage()
