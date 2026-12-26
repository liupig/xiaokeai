"""Collision against horizontal hulls of the actual PMX bodice, in chest-local metres."""
from studio import *
from common import *
from finish import channel_merge,separate
from audit import audit
from scipy.ndimage import distance_transform_edt,map_coordinates,gaussian_filter,maximum_filter1d
from scipy.spatial import ConvexHull
from scipy.interpolate import PchipInterpolator
from functools import lru_cache
import shutil

step=.0035
origin=np.array([-.24,-.245,-.249])
def prepare():
    data=json.loads((DIR25/'rig.json').read_bytes())['skins']
    xyz=np.vstack([np.array(data['near:'+k]) for k in ['上半身2','上半身']])[:,:3]*scale
    # Geometry is stored in the rest coordinate system. Keep both sides of
    # the bow, front panel and back. Exclude loose hair and moving sleeves.
    q={k:R.identity(1) for k in ['全ての親','センター']}
    ref=fk(q,np.zeros((1,3)),['上半身2'])[0]['上半身2'][0]
    xyz-=ref
    A,B,C=[origin[k]+np.arange(n)*step for k,n in enumerate([139,143,143])]
    X,Z=np.meshgrid(A,C,indexing='ij')
    mask=np.zeros((len(A),len(B),len(C)),bool)
    for k,y in enumerate(B):
        if y<-.176 or y>.209:continue
        section=xyz[abs(xyz[:,1]-y)<.009][:,[0,2]]
        if len(section)<6:continue
        hull=ConvexHull(section)
        region=np.ones_like(X,dtype=bool)
        for nx,nz,d in hull.equations:region&=nx*X+nz*Z+d<=0
        mask[:,k]=region
    # Round voxel stair steps to keep the gradient continuous in motion.
    phi=gaussian_filter((distance_transform_edt(~mask)-distance_transform_edt(mask))*step,1.12)
    fields=np.asarray([phi,*np.gradient(phi,step)],dtype=np.float32)
    np.save(DIR25/'bodice.npy',fields)
    print('bodice',ref.round(4),len(xyz),'vertices',mask.sum(),flush=True)

@lru_cache(None)
def field():return np.load(DIR25/'bodice.npy')
def points(z,w,s):
    # Probe the wrist and cuff, across the heel of the hand and along
    # every phalanx. The first six samples are on the forearm and sleeve.
    wrist=z[s+'手首'];elbow=z[s+'ひじ']
    buf=[];rad=[]
    def add(x,r):buf.append(x);rad.append(r)
    for a,r in zip([0,.22,.44,.65,.82,.92,1],[.036,.037,.036,.038,.043,.043,.031]):
        add(elbow+(wrist-elbow)*a,r)
    for name in ('人指１','中指１','小指１'):
        add((wrist+z[s+name])*.5,.023)
    for d in digits:
        chain=[s+d+'指'+k for k in ('０１２先' if d=='親' else '１２３先')]
        for j,key in enumerate(chain):
            add(z[key],[.016,.011,.009,.008][j])
            if j:add(.5*(z[key]+z[chain[j-1]]),[0,.012,.010,.009][j])
    local=(np.stack(buf,1)-z['上半身2'][:,None])@w['上半身2'].as_matrix()
    return local,np.array(rad)
def sample(cloud,radii):
    # Avoid extrapolating the signed distance outside the sampled box.
    mask=(np.abs(cloud[:,:,[0,2]])<.220).all(2)&(cloud[:,:,1]>-.234)&(cloud[:,:,1]<.246)
    value=np.full(mask.shape,.25)
    if mask.any():value[mask]=map_coordinates(field()[0],((cloud[mask]-origin)/step).T,order=1,mode='nearest')
    return value-radii
def nearest(cloud,radii):
    d=sample(cloud,radii)
    j=d.argmin(1);row=np.arange(len(d))
    return d[row,j],cloud[row,j],j
def grad(p):
    xyz=((p-origin)/step).T
    return unit(np.stack([map_coordinates(a,xyz,order=1,mode='nearest') for a in field()[1:]],axis=-1))

def measure(q,p):
    z,w=frames(q,p)
    data=[]
    for s in sides:
        a,r=points(z,w,s)
        d=sample(a,r)
        data.append(np.column_stack([d.min(1),d[:,6:].min(1),d[:,10:].min(1)]))
    return np.stack(data,axis=1)
def stats(arr):
    return dict(contactFrames=int((arr[:,:,0].min(1)<0).sum()),handFrames=int((arr[:,:,1].min(1)<0).sum()),
       fingerFrames=int((arr[:,:,2].min(1)<0).sum()),deepFrames=int((arr[:,:,1].min(1)<-.01).sum()),minimumMm=round(arr[:,:,0].min()*1000,2),handMinMm=round(arr[:,:,1].min()*1000,2))
def depth(c,w,s,guard=True):
    # MediaPipe world depth is useful only for persistent, visible passes.
    # Distinguish a back-facing dancer from a hand behind that dancer.
    v=c['track']
    folder=DIR25.parent/f'v{v}'
    if v!=14:folder=folder/str(c['take'])
    if not (folder/'mp.npy').exists():return np.zeros(c['frames']+1)
    a=np.load(folder/'mp.npy')
    t=c['offset']+(np.r_[c['warp'][:c['frames']],c['warp'][-1]] if c.get('warp') else np.arange(c['frames']+1))/30
    idx=np.clip(np.rint((t-(6 if v==14 else 0))*(30 if v==14 else 15)).astype(int),0,len(a)-1)
    a=a[idx];j=0 if s=='右' else 1
    d=(a[:,16-j,4:7]-a[:,11:13,4:7].mean(1))*[1,-1,-1]
    if c['reverse']:d[:,[0,2]]*=-1
    ok=(a[:,16-j,3]>.62)&np.isfinite(d).all(1)
    if guard:
        from tracking import check
        ok&=check(c['id'])[4][idx]
    return smooth(np.where(ok,w['上半身2'].inv().apply(d)[:,2],0.),3.)

def envelope(a,r,t,s,c,w):
    # Select a route for each continuous pass. Require sustained evidence
    # for changing sides, rather than flipping at an occluded wrist.
    wrist=a[:,6];palm=a[:,8];x=.55*wrist+.45*palm
    visible=(abs(x[:,0])<.177)&(x[:,1]>-.19)&(x[:,1]<.23)
    side=1 if s=='左' else -1
    mp=depth(c,w,s,not t.get("unchecked"))
    score=smooth(.74*x[:,2]+.26*np.clip(mp,-.18,.25)+.023,3.2)
    rear=(score<-.033)&((x[:,2]<-.045)|(mp<-.065))
    rear=smooth(rear.astype(float),3.15)>.44
    hand=np.ones(len(a))
    for l,h in windows(maximum_filter1d(visible.astype(int),7)):
        if h-l<3:continue
        v=score[l:h]
        if np.mean(rear[l:h])>.58:hand[l:h]=-1
        elif min(v)<-.062:
            hand[l:h]=np.where(rear[l:h],-1,1)
    # In the wide back pose one hand traces the back of the waist.
    for start,end,arm in t.get('behind',[]):
        if arm==s:
            secs=c['offset']+np.arange(len(a))/30
            hand[(secs>=start)&(secs<=end)]=-1
    return hand
if __name__=='__main__' and sys.argv[1]=='setup':prepare()

def route(q,p,c,s,rounds=14,pad=.008):
    z,w=frames(q,p)
    body=w['上半身2']
    cloud,radii=points(z,w,s)
    config=json.loads((Path(__file__).with_name('takes.json')).read_bytes()).get(str(c['id']),{})
    route=envelope(cloud,radii,config,s,c,w)
    n=len(p); row=np.arange(n)
    arm=body.inv().apply(z[s+'腕']-z['上半身2'])
    elbow=cloud[:,0]
    axis=unit(q[s+'ひじ'].as_rotvec())
    hinge=body.inv().apply(w[s+'ひじ'].apply(axis))
    depth0=cloud[:,8,2].copy()
    angle=q[s+'ひじ'].magnitude()
    side=1. if s=='左' else -1.
    d=np.zeros((n,4))
    # Samples rotate about the anatomical shoulder and the elbow hinge.
    # Never translate a wrist, scale a limb or reflect through the torso.
    def trial():
        A=R.from_rotvec(d[:,:3])
        H=R.from_rotvec(hinge*d[:,3,None])
        after=(cloud-elbow[:,None])@H.as_matrix().transpose(0,2,1)
        out=arm[:,None]+(after+(elbow-arm)[:,None])@A.as_matrix().transpose(0,2,1)
        return out,arm+A.apply(elbow-arm),A.apply(hinge)
    # Do not push natural rear passes toward the front. Resolve ambiguous
    # contacts from the entire sweep; let the elbow go outward on its side.
    for k in range(rounds):
        out,el,ax=trial()
        gap,pt,ix=nearest(out,radii)
        delta=np.maximum(pad-gap,0.)
        if delta.max()<.0006:break
        dir0=grad(pt)
        local=np.clip((.145-abs(pt[:,0]))/.09,0,1)
        strong=ease((delta-.012)/.047)*local
        front=route
        # Elbow clearance takes the outside lane, so the wrist can cross
        # on the front without the forearm cutting through the chest.
        elbowWeight=np.clip((5.-ix)/4.,0.,1.)
        goal=unit(np.column_stack([side*(.22+.94*elbowWeight),np.zeros(n),front*(1-.67*elbowWeight)]))
        bias=strong*np.clip(.62-.49*dot(dir0,goal),.15,1.)
        direct=unit(dir0*(1-bias[:,None])+goal*bias[:,None])
        # Near the centre line pick the supported side before solving.
        flip=(direct[:,2]*route<-.14)&(local>.55)&(delta>.022)&(ix>2)
        direct[flip]=goal[flip]
        b=np.cross(pt-arm,direct)
        e=dot(np.cross(pt-el,direct),ax)
        jac=np.column_stack([b,e*.83])
        update=jac*(delta/(.0015+dot(jac,jac)))[:,None]
        update[:,3]*=.83
        # Back off an over-flexed elbow. Use a shared motion envelope
        # rather than forcing keyframes apart at single-frame contacts.
        bounded_update=update/np.maximum(1,norm(update)/.196)[:,None]
        amp=norm(bounded_update)
        smooth_update=smooth(bounded_update,1.55 if k<6 else 1.16)
        strength=maximum_filter1d(amp,5)
        add=unit(smooth_update)*np.minimum(smooth(strength,1.36),norm(smooth_update)*2.6)[:,None]
        d+=add*.93
        d[:,:3]=bounded(d[:,:3],1.50)
        d[:,3]=np.clip(d[:,3],np.maximum(-.58,.033-angle),np.minimum(.58,2.55-angle))
        if k<6:d=smooth(d,.65)
    d=smooth(d,1.14)
    q[s+'腕']=R.from_rotvec(w[parents[s+'腕']].inv().apply(body.apply(d[:,:3])))*q[s+'腕']
    q[s+'ひじ']=R.from_rotvec(axis*(angle+d[:,3])[:,None])
    return np.degrees(norm(d[:,:3])).max()

def relax(q,base,initial):
    # Do not allow a short front/back error to become a large shoulder
    # excursion. Repair the crossing as one curve through its neighbours.
    for s in sides:
        k=s+'腕'
        if initial:
            size=(base[k].inv()*q[k]).magnitude()
            for l,r in windows(maximum_filter1d((size>np.deg2rad(43)).astype(int),7)):
                if r-l>32 or l<1 or r>=len(size)-1:continue
                for key in (k,s+'ひじ'):
                    path=q[key]
                    d=np.linspace(0,1,r-l+2)[1:-1]
                    goal=path[l-1]*R.from_rotvec((path[l-1].inv()*path[r]).as_rotvec()*d[:,None])
                    path[l:r]=mix(path[l:r],goal,ease(np.minimum(d,1-d)*5)*.85)
        for bone,cap in [(k,11.6),(s+'ひじ',12.5)]:
            path=q[bone]
            for it in range(9):
                speed=np.r_[turn_speed(path),0][:len(path)]
                excess=maximum_filter1d(ease((speed-cap)/3.8),9)
                if not np.any(excess>.03):break
                path=mix(path,rot(smooth(aligned(path),2.05)),smooth(excess,1.67))
            q[bone]=path
def apply(i,redo=False):
    c=select(i);j=c['id']
    top=DIR25/'clips'/f'{j}.vmd'
    raw=c['old']
    assert sha(raw)==c['hash']
    q,p,info=decode(j,raw)
    before=measure(q,p)
    print(i,'before',stats(before),flush=True)
    active=[s+a for s in sides for a in ('腕','ひじ')]
    original=raw.read_bytes()
    tmp=top.with_name(f'qa{j}.vmd')
    results=[]
    base=q.copy()
    if before[:,:,0].min()>=.0001:
        results.append((0,original,before,{k:round(float(np.max(turn_speed(q[k]))),2) for k in active}))
    for it in range(0 if results else 6):
        degrees=[route(q,p,c,s,rounds=12 if not it else 7,pad=.012-min(it,3)*.0015) for s in sides]
        separate(q,p)
        relax(q,base,it==0)
        save(j,q,p,info,tmp)
        tmp.write_bytes(channel_merge(original,tmp.read_bytes(),active))
        q1,p1,_=decode(j,tmp)
        after=measure(q1,p1)
        speed={k:round(float(np.max(turn_speed(q1[k]))),2) for k in active}
        print(i,it,stats(after),stamp(degrees),speed,flush=True)
        results.append((int(np.sum(after[:,:,0].min(1)<0))+int(np.sum(after[:,:,1].min(1)<0))*3+max(0,max(speed.values())-16.)*3,tmp.read_bytes(),after,speed))
        if after[:,:,0].min()>=.0001 and max(speed.values())<16:break
    _,chosen,after,speed=min(results,key=lambda v:v[0])
    top.write_bytes(chosen)
    tmp.unlink(missing_ok=True)
    report=dict(before=stats(before),after=stats(after),speed=speed,base=c['hash'],sha=sha(top))
    np.save(DIR25/'qa'/f'gaps{i}.npy',np.stack([before,after]))
    (DIR25/'qa'/f'space{i}.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')

if __name__=='__main__' and sys.argv[1]!='setup':
    for i in map(int,sys.argv[1:]):apply(i)
