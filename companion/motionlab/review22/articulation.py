"""Image-guided PMX hand fitting. No reference time series is repeated across dances."""
from common import *
from functools import lru_cache

@lru_cache(maxsize=1)
def prototypes():
    # Learn flexion curves of each phalanx independently, preserving thumb opposition
    # and lateral spread. No source times are retained.
    _,q,_,_=load('default')
    result={}
    for side in sides:
        raw=shorthand(side,q).reshape(-1,5,3,3)
        ang=np.mean(norm(raw[:,1:]),axis=(1,2))
        score=np.column_stack([ang,norm(raw[:,1:,1])])
        lo=np.stack([np.mean(raw[score[:,j]<.12,j],axis=0) for j in range(5)])
        hi=np.stack([np.median(raw[score[:,j]>1.16,j],axis=0) for j in range(5)])
        hi[1:,2]*=.83
        # Keep the last joint behind the middle one when curling.
        result[side]=lo,hi
    return result

def screen_hand(a,j):
    k=112-21*j
    raw=a[:,k:k+21]
    # Scale with the performer, not the current hand length. A foreshortened
    # palm must remain short when the index points towards the viewer.
    wrist=raw[:,0,:2]
    fingers=raw[:,1:,:2].reshape(-1,5,4,2)-wrist[:,None,None]
    palm=norm(fingers[:,1:,0]).mean(1)
    arm=norm(a[:,10-j,:2]-a[:,8-j,:2])
    mul=np.clip(.069/max(.07,np.percentile(palm,88)),.25,.53)
    check=norm(wrist-a[:,10-j,:2])
    good=ease((raw[:,1:,2].reshape(-1,5,4).mean(2)-1.92)/2.0)
    good*=ease((raw[:,0,2]-1.9)/1.7)[:,None]*ease((.20-check)/.137)[:,None]
    good*=ease((.41-palm)/.15)[:,None]*ease((palm-.013)/.042)[:,None]
    good*=ease((1.14-arm)/.34)[:,None]
    # Large scale jumps, cuts or a detector on the other hand carry little weight.
    rel=norm(wrist-a[:,9+j,:2])
    good*=.38+.62*ease((rel-.045)/.17)[:,None]
    good*=ease((.20-norm(np.gradient(fingers[:,:,3],axis=0)))/.12)
    return fingers*mul,smooth(good,1.04)

def finger_goals(a,j,old,side):
    x,weight=screen_hand(a,j)
    length=norm(np.diff(x,axis=2)).sum(2)
    reach=norm(x[:,:,3]-x[:,:,0])
    ratio=reach/np.maximum(.006,length)
    root=norm(x[:,:,0]);end=norm(x[:,:,3])
    # Distal folds, reversed tips and relative separation distinguish a fist
    # from foreshortening. A straight finger is an independent observation.
    axial=dot(x[:,:,3]-x[:,:,0],unit(x[:,:,0]))
    fold=ease((.952-ratio)/.35)
    back=ease((.009-axial)/.042)*ease((root-.021)/.036)
    short=ease((.88-end/(root+.004))/.62)
    close=np.maximum(fold,.85*back+.15*short)
    trust=ease((length-.008)/.025)
    close=close*(.55+.45*trust)
    grip=np.median(close[:,1:],axis=1)
    together=ease((grip-.10)/.45)
    straight=ease((ratio-.86)/.14)*ease((axial-.016)/.022)
    close[:,1:]=np.maximum(close[:,1:],together[:,None]*.84*(1-straight[:,1:]))
    close[:,0]=.68*grip+.32*ease((.084-end[:,0])/.054)
    desired=close*.82+np.array([.067,.036,.051,.074,.093])
    hint=np.clip(norm(old[:,:,1])/1.44,.02,.88)
    hint[:,0]=.14+.55*hint[:,1:].mean(1)
    # Preserve deliberate split fingers and broad holds in the authored take.
    prior=.69*hint+.31*np.array([.16,.12,.15,.2,.24])
    if side not in sides:raise ValueError(side)
    g=np.clip(weight*1.12,0,1)
    target=prior+(desired-prior)*g
    return x,weight,plan(target,.44+.65*g.mean(1),3.,.95)

def reach_model(side,n):
    links=np.array([[offsets[side+d+'指'+h] for h in ('０１２先' if d=='親' else '１２３先')] for d in digits])*scale
    return np.broadcast_to(links,(n,5,4,3))
def wrist_state(q,side):
    bind=R.from_euler('z',-54.5 if side=='右' else 54.5,degrees=True)
    e=(bind.inv()*q[side+'手捩']*q[side+'手首']*bind).as_euler('YXZ')
    return bind,e
def rig_points(angles,links,origin,bind,open_,delta,curls):
    n=len(curls)
    loc=R.from_euler('YXZ',angles)
    wrist=origin*loc*bind.inv()
    # Analytic columns of the rotation Jacobian, evaluated in world space.
    axes=np.stack([origin.apply([0.,1.,0.]),(origin*R.from_euler('y',angles[:,0])).apply([1.,0.,0.]),
                   (origin*loc).apply([0.,0.,1.])],axis=1)
    joints=open_[None,:,:,:]+delta[None,:,:,:]*curls[:,:,None,None]
    rm=R.from_rotvec(joints.reshape(-1,3)).as_matrix().reshape(n,5,3,3,3)
    mat=wrist.as_matrix()[:,None]
    now=(mat@links[:,:,0,:,None])[...,0]
    pts=[now]
    jac=[np.zeros_like(now)]
    axis=0
    for h in range(3):
        axis=axis+(mat@delta[None,:,h,:,None])[...,0]
        mat=mat@rm[:,:,h]
        ray=(mat@links[:,:,h+1,:,None])[...,0]
        pts.append(pts[-1]+ray)
        jac.append(jac[-1]+np.cross(axis,ray))
    pts=np.stack(pts,2)
    jac=np.stack(jac,2)
    return pts,jac,axes

def fit_video(q,w,c,a,j):
    side=sides[j]
    old=shorthand(side,q).reshape(-1,5,3,3)
    xy,conf,target=finger_goals(a,j,old,side)
    n=len(a);links=reach_model(side,n)
    op,cl=prototypes()[side];delta=cl-op
    bind,original=wrist_state(q,side)
    origin=w[side+'ひじ']*bind
    limits=read_style()[side]['wrist_limits']*[1.27,1.03,1.02]
    limits=np.maximum(limits,np.abs(original))
    # A per-shot guess anchors disambiguation in profile and in low confidence frames.
    seed=original.copy()
    x=seed.copy()
    z=target.copy()
    wi=np.array([.32,.87,1.,.98,.81])[None,:,None]*np.array([1.55,1.1,.79,.89])
    chain=np.eye(5)[None,:,None,None,:]
    acc=np.zeros(n)
    for iteration in range(6):
        pts,jac,axes=rig_points(x,links,origin,bind,op,delta,z)
        residual=xy-pts[...,:2]
        weight=wi*conf[:,:,None]/np.sqrt(1+(norm(residual)/.034)**2)
        wt=np.sqrt(weight)[...,None]/.045
        wrists=np.cross(axes[:,None,None,:,:],pts[:,:,:,None,:])[...,:2].swapaxes(-1,-2)
        mat=np.concatenate((wrists,jac[...,:2,None]*chain),axis=-1)
        mat=(mat*wt[...,None]).reshape(n,-1,8)
        error=(residual*wt).reshape(n,-1,1)
        prior=np.array([.55,1.28,1.1,1.9,1.2,1.2,1.26,1.29])
        lhs=mat.swapaxes(1,2)@mat+np.diag(prior+.35)
        rhs=(mat.swapaxes(1,2)@error)[...,0]+np.column_stack([seed-x,target-z])*prior
        step=np.linalg.solve(lhs,rhs[...,None])[...,0]
        x+=.75*bounded(step[:,:3],.265)
        z+=.71*np.clip(step[:,3:],-.21,.21)
        x=seed+bounded(x-seed,.96)
        x=np.clip(x,-limits,limits)
        x=plan(x,.64+conf.mean(1),3.6,1.14)
        z=plan(np.clip(z,0,1.),.5+conf.mean(1),2.4,.82)
    # The ring and little fingers move together, without suppressing intentional
    # open index/peace/thumb shapes. Offset less than a frame at a rapid accent.
    z[:,3]+=.15*(z[:,2]+z[:,4]-2*z[:,3])
    z[:,4]+=.17*(z[:,3]-z[:,4])
    z=np.clip(z,.0,1.)
    vals=op[None]+delta[None]*z[:,:,None,None]
    preserve=.10+.55*(1-conf)
    if c['id'] in (3,15,16):
        preserve=np.maximum(preserve,.28)
        if c['id']==16:
            t=np.arange(n)/30
            preserve=np.maximum(preserve,(ease((t-46.9)/.48)*ease((50.85-t)/.5))[:,None])
    vals+=preserve[:,:,None,None]*(old-vals)
    # Soft transitions when the tracker first sees a hidden fingertip.
    vals=plan(vals,1.,2.,.8)
    for d,digit in enumerate(digits):
        for h,st in enumerate('０１２' if d==0 else '１２３'):
            r=vals[:,d,h]
            lag=(.1*d+.08*h)
            r=r+lag*(np.vstack([r[:1],r[:-1]])-r)
            q[side+digit+'指'+st]=R.from_rotvec(r)
    q[side+'手捩']=bind*R.from_euler('y',x[:,0])*bind.inv()
    q[side+'手首']=bind*R.from_euler('XZ',x[:,1:])*bind.inv()

def refine_authored(q,p,c):
    for j,s in enumerate(sides):
        orig=shorthand(s,q).reshape(-1,5,3,3)
        op,cl=prototypes()[s]
        z=norm(orig[:,:,1])/1.48
        z[:,0]=.08+.73*z[:,1:].mean(1)
        gain=ease((z-.045)/.3)
        z=np.clip(z*(1.1+.22*gain)+.018,0,.96)
        shape=op[None]+(cl-op)[None]*z[:,:,None,None]
        new=orig+.39*(shape-orig)
        for d,digit in enumerate(digits):
            for h,st in enumerate('０１２' if d==0 else '１２３'):
                r=new[:,d,h]
                lag=.075*d+.13*h
                filtered=plan(r+.4*(r-smooth(r,2.6)),1.,2.2,.8)
                q[s+digit+'指'+st]=R.from_rotvec(filtered+lag*(np.roll(filtered,1,axis=0)-filtered))
        for name in ['手捩','手首']:
            r=q[s+name].as_rotvec()
            # Keep loop endpoints fixed and delay the wrist slightly after the elbow.
            env=ease(np.minimum(np.arange(len(r)),np.arange(len(r))[::-1])/6)
            new=plan(r+.32*(r-smooth(r,3.4))-.38*np.gradient(r,axis=0),1.,1.85,.42)
            q[s+name]=R.from_rotvec(r+env[:,None]*(new-r))

def shape_hands(q,p,c,a):
    if a is None:refine_authored(q,p,c)
    elif c['id']==1:
        # The already paired take has more reliable finger articulation than the video.
        # Correct residual palm tilt only where the reference is unambiguous.
        _,hand,world,_=load('default')
        pos,w=frames(q,p)
        for s in sides:
            key=s+'手首';bind,angles=wrist_state(q,s)
            delta=(w[key].inv()*world[key]).as_rotvec()
            correction=bounded(delta,.42)*(.31*ease((2.2-norm(delta))/1.2))[:,None]
            rot=R.from_rotvec(plan(correction,1.,2.6,.77))
            target=(bind.inv()*q[s+'手捩']*q[key]*rot*bind).as_euler('YXZ')
            cap=np.maximum(abs(angles),read_style()[s]['wrist_limits']*[1.26,1.04,1.05])
            x=angles+plan(np.clip(target,-cap,cap)-angles,1.,2.2,.75)
            q[s+'手捩']=bind*R.from_euler('y',x[:,0])*bind.inv()
            q[key]=bind*R.from_euler('XZ',x[:,1:])*bind.inv()
            for key in keys:
                q[s+key]=mix(q[s+key],hand[s+key],.13)
    else:
        pos,w=fk(q,p)
        for j in range(2):fit_video(q,w,c,a,j)
    limit(q)
    protect(q,p)
    resolve(q,p,True)
    limit(q)
