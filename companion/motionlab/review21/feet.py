"""Heel/toe support transitions, swing arc and two-link leg reconstruction."""
from style import *
from polish import solve
from refine import foot_room,steer_knees
from shoe import lowest

HEEL=np.array([0.,-.112,-.027])
TOE=np.array([0.,-.1093,.148])
def sole(r):
    return np.stack([r.apply(pt) for pt in (HEEL,TOE)],axis=1)
def windows(mask):
    return np.nonzero(np.diff(np.r_[0,mask,0]))[0].reshape(-1,2)

def contact_path(xyz,attitude,recorded,side):
    # Locate sustained support from the point on the sole that is both
    # low and slow. A heel can lift while the ball of the foot stays fixed.
    offsets=sole(attitude)
    height=recorded[:,:,1]
    velocity=norm(np.gradient(smooth(recorded[:,:,::2],1.05),axis=0))
    weights=ease((.049-height)/.039)*ease((.026-velocity)/.017)
    strength=np.maximum(*weights.T)
    position=xyz.copy()
    for a,b in windows(maximum_filter1d(strength,3)>.26):
        if b-a<4:continue
        # Split slides and long supports into runs by which end bears weight.
        ix=np.argmax(smooth(weights[a:b],2.0),axis=1)
        marks=np.r_[a,a+1+np.flatnonzero(ix[1:]!=ix[:-1]),b]
        for l,r in zip(marks[:-1],marks[1:]):
            if r-l<4:continue
            j=ix[l-a]
            hit=recorded[l:r,j,::2]
            z=xyz[l:r,::2]+offsets[l:r,j,::2]
            if norm(np.ptp(hit,axis=0))<.092:
                anchor=.75*np.median(hit,axis=0)+.25*np.median(z,axis=0)
            else:
                anchor=smooth(hit,2.2)
            envelope=ease(np.minimum(np.arange(r-l)+1,np.arange(r-l,0,-1))/2.65)
            position[l:r,::2]+=bounded(anchor-z,.067)*envelope[:,None]
    position[:,::2]=plan(position[:,::2],1.+6*strength,3.6,1.05)
    # The PMX heel lies below the ankle and extends behind it. Use the
    # rotated shoe hull, not a fixed distance or the toe bone, as the ground bound.
    floor=-lowest(attitude,side)+.00065
    position[:,1]=np.maximum(plan(position[:,1],1.+strength,1.3,.56),floor)
    position[:,1]-=np.minimum(.025,position[:,1]-floor)*strength*.94
    return position

def legs(q,p,ref,reference):
    pos,w=fk(q,p)
    goals={};shoes={};poles={}
    for s in sides:
        k=s+'足首'
        # Do not impose noisy IK snap from the default file on the new shoes.
        base=w[k]
        target=reference[k]
        correction=bounded((base.inv()*target).as_rotvec(),1.)
        desired=base*R.from_rotvec(.81*correction)
        shoe=path_rotation(desired,1.95,.78)
        shoes[s]=shoe
        original=pos[k]
        foot=ref[k]+.20*((pos['腰']-ref['腰'])*[1,0,1])
        xyz=original+bounded(foot-original,.25)*.71
        xyz[:,1]=.17*original[:,1]+.83*ref[k][:,1]
        support=ref[k][:,None,:]+sole(target)
        goals[k]=contact_path(xyz,shoe,support,s)
        # Find the observed bend plane relative to the hip-ankle axis.
        # When the leg straightens, gradually switch to the prior pole.
        knee=s+'ひざ';hip=s+'足'
        v=unit(ref[k]-ref[hip])
        u=ref[knee]-ref[hip]
        measured=u-dot(u,v)[:,None]*v
        a,b=offsets[knee],offsets[k]
        default_pole=unit(a-unit(a+b)*dot(a,unit(a+b)))
        prior=w[hip].apply(default_pole)
        weight=.76*ease((norm(measured)-.03)/.087)
        direction=unit(measured)
        turn=np.cross(prior,direction)
        delta=unit(turn)*np.minimum(.95,np.arctan2(norm(turn),dot(prior,direction)))[:,None]
        poles[s]=unit(plan(R.from_rotvec(delta*weight[:,None]).apply(prior),1.,3.51,1.45))
    foot_room(goals,{s+'足首':shoes[s] for s in sides})
    # Reconcile the stage plane with the observed knee angle. The default
    # dancer can place the PMX high heels below y=0. Raise the pelvis by
    # the robust support correction before solving the two knee hinges.
    shift=np.minimum(*[goals[s+'足首'][:,1] for s in sides])-np.minimum(*[ref[s+'足首'][:,1] for s in sides])
    rise=smooth(np.clip(shift,.0,.035),4.4)*.88
    p[:,1]+=rise/(scale*units)
    pos,w=fk(q,p,['右足','左足'])
    lower=np.zeros(len(p))
    for s in sides:
        v=goals[s+'足首']-pos[s+'足']
        r=(norm(offsets[s+'ひざ'])+norm(offsets[s+'足首']))*scale-.002
        lower=np.maximum(lower,-v[:,1]-np.sqrt(np.maximum(.042,r*r-norm(v[:,::2])**2)))
    lower=smooth(maximum_filter1d(lower,3),1.25)
    p[:,1]-=lower/(scale*units)
    root=w['センター']
    for s in sides:
        k=s+'足首'
        v=goals[k]-pos[s+'足'];v[:,1]+=lower
        a,b=offsets[s+'ひざ'],offsets[k]
        end=bounded(root.inv().apply(v)/scale,norm(a)+norm(b)-.017)
        hip,knee=solve(a,b,end,root.inv().apply(poles[s]))
        q[s+'足']=hip
        q[s+'ひざ']=knee
        q[k]=(root*hip*knee).inv()*shoes[s]
    steer_knees(q,p)
    return p
