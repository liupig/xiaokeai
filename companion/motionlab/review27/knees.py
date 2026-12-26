"""Foot contacts and knee paths for the local Kemu San take, in player seconds."""
from source_motion import *
from polish import solve
from scipy.ndimage import maximum_filter1d
from dataclasses import dataclass
@dataclass(frozen=True)
class Stance:
    title:str
    start:float
    end:float
    yaw:tuple
    pitch:tuple=(0,0)
    ramp:float=.18
    mode:str='shift'
# These are holds between travelling steps, not cut points in the source.
# Angles are world headings on our rig. A held toe may still raise the heel.
holds=[
    Stance('左脚点地',19.36,19.88,(6,25),(0,16),.21),
    Stance('右脚尖支撑',22.34,23.29,(-14,8),(23,0),.22),
    Stance('左脚尖支撑',24.07,25.05,(-4,23),(0,24),.23),
    Stance('后仰摆膝',59.12,60.28,(-16,-6),(19,0),.22),
    Stance('落脚压膝',66.16,66.97,(-15,20),(0,0),.17),
    Stance('侧倚换重心',73.94,74.95,(-8,12),(22,0),.20),
    Stance('开步移膝',85.87,86.23,(-24,3),(0,0),.17),
    Stance('并步右摆',102.73,103.04,(9,22),(0,0),.13,'quick'),
    Stance('并步回摆',105.65,105.85,(-4,9),(0,0),.16,'quick'),
    Stance('踏稳转胯',115.74,117.76,(-32,-2),(0,0),.22),
    Stance('换重心左摆',129.14,129.315,(-11,7),(0,0),.17,'quick'),
    Stance('换重心右摆',130.47,130.66,(0,17),(0,0),.17,'quick'),
    Stance('双膝连续开合',137.01,138.56,(-12,12),(0,0),.21,'pulse'),
    Stance('宽站左右压膝',139.00,141.37,(-29,29),(0,0),.22,'wide'),
    Stance('落脚侧摆',144.18,144.67,(-17,12),(0,0),.19),
]
# Times checked on the camera frames. At the narrow beats the hands hide one
# knee and the 2-D detector sometimes swaps the two. Interpolate between the
# verified extrema, not the occluded samples. Values are normalised openness.
beats=np.array([[136.83,.78],[137.005,0],[137.261,1],[137.471,0],
    [137.700,1],[137.957,.02],[138.181,.96],[138.412,.04],[138.638,.83],[138.79,.51]])
def ramp(u):
    u=np.clip(u,0,1);return u*u*(3-2*u)
def envelope(t,h):
    return ramp(1+(t-h.start)/h.ramp)*ramp(1+(h.end-t)/h.ramp)
def project(x,d):
    return x-d*(x*d).sum(1,keepdims=True)
def plane(d):
    u=unit(project(np.array([[1.,0,0]]),d))
    return u,unit(np.cross(d,u))
def save_regions(q,p,old,active):
    # Preserve the original bytes of every unaffected channel/key, including
    # Bezier handles. Use full-rate keys locally so IK constraints hold on odd frames.
    raw=old.read_bytes()
    n=int.from_bytes(raw[50:54],'little')
    arr=np.frombuffer(raw,offset=54,count=n,dtype=dt)
    groups=[]
    targets={s+k for s in sides for k in ('足','ひざ','足首')}|{'センター'}
    for name in dict.fromkeys(arr['name']):
        k=name.decode('cp932');a=arr[arr['name']==name]
        if k in targets:
            ids=np.union1d(a['t'],np.flatnonzero(active))
            tmp=a[np.searchsorted(a['t'],ids)].copy()
            take=active[ids]
            f=ids[take];tmp['t'][take]=f
            quat=aligned(q[k])*[-1,-1,1,1]
            sign=np.sign((tmp['q'][take]*quat[f]).sum(1))
            tmp['q'][take]=quat[f]*np.where(sign<0,-1.,1.)[:,None]
            if k=='センター':tmp['p'][take]=p[f]*[1,1,-1]
            groups.append(tmp)
        else:groups.append(a)
    keys2=np.concatenate(groups)
    path=DIR27/'clips/22.vmd'
    path.write_bytes(raw[:50]+len(keys2).to_bytes(4,'little')+keys2.tobytes()+raw[54+arr.nbytes:])
def correct():
    q,p,info=decode_take(C);z,w=frames(q,p)
    n=len(p);t=np.arange(n)/30
    raw,conf,scale0=ref()
    hip,knee,ankle,toe,heel=g(raw,1.18,axis=0).transpose(2,0,1,3)
    # Remove camera pan, dancer travel and scale. Knee offset is measured
    # from the sloping hip-ankle line, not the absolute screen position.
    resid=(knee[:,:,0]-.52*hip[:,:,0]-.48*ankle[:,:,0])/scale0[:,None]
    resid=g(np.clip(resid,-.22,.22),.8,axis=0)
    a0=np.stack([z[s+'足首'] for s in sides],1)
    h0=np.stack([z[s+'足'] for s in sides],1)
    k0=np.stack([z[s+'ひざ'] for s in sides],1)
    target=a0.copy();world=[w[s+'足首'][:] for s in sides]
    strength=np.zeros(n);down=np.zeros(n);body=h0[:,:,1].mean(1)
    opening=PchipInterpolator(*beats.T)(np.clip(t,*beats[[0,-1],0]))
    opening=g(opening,.79)
    flex=np.zeros(n)
    goals=np.zeros((n,2))
    for h in holds:
        env=envelope(t,h);fs=(t>=h.start)&(t<=h.end);use=env>0
        assert not np.any(strength[use])
        strength+=env
        if h.mode=='pulse':
            down+=env*np.maximum(0,body-(.916-.048*opening))
        elif h.mode=='wide':
            down+=env*np.maximum(0,body-(.933-.062*ramp((t-139.38)/.6)))
        else:
            flex+=env*(34 if h.mode=='quick' else 25)
        for j,s in enumerate(sides):
            sign=j*2-1
            old=w[s+'足首']
            pitch=h.pitch[j]
            lift=np.full(n,float(pitch))
            if pitch:
                # Anchor the ball of the foot; let the heel breathe with the
                # dancer's weight. The opposite sole is fully planted.
                lift+=np.clip(g((np.median(body[fs])-body)*106,2),-3,3)
            facing=R.from_euler('y',h.yaw[j],degrees=True)*R.from_euler('x',lift,degrees=True)
            nextRot=mix(old[use],facing[use],env[use])
            world[j][use]=nextRot
            pivot=np.array([0.,-.118,.152]) if pitch else np.array([0.,-.124,.071])
            center=np.median(a0[fs,j]+old[fs].apply(pivot),axis=0)
            if h.mode=='pulse':center[::2]=[.021+sign*.282,-.022]
            if h.mode=='wide':center[::2]=[-.017+sign*.466,-.088]
            anchor=center-facing[use].apply(pivot)
            target[use,j]=a0[use,j]+env[use,None]*(anchor-a0[use,j])
            base=z[s+'足首'][use,1]+lowest(old[use],s)
            target[use,j,1]=-lowest(nextRot,s)+base*(1-env[use])+.0014*env[use]
            if h.mode=='pulse':
                goals[use,j]=sign*(-11.8+42.8*opening[use])
            elif h.mode=='wide':
                goals[use,j]=np.clip(np.degrees(np.arcsin(np.clip(resid[use,j]/.225,-.77,.77)))*.76+sign*7,-44,44)
            else:
                goals[use,j]=np.degrees(np.arcsin(np.clip(resid[use,j]/.191,-.79,.79)))
    a=offsets['右ひざ']*scale;b=offsets['右足首']*scale
    L,M=norm(a),norm(b)
    length=np.sqrt(L*L+M*M+2*L*M*np.cos(np.radians(flex+5.4)))
    reach=target[:,:,1]+np.sqrt(np.maximum(0,length[:,None]**2-((h0-target)[:,:,::2]**2).sum(2)))
    must=np.maximum(0,h0[:,:,1]-reach).max(1)
    must[strength==0]=0
    # Round off the limiting envelope without allowing a straight-knee snap.
    down=np.maximum(down,g(high(must,5),1.6))
    down=np.maximum(g(down,.83),must)
    active=high((strength>0).astype(int),17)>0
    down[~active]=0
    p[:,1]-=down/(scale*units)
    for j,s in enumerate(sides):
        a=offsets[s+'ひざ']*scale;b=offsets[s+'足首']*scale
        H=h0[:,j]-down[:,None]*[0,1,0]
        goal=target[:,j]-H
        d0=unit(a0[:,j]-h0[:,j]);d=unit(goal)
        x0,f0=plane(d0);x,f=plane(d)
        oldPole=unit(project(k0[:,j]-h0[:,j],d0))
        oldAng=np.degrees(np.arctan2((oldPole*x0).sum(1),(oldPole*f0).sum(1)))
        turn=oldAng.copy()
        for h in holds:
            env=envelope(t,h)
            use=env>0
            if h.mode in ('wide','pulse'):
                want=goals[:,j]
            else:
                # In the quick rocking steps the original solve biases both
                # knees towards their respective outside hip.
                wt=np.clip(conf[:,j]/2.5,.32,1.)*(.85 if h.mode=='quick' else .76)
                want=oldAng+wt*np.clip(goals[:,j]-oldAng,-36,36)
                want=np.clip(want,h.yaw[j]-33,h.yaw[j]+33)
            turn[use]+=env[use]*(want[use]-oldAng[use])
        turn=oldAng+g(turn-oldAng,.90)
        theta=np.radians(turn)[:,None]
        pole=x*np.sin(theta)+f*np.cos(theta)
        activeIDs=np.flatnonzero(active)
        assert norm(goal[active]).max()<norm(a)+norm(b)
        W,B=solve(a,b,goal[active],pole[active])
        q[s+'足'][activeIDs]=w[parents[s+'足']][active].inv()*W
        q[s+'ひざ'][activeIDs]=B
        q[s+'足首'][activeIDs]=(W*B).inv()*world[j][active]
    save_regions(q,p,C['old'],active)
    np.save(DIR27/'data/active.npy',active)
    print('Edited interval coverage',int(active.sum()),'max hip drop cm',np.round(down.max()*100,1))
if __name__=='__main__':correct()
