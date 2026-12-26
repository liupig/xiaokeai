from build_all import export_motion,items
from finish import finish
import traceback,sys
def process(i):
    try:
        export_motion(i)
        finish(i,fresh=True)
    except Exception:
        print('error',i,traceback.format_exc(),flush=True)
        return i
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        issues=[i for i in pool.map(process,list(map(int,sys.argv[1:])) or list(items)) if i]
    if issues:raise SystemExit('failed: '+str(issues))
