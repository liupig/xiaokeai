"""Fit the tracked performance against the reference PMX's timing and reach.
Use the positions measured at runtime, never the default VMD's keyframe data.
"""
from polish import *
from contact import protect
from align import baseline,fromtrace,matching
from scipy.interpolate import CubicSpline

def foot_room(pos,w):
    # Test a short capsule chain over each shoe, including the toe box.
    # Choose a continuous escape direction for the whole crossing interval.
    for _ in range(2):
        paths=[]
        for side in '右左':
            q=w[side+'足首']
            paths.append(np.stack([pos[side+'足首']+q.apply([0.,h,d]) for h,d in ((-.045,-.025),(-.080,.044),(-.092,.12))],1))
        diff=(paths[1][:,:,None]-paths[0][:,None,:]).reshape(-1,9,3)
        distance=norm(diff);margin=distance.min(1)
        for lo,hi in np.nonzero(np.diff(np.r_[0,margin<.113,0]))[0].reshape(-1,2):
            if margin[lo:hi].min()>.102:continue
            mid=lo+margin[lo:hi].argmin()
            rays=diff[mid]
            delta=unit(rays[norm(rays).argmin()])
            test=np.linspace(0,2*np.pi,36,endpoint=False)
            dirs=np.stack([np.cos(test),np.zeros_like(test),np.sin(test)],axis=1)
            a=max(0,lo-6);b=min(len(margin),hi+6)
            env=ease((np.arange(a,b)-lo+6)/6)*ease((hi+5-np.arange(a,b))/6)
            best=(-1,None)
            step=min(.092,.118-margin[lo:hi].min())
            for d in dirs:
                trial=norm(diff[a:b]+d[None,None,:]*step*env[:,None,None])
                score=min(.104,trial.min())+.002*np.dot(d,delta)-.006*abs(np.dot(w["右足首"][mid].apply([0.,0.,1.]),d))
                if score>best[0]:best=score,d
            if best[0]<=margin[lo:hi].min():continue
            move=best[1][None,:]*env[:,None]*step*.52
            pos['左足首'][a:b]+=move
            pos['右足首'][a:b]-=move

def steer_knees(q,p):
    for _ in range(4):
        pos,w=fk(q,p)
        gap=pos['左ひざ']-pos['右ひざ']
        amount=np.maximum(.093-norm(gap),0)
        for i,s in enumerate('右左'):
            axis=unit(pos[s+'足首']-pos[s+'足'])
            tangent=np.cross(axis,pos[s+'ひざ']-pos[s+'足'])
            d=dot(tangent,unit(gap))*(2*i-1)
            twist=np.clip(amount*d/(.0019+2*d*d),-.16,.16)
            theta=smooth(twist,1.35)
            q[s+'足']=R.from_rotvec(w['センター'].inv().apply(axis)*theta[:,None])*q[s+'足']
            q[s+'足首']=(w['センター']*q[s+'足']*q[s+'ひざ']).inv()*w[s+'足首']

    # Keep a single bend direction throughout a crossover. Search paired
    # hip twists within a small cone. Pin both shoe transforms exactly.
    for _ in range(2):
        pos,w=fk(q,p)
        d=norm(pos['左ひざ']-pos['右ひざ'])
        for lo,hi in np.nonzero(np.diff(np.r_[0,d<.102,0]))[0].reshape(-1,2):
            if d[lo:hi].min()>=.086:continue
            start=max(0,lo-6);end=min(len(d),hi+6)
            idx=slice(start,end)
            t=np.arange(start,end)
            env=ease((t-start)/6)*ease((end-1-t)/6)
            moves=np.arange(-.33,.331,.055)
            variants=[]
            for side in '右左':
                base=pos[side+'足'][idx]
                axis=unit(pos[side+'足首'][idx]-base)
                ray=pos[side+'ひざ'][idx]-base
                variants.append(np.stack([base+R.from_rotvec(axis*(env*x)[:,None]).apply(ray) for x in moves]))
            margin=norm(variants[0][:,None]-variants[1][None,:]).min(2)
            quality=np.minimum(.096,margin)-.025*(moves[:,None]**2+moves[None,:]**2)
            pick=np.unravel_index(quality.argmax(),quality.shape)
            for i,s in enumerate('右左'):
                axis=unit(pos[s+'足首'][idx]-pos[s+'足'][idx])
                twist=R.from_rotvec(w['センター'][idx].inv().apply(axis)*(env*moves[pick[i]])[:,None])
                q[s+'足'][idx]=twist*q[s+'足'][idx]
                q[s+'足首'][idx]=(w['センター'][idx]*q[s+'足'][idx]*q[s+'ひざ'][idx]).inv()*w[s+'足首'][idx]

def align_pose(q,p,ref):
    n=len(p)
    before=trace(q,p)
    clock=matching(fromtrace(ref),fromtrace(before))
    np.save(WD/'4'/'clock.npy',clock)
    # Resample in the local bone frames. Continuous quaternion signs prevent
    # spins on the short arc where the hand crosses the face.
    grid=np.arange(n)
    p=CubicSpline(grid,p)(clock)
    q={k:rot(CubicSpline(grid,aligned(r))(clock)) for k,r in q.items()}
    src=trace(q,p)
    a=src[:,0].copy();b=ref[:,0]
    # Preserve individual accents. Follow the long stage traverse and adapt
    # both legs to the resulting support frame rather than sliding the rig.
    correction=smooth(b-a,2.65)*[.68,.71,.79]+smooth(b-a,14)*[.09,0,.21]
    p+=correction/(scale*units)
    pos,w=fk(q,p)
    for j,s in enumerate('右左'):
        name=s+'足首'
        # Estimate the active foot at each phase. Use a stronger vertical
        # constraint for the butterfly step and a lighter one in double support.
        target=pos[name].copy()
        support=ease((.17-ref[:,4+j,1])/.06)
        lifted=ease((ref[:,4+j,1]-.135)/.08)
        planted=ease((.009-norm(np.gradient(ref[:,4+j],axis=0)))/.0075)*support
        amount=.60+.32*planted+.13*lifted
        target[:,[0,2]]+=smooth((ref[:,4+j]-target)[:,[0,2]],1.25)*amount[:,None]
        target[:,1]=src[:,4+j,1]+smooth((ref[:,4+j,1]-src[:,4+j,1])*(.86+.09*lifted),1.15)
        # Bring the shoe toward the measured toe line, keeping yaw and
        # dorsiflexion inside the range of the local ankle.
        v=pos[s+'足先EX']-pos[name]
        u=ref[:,10+j]-ref[:,4+j]
        axis=np.cross(unit(v),unit(u))
        tw=bounded(smooth(axis,2.4),.69)*(.45+.36*lifted[:,None])
        w[name]=R.from_rotvec(tw)*w[name]
        heel=w[name].apply([0.,-.125,-.024])[:,1]
        toe=w[name].apply([0.,-.125,.148])[:,1]
        target[:,1]=np.maximum(target[:,1],-np.minimum(toe,heel)-.008)
        pos[name]=target
    foot_room(pos,w)
    p=legs(4,q,p,pos,w,.96)
    # A single hinge controls elbow extension. Fit its projected span
    # before steering the complete arm. Keep the measured arm planes.
    for j,s in enumerate('右左'):
        name=s+'ひじ'
        pos,w=fk(q,p)
        shoulder=pos[s+'腕']
        wrist=pos[s+'手首']
        elbow=pos[name]
        desired=shoulder+(ref[:,2+j]-ref[:,18+j])
        goal=wrist+.79*smooth(desired-wrist,1.04)
        la=norm(shoulder-elbow);lb=norm(elbow-wrist)
        old=q[name].as_rotvec()
        flex=np.arccos(np.clip((norm(goal-shoulder)**2-la**2-lb**2)/(2*la*lb),-.86,.998))
        ang=np.clip(norm(old)+.86*smooth(np.clip(flex-norm(old),-1.16,1.12),1.35),.05,2.5)
        q[name]=R.from_rotvec(unit(old)*ang[:,None])
        pos,w=fk(q,p)
        cur=pos[s+'手首']-shoulder; dest=goal-shoulder
        ax=np.cross(unit(cur),unit(dest))
        swing=unit(ax)*np.arctan2(norm(ax),dot(unit(cur),unit(dest)))[:,None]
        delta=bounded(smooth(swing,1.44),1.15)
        parent=w[parents[s+'腕']]
        q[s+'腕']=R.from_rotvec(parent.inv().apply(delta))*q[s+'腕']
        # Twist only around the shoulder-wrist axis to improve elbow
        # silhouette, without moving the hand away from the target.
        pos,w=fk(q,p)
        axis=unit(pos[s+'手首']-shoulder)
        el=pos[name]-shoulder
        change=np.cross(axis,el)
        wanted=ref[:,8+j]-ref[:,18+j]
        angle=dot(change,wanted-el)/np.maximum(.009,dot(change,change))
        rv=axis*smooth(np.clip(angle,-.76,.76),2.2)[:,None]*.60
        q[s+'腕']=R.from_rotvec(parent.inv().apply(rv))*q[s+'腕']
        # The palm is a separate chain with its own lead and release.
        pos,w=fk(q,p)
        cur=unit(pos[s+'中指２']-pos[s+'手首'])
        goal=unit(ref[:,6+j]-ref[:,2+j])
        rv=bounded(smooth(np.cross(cur,goal),2.0),.74)*.62
        q[s+'手首']=R.from_rotvec(w[parents[s+'手首']].inv().apply(rv))*q[s+'手首']
    limit(q)
    resolve(q,p)
    steer_knees(q,p)
    protect(q,p)
    resolve(q,p,True)
    limit(q)
    # Prevent the motion detector from bringing back the end card.
    t=np.arange(n)
    for pad,hold in [(0,32),(6440,n)]:
        i=hold if pad==0 else pad
        w=ease((i-t)/16) if pad==0 else ease((t-i)/20)
        p+=(p[i]-p)*w[:,None]
        for name,r in q.items():q[name]=mix(r,r[i],w)
    return q,p

def report(z,b):
    def center(x):return x-x[:,0:1]
    err=norm(center(z)-center(b))
    result={}
    for key,pair in [('wrist',[2,3]),('ankle',[4,5]),('elbow',[8,9]),('knee',[24,25]),('fingertip',[12,13])]:
        result[key]=round(100*np.mean(err[:,pair]),2)
    result['root']=round(100*norm(z[:,0]-b[:,0]).mean(),2)
    result['lift']=round(np.percentile(z[:,4:6,1],95)*100,2)
    result['handsApart']=round(np.min(norm(z[:,2]-z[:,3]))*100,2)
    result['feetApart']=round(np.min(norm(z[:,4]-z[:,5]))*100,2)
    return result
if __name__=='__main__':
    b=baseline()
    q,p,info=decode(4,WD/'clips/4.vmd')
    print('before',report(trace(q,p),b),flush=True)
    q,p=align_pose(q,p,b)
    save(4,q,p,info,WD/'clips/9.vmd')
    q,p,_=decode(4,WD/'clips/9.vmd')
    print('after',report(trace(q,p),b),flush=True)
