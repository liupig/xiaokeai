"""Performance pass for the studio PMX. All times are fixed to the source edit."""
from bones import *
import sys
from scipy.ndimage import minimum_filter1d
def basis(to,front):
    y=-unit(to)
    x=unit(np.cross(y,front))
    return R.from_matrix(np.stack([x,y,np.cross(x,y)],axis=-1))

def solve(a,b,target,pole):
    """Map a non-planar bind leg to an exact endpoint without axial knee twist."""
    l,m=np.linalg.norm(a),np.linalg.norm(b)
    def angles(v):
        d=np.linalg.norm(v,axis=-1)
        if np.any(d>=l+m) or np.any(d<=abs(l-m)):raise ValueError(('leg reach',d.max(),l+m))
        return np.arccos((d*d+l*l-m*m)/(2*d*l)),np.arccos((d*d+m*m-l*l)/(2*d*m))
    alpha0,beta0=angles(a+b)
    alpha,beta=angles(target)
    thigh0=basis(a+b,a)*R.from_euler('x',-alpha0)
    thigh=basis(target,pole)*R.from_euler('x',-alpha)*thigh0.inv()
    knee=thigh0*R.from_euler('x',alpha+beta-alpha0-beta0)*thigh0.inv()
    assert np.max(abs(thigh.apply(a+knee.apply(b))-target))<1e-6
    return thigh,knee


# Body flow, extension, distal follow and foot anchoring are independent.
profiles=[
 (.74,.92,.69,.80),(.82,.79,.88,.79),(.72,.86,.66,.82),(.91,.94,.89,.92),
 (.70,.86,.70,.82),(1.15,1.02,1.10,.72),(1.16,1.05,1.16,.85),(1.00,1.03,1.,.90),
 (.69,.82,.70,.77),(.83,.93,.85,.88),(.85,.91,.88,.90),(.94,.89,.91,.90),
 (.58,.74,.50,.49),(.72,.78,.64,.66),(.88,.91,.85,.89)]
def peak(x,w=7):return maximum_filter1d(x,w,axis=0,mode='nearest')
def flow(x,width=1.5,detail=.42):
    # A zero-phase low pass with partial recovery of the original broad arcs.
    u=smooth(x,width)
    return u+(u-smooth(u,width))*detail
def soften(q,width=1.55,detail=.41):
    a=aligned(q)
    return rot(flow(a,width,detail))
def bounded(x,maxlen):return x/np.maximum(1,norm(x)/maxlen)[:,None]
def offset_by(x,frames):
    t=np.clip(np.arange(len(x))+frames,0,len(x)-1)
    j=np.minimum(t.astype(int),len(x)-2)
    return x[j]+(x[j+1]-x[j])*(t-j).reshape((-1,)+(1,)*(x.ndim-1))
def shift(q,frames):
    return rot(offset_by(aligned(q),frames))
def window(t,a,b,ramp):return ease((t-a+ramp)/ramp)*ease((b+ramp-t)/ramp)
def columns(*a):return np.column_stack(a)
def angular(q):
    v=(q[1:]*q[:-1].inv()).as_rotvec()
    return .5*(np.vstack((v[:1],v))+np.vstack((v,v[-1:])))
def plant(raw,fitted,support,k):
    # Integrate the correction between consecutive *key poses*, then release
    # it in the mobile part of the step. No anticipatory motion at lift-off.
    y=raw[::2]
    diff=np.diff(y,axis=0)
    delta=norm(diff)*15
    foot=np.maximum(y[:-1,1],y[1:,1])
    gate=ease((.151-foot)/.029)*ease((.31-delta)/.14)
    x=fitted[::2].copy()
    for a,b in np.flatnonzero(np.diff(np.r_[0,gate>.35,0])).reshape(-1,2):
        if b-a<2:continue
        z=y[a:b+1,::2]
        # Freeze residual drift, leave intentional travel and slides visible.
        center=np.median(z,axis=0)
        shift=bounded(center-z,.026)
        anchored=z+shift*support
        x[a:b+1,::2]=anchored
    # Solve a weighted acceleration penalty in key time, with contact frames
    # pinned more tightly than the airborne ankle. Avoid a kink on release.
    from scipy.linalg import solveh_banded
    n=len(x)
    w=1+24*np.maximum(np.r_[gate,0],np.r_[0,gate])**2
    stiff={6:.74,8:.41,15:.54,13:.125,14:.33}.get(k,.215)
    bands=np.zeros((3,n))
    bands[0]=6;bands[0,[0,-1]]=1;bands[0,[1,-2]]=5
    bands[1,:-1]=-4;bands[1,[0,-2]]=-2;bands[2,:-2]=1
    bands*=stiff;bands[0]+=w
    return solveh_banded(bands,w[:,None]*x,lower=True)
def legs(k,q,p,ref,old,weight):
    pos,base=fk(q,p,['右足','左足'])
    root=base['センター']
    targets=[]; poles=[];shoes=[]
    for j,side in enumerate('右左'):
        ankle=ref[side+'足首']
        shoe=old[side+'足首']
        speed=norm(np.gradient(smooth(ankle[:,[0,2]],1.3),axis=0))*30
        turn_speed=norm(angular(shoe))
        sole=ankle+shoe.apply([0.,-.125,.142])
        floor=np.minimum(ankle[:,1]-.125,sole[:,1])
        on=ease((.024-floor)/.030)*ease((.28-speed)/.19)*ease((.097-turn_speed)/.076)
        if k==13:on*=ease((.15-speed)/.11)
        on=smooth(on,1.15)
        # A hand can ease independently. A planted shoe has to counter the
        # pelvis at the *same* interpolation phase, including the odd frames.
        # Retain exact quiet contacts at step boundaries instead of mixing in
        # samples from the upcoming stride.
        xyz=flow(ankle,1.41,.55)
        quiet=ease((.26-speed)/.19)*ease((.025-floor)/.027)
        xyz+=(ankle-xyz)*quiet[:,None]
        contact=plant(ankle,xyz,weight,k)
        xyz[::2]=contact
        xyz[1::2]=(contact[1:]+contact[:-1])*.5
        ori=soften(shoe,1.55,.57)
        # Heel or ball of the foot, whichever is lower, supports the stance.
        # Keep the kneeling intro independent from foot plant logic.
        toe=ori.apply([0.,-.125,.148])[:,1]
        heel=ori.apply([0.,-.125,-.025])[:,1]
        margin=xyz[:,1]+np.minimum(toe,heel)+.009
        pressure=on*.32
        up=np.maximum(-margin,0.)*ease((.076+margin)/.05)
        change=up-np.clip(margin,0,.014)*pressure
        if k==3:change*=ease((np.arange(len(p))/30-5.45)/.65)
        xyz[:,1]+=smooth(change,1.3)
        targets.append(xyz)
        # Preserve the measured plane of flexion even when a nearly straight
        # leg has little positional leverage for a knee-pole estimate.
        a,b=offsets[side+'ひざ'],offsets[side+'足首']
        pole=unit(a-unit(a+b)*dot(a,unit(a+b)))
        poles.append(smooth(old[side+'足'].apply(pole),1.7))
        shoes.append(ori)
    # Both hips share the same center adjustment. Don't stretch a leg to reach its pin.
    dip=np.zeros(len(p))
    for j,side in enumerate('右左'):
        v=targets[j]-pos[side+'足']
        limit=(norm(offsets[side+'ひざ'])+norm(offsets[side+'足首']))*scale-.0021
        dip=np.maximum(dip,-v[:,1]-np.sqrt(np.maximum(.03,limit**2-v[:,0]**2-v[:,2]**2)))
    dip=smooth(peak(dip,5),1.48)
    p[:,1]-=dip/(scale*units)
    for j,side in enumerate('右左'):
        a,b=offsets[side+'ひざ'],offsets[side+'足首']
        v=targets[j]-pos[side+'足']
        v[:,1]+=dip
        target=root.inv().apply(v)/scale
        target=bounded(target,norm(a)+norm(b)-.014)
        thigh,knee=solve(a,b,target,root.inv().apply(poles[j]))
        q[side+'足']=thigh
        q[side+'ひざ']=knee
        q[side+'足首']=(root*thigh*knee).inv()*shoes[j]
    return p

def fingers(k,side,q,activity,free,soft,t):
    mirror=1 if side=='右' else -1
    special=window(t,47.35,50.35,.52) if k==7 else np.zeros(len(t))
    if k==6 and side=='右':special=np.ones_like(t)
    # Finger motion shares a common grip, but index pointing and the thumb
    # opposition come from their own tracks. Ring and little finger finish later.
    curl=np.stack([q[side+d+'指２'].magnitude() for d in '人中薬小'],axis=1)
    grip=smooth(np.median(curl,axis=1),2)
    pointing=ease((grip-curl[:,0]-.045)/.20)
    relaxed=ease((.53-grip)/.43)*(.55+.45*free)
    for i,d in enumerate('人中薬小'):
        for h,st in enumerate('１２３'):
            key=side+d+'指'+st
            old=q[key]
            flex=old.as_rotvec()
            new=flow(flex,2.12,.32)
            new=offset_by(new,-(.10+.11*i+.09*h)*soft)
            # A curved rest line opens as the arm extends and settles on recovery.
            add=np.deg2rad([2.6,4.6,2.5][h])*[.44,.86,1.18,1.53][i]
            line=relaxed*(1-.58*activity)*add*soft
            if i==0:line*=1-pointing
            new[:,2]+=mirror*line
            new[:,2]=mirror*np.clip(mirror*new[:,2],-.075,[1.09,1.22,.81][h])
            q[key]=mix(R.from_rotvec(new),old,special)
    for st in '０１２':
        key=side+'親指'+st
        old=q[key];v=flow(old.as_rotvec(),1.94,.28)
        if st=='０':
            v+=np.outer(relaxed*(.75+.25*activity),[-.036,.050*mirror,0])
        if st=='２':v[:,2]+=.045*relaxed*mirror
        q[key]=mix(R.from_rotvec(v),old,special)

def body(k,q,p,ref,world,profile):
    softness,extent,follow,weight=profile
    t=np.arange(len(p))/30
    root=q['センター']
    yaw_speed=norm(angular(root))
    stable=1-ease((yaw_speed-.045)/.13)
    left,right=ref['左手首'],ref['右手首']
    palm_gap=norm(right-left)
    protect=ease((.245-palm_gap)/.177)
    if k==7:protect=np.maximum(protect,window(t,47.3,50.4,.38))
    chest=world['上半身2']
    local=chest.inv().apply((right+left)/2-ref['上半身2'])
    lateral=smooth(local[:,0],3.7)
    weightshift=smooth(np.gradient(p[:,0]),3.1)
    # Initiate a sweep from the chest, allow the head to follow at a different rate.
    # Motion-driven only. No repetitive wobble is added to a held pose.
    reach=np.clip(-lateral*.107-.061*weightshift,-.045,.045)
    turn=np.clip(offset_by(lateral,1.35)*.142,-.052,.052)
    breath=np.clip((smooth(local[:,1],9)-smooth(local[:,1],3.5))*.098,-.022,.022)
    travel=columns(breath,turn,reach)*((1-.72*protect)*stable*softness)[:,None]
    for b,w in [('上半身',.44),('上半身2',.56)]:
        q[b]=shift(soften(q[b],1.68,.46),.29*follow)*R.from_rotvec(travel*w)
    for b,w in [('首',.38),('頭',.62)]:
        r=soften(q[b],1.92,.34)
        lead=np.clip(angular(root)[:,1]*.34,-.058,.058)
        z=-travel*.53
        z[:,1]+=lead
        q[b]=shift(r,-.36*follow)*R.from_rotvec(z*w)
    for j,side in enumerate('右左'):
        wrist=ref[side+'手首'];shoulder=ref[side+'腕']
        handgap=np.minimum(norm(wrist-ref['頭']),norm(ref[side+'中指２']-ref['頭']))
        free=ease((handgap-.12)/.21)*(1-protect)
        motion=norm(np.gradient(smooth(wrist,1.6),axis=0))*30
        active=ease((motion-.12)/1.62)
        line=ease((norm(wrist-shoulder)-.237)/.22)*free
        q[side+'肩']=shift(soften(q[side+'肩'],1.85,.32),.65*follow)
        # Mild anticipation at the shoulder, distal drag at the wrist.
        arm=q[side+'腕']
        mean=soften(arm,1.51,.51)
        elbow=q[side+'ひじ']
        flex=flow(elbow.as_rotvec(),1.57,.54)
        # Lengthen the free arc as it opens without straightening a planted hand.
        motion_axis=chest.inv().apply(wrist-shoulder)
        target=unit(motion_axis)
        outward=unit(columns(np.full(len(p),2*j-1),.65*target[:,1],.34*target[:,2]))
        widen=np.cross(target,outward)*(.066*extent*line*(.54+.46*active))[:,None]
        elevate=columns(np.zeros(len(p)),np.ones(len(p)),np.zeros(len(p)))
        widen+=np.cross(target,elevate)*(.042*line*ease((motion_axis[:,1]+.15)/.25)*softness)[:,None]
        q[side+'腕']=R.from_rotvec(smooth(widen,2.6))*shift(mean,.23*follow)
        flex*=1-(.054*line*extent)[:,None]
        flex=bounded(flex,2.58)
        q[side+'ひじ']=R.from_rotvec(offset_by(flex,-.14*follow))
        # Preserve palm facing through turns. Dampen rapid forearm-roll reversals.
        key=side+'手捩'
        twist=flow(q[key].as_rotvec(),2.05,.40)
        q[key]=R.from_rotvec(offset_by(bounded(twist,1.08),-.31*follow))
        key=side+'手首'
        bend=flow(q[key].as_rotvec(),2.12,.43)
        mag=norm(bend)
        bend*=1-(.15*ease((mag-.34)/.45)*(.4+.6*free))[:,None]
        speed=angular(world[side+'手捩'])
        trail=world[side+'手捩'].inv().apply(smooth(speed,2.15))
        trail=bounded(trail,.158)*((.33+.48*free)*follow)[:,None]
        v=offset_by(bend,-.47*follow)-trail
        q[key]=R.from_rotvec(bounded(v,.738))
        fingers(k,side,q,active,free,softness,t)

def clearance(k,q,p,ref):
    # Compare against the previous performance, only widening dangerous contacts.
    # For intentional joined hands keep their frame and preserve the finger shape.
    for step in range(2):
        pos,w=fk(q,p)
        diff=pos['右手首']-pos['左手首']
        old=ref['右手首']-ref['左手首']
        dist=norm(diff)
        steer=np.zeros((len(p),2,3))
        # Use one separating direction per contact so the palms never snap past each other.
        for a,b in np.flatnonzero(np.diff(np.r_[0,dist<.098,0])).reshape(-1,2):
            if dist[a:b].min()>.067:continue
            sl=slice(max(0,a-5),min(len(p),b+5))
            anchor=w['上半身2'][(a+b)//2].as_matrix().T
            dirs=unit(np.vstack((anchor,-anchor,anchor+np.roll(anchor,1,0),-anchor-np.roll(anchor,1,0))))
            z=diff[sl]
            amount=.040*ease((.101-dist[sl])/.084)
            best=-1
            for cand in dirs:
                x=z+2*amount[:,None]*cand
                gap=norm(x)
                score=gap.min()+.25*np.minimum(.078,gap).mean()+.02*dot(unit(old[sl]),cand).mean()
                if score>best:best=score;bestdir=cand
            steer[sl]+=amount[:,None,None]*np.array([1,-1])[None,:,None]*bestdir
        head=w['頭']
        center=pos['頭']+head.apply([0,.065,.027])
        for j,side in enumerate('右左'):
            for tip,factor in [('手首',1),('中指２',.77),('人指先',.46),('小指先',.35)]:
                v=pos[side+tip]-center
                l=norm(v)
                clearance=.139 if tip=='手首' else .128
                vec=unit(v+head.apply([0,.002,.022]))
                steer[:,j]+=vec*(np.clip(clearance-l,0,.085)*factor)[:,None]
            arm=pos[side+'手首']-pos[side+'腕']
            adjust=np.cross(arm,smooth(steer[:,j],1.63))/np.maximum(.043,norm(arm)**2)[:,None]
            parent=w[parents[side+'腕']]
            delta=parent.inv().apply(bounded(adjust,.154))
            q[side+'腕']=R.from_rotvec(delta)*q[side+'腕']

def limit(q):
    # Limit local orientation spikes on the upper arm. Turning the whole
    # body around the vertical axis remains independent from shoulder motion.
    for side in '右左':
        for key,cap in [('腕',15.),('手首',11.),('手捩',10.),('ひじ',14.8)]:
            r=q[side+key]
            for _ in range(4):
                v=np.degrees((r[2:]*r[:-2].inv()).magnitude())*.5
                w=smooth(peak(ease((np.pad(v,(1,1),mode='edge')-cap+1.8)/4.6),7),1.6)
                if w.max()<.01:break
                r=mix(r,soften(r,1.74,.19),w)
            q[side+key]=r

def resolve(q,p,wrists_only=False):
    # The full-arm pass can put the wrists too close on a fast crossover.
    # Search small opposing shoulder shifts in the chest frame, keeping
    # one direction through the entire near-contact window.
    pos,w=fk(q,p)
    count=len(p)
    gap=pos['右手首']-pos['左手首']
    delta=np.zeros((count,2,3))
    dist=norm(gap)
    for a,b in np.flatnonzero(np.diff(np.r_[0,peak((dist<.051).astype(int),9),0])).reshape(-1,2):
        sl=slice(max(0,a-4),min(count,b+4))
        rays=np.stack([pos[s+'手首']-pos[s+'腕'] for s in '右左'],axis=1)[sl]
        basis=w['上半身2'][(a+b)//2].as_matrix().T
        dirs=unit(np.array([[x,y,z] for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if x or y or z])@basis)
        envelope=smooth(peak(ease((.068-dist[sl])/.025),5),2.24)
        score=np.minimum(.058,dist[sl]).min()
        best=np.zeros_like(rays)
        for d in dirs:
            axes=np.cross(rays,d)*np.array([1,-1])[None,:,None]
            rv=axes/np.maximum(.082,norm(rays)**2)[:,:,None]
            rv*=envelope[:,None,None]*.023
            mov=np.cross(rv,rays)
            test=norm(gap[sl]+mov[:,0]-mov[:,1])
            value=min(.058,test.min())-.025*norm(rv).max()
            if value>score:
                score=value;best=rv
        delta[sl]+=best
    for j,s in enumerate('右左'):
        parent=w[parents[s+'腕']]
        q[s+'腕']=R.from_rotvec(parent.inv().apply(bounded(delta[:,j],.092)))*q[s+'腕']
    if wrists_only:return
    # Give the free knee a little more room. Rotate about the hip-ankle
    # axis, which preserves the reach, knee bend and world foot orientation.
    knee=pos['左ひざ']-pos['右ひざ']
    low=smooth(peak(ease((.085-norm(knee))/.046),5),2.1)
    for j,s in enumerate('右左'):
        axis=unit(pos[s+'足首']-pos[s+'足'])
        velocity=np.cross(axis,pos[s+'ひざ']-pos[s+'足'])
        sign=np.sign(dot(velocity,knee))*(2*j-1)
        angle=smooth(low*sign,2.4)*.088
        r=w['センター']
        twist=R.from_rotvec(r.inv().apply(axis)*angle[:,None])
        q[s+'足']=twist*q[s+'足']
        q[s+'足首']=(r*q[s+'足']*q[s+'ひざ']).inv()*w[s+'足首']
def polish(k):
    q,p,info=decode(k)
    old,world=fk(q,p)
    profile=profiles[k-1]
    q['センター']=soften(q['センター'],1.33,.64)
    p=flow(p,1.42,.50)
    body(k,q,p,old,world,profile)
    p=legs(k,q,p,old,world,profile[3])
    limit(q)
    clearance(k,q,p,old)
    limit(q)
    resolve(q,p)
    from contact import protect
    protect(q,p)
    if k in (4,6,8,11):
        for _ in range(2):resolve(q,p,True)
    digest=save(k,q,p,info)
    print(k,catalog[k-1]['title'],digest[:12],flush=True)
if __name__=='__main__':
    for k in list(map(int,sys.argv[1:])) or range(1,16):polish(k)
