"""Last pass against the interpolated take, preserving unedited channels byte-for-byte."""
from common import *
from audit import audit,gap
from footwork import align_axis
from anchors import anchor_adjust
import shutil
from scipy.ndimage import minimum_filter1d

def steer(q,w,s,omega):
    key=s+'腕'
    q[key]=R.from_rotvec(w[parents[key]].inv().apply(omega))*q[key]

def torso_space(q,p):
    # Smooth, conservative trunk envelope. Distinguish an intentional arm
    # behind the waist from one travelling across the chest.
    names=['腰','頭','上半身2']+[s+k for s in sides for k in ('足','腕','ひじ','手首','中指２','人指先','小指先','親指先')]
    for rep in range(2):
        z,w=fk(q,p,names)
        origin=(z['右足']+z['左足'])/2
        up=unit(z['上半身2']-origin)
        for j,s in enumerate(sides):
            knots=np.stack([z[s+k] for k in ('手首','中指２','人指先','小指先','親指先')],axis=1)
            l=knots-origin[:,None]
            y=dot(l,up[:,None])
            radial=l-y[:,:,None]*up[:,None]
            radius=np.interp(y,[-.47,-.28,-.11,.03,.15,.305,.405,.50],[.18,.241,.18,.136,.112,.14,.11,.05])
            radius+=np.array([.044,.018,.008,.008,.008])
            deficit=np.maximum(radius-norm(radial),0)*ease((.445-y)/.121)*ease((y+.5)/.18)
            aim=radial[:,0]+.6*radial[:,1]
            fallback=w['上半身2'].apply([-.65 if j==0 else .65,0,.45])
            d=unit(smooth(aim,2.)+.045*fallback)
            r=knots-z[s+'腕'][:,None]
            target=unit(radial+.15*d[:,None])
            correction=np.cross(r,target)*deficit[:,:,None]/(.026+dot(r,r))[:,:,None]
            amp=deficit.max(1)
            k=deficit.argmax(1)
            swing=correction[np.arange(len(k)),k]
            swing=plan(swing,1.,7.,3.)
            steer(q,w,s,bounded(swing,.133))
    protect(q,p)
    resolve(q,p,True)

def separate(q,p):
    # Choose the same escape direction through a whole hand crossing.
    names=[s+k for s in sides for k in ['腕','手首']+[d+'指先' for d in digits]]
    grid=unit(np.array([[i,j,k] for i in (-1.,0.,1.) for j in (-1.,0.,1.) for k in (-1.,0.,1.) if i or j or k]))
    for rep in range(2):
        z,w=fk(q,p,names)
        err=gap(z)
        if min(err)>.011:break
        changes=np.zeros((2,len(p),3))
        for lo,hi in windows(maximum_filter1d((err<.013).astype(int),7)):
            if err[lo:hi].min()>.010:continue
            idx=slice(lo,hi);t=np.arange(lo,hi);env=ease(np.minimum(t-lo+1,hi-t)/4)
            points=[np.stack([z[s+d+'指先'][idx] for d in digits],axis=1) for s in sides]
            trial=[]
            for j,s in enumerate(sides):
                anchor=z[s+'腕'][idx];lever=points[j].mean(1)-anchor
                omega=np.cross(lever[None],grid[:,None]*(1-2*j))*(.0105/(.01+dot(lever,lever)))[None,:,None]*env[None,:,None]
                cloud=points[j][None]+np.cross(omega[:,:,None],points[j][None]-anchor[None,:,None])
                trial.append((omega,cloud))
            ds=norm(trial[0][1][:,:,:,None]-trial[1][1][:,:,None,:])
            score=ds.min((1,2,3))
            best=score.argmax()
            if score[best]>err[idx].min()+.0005:
                for j in range(2):changes[j,idx]=trial[j][0][best]
        for j,s in enumerate(sides):steer(q,w,s,smooth(changes[j],.82))

def channel_merge(raw,baked,changed):
    def keys(src):return np.frombuffer(src,dtype=dt,count=int.from_bytes(src[50:54],'little'),offset=54)
    old=keys(raw);new=keys(baked);take=np.array([k.encode('cp932') for k in changed])
    combined=np.r_[old[~np.isin(old['name'],take)],new[np.isin(new['name'],take)]]
    return raw[:50]+len(combined).to_bytes(4,'little')+combined.tobytes()+raw[54+old.nbytes:]

def kneel(q,p):
    # The opening has three contacts: the right knee and both shoes. Hold
    # the feet fixed, solve pelvis height, and release the pole on the rise.
    from polish import solve
    z,w=fk(q,p)
    end=166;sl=slice(0,end)
    root=w['センター'][sl]
    hold=1-ease((np.arange(end)-120)/44)
    knees={};targets={}
    for s in sides:
        targets[s]=z[s+'足首'][sl]-z[s+'足'][sl]
        plane=z[s+'ひざ'][sl]-z[s+'足'][sl]
        if s=='右':
            x=z[s+'ひざ'][sl,0]
            plane[:,0]+=(np.median(x[:120])-x)*.95*hold
        knees[s]=root.inv().apply(plane)
    def pose(s,drop):
        aim=targets[s].copy();aim[:,1]+=drop
        a,b=offsets[s+'ひざ'],offsets[s+'足首']
        dest=bounded(root.inv().apply(aim)/scale,norm(a)+norm(b)-.0001)
        return solve(a,b,dest,knees[s])
    drop=np.zeros(end)
    for _ in range(4):
        hip,_=pose('右',drop)
        contact=z['右足'][sl,1]+(root*hip).apply(offsets['右ひざ']*scale)[:,1]-.055
        drop=np.clip(contact,0,.134)
    drop=smooth(drop,1.5)*hold
    p[sl,1]-=drop/(scale*units)
    for s in sides:
        hip,bend=pose(s,drop)
        q[s+'足'][sl]=hip;q[s+'ひざ'][sl]=bend
        q[s+'足首'][sl]=(root*hip*bend).inv()*w[s+'足首'][sl]

def finish(i, *, fresh=False):
    c=items[i];path=RUN/'clips'/f'{i}.vmd'
    temp=RUN/'clips'/f'tmp{i}.vmd';bkp=RUN/'raw'/path.name;bkp.parent.mkdir(exist_ok=True)
    if fresh or not bkp.exists():shutil.copyfile(path,bkp)
    raw=bkp.read_bytes()
    q,p,info=decode(i,bkp)
    changed=['センター']
    if i==12:
        kneel(q,p)
        changed.extend([s+k for s in sides for k in ['足','ひざ','足首']])
    if i==5:
        # Only a waist-up reference is available. Hold both ankles at the
        # stage marks of the authored take. Dampen unsupported heel swivels
        # while retaining enough roll to follow large torso turns.
        old,p,_=decode_take(c)
        z0,w0=fk(old,p)
        for side in sides:
            for k in ['足','ひざ','足首']:q[side+k]=old[side+k]
            key=side+'足首';w0foot=w0[key]
            mean=R.from_quat(np.median(aligned(w0foot),axis=0))
            swing=(mean.inv()*w0foot).as_rotvec()
            swing=plan(swing,1.,28.,5.)
            compensation=np.clip(-.70*swing[:,1],-.29,.29)
            q[key]=q[key]*R.from_euler('y',compensation)
        p[:,1]+=.0106/(scale*units)
        changed.extend([s+k for s in sides for k in ['足','ひざ','足首']])
    if i!=1:
        torso_space(q,p)
        separate(q,p)
        changed.extend([s+'腕' for s in sides])
    z,w=fk(q,p,['右足首','左足首'])
    base,orig,_=decode_take(c)
    initial=clearance(*fk(base,orig,['右足首','左足首'])).min(1)
    current=clearance(z,w).min(1)
    # Keep jumps from the reference. Lower excess air only where the old
    # foot should be on the ground; avoid lowering adjacent grounded keys.
    margin=np.maximum(current-np.maximum(initial,.0014),0.)
    drop=np.minimum(margin,.047)
    drop=np.minimum(smooth(drop,1.27),np.maximum(current-.0008,0))
    p[:,1]-=drop/(scale*units)
    for _ in range(5):
        save(i,q,p,info,temp)
        baked=channel_merge(raw,temp.read_bytes(),changed)
        temp.write_bytes(baked)
        check,center,_=decode(i,temp)
        gapY=clearance(*fk(check,center,['右足首','左足首'])).min(1)
        if gapY.min()>=.00012:break
        p[:,1]+=maximum_filter1d(np.maximum(.00054-gapY,0),3)/(scale*units)
    assert gapY.min()>=0
    temp.replace(path)
    audit(i)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        for _ in pool.map(finish,list(map(int,sys.argv[1:])) or list(items)):pass
