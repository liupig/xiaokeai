"""Recheck exported keys, cuff/hand clearance and cumulative spin at actual playback times."""
from measure_arm import *
from escape import escape
from audit import gap
import traceback
from scipy.ndimage import gaussian_filter1d as gf
def extract(q):
    out={}
    for s in sides:
        for key,val in limb(q,s).items():out.setdefault(key,[]).append(val)
    return {k:np.stack(v,1) for k,v in out.items()}
def peaks(d):
    return {k:round(float(np.max(np.abs(d[k]))),3) for k in ['roll','step','hum','a12','a24','a45','a75','p18','p30','palm','pair','forearm','rev']}
def window_cost(d):
    return np.maximum.reduce([abs(d['roll'])/125.,d['a24']/160,d['a45']/210,d['a75']/265,d['p18']/190,d['p30']/235,d['palm']/29,d['step']/15.,d['pair']/208])
def bounded_arc(inc,widths):
    # Minimum local correction to the signed integral. Use smooth endpoint
    # offsets instead of changing the time or the sign of a quaternion.
    angle=np.cumsum(inc);out=np.zeros(len(angle))
    for _ in range(7):
        x=angle+out
        delta=np.zeros_like(x)
        for span,cap in widths:
            top=maximum_filter1d(x,2*span+1,mode='nearest')
            low=minimum_filter1d(x,2*span+1,mode='nearest')
            delta+=np.minimum(0.,cap-(x-low))+np.maximum(0.,top-x-cap)
        if np.max(abs(delta))<1:break
        out+=np.clip(gf(delta,2.6)*.52,-7.,7.)
    return out
def damp(q,s,force=False):
    d=limb(q,s);u,v=along(s);sign=1 if s=='左' else -1
    armcaps=(149,175,248) if force else (154,200,251)
    handcaps=(174,208) if force else (179,218)
    if any(d[k].max()>cap for k,cap in zip(('a24','a45','a75'),armcaps)):
        corr=bounded_arc(d['hum'],[(24,136.),(45,160.),(75,226.)] if force else [(24,145.),(45,187.),(75,234.)])
        corr=np.clip(corr,np.maximum(-20,-115-d['roll']),np.minimum(20,115-d['roll']))
        q[s+'腕']=q[s+'腕']*R.from_rotvec(np.deg2rad(corr*sign)[:,None]*u)
    d=limb(q,s)
    if max(d['p18'])>handcaps[0] or max(d['p30'])>handcaps[1] or max(d['pair'])>205:
        corr=bounded_arc(d['hand'],[(18,154.),(30,185.)] if force else [(18,166.),(30,199.)])
        corr+=.38*bounded_arc(d['hum']+d['pro'],[(22,182.)])
        corr=np.clip(corr,np.maximum(-26,-76-d['twist']),np.minimum(26,76-d['twist']))
        q[s+'手捩']=q[s+'手捩']*R.from_rotvec(np.deg2rad(corr*sign)[:,None]*v)
    for it in range(8):
        d=limb(q,s)
        excess=np.maximum.reduce([d['step']/14.,d['palm']/27.5,abs(d['pro'])/11.7,np.r_[0,turn_speed(q[s+'ひじ'])]/13.7])
        if excess.max()<1.02:break
        ratio=gf(maximum_filter1d(ease((excess-.94)/.29),9),1.7)
        for bone in ('腕','ひじ','手捩'):
            r=q[s+bone];q[s+bone]=mix(r,rot(gf(aligned(r),1.84,axis=0)),ratio)
def result(i,strict=False):
    c=select(i);path=DIR26/f'clips/{i}.vmd';src=DIR26/f'temp/{i}.vmd'
    assert sha(src)==(DIR26/f'temp/{i}.done').read_text() and sha(c['old'])==c['hash']
    q,p,info=decode(i,src);original=src.read_bytes()
    old=dict(np.load(DIR26/f'data/before{i}.npz'))
    touched=sha(src)!=c['hash']
    if touched:
        for _ in range(2 if strict else 1):
            for s in sides:damp(q,s,strict)
    active=[s+k for s in sides for k in ('腕','ひじ','手捩')]
    best=None
    for it in range(8):
        if touched:
            separate(q,p)
            save(i,q,p,info,path);path.write_bytes(channel_merge(original,path.read_bytes(),active))
        else:path.write_bytes(original)
        q,p,_=decode(i,path)
        data=extract(q);met=peaks(data)
        space=measure(q,p);g=gap(frames(q,p)[0])
        violations=stats(space)['contactFrames'];cross=int((g<.007).sum())
        cost=violations+500*cross+12*max(0,met['step']-15.5)+max(0,met['a24']-165)
        if best is None or cost<best[0]:best=(cost,path.read_bytes(),space,g,met,data)
        if cost<.001:break
        for side,s in enumerate(sides):
            if met['step']>15.5 or met['a24']>165:damp(q,s,strict)
            if space[:,side,0].min()<0:escape(q,p,s,side,it)
    _,raw,space,g,met,data=best;path.write_bytes(raw)
    if not strict and (met['a45']>=179 or met['p18']>=179 or met['p30']>=218):
        return result(i,True)
    np.savez(DIR26/f'data/after{i}.npz',**data)
    q,p,_=decode(i,path)
    # Find windows of genuine axial spin and the largest physically necessary path change.
    a,b,_=decode_take(c)
    first,z=frames(a,b);last,w=frames(q,p)
    delta=np.column_stack([norm(first[s+'手首']-last[s+'手首']) for s in sides])
    before=window_cost(old);after=window_cost(data)
    diff=np.maximum.reduce([np.degrees((a[s+k].inv()*q[s+k]).magnitude()) for s in sides for k in ('腕','ひじ','手捩')])
    shots=[]
    for key,label in [('a24','上臂转向'),('p18','掌心翻转'),('roll','肘尖朝向'),('delta','手臂路线'),('a45','连续旋转'),('step','快速衔接')]:
        score=(delta if key=='delta' else np.abs(old[key])).copy()
        for l,_,_ in shots:score[max(0,l-30):l+31]=-1.
        k,j=np.unravel_index(score.argmax(),score.shape)
        if key=='a24' and old[key].max()<145 and old['p18'].max()>156:k,j=np.unravel_index(old['p18'].argmax(),old['p18'].shape);label='掌心翻转'
        shots.append([int(min(k,len(p)-2)),label,sides[j]])
    row=dict(id=i,sha=sha(path),base=c['hash'],before=peaks(old),after=met,clearance=stats(space),fingerGapMm=round(1000*float(g.min()),2),
        touched=bool(touched),changedFrames=int((diff>.35).sum()),wristMm=np.round(np.percentile(delta,[50,95,99,100])*1000,2).tolist(),
        shots=shots,problemsBefore=int((before>1).any(1).sum()),problemsAfter=int((after>1).any(1).sum()))
    (DIR26/f'qa/arm{i}.json').write_text(json.dumps(row,ensure_ascii=False,indent=1),'utf8')
    print('DONE',i,stats(space)['contactFrames'],row['fingerGapMm'],row['problemsAfter'],met,flush=True)
    audit(i)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        try:result(i)
        except Exception:traceback.print_exc()
