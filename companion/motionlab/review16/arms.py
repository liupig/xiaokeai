"""Fit shoulder and hinge trajectories jointly across the complete take."""
from motion import *

def reflect(q,j):
    return R.from_quat(q.as_quat()*([1,-1,-1,1] if j else [1,1,1,1]))

def fit(j,save):
    import torch as T
    T.set_num_threads(2)
    # Use projected lengths for the silhouette and the second estimate for depth.
    M=1-2*j
    def limb(k,h,length,ml):
        v=(pts[:,k+2]-pts[:,k])*[1,-1]/(scale[:,None]*length)
        local=world[:,h+2]-world[:,h]
        z=clip((local[:,2]+local[:,1]*.10)/ml,-1,1)
        z=clip(z-.06,-1,1)
        foreshortening=np.sqrt(clip(1-norm(v)**2,0,1))
        z=z*.73+np.tanh(z*6)*foreshortening*.27
        return rows(v,z)
    u=limb(6-j,12-j,144,.275)
    v=limb(8-j,14-j,131,.243)
    local_u=torso.inv().apply(u)*[M,1,1]
    local_v=torso.inv().apply(v)*[M,1,1]
    # Hands near the face or crossed over the front panel must not retreat through it.
    for i in [0,1]:
        wrist=local_u+local_v
        near=ease((.38-wrist[:,0])/.52)*ease((1.12-abs(wrist[:,1]))/.6)
        near*=ease((wrist[:,2]+.85)/.66)
        dz=near*clip(.83-wrist[:,2],0,.95)
        local_v[:,2]+=.62*dz
        local_u[:,2]+=.38*dz
    u=torso.apply(local_u*[M,1,1]);v=torso.apply(local_v*[M,1,1])
    along=unit(local_u)
    side=np.cross(-along,local_v)
    forward=np.cross(side,-along)
    fallback=np.broadcast_to([0,0,1],along.shape).copy()
    fallback[:,0]=.39
    forward+=fallback*clip((.35-norm(side))/.35,0,1)[:,None]*.34
    x=unit(np.cross(-along,forward))
    rot=R.from_matrix(np.stack((x,-along,np.cross(x,-along)),axis=-1))
    rot=clean(rot,1.75)
    flex=np.arccos(clip(dot(unit(local_u),unit(local_v)),-.82,.996))
    X=T.tensor(np.c_[rot.as_quat(),flex],dtype=T.float64,requires_grad=True)
    base=T.tensor(torso.as_matrix()*[M,1,1],dtype=T.float64)
    U=T.tensor(u);V=T.tensor(v)
    weights=T.tensor([1.,1.,.36])
    def evaluate(var):
        X.data.copy_(T.from_numpy(var.reshape(-1,5)))
        if X.grad is not None:X.grad.zero_()
        q=X[:,:4]
        mag=T.linalg.vector_norm(q,dim=-1)
        x,y,z,w=(q/mag[:,None]).unbind(-1)
        bend=X[:,4]
        d=T.stack((2*(w*z-x*y),2*(x*x+z*z)-1,-2*(y*z+w*x)),dim=-1)
        a=T.stack((2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)),dim=-1)
        lower=d*T.cos(bend[:,None])+a*T.sin(bend[:,None])
        projected=T.bmm(base,T.stack((d,lower),dim=-1))
        e1=projected[:,:,0]-U
        e2=projected[:,:,1]-V
        loss=((e1.square()+.79*e2.square()+.43*(e1+e2).square())*weights).sum()
        # Regularize orientation itself. Penalizing the absolute quaternion
        # components would introduce singular flips near fully extended arms.
        Y=T.cat((d,.75*a,.8*lower,.33*bend[:,None]),dim=1)
        loss+=.43*Y.diff(dim=0).square().sum()+3.3*Y.diff(n=2,dim=0).square().sum()
        loss+=.065*(a[:,2]-.75).clamp(max=0).square().sum()
        loss+=.04*(a[:,0]-.12).clamp(max=0).square().sum()
        loss+=3*(mag-1).square().sum()+4*((bend-2.57).clamp(min=0).square()+(.055-bend).clamp(min=0).square()).sum()
        loss.backward()
        return loss.item(),X.grad.numpy().ravel().copy()
    fit=minimize(evaluate,X.detach().numpy().ravel().copy(),jac=True,method='L-BFGS-B',options={'maxiter':135,'maxcor':7,'ftol':2e-8})
    par=fit.x.reshape(-1,5)
    np.save(save,par)
    print('arm optimizer',j,fit.fun,fit.nit)
    return par

def build(j,again=False):
    save=WD/f'fit{j}.npy'
    par=fit(j,save) if again or not save.exists() else np.load(save)
    pose=clean(R.from_quat(par[:,:4]),1.16)
    bend=clip(smooth(par[:,4],1.07),.035,2.60)
    # Account for the width of the bell skirt at the lowest wrist positions.
    rel=pose.apply([0,-2.98,0])+(pose*rx(-bend)).apply([0,-2.96,0])
    space=clip((rel[:,0]+1.90)/5.8,0,.41)
    space*=ease((-rel[:,1]-4.12)/1.13)*ease((2.55-abs(rel[:,2]))/1.08)
    pose=rz(-smooth(space,1.6))*pose
    side='右左'[j]
    def put(name,rot):bones[side+name]=reflect(rot,j)
    bind=rz(deg(-54.5))
    local=pose.apply([0.,-1.,0.])
    elevation=np.arccos(clip(-local[:,1],-1,1))
    clavicle=turn(smooth(local[:,2]*.108,1.35))*rz(-.103*np.maximum(elevation-.57,0))
    put('肩',clavicle)
    put('腕',clavicle.inv()*pose*bind.inv())
    put('ひじ',bind*rx(-bend)*bind.inv())
    M=1-2*j
    lower=pose*rx(-bend)
    k=112-j*21
    # Hand motion is inferred independently from the wrist to the metacarpals.
    palm=pts[:,[k+5,k+9,k+13]].mean(1)-pts[:,k]
    palm_xy=palm*[1,-1]/(scale[:,None]*43)
    wv=world[:,[18-j,20-j]].mean(1)-world[:,16-j]
    hand3=unit(rows(palm_xy,clip(wv[:,2]/.1,-1,1))+.0001)
    guess=lower.inv().apply(torso.inv().apply(hand3)*[M,1,1])
    thumb=(pts[:,k+5]-pts[:,k+17])*[1,-1]/(scale[:,None]*32)
    thumb_local=lower.inv().apply(torso.inv().apply(rows(thumb,zero))*[M,1,1])
    reliability=ease((rt[:,[k+5,k+9,k+17],2].mean(1)-1.4)/2.6)
    twist=clip(smooth(np.arctan2(thumb_local[:,0],np.maximum(.24,thumb_local[:,2]))*reliability,2.9),-1.2,1.25)
    twist*=.90
    vector=turn(-twist).apply(guess)
    flex=clip(smooth(np.arctan2(vector[:,0],np.maximum(.42,-vector[:,1]))*reliability,2.35),-.69,.68)
    dev=clip(smooth(np.arctan2(vector[:,2],np.maximum(.49,-vector[:,1]))*reliability,2.35),-.4,.4)
    put('手捩',bind*turn(twist)*bind.inv())
    put('手首',bind*rx(-dev)*rz(flex)*bind.inv())
    # Finger curls are estimated from the bend of each digit in the image.
    # Use a relaxed splay when the hand turns edge-on or is blurred.
    shapes={}
    curl=[]
    for h in [5,9,13,17]:
        joints=pts[:,k+h:k+h+4]
        reach=norm(joints[:,-1]-joints[:,0])
        chord=np.sum(norm(np.diff(joints,axis=1)),axis=1)
        curl.append(clip((1-reach/(chord+.2))*1.06+.075,.05,.88))
    grip=clip(smooth((np.mean(curl,axis=0)*reliability+.20*(1-reliability)),1.94),.07,.6)
    dummy=np.tile(np.asarray(rig.REST_R),(n,1))
    dummy[:,7]=grip
    # Follow the independent bend of each digit. Foreshortened observations
    # fall back to a relaxed hand rather than a sudden closed fist.
    shapes['keys']={s:smooth(clip((g-.118)*1.68,0,1)*reliability,1.8) for s,g in zip('人中薬小',curl)}
    shapes['point']=smooth(clip((np.mean(curl[1:],axis=0)-curl[0]-.095)*2.85,0,1)*reliability,1.8)
    temp={}
    rig.arm(side,dummy,np.zeros((n,3)),zero,temp,shapes)
    for key,q in temp.items():
        if '指' in key:bones[key]=R.from_quat(q)
    print(side,'elbow',np.degrees(np.percentile(bend,[0,50,100])).round(1))

def hand_clearance():
    # Estimate a small shoulder correction from the first PMX pass. Preserve
    # the choreography and keep the projection close to the captured silhouette.
    data=WD.parent/'renders'/f'test{ID}'/'facts.json'
    cache=WD/'corrections.npy'
    if not data.exists() and not cache.exists():return
    if data.exists():
        trace=np.array(json.loads(data.read_bytes())['trace']).reshape(-1,28,3)
        if len(trace)!=n:return
        arm=trace[:,2:4]-trace[:,18:20]
        diff=trace[:,2]-trace[:,3]
        steer=np.zeros_like(arm)
        # Keep one ordering for the whole impact window instead of flipping it at contact.
        for a,b in np.flatnonzero(np.diff(np.r_[0,norm(diff)<.081,0])).reshape(-1,2):
            if norm(diff[a:b]).min()>.063:continue
            d=slice(max(0,a-5),min(n,b+5))
            v=unit(arm[d])
            p=diff[d]
            basis=torso[(a+b)//2].as_matrix().T
            candidates=np.array([*basis,*-basis,*(basis+np.roll(basis,1,0)),*(-basis-np.roll(basis,1,0))])
            best=0
            for direction in unit(candidates):
                w=ease((.105-norm(p))/.085)
                inc=direction-dot(v,direction)[:,:,None]*v
                margin=.066 if ID==13 else .048
                extra=inc*np.array([1,-1])[None,:,None]*w[:,None,None]*margin
                test=norm(p+extra[:,0]-extra[:,1])
                score=test.min()+.15*np.minimum(test,.08).mean()
                if score>best:best=score;chosen=extra
            steer[d]+=chosen
        for j in [0,1]:
            for i in [2+j,6+j]:
                diff=trace[:,i]-trace[:,1]
                gap=norm(diff)
                move=unit(diff+torso.apply([0,.003,.032]))*clip(.134-gap,0,.076)[:,None]
                if ID in (11,12):
                    # At the cheek pose keep the fingers in front of the face,
                    # even when the monocular depth swaps front and back.
                    w=ease((.12-gap)/.065)
                    front=torso.apply([0.,0.,1.])
                    move=move*(1-w[:,None])+front*(w*clip(.16-dot(diff,front),0,.17))[:,None]
                steer[:,j]+=move*(.9 if i==2+j else .62)
        rot=np.cross(arm,smooth(steer,1.7))/np.maximum(norm(arm)**2,.046)[:,:,None]
        rot/=np.maximum(1,norm(rot)/.25)[:,:,None]
        correction=np.stack([torso.inv().apply(rot[:,j]) for j in (0,1)],axis=1)
        np.save(cache,correction)
    else:correction=np.load(cache)
    for j,side in enumerate('右左'):
        name=side+'腕'
        shoulder=bones[side+'肩']
        bones[name]=shoulder.inv()*R.from_rotvec(correction[:,j])*shoulder*bones[name]

def export():
    pos=roots()
    for j in range(2):build(j,'--fit' in sys.argv)
    hand_clearance()
    # Bound isolated tracking spikes, retaining direction and endpoint timing.
    for k,r in list(bones.items()):
        if '指' in k:continue
        for _ in range(4):
            step=(r[1:]*r[:-1].inv()).magnitude()
            limit=deg(20 if 'センター' in k else 16)
            strength=smooth(maximum_filter1d(clip((np.r_[step,0.]-limit)/deg(8),0,1),5),1.3)
            if strength.max()<.002:break
            r=blend(r,clean(r,1.62),strength)
        bones[k]=r
    # Smooth root motion during camera edits and keep the keyframe times unchanged.
    pos=smooth(pos,1.1)
    f=np.arange(0,n,2)
    tracks={}
    for k,r in bones.items():
        v=np.degrees((r[1:]*r[:-1].inv()).magnitude())
        if v.max()>13:print(k,round(v.max(),2),'at',round(secs[v.argmax()],2))
        tracks[k]=r.as_quat()[f].copy()
    data=rig.encode(SimpleNamespace(end=n-1,eyes=[],posture='dance'),
                    leg_solver=lambda *_:({},{'センター':pos[f]}),track_builder=lambda *_:(f,tracks))
    p=WD.parent/'clips';p.mkdir(exist_ok=True)
    (p/f'{ID}.vmd').write_bytes(data)
    (WD/'index.json').write_text(json.dumps([dict(id=ID,frames=n-1,start=start,stop=stop,sha256=hashlib.sha256(data).hexdigest())]))
    print('bytes',len(data))

if __name__=='__main__':export()
