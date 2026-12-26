"""Rebuild only the independent 022 test cut and replay the exported PMX."""
from knees import *
from survey import survey
from audit import audit,names
import subprocess
def shoot():
    shots={}
    def snap(t,key,a=0,zoom=2.35):
        shots.setdefault(str(round(t*30)),{})[key]=[a,1.045,5.32,.019,0,'knees',0,zoom]
    for i,t in enumerate(np.arange(136.90,138.78,.10)):
        snap(t,'a'+str(i))
        if i%2==1:snap(t,'s'+str(i),1.01)
    for i,t in enumerate([19.6,22.8,24.5,59.5,66.5,74.4,86,102.93,105.8,117,129.26,130.53,139.4,140.13,140.7,141.13,144.38]):
        snap(t,'b'+str(i),0,2.28)
        snap(t,'d'+str(i),1.38)
    job=dict(id=22,sample=22,tag='v22',at=.003,lead=0,settle=20,shots=shots,lite=True,stop=C['frames'],audit=True,all=False,
        points=names+['右ひざ','左ひざ','右足','左足'],joints=[s+k for s in sides for k in ('足','ひざ','足首')])
    subprocess.run(['node',str(Path(__file__).with_name('capture.cjs'))],input=json.dumps([job]).encode(),check=True)
if __name__=='__main__':
    prepare()
    correct()
    survey()
    audit(22)
    shoot()
    from publish import publish
    publish()
