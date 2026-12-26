from samples import *
from feet import sole
def stat(x):
    return [round(float(x.mean()),3),round(float(np.percentile(x,95)),3),round(float(np.max(x)),3)]
def pack(q):
    return np.stack([np.degrees(np.column_stack([q[s+k+'指２'].magnitude() for k in "人中薬小"])) for s in sides],axis=1)
def support(p,w):
    return np.stack([p[s+'足首'][:,None]+sole(w[s+'足首']) for s in sides],axis=1)
def inspect_triplet(teacher,motion):
    a,u,h,_=teacher;b,v,w,_=motion
    rel=lambda p,name:combine(p,name)-p['腰'][:,None]
    size=lambda p:np.stack([hand_local(p[0],p[2],s) for s in sides],axis=1)
    result={}
    for name,label in [('wrist','手首'),('elbow','ひじ'),('knee','ひざ'),('ankle','足首'),('toe','つま先'),('finger','人指先')]:
        result[name]=stat(norm(rel(a,label)-rel(b,label))*100)
        result[name+'Speed']=stat(norm(np.diff(rel(b,label),axis=0))*30)
    result['shape']=stat(norm(size(teacher)-size(motion))*100)
    result['curl']=stat(abs(pack(u)-pack(v)))
    for key,joint in [('palm','手首'),('shoe','足首')]:
        result[key]=stat(np.concatenate([np.degrees((h[s+joint]*w[s+joint].inv()).magnitude()) for s in sides]))
        result[key+'Speed']=stat(np.concatenate([turn_speed(w[s+joint]) for s in sides]))
        result[key+'LocalSpeed']=stat(np.concatenate([turn_speed(v[s+joint]) for s in sides]))
    result['tipArc']=round(norm(np.diff(combine(b,'つま先')-combine(b,'足首'),axis=0)).sum()/2,2)
    result['handArc']=round(norm(np.diff(rel(b,'手首'),axis=0)).sum()/2,2)
    result['ankleArc']=round(norm(np.diff(rel(b,'足首'),axis=0)).sum()/2,2)
    result['gap']=band(100*norm(combine(b,'人指先')-combine(b,'小指先'))).tolist()
    result['gripPct']=round(100*(pack(v).mean(2)>48).mean(),2)
    result['indexPip']=band(pack(v)[:,:,0]).tolist()
    result['ankleHeight']=band(combine(b,'足首')[:,:,1]*100).tolist()
    # Inspect the speed over exactly the same support intervals for all three takes.
    pa=support(a,h);pb=support(b,w)
    speed=norm(np.diff(pa[:,:,:,::2],axis=0))
    stance=(np.maximum(pa[1:,:,:,1],pa[:-1,:,:,1])<.027)&(speed<.004)
    result['anchored']=stat(1000*norm(np.diff(pb[:,:,:,::2],axis=0))[stance])
    result['soleY']=round(100*pb[:,:,:,1].min(),3)
    result['slip']=stat(1000*norm(np.diff(pb[:,:,:,::2],axis=0))[stance&(pb[:-1,:,:,1]<.029)])
    for n,k in [('fingers','人指先'),('wrists','手首'),('knees','ひざ'),('ankles','足首'),('toes','つま先')]:
        ds=norm(b['右'+k]-b['左'+k])
        result[n+'Min']=[round(ds.min()*100,2),round(ds.argmin()/30,2)]
    return result
def summary(names):
    base=load('default')
    return {x:inspect_triplet(base,base if x=='default' else load(x)) for x in names}
if __name__=='__main__':
    result=summary(sys.argv[1:] or ['default','v20','v21'])
    for k in result['default']:print(k,*[r[k] for r in result.values()])
