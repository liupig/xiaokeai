"""Recheck pending or superseded playback results after the local arm corrections."""
from verify import *
from inspect_pmx import run
def pending():
    repeat=[];ready=[];missing=[]
    for i in range(1,35):
        f=DIR26/f'renders/v{i}/facts.json';r=DIR26/f'qa/pmx{i}.json'
        doc=DIR26/f'qa/{i}.json'
        if not f.exists() or not doc.exists():
            missing.append(i);continue
        try:
            h=read(doc)['hash']
            if h!=sha(DIR26/f'clips/{i}.vmd'):missing.append(i);continue
            if r.exists() and h==read(r)['hash']:continue
            if read(f)['hash']==h:ready.append(i)
            else:repeat.append(i)
        except (ValueError,KeyError,PermissionError):missing.append(i)
    return repeat,ready,missing
if __name__=='__main__':
    for attempt in range(120):
        redo,ready,missing=pending()
        print('stale',redo,'ready',ready,'waiting',missing,flush=True)
        for i in ready:verify(i)
        if redo:run(redo)
        elif not missing and not ready:break
        elif not ready:time.sleep(6)
