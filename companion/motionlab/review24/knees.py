"""Support the right knee during the two measured kneeling sections of the solo fan take."""
from bodice import *
from polish import solve
def knees(i=3):
    c=select(i);j=c['id'];path=DIR24/'clips'/f'{j}.vmd'
    copy=DIR24/'raw'/'solo3.vmd'
    if not copy.exists():shutil.copyfile(path,copy)
    q,p,info=decode(j,copy)
    t=np.arange(len(p))/30+c['offset'];z,w=frames(q,p)
    for l,a,b,r,heading,center in [(0,0,13.05,14.61,57,[-.047,0,-.06]),(143.04,144.35,150.63,151.94,5,[.008,0,.027])]:
        ix=(t>=l)&(t<=r)
        count=ix.sum();root=w['センター'][ix]
        turn=R.from_euler('y',np.full(count,heading),degrees=True)
        hold=(ease((t[ix]-l)/(a-l)) if a>l else np.ones(count))*ease((r-t[ix])/(r-b))
        merge=lambda x,y:mix(x,y,hold)
        mid=(z['右足'][ix]+z['左足'][ix])*.5
        hips=np.broadcast_to(center,mid.shape).copy()
        hips[:,0]+=.065*(mid[:,0]-np.median(mid[:,0]))
        hips+=turn.apply(np.column_stack([np.zeros(count),np.zeros(count),.068*ease((t[ix]-b+.27)/.54)]))
        # Exact two-link right knee contact, toe tucked behind and fixed.
        knee=turn.apply([-.096,.064,.235])+center
        right=hips+z['右足'][ix]-mid
        delta=(knee-right)[:,[0,2]]
        hips[:,1]=.064+np.sqrt(np.maximum(.072,(norm(offsets['右ひざ'])*scale)**2-dot(delta,delta)))
        p[ix]+=(hips-mid)*hold[:,None]/(units*scale)
        for s in sides:
            upper=hips+z[s+'足'][ix]-mid
            A,B=offsets[s+'ひざ'],offsets[s+'足首']
            if s=='右':
                soleRot=turn*R.from_euler('x',110,degrees=True)
                y=-lowest(soleRot,s)+.002
                run=np.sqrt((norm(B)*scale)**2-(y-.064)**2)
                heel=knee+turn.apply(np.column_stack([np.zeros(count),y-.064,-run]))
                pole=knee-upper
            else:
                soleRot=turn*R.from_euler('y',9,degrees=True)
                heel=turn.apply([.105,0,.267])+center
                heel[:,1]=-lowest(soleRot,s)+.002
                pole=turn.apply([.28,.3,1.])
            v=bounded(root.inv().apply(heel-upper)/scale,norm(A)+norm(B)-.01)
            hip,bend=solve(A,B,v,root.inv().apply(pole))
            hip=merge(q[s+'足'][ix],hip);bend=merge(q[s+'ひざ'][ix],bend)
            q[s+'足'][ix]=hip;q[s+'ひざ'][ix]=bend
            q[s+'足首'][ix]=(root*hip*bend).inv()*merge(w[s+'足首'][ix],soleRot)
        bot=clearance(*fk(q,p,['右足首','左足首'])).min(1)
        p[ix,1]+=(.0017-bot[ix])*ease(hold/.16)/(scale*units)
    temp=path.with_name('knees3.vmd')
    changed=['センター']+[s+k for s in sides for k in ['足','ひざ','足首']]
    for trial in range(6):
        save(j,q,p,info,temp)
        temp.write_bytes(channel_merge(copy.read_bytes(),temp.read_bytes(),changed))
        f,x,_=decode(j,temp)
        pos,world=frames(f,x)
        low=clearance(pos,world).min(1)
        if low.min()>=.0001:break
        p[:,1]+=maximum_filter1d(np.maximum(.0006-low,0),3)/(scale*units)
    print('minimum',low.min(),'knee',np.percentile(pos['右ひざ'][:380,1],[0,50,100]),'speeds',[(k,round(float(turn_speed(f[k]).max()),1)) for k in changed])
    assert low.min()>=0
    temp.replace(path)
    shutil.copyfile(path,DIR24/'baseline'/path.name)
if __name__=='__main__':knees()
