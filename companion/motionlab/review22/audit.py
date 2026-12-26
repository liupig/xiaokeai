"""All comparisons use the same decoded, time-aligned frames on each side."""
from common import *
from articulation import screen_hand
from scipy.ndimage import uniform_filter1d
from measure import pack
from functools import lru_cache
names=['右手首','左手首','右足首','左足首','右人指先','左人指先','右親指先','左親指先','右つま先','左つま先','右中指先','左中指先','右薬指先','左薬指先','右小指先','左小指先']
def track(tag,z,w):
    a=np.stack([z[k] for k in names],1)
    turns=np.column_stack([w[s+'手首'].as_quat() for s in sides])
    packed=np.column_stack([a.reshape(len(a),-1)*1000,turns*30000])
    assert np.isfinite(packed).all() and abs(packed).max()<32767
    np.rint(packed).astype('<i2').tofile(RUN/'tracks'/f'{tag}.bin')
def gap(z):
    x=np.stack([z['右'+d+'指先'] for d in digits],axis=1)
    y=np.stack([z['左'+d+'指先'] for d in digits],axis=1)
    return norm(x[:,:,None]-y[:,None]).min((1,2))
def support(z,w):
    return np.stack([z[s+'足首'][:,None]+sole(w[s+'足首']) for s in sides],1)
def soles(y):
    return norm(np.diff(y[:,:,:,::2],axis=0))
def hands(z):
    return np.stack([np.stack([z[s+d+'指先']-z[s+'手首'] for d in digits],1) for s in sides],1)
def frame_error(z,a):
    total=np.zeros((len(a),2,5));wt=total.copy()
    model=hands(z)
    for j in range(2):
        x,w=screen_hand(a,j)
        total[:,j]=norm(x[:,:,3]-model[:,j,:,:2])*100
        wt[:,j]=w
    return total,wt
def drift(err,w):return float(np.sum(err*w)/max(float(w.sum()),1e-9))
def score(z,w,q,stance,ref,obs,c):
    r={}
    shoe=clearance(z,w)
    r['minimum']=float(shoe.min()*1000)
    r['ground']=float(np.mean(np.maximum(0,-shoe.min(1)))*1000)
    r['under']=int((shoe.min(1)<-.002).sum())
    r['hover']=int((shoe.min(1)>.036).sum())
    r['plant']=float(soles(support(z,w))[stance].mean()*1000)
    r['curl']=float(100*(pack(q).mean(2)>45).mean())
    r['fingerRange']=float(np.mean(np.ptp(pack(q),axis=0)))
    r['handsMin']=float(gap(z).min()*1000)
    r['clip']=int(np.sum(gap(z)<.007))
    for label,bone in [('wrists','手首'),('ankles','足首'),('knees','ひざ')]:
        r[label]=float(norm(z['右'+bone]-z['左'+bone]).min()*1000)
    for label,bone in [('wrist','手首'),('elbow','ひじ'),('twist','手捩'),('ankle','足首'),('knee','ひざ'),('leg','足')]+[(key,key) for key in keys]:
        r[label+'Max']=float(max(turn_speed(q[s+bone]).max() for s in sides))
    r['fingersMax']=max(r[k+'Max'] for k in keys)
    if c['id']==1:
        a,v,h,_=ref
        r['finger']=float(norm(hands(z)-hands(a)).mean()*100)
        r['palm']=float(np.mean([np.degrees((h[s+'手首']*w[s+'手首'].inv()).magnitude()).mean() for s in sides]))
        r['toe']=float(norm((combine(z,'つま先')-z['腰'][:,None])-(combine(a,'つま先')-a['腰'][:,None])).mean()*100)
    elif obs is not None:
        e,wt=frame_error(z,obs)
        r['finger']=drift(e,wt)
        r['confidence']=float(np.mean(wt>.5)*100)
        r['samples']=float(wt.sum())
    return {k:round(v,5) if isinstance(v,float) else v for k,v in r.items()}
def preview(c,z,w,v,h,q):
    stretch=norm(hands(v)-hands(z)).mean(2)
    shape=pack(q)
    sig=shape[:,:,1:].mean(2)-shape[:,:,0]
    freq=norm(np.gradient(hands(v),axis=0)).mean(2)
    x=uniform_filter1d(stretch*500+np.maximum(sig,0)+.17*shape.mean(2)+freq*85,9,axis=0)
    best=np.unravel_index(x.argmax(),x.shape)
    focus=[]
    for j,s in enumerate(sides):
        pos=x[:,j]
        if j!=best[1]:pos[max(0,best[0]-70):best[0]+70]=0
        focus.append(int(pos.argmax()))
    flex=shape.mean(2)
    alt=np.unravel_index(uniform_filter1d(flex,7,axis=0).argmax(),flex.shape)
    slide=norm(np.gradient(combine(v,'足首'),axis=0))+.78*norm(combine(z,'つま先')-combine(v,'つま先'))
    fast=np.unravel_index(uniform_filter1d(slide,7,axis=0).argmax(),slide.shape)
    low=np.unravel_index(clearance(z,w).argmin(),(len(x),2))
    diff=norm(combine(z,'手首')-combine(v,'手首'))
    t=int(uniform_filter1d(norm(combine(v,'手首')-combine(v,'腕')).sum(1),7).argmax())
    out=[[t,'展臂','all','front'],[focus[0],'右手指形','right','front'],[focus[1],'左手指形','left','front'],
         [int(alt[0]),'收指','right' if not alt[1] else 'left','side'],
         [int(fast[0]),'脚步变化','feet','front'],[int(low[0]),'落地检查','feet','side']]
    return out
def audit(i):
    c=items[i];a=observation(c)
    q,p,_=decode_take(c);z,w=frames(q,p)
    u,r,_=decode_take(c,True);v,h=frames(u,r)
    assert len(r)==len(p)==c['frames']+1 and set(u)==set(q)
    for k in ('頭','上半身','首','センター'):
        assert max((u[k]*q[k].inv()).magnitude())<.001
    ref=load('default') if i==1 else None
    surf=support(z,w);stance=(np.maximum(surf[:-1,:,:,1],surf[1:,:,:,1])<.028)&(soles(surf)<.011)
    for tag,pos,wr in [(c['key'],v,h),('old'+c['key'],z,w)]:track(tag,pos,wr)
    if ref:track('library',ref[0],ref[2])
    before=score(z,w,q,stance,ref,a,c);after=score(v,h,u,stance,ref,a,c)
    cues=preview(c,z,w,v,h,u)
    digest=hashlib.sha256((RUN/'clips'/f'{i}.vmd').read_bytes()).hexdigest()
    result=dict(title=c['title'],id=i,hash=digest,old=c['hash'],before=before,after=after,cues=cues,
        beforeTag=c['batch'],frames=c['frames'],torsoMax=float(norm(v['腰']-z['腰']).max()),support=int(stance.sum()))
    (RUN/'qa'/f'{i}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(i,c['title'],stamp([before.get('finger',0),after.get('finger',0),before['plant'],after['plant'],after['minimum'],after['wristMax'],after['fingersMax'],after['ankleMax'],after['kneeMax']]),flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=2) as pool:
        for i in pool.map(audit,list(map(int,sys.argv[1:])) or list(items)):pass
