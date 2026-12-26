"""Batch recipe. Only outputs under out/v22 and the V22 artifact directory are writable."""
from common import *
from articulation import shape_hands,screen_hand
from footwork import lower_body,floor_pass,align_axis
from time import perf_counter

def arm_path(q,p,c,a):
    if c['id']==1 or a is None:return
    z,w=fk(q,p)
    for j,s in enumerate(sides):
        arm=s+'腕';elbow=s+'ひじ';wrist=s+'手首'
        actual=z[wrist]-z[arm]
        length=norm(offsets[elbow])+norm(offsets[wrist])
        top=a[:,6-j,:2];bend=a[:,8-j,:2];hand=a[:,10-j,:2]
        fore=hand-bend;up=bend-top
        # Estimate scale independently from the finger fit. Retain depth and
        # prioritize the traced lateral/vertical path in a reliable view.
        scale1=norm(offsets[elbow])*scale/max(.2,np.percentile(norm(up),89))
        scale2=norm(offsets[wrist])*scale/max(.2,np.percentile(norm(fore),89))
        goal=fore*scale2+up*scale1
        conf=ease((a[:,[6-j,8-j,10-j],2].min(1)-1.9)/1.95)
        conf*=ease((.265-norm(actual[:,:2]-goal))/.16)
        conf*=ease((.33-norm((z[elbow]-z[arm])[:,:2]-up*scale1))/.17)
        shift=bounded(goal-actual[:,:2],.078)*(.60*conf[:,None])
        correction=plan(shift,1.,6.,2.4)
        target=actual.copy();target[:,:2]+=correction
        # Solve the swing on a sphere so the elbow hinge stays intact.
        omega=align_axis(actual,target,.165)*ease((norm(actual)-.08)/.17)[:,None]
        q[arm]=R.from_rotvec(w[parents[arm]].inv().apply(plan(omega,1.,2.6,.96)))*q[arm]

def export_motion(i):
    t=perf_counter();c=items[i]
    q,p,info=decode_take(c);a=observation(c)
    arm_path(q,p,c,a)
    shape_hands(q,p,c,a)
    if i==1:
        # Already paired to a complete 3-D reference. Correct free-foot
        # orientation while leaving the previously approved contacts intact.
        _,_,lib,_=load('default')
        z,w=frames(q,p)
        for j,s in enumerate(sides):
            bone=s+'足首'
            free=ease((clearance(z,w)[:,j]-.012)/.046)
            desired=bounded((w[bone].inv()*lib[bone]).as_rotvec(),.36)
            q[bone]=q[bone]*R.from_rotvec(plan(desired*.43*free[:,None],1.,2.2,.91))
    elif c['batch']==13:
        z,w=frames(q,p)
        gap=clearance(z,w)
        for j,s in enumerate(sides):
            key=s+'足首'
            free=ease((gap[:,j]-.004)/.065)
            rise=np.gradient(z[key][:,1])
            # Preserve the designed step, match the plantar roll to lift-off.
            pitch=.135*free*np.tanh(52*rise)
            yaw=.045*free*np.tanh(50*np.gradient(z[key][:,0]))
            q[key]=q[key]*R.from_rotvec(plan(np.column_stack([pitch,yaw,0*yaw]),1.,2.1,.7))
        p[:,1]+=.0096/(scale*units)
    else:lower_body(q,p,c,a)
    from anchors import anchor_adjust
    anchor_adjust(q,p,c)
    path=RUN/'clips'/f'{i}.vmd'
    # Re-evaluate actual interpolated frames after compression, including the
    # odd frames between keys. Widen the lift to neighboring keys as needed.
    for trial in range(7):
        digest=save(i,q,p,info,path)
        if c['batch']==13:
            # Carry forward the original sparse keys for the unedited upper
            # body. Resampling these keys can change the loop's timing.
            def read(data):return np.frombuffer(data,offset=54,count=int.from_bytes(data[50:54],'little'),dtype=dt)
            raw=path.read_bytes()
            prev=read(c['old'].read_bytes());current=read(raw)
            keep=np.array([k.encode('cp932') for k in ['頭','上半身','上半身2','下半身','首','全ての親']])
            merged=np.concatenate([current[~np.isin(current['name'],keep)],prev[np.isin(prev['name'],keep)]])
            path.write_bytes(raw[:50]+len(merged).to_bytes(4,'little')+merged.tobytes()+raw[54+current.nbytes:])
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
        check,center,_=decode_take(c,True)
        z,w=fk(check,center,['右足首','左足首'])
        y=clearance(z,w).min(1)
        if y.min()>=.00015:break
        p[:,1]+=maximum_filter1d(floor_pass(.00072-y),3)/(scale*units)
    assert np.isfinite(y).all() and y.min()>=-.0001,(i,y.min())
    print(i,c['title'],'min mm',round(y.min()*1000,2),'sec',round(perf_counter()-t,1),digest[:8],flush=True)
    return i
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    ids=list(map(int,sys.argv[1:])) or list(items)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for result in pool.map(export_motion,ids):pass
