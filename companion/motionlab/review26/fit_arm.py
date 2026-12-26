"""Refit humeral direction, elbow fold and forearm roll on both sides of a suspect interval."""
from measure_arm import *
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter1d as gauss
from audit import gap
import torch as T
T.set_num_threads(1)
T.set_default_dtype(T.float64)
D=np.pi/180
def suspect(d):
    # Rotations are relative to the chest, so whole-body pirouettes don't trigger this.
    return ((abs(d['roll'])>114)|(d['a24']>145)|(d['a45']>191)|(d['a75']>246)|
            (d['p18']>168)|(d['p30']>224)|(d['pair']>215)|(d['palm']>27)|(d['lat']<-.70))
def basis(n,pole):
    return np.stack((n,pole,np.cross(n,pole)),axis=-1)
def convert(q,s):
    sign=1 if s=='左' else -1
    u,v=along(s)
    h=unit(np.median(unit(q[s+'ひじ'].as_rotvec()),0))
    t=unit(np.array([sign*.81411552,-.58070296,0.]))
    A=q[s+'肩']*q[s+'腕']
    n=A.apply(u);r=limb(q,s)
    local=n[:,1:]/np.maximum(1+n[:,:1]*sign,1e-7)
    values=np.column_stack([local,r['roll']*D,q[s+'ひじ'].as_rotvec()@h,q[s+'手捩'].as_rotvec()@t*sign])
    return values,(sign,u,v,h,t,basis(u,unit(np.cross(h,u))))
def rebuild(x,params):
    sign,u,v,h,t,base=params
    y,z,a,b,tw=x.T
    l=1+y*y+z*z;ny=2*y/l;nz=2*z/l;nx=2/l-1
    n=np.column_stack([sign*nx,ny,nz])
    f=np.column_stack([-sign*nz,-y*nz,1-z*nz])
    pole=np.cos(a[:,None])*f+sign*np.sin(a[:,None])*np.cross(n,f)
    A=R.from_matrix(basis(n,pole)@base.T)
    return A,R.from_rotvec(h*b[:,None]),R.from_rotvec(t*(tw*sign)[:,None])
def limits(d):
    return [round(float(np.max(np.abs(d[k]))),1) for k in ('roll','step','a24','a45','a75','p18','p30','palm','pair')]
def active(d):
    bad=suspect(d)
    # Include the entire transition even when a winding crosses zero in the middle.
    return maximum_filter1d(bad.astype(int),41)>0
def tensor(a):return T.as_tensor(np.ascontiguousarray(a),dtype=T.float64)
def sq(a):return a.square().sum()
def length(a):return T.linalg.vector_norm(a,dim=-1)
def pos(a):return T.relu(a)
def speedloss(ang,cap):
    return sq(pos(ang.abs()-cap*D))
def mat(axis,ang):
    x,y,z=axis
    K=tensor([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    return T.eye(3)+T.sin(ang)[:,None,None]*K+(1-T.cos(ang))[:,None,None]*(K@K)
@lru_cache(None)
def sdf():return tensor(field()[0].copy())[None,None]
def clearance_loss(x,r):
    dims=tensor(np.array(field()[0].shape)-1)
    g=((x-tensor(origin))*(2./step)/dims-1.).flip(2)
    y=T.nn.functional.grid_sample(sdf(),g[None,None],mode='bilinear',padding_mode='border',align_corners=True)[0,0,0]
    return sq(pos(r+.007-y))
def optimize(q,p,z,w,s,debug=False):
    vals,params=convert(q,s)
    sign,u,v,h,t,bind=params
    A,E,W=rebuild(vals,params)
    assert np.max((A.inv()*(q[s+'肩']*q[s+'腕'])).magnitude())<1.e-4
    d=limb(q,s);bad=active(d)
    if not bad.any():return []
    # Work inside expanded runs. Keep at least two anchor samples at every internal edge.
    where=np.flatnonzero(maximum_filter1d(bad.astype(int),7))
    weight=gauss(maximum_filter1d(suspect(d).astype(float),27),3.25)
    weight[~bad]=0
    n0=len(p)
    a,r=points(z,w,s)
    body=w['上半身2']
    root=body.inv().apply(z[s+'腕']-z['上半身2'])
    head=body.inv().apply(z['頭']+w['頭'].apply([0,.078,.012])-z['上半身2'])
    # Project the old elbow pole only in singular or deeply inverted poses.
    prior=vals.copy()
    prior[:,:2]=bounded(prior[:,:2],2.1)
    angle=vals[:,2];reliable=(abs(angle)<107*D)&(d['lat']>-.64)
    t0=np.arange(len(angle))
    robust=np.interp(t0,t0[reliable],angle[reliable]) if reliable.any() else np.zeros(len(angle))
    coeff=ease((abs(angle)/D-93)/34)
    prior[:,2]=np.clip(angle*(1-coeff)+robust*coeff,-103*D,94*D)
    # When the upper arm points back through the opposite shoulder, the
    # lateral chart has a pole. Infer the sweep from nearby valid poses.
    invalid=(d['lat']<-.48)
    bypass=gauss(maximum_filter1d(invalid.astype(float),13),3.2)
    keep=(maximum_filter1d(invalid.astype(int),11)==0)
    if invalid.any() and keep.sum()>2:
        for k in range(3):
            safe=np.interp(t0,t0[keep],prior[keep,k])
            prior[:,k]+=bypass*(safe-prior[:,k])
        # For a real cross-body reach the elbow clears the face, then
        # the hand moves across the chest. Don't follow a through-neck fit.
        prior[:,1]+=bypass*np.clip(.53-prior[:,1],0,.94)
        prior[:,0]+=bypass*np.clip(.3*(a[:,6,1]-.09)-prior[:,0],-.37,.37)
    prior[:,2]=gauss(prior[:,2],2.25)
    prior[:,:2]=gauss(prior[:,:2],1.24,axis=0)
    prior[:,3:]=gauss(prior[:,3:],1.22,axis=0)
    trust=tensor((1.-.966*bypass)[where,None])
    # Canonical pole plus the actual bind vectors reproduce the old skeleton exactly.
    # Distal samples use their old local coordinates. The finger curls stay unchanged.
    fore=A*E*W
    ix=where
    indices=[0,2,4,5,6,8,10,14,16,19,23,26,30,33,37,40,44]
    arms=tensor((offsets[s+'腕捩']+offsets[s+'ひじ'])*scale)
    distal=tensor(((a[:,indices]-a[:,0:1])@fore.as_matrix())[ix])
    rad=tensor(r[indices])
    wrist0=tensor(a[ix,6]);elbow0=tensor(a[ix,0]);palm0=tensor(a[ix,8]);org=tensor(root[ix])
    n_orig=tensor(A.apply(u)[ix]);tip0=tensor(a[ix,30])
    head0=tensor(head[ix,None]);headgap=tensor(np.minimum(.118,norm(a[ix][:,indices]-head[ix,None])-r[indices]-.003))
    oldrot=tensor((fore*q[s+'手首']).as_matrix()[ix])
    handrot=tensor(q[s+'手首'].as_matrix()[ix])
    tf=tensor(bind.T);input0=tensor(vals[ix])
    mask=tensor(weight[ix,None]);bias=tensor([.31,.31,1.,.61,.78])
    init=(prior[ix]-vals[ix])/bias.numpy()
    mask1=tensor((np.diff(ix)==1).astype(float))
    mask2=mask1[1:]*mask1[:-1]
    ranges=[(k,tensor((ix[k:]-ix[:-k]==k).astype(float))) for k in [8,14,21,29,39,55] if len(ix)>k]
    rough=tensor(prior[ix])
    def evaluate(var):
        var=T.tensor(var.reshape(-1,5),requires_grad=True)
        x=input0+var*mask*bias
        y,z,a1,b,tw=x.unbind(1)
        inv=2/(1+y*y+z*z)
        ny=y*inv;nz=z*inv;nx=inv-1
        n=T.stack((sign*nx,ny,nz),1)
        f=T.stack((-sign*nz,-y*nz,1-z*nz),1)
        pole=T.cos(a1[:,None])*f+sign*T.sin(a1[:,None])*T.linalg.cross(n,f)
        b1=T.stack((n,pole,T.linalg.cross(n,pole)),2)@tf
        b2=b1@mat(h,b)@mat(t,tw*sign)
        el=org+b1@arms
        cloud=el[:,None]+distal@b2.transpose(1,2)
        wr=cloud[:,4]
        forepoints=el[:,None]+(wr-el)[:,None]*tensor([0.,.44,.82,.92])[:,None]
        cloud=T.cat([forepoints,cloud[:,4:]],dim=1)
        palm=b2@handrot
        # Preserve endpoint rhythm, especially at a stopped palm. Prefer a natural
        # elbow over reproducing the silhouette of a reversed elbow.
        loss=22*sq((wr-wrist0)*trust)+10*sq((el-elbow0)*trust)+7*sq((cloud[:,5]-palm0)*trust)+4*sq((cloud[:,10]-tip0)*trust)
        loss+=.45*sq((x-rough)*(1-trust))+2.5*sq((wr[:,:2]-wrist0[:,:2])*(1-trust))
        loss+=.029*sq(palm-oldrot)+.038*sq(tw-input0[:,4])+.061*sq(b-input0[:,3])
        loss+=.0002*sq(var)+.035*sq(pos(-nx-.30))+.24*sq(pos(-n[:,2]-.46))
        loss+=6*sq(pos(-nx-.64))+7*sq(pos(-n[:,2]-.815))
        loss+=8*sq(pos(-a1-109*D))+8*sq(pos(a1-99*D))
        loss+=19*sq(pos(b-143*D))+15*sq(pos(.045-b))+11*speedloss(tw,71.8)
        # Relative motion of a material point on the humerus, independent of
        # world yaw. A straight elbow must not allow the forearm to spin.
        hum=sign*(T.linalg.cross(pole[:-1],pole[1:])*n[:-1]).sum(1)*mask1
        foreaxis=b2@tensor(v)
        axes=T.linalg.cross(palm[:-1].transpose(1,2),palm[1:].transpose(1,2)).sum(1)*.5
        spin=sign*(axes*foreaxis[:-1]).sum(1)*mask1
        speed=length(b1.diff(dim=0).flatten(1))*(.7071*mask1)
        palmspeed=length(palm.diff(dim=0).flatten(1))*(.7071*mask1)
        db=b.diff()*mask1;dt=tw.diff()*mask1
        # Land in the same continuous fold plane even near full reach.
        chart=x[:,:2].diff(dim=0)*mask1[:,None]
        rollstep=a1.diff()*mask1
        loss+=.25*sq(rollstep)+.21*sq(chart)+3.4*speedloss(rollstep,10)+.9*sq(pos(length(chart)-.185))
        loss+=1.15*sq(rollstep.diff()*mask2)+1.*sq(chart.diff(dim=0)*mask2[:,None])
        loss+=.20*sq(hum)+.053*sq(spin)+.041*sq(speed)+.013*sq(palmspeed)
        loss+=6.2*speedloss(hum,7.65)+10.*speedloss(speed,10.8)+2*speedloss(palmspeed,21.2)
        loss+=3.*speedloss(db,11.5)+2.2*speedloss(dt,9.)+1.*speedloss(spin,14.)
        loss+=2.0*sq((b1.diff(n=2,dim=0)*mask2[:,None,None]))+.51*sq(palm.diff(n=2,dim=0)*mask2[:,None,None])
        loss+=1.3*sq(db.diff()*mask2)+1.5*sq(dt.diff()*mask2)
        for speed,sizes in ((hum,[60,90,115,132,147,169]),(spin,[98,130,152,175,194,229]),(hum+dt,[100,136,163,192,220,254])):
            run=T.cat([T.zeros(1),speed.cumsum(0)])
            for (width,m),cap in zip(ranges,sizes):
                loss+=.77*speedloss((run[width:]-run[:-width])*m,cap)
        loss+=284*clearance_loss(cloud,rad)+58*sq(pos(headgap+rad-length(cloud-head0)))
        loss.backward()
        return float(loss.detach()),var.grad.numpy().ravel()
    opt=minimize(evaluate,init.ravel(),method='L-BFGS-B',jac=True,options=dict(maxiter=99,maxcor=8,ftol=1e-8))
    val=vals.copy();val[ix]+=opt.x.reshape(-1,5)*weight[ix,None]*bias.numpy()
    val[:,2]=np.clip(val[:,2],-113*D,108*D)
    val[:,3]=np.clip(val[:,3],.028,149*D);val[:,4]=np.clip(val[:,4],-76*D,76*D)
    # Interpolate in the fold plane rather than across a quaternion antipode.
    for _ in range(8):
        A,E,W=rebuild(val,params)
        excess=np.maximum.reduce([np.r_[turn_speed(A),0]/13.6,np.r_[turn_speed(E),0]/13.8,np.r_[turn_speed(W),0]/11.4,
                                 np.r_[turn_speed(A*E*W*q[s+'手首']),0]/28])
        m=maximum_filter1d(ease((excess-.98)*4.5),8)
        if m.max()<.01:break
        val+=gauss(m,1.8)[:,None]*weight[:,None]*(gauss(val,1.72,axis=0)-val)
    A,E,W=rebuild(val,params)
    for key,target in [(s+'腕',q[s+'肩'].inv()*A),(s+'ひじ',E),(s+'手捩',W)]:
        q[key][bad]=target[bad]
    if debug:print(s,len(ix),opt.nit,limits(d),limits(limb(q,s)),flush=True)
    return [s+k for k in ('腕','ひじ','手捩')]
