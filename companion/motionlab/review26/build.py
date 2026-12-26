"""Solve locally, keep the old VMD channels byte-for-byte where no edit is needed."""
from fit_arm import *
import time,traceback
def fit(i):
    t=time.time()
    c=select(i)
    q,p,info=decode_take(c);z,w=frames(q,p)
    changed=[]
    for s in sides:changed.extend(optimize(q,p,z,w,s,True))
    path=DIR26/f'temp/{i}.vmd'
    raw=c['old'].read_bytes()
    if changed:
        separate(q,p)
        changed=list(set(changed+[s+'腕' for s in sides]))
        save(i,q,p,info,path)
        path.write_bytes(channel_merge(raw,path.read_bytes(),changed))
    else:path.write_bytes(raw)
    u,r,_=decode(i,path)
    v,h=frames(u,r)
    print('fit',i,round(time.time()-t,2),stats(measure(u,r)),round(1000*gap(v).min(),1),np.round(np.percentile(np.stack([norm(v[s+'手首']-z[s+'手首']) for s in sides]),[95,99,100]),4),flush=True)
    for s in sides:print(i,s,limits(limb(u,s)),flush=True)
    (DIR26/f'temp/{i}.done').write_text(sha(path),'utf8')
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        try:fit(i)
        except Exception:traceback.print_exc()
