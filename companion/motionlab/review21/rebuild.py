"""Rebuild from the V20 take and read-only default library. Run with --film for the 6 close-ups."""
from samples import *
import subprocess,shutil
from film import sections,assemble
from style import train_style,write_style
from build import perform
from pack import export

def capture(jobs):
    subprocess.run(['node',str(HERE/'capture.cjs')],input=json.dumps(jobs).encode(),check=True)

def specification(sample,cut=None):
    job=dict(id=1,tag='v'+str(sample) if sample else 'default',sample=sample,shots={},at=.003,
             lead=0,settle=20,stop=6542,audit=True,all=False,lite=True)
    if cut is None:
        job.update(json.loads((HERE/'channels.json').read_bytes()))
    else:
        start,length,angle,bone,zoom,_=sections[cut]
        job.update(tag=f'cut{cut}_{sample or 0}',at=start+.003,lead=min(start,15),stop=length,
                   all=True,audit=False,lens=[angle,1.045,5.38,.019,0,bone,0,zoom])
    return job

def rebuild(film):
    previous=OUT.parent/'极乐净土对齐-20/舞蹈VMD/01·极乐净土.vmd'
    (WORK/'clips').mkdir(parents=True,exist_ok=True)
    shutil.copyfile(previous,WORK/'clips/20.vmd')
    capture([specification(i) for i in (None,20)])
    write_style(train_style(*load('default')[:3]))
    perform(23)
    capture([specification(23)])
    if film:
        capture([specification(i,j) for j in range(len(sections)) for i in (None,20,23)])
        assemble()
    export()
if __name__=='__main__':rebuild('--film' in sys.argv)
