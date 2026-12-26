"""Plan the support and swing phases separately, on the actual shoe hull."""
from common import *
from scipy.linalg import solveh_banded

def floor_pass(x):
    # Raise around the offending sample without inserting a sharp vertical key.
    pad=maximum_filter1d(np.maximum(x,0),3,mode='nearest')
    return np.maximum(x,smooth(pad,1.28))

def align_axis(u,v,cap):
    a=unit(u);b=unit(v)
    d=np.cross(a,b)
    return unit(d)*np.minimum(cap,np.arctan2(norm(d),dot(a,b)))[:,None]

def ankle_angles(pos,w,s,j,c,a):
    key=s+'足首'
    base=w[key]
    origin=pos[key]
    tip=pos[s+'つま先']-origin
    ball=origin[:,None]+sole(base)
    # Contact is known from the uncorrected take, before changing foot orientation.
    y=ball[:,:,1];minimum=y.min(1)
    floor=lowest(base,s)+origin[:,1]
    vy=np.gradient(smooth(origin[:,1],1.75))
    grounded=ease((.044-minimum)/.036)*ease((.026-abs(vy))/.019)
    swing=ease((minimum-.002)/.09)
    travel=norm(np.gradient(smooth(origin[:,::2],1.6),axis=0))
    lift=ease((vy+.003)/.019)
    foot=base.apply([0.,0.,1.])
    # Preserve the measured direction at crossing steps and the original heading
    # during a spin. Toe-off and landing are gated by observed vertical velocity.
    pitch=(lift-.42)*.17*ease((travel-.003)/.032)*(.18+.82*swing)
    yaw=np.zeros(len(pitch));roll=yaw.copy()
    if a is not None and not c['upper']:
        k=20-j*3
        xyz=a[:,k:k+3,:2]
        trust=ease((a[:,k:k+3,2].mean(1)-1.95)/1.8)
        ray=(xyz[:,:2].mean(1)-xyz[:,2])
        span=max(.22,np.percentile(norm(ray),88))
        ray=ray/span
        trust*=ease((1.66-norm(ray))/.56)
        trust=smooth(trust,1.12)
        dx=ray[:,0]-foot[:,0]
        dy=ray[:,1]-foot[:,1]
        err_x=dx-smooth(dx,12)*.45
        # The optical axis is slightly inclined. Estimate its vertical bias on
        # level ground, independently for each dancer and camera.
        mask=(grounded>.7)&(trust>.32)
        bias=np.median(dy[mask]) if mask.sum()>10 else .12
        err_y=dy-np.clip(bias,-.48,.36)
        yaw=trust*np.clip(err_x*foot[:,2]/(.52+foot[:,2]**2),-.35,.35)*(.16+.74*swing)
        pitch+=trust*np.clip(-err_y*.65,-.26,.26)*(.09+.91*swing)
        # An observed tilt is trusted only while the sole is unloaded.
        roll=trust*foot[:,0]*np.clip(err_y,-.38,.38)*.34*swing
    elif a is None:
        pitch+=.044*swing*(2*lift-1)
        yaw+=.045*swing*np.tanh(np.gradient(origin[:,0])*23)
    if c['id']==1:
        # The paired PMX provides heel and toe depth, so do not trust 2-D yaw.
        _,_,library,_=load('default')
        dv=bounded((base.inv()*library[key]).as_rotvec(),.28)
        delta=dv*(.12+.2*swing[:,None])
        rot=base*R.from_rotvec(plan(delta,1.,3.2,.68))
    else:
        rotation=plan(np.column_stack([pitch,yaw,roll]),.75+grounded,5.,1.8)
        rot=R.from_rotvec(np.column_stack([np.zeros(len(yaw)),rotation[:,1],np.zeros(len(yaw))]))*base*R.from_rotvec(rotation*[1,0,1])
    rot=path_rotation(rot,1.3,.46)
    # During kneels, solving the deeply embedded ankle by lifting the entire
    # body would move the other foot off its mark.
    return rot,grounded,floor,ball

def lock_foot(raw,rot,ground,ref,oldfloor,side):
    rel=sole(rot)
    xy=raw[:,::2].copy()
    vel=norm(np.gradient(smooth(ref[:,:,::2],1.16),axis=0))
    score=ease((.042-ref[:,:,1])/.037)*ease((.026-vel)/.02)*ground[:,None]
    hold=smooth(score.max(1),.9)
    # Split a long stance into heel, toe and whole-shoe support runs. Avoid
    # pinning the free end during a pivot and do not anchor deliberate slides.
    for a,b in windows(maximum_filter1d(hold,3)>.26):
        if b-a<4:continue
        j=np.argmax(smooth(score[a:b],2.4),axis=1)
        cuts=np.r_[a,a+1+np.flatnonzero(j[1:]!=j[:-1]),b]
        for l,r in zip(cuts[:-1],cuts[1:]):
            if r-l<4:continue
            k=j[l-a];track=ref[l:r,k,::2]
            p=raw[l:r,::2]+rel[l:r,k,::2]
            med=np.median(track,axis=0)
            if np.percentile(norm(track-med),92)<.049:dest=med
            else:
                dest=smooth(track,3.)
            envelope=ease(np.minimum(np.arange(1,r-l+1),np.arange(r-l,0,-1))/2.7)
            xy[l:r]+=bounded(dest-p,.042)*(.9*envelope*hold[l:r])[:,None]
    xy=plan(xy,1.+hold*4.,2.,.78)
    floor=-lowest(rot,side)+.0008
    height=raw[:,1]+.0068
    # Strongly planted keys retain contact. Unloaded feet keep their swing arcs.
    height=np.maximum(floor,height)
    height=height-np.minimum(.024,np.maximum(height-floor,0))*.95*ground
    height=np.maximum(floor,plan(height,1.+2*ground,1.64,.52))
    return np.column_stack([xy[:,0],height,xy[:,1]])

def plant_solver(goal,rot,ref):
    # Simultaneous velocity fit. The toe may stay planted while the heel lifts.
    # Keep the same contact intervals as the source and use a smooth cutoff.
    y=np.maximum(ref[1:,:,1],ref[:-1,:,1])
    vel=norm(np.diff(ref[:,:,::2],axis=0))
    weights=13.*ease((.045-y)/.03)*ease((.019-vel)/.012)
    offset=sole(rot)[:,:,::2]
    diff=np.diff(offset,axis=0)
    rhs=goal[:,::2].copy()
    shift=(weights[:,:,None]*diff).sum(1)
    rhs[:-1]+=shift
    rhs[1:]-=shift
    lam=weights.sum(1)
    diag=1.+np.r_[lam,0]+np.r_[0,lam]
    x=solveh_banded(np.stack([diag,-np.r_[lam,0]]),rhs,lower=True)
    goal[:,::2]+=bounded(x-goal[:,::2],.047)
    return goal

def lower_body(q,p,c,a):
    pos,w=frames(q,p)
    goals={};shoes={};grounds={}
    for j,s in enumerate(sides):
        rot,ground,oldfloor,ball=ankle_angles(pos,w,s,j,c,a)
        shoes[s+'足首']=rot;grounds[s]=ground
        goals[s+'足首']=lock_foot(pos[s+'足首'],rot,ground,ball,oldfloor,s)
        plant_solver(goals[s+'足首'],rot,ball)
    foot_room(goals,shoes)
    # Keep the pelvis close to the source and shorten only the leg that needs it.
    root=w['センター']
    rise=np.minimum(*[goals[s+'足首'][:,1]-pos[s+'足首'][:,1] for s in sides])
    rise=smooth(np.clip(rise,-.009,.021),2.35)
    for s in sides:
        dst=goals[s+'足首']-pos[s+'足']
        r=(norm(offsets[s+'ひざ'])+norm(offsets[s+'足首']))*scale-.0011
        maxrise=dst[:,1]+np.sqrt(np.maximum(0,r*r-norm(dst[:,::2])**2))
        rise=np.minimum(rise,maxrise)
    rise=smooth(np.clip(rise,-.038,.027),1.2)
    p[:,1]+=rise/(scale*units)
    for s in sides:
        hip=s+'足';knee=s+'ひざ';ankle=s+'足首'
        dst=goals[ankle]-pos[hip]
        dst[:,1]-=rise
        local=root.inv().apply(dst)/scale
        v,b=offsets[knee],offsets[ankle]
        a0,b0=norm(v),norm(b)
        length=np.clip(norm(local),abs(a0-b0)+.13,a0+b0-.005)
        cos=(length**2-a0*a0-b0*b0)/(2*a0*b0)
        rest=np.arccos(np.clip(np.dot(unit(v),unit(b)),-1,1))
        axis=unit(np.cross(v,b))
        # Preserve the bend plane even near extension, where finding the pole
        # from three almost collinear positions is numerically unstable.
        bend=np.arccos(np.clip(cos,-1,1))-rest
        bent=R.from_rotvec(axis*plan(np.clip(bend,0,2.68),1.,1.,.32)[:,None])
        src=q[hip].apply(v+bent.apply(b))
        arc=align_axis(src,local,.46)
        hiprot=R.from_rotvec(plan(arc,1.,.83,.3))*q[hip]
        q[hip]=hiprot;q[knee]=bent
        q[ankle]=(root*hiprot*bent).inv()*shoes[ankle]
    steer_knees(q,p)
    return p
