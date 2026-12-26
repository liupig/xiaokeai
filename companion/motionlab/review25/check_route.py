"""Only rerun IK when suppressing unreliable depth changes the routing of a pass."""
from bodice import *
from tracking import check
def changed(i):
    c=select(i)
    t,x,target,accepted,ok,report=check(i)
    if not report['depthRejected'] and i not in (1,9,15,10):return []
    q,p,_=decode_take(c)
    z,w=frames(q,p);changes=[]
    for s in sides:
        a,r=points(z,w,s);d=sample(a,r).min(1)
        diff=(envelope(a,r,{},s,c,w)!=envelope(a,r,{'unchecked':True},s,c,w))&(d<.013)
        changes.extend([[s,l,h] for l,h in state.windows(diff.astype(int))])
    return changes
if __name__=='__main__':
    for i in range(1,25):
        data=changed(i);print(i,data,flush=True)
