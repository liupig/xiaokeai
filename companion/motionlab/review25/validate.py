"""Final local correction and real PMX playback, in memory-bounded batches."""
from settle import *
import time,subprocess
def main():
    todo=set(range(1,28))
    done=set()
    since=time.time()
    while todo:
        ids=[]
        for i in sorted(todo):
            f=DIR25/f'qa/{i}.json'
            if not f.exists():continue
            check=json.loads(f.read_bytes())
            if check['hash']!=sha(DIR25/f'clips/{i}.vmd'):continue
            report=DIR25/f'qa/space{i}.json'
            if json.loads(report.read_bytes())['after']['contactFrames'] and i not in done:
                finish(i);done.add(i)
            if json.loads(report.read_bytes())['after']['contactFrames']:
                print('REVIEW',i,flush=True);todo.remove(i);continue
            facts=DIR25/f'renders/v{i}/facts.json'
            if facts.exists() and (DIR25/f'inspect{i}.jpg').exists() and json.loads(facts.read_bytes())['hash']==sha(DIR25/f'clips/{i}.vmd'):
                todo.remove(i);continue
            ids.append(i)
        if len(ids)>=4 or (ids and (len(todo)==len(ids) or time.time()-since>110)):
            batch=ids[:6];print('render',batch,flush=True)
            subprocess.run([sys.executable,'-u','-X','utf8',str(Path(__file__).with_name('inspect_pmx.py')),*map(str,batch)],check=True)
            since=time.time()
        elif todo:time.sleep(5)
if __name__=='__main__':main()
