"""Recover short, difficult occlusions with a smooth arc over the full pass."""
from bodice import *
from audit import gap
def escape(q,p,s,side,rep):
    z,w=frames(q,p)
    body=w['上半身2']
    cloud,radii=points(z,w,s)
    root=body.inv().apply(z[s+'腕']-z['上半身2'])
    head=body.inv().apply(z['頭']+w['頭'].apply([0,.078,.012])-z['上半身2'])
    other=sides[1-side]
    fingers=(np.stack([z[other+k+'指先'] for k in digits],1)-z['上半身2'][:,None])@body.as_matrix()
    clearance0=sample(cloud,radii).min(1)
    # Candidate directions live in the rotating chest frame.
    k=s+'腕';parent=w[parents[k]]
    seed=np.arange(46)
    h=1-2*(seed+.5)/len(seed);phi=seed*2.3999632+.85*rep
    rr=np.sqrt(1-h*h)
    dirs=np.r_[np.eye(3),-np.eye(3),np.column_stack([np.cos(phi)*rr,np.sin(phi)*rr,h])]
    for left,right in windows(maximum_filter1d((clearance0<.001).astype(int),11)):
        at=np.flatnonzero(clearance0[left:right]<.001)+left
        if not len(at):continue
        a,b=at.min(),at.max()+1
        old=clearance0[a:b].min()
        best=None
        for ang in (2,4,7,10,14,18,28,40,55,73,92):
            # Keep the speed of the correction below the speed of a natural reach.
            span=int(7+ang*.21)+2*rep
            ix=slice(max(0,a-span),min(len(p),b+span));t=np.arange(len(p))[ix]
            weight=ease(np.minimum(t-a+span,b-1-t+span)/span)
            rv=np.deg2rad(ang)*dirs[:,None,:]*weight[None,:,None]
            om=R.from_rotvec(rv.reshape(-1,3)).as_matrix().reshape(len(dirs),len(t),3,3)
            new=root[None,ix,None]+(cloud[ix]-root[ix,None])[None]@om.swapaxes(-1,-2)
            check=sample(new.reshape(-1,len(radii),3),radii).reshape(len(dirs),len(t),-1)
            # Near another event do not borrow its error as a reason to
            # reject an otherwise good solution.
            outside=(t<a-4)|(t>=b+4)
            low=check.min(2)
            low[:,outside]-=np.minimum(0,clearance0[ix][outside]-.003)
            bodygap=low.min(1)
            loss=np.maximum(.004-low,0.)
            severity=loss.max(1)+.13*loss.sum(1)
            # Avoid displacing one hand through the other or into the face.
            tips=new[:,:,16::7]
            hh=norm(tips[:,:,:,None]-fingers[None,ix,None]).min((1,2,3))
            neck=(norm(new-head[None,ix,None])-radii).min((1,2))
            head0=(norm(cloud[ix]-head[ix,None])-radii).min()
            extra=np.maximum(0,.011-hh)*6+np.maximum(0,min(.119,head0-.001)-neck)*3.
            # Penalize moving a reference in front to the opposite side.
            hand_z=new[:,:,8,2]
            moves=np.mean(norm(new[:,:,8]-cloud[None,ix,8]),1)
            switch=np.maximum(0,-hand_z-.07)*(cloud[None,ix,8,2]>.025)
            cost=severity+extra+.013*moves+.12*switch.max(1)+ang*.000018
            i=cost.argmin()
            if best is None or cost[i]<best[0]:best=(cost[i],ix,rv[i],ang,bodygap[i])
            if best[-1]>.0017 and best[0]<.006:break
        if best[-1]<old+.0002:continue
        _,ix,rv,ang,value=best
        local=parent[ix].inv().apply(body[ix].apply(rv))
        q[k][ix]=R.from_rotvec(local)*q[k][ix]
        print(s,round(a/30,2),ang,round(1000*old,1),round(1000*value,1),flush=True)

def fix(i,local=False):
    c=select(i);j=c['id']
    path=DIR25/'clips'/f'{j}.vmd'
    report=DIR25/'qa'/f'space{i}.json'
    r=json.loads(report.read_bytes())
    if not r['after']['contactFrames']:return
    q,p,info=decode(j,path)
    original=path.read_bytes()
    file=DIR25/'qa'/f'gaps{i}.npy'
    initial,before=np.load(file)
    best=(r['after']['contactFrames']+3*r['after']['handFrames'],original,before,r['speed'])
    for rep in range(8):
        for side,s in enumerate(sides):escape(q,p,s,side,rep)
        separate(q,p)
        if not local and (best[0]>7 or before.min()<-.012):relax(q,q,False)
        elif local and max(turn_speed(q[s+'腕']).max() for s in sides)>15.65:relax(q,q,False)
        tmp=path.with_name(f'escape{j}.vmd')
        save(j,q,p,info,tmp)
        tmp.write_bytes(channel_merge(original,tmp.read_bytes(),[s+'腕' for s in sides]+[s+'ひじ' for s in sides]))
        q,p,_=decode(j,tmp)
        after=measure(q,p);stat=stats(after)
        speed={k:round(float(np.max(turn_speed(q[k]))),2) for k in r['speed']}
        f=gap(frames(q,p)[0]).min()
        cost=stat['contactFrames']+stat['handFrames']*3+1000*(f<.007)+max(0,max(speed.values())-16)*3
        print(i,rep,stat,round(f*1000,1),speed,flush=True)
        if cost<best[0]:best=(cost,tmp.read_bytes(),after,speed)
        tmp.unlink(missing_ok=True)
        if cost<.01:break
    path.write_bytes(best[1])
    np.save(file,np.stack([initial,best[2]]))
    r.update(after=stats(best[2]),speed=best[3],sha=sha(path))
    report.write_text(json.dumps(r,ensure_ascii=False,indent=1),'utf8')

if __name__=='__main__':
    for i in map(int,sys.argv[1:]):fix(i)
