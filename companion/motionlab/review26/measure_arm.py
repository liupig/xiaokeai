"""Measure signed axial rotation on SO(3), without Euler wrap, including accumulated wrist spin."""
from bodice import *
from scipy.ndimage import uniform_filter1d,minimum_filter1d,maximum_filter1d
def vec(a):return np.linalg.norm(a,axis=-1)
def along(s):
    return unit(offsets[s+'腕捩']+offsets[s+'ひじ']),unit(offsets[s+'手捩']+offsets[s+'手首'])
def axial(path,axis):
    return np.r_[0,np.degrees((path[:-1].inv()*path[1:]).as_rotvec()@axis)]
def travel(inc,w):
    a=np.cumsum(inc)
    return maximum_filter1d(a,w+1,mode='nearest')-minimum_filter1d(a,w+1,mode='nearest')
def limb(q,s):
    u,v=along(s);sign=1 if s=='左' else -1
    arm=q[s+'肩']*q[s+'腕'];fore=arm*q[s+'ひじ'];wrist=fore*q[s+'手捩']*q[s+'手首']
    n=arm.apply(u);lat=np.array([sign,0.,0.])
    pole=arm.apply(unit(np.cross(np.array([-.581,-sign*.814,0.]),u)))
    # Parallel transport the forward elbow fold from a neutral lateral reach.
    ref=unit([0.,0.,1.]-((n+lat)*(n[:,2]/np.maximum(1.+n[:,0]*sign,.00001))[:,None]))
    roll=np.degrees(np.arctan2(dot(np.cross(ref,pole),n),dot(ref,pole)))*sign
    hum=axial(arm,u)*sign
    pro=axial(q[s+'手捩']*q[s+'手首'],v)*sign
    hand=axial(wrist,v)*sign
    direction=np.r_[0,np.degrees(np.arccos(np.clip(dot(n[1:],n[:-1]),-1,1)))]
    step=np.r_[0,turn_speed(arm)]
    elbow=np.degrees(q[s+'ひじ'].magnitude())
    return dict(roll=roll,lat=n[:,0]*sign,elevation=n[:,1],reach=n[:,2],bend=elbow,step=step,swing=direction,
          hum=hum,pro=pro,hand=hand,palm=np.r_[0,turn_speed(wrist)],twist=np.degrees(q[s+'手捩'].as_rotvec()@v)*sign,
          a12=travel(hum,12),a24=travel(hum,24),a45=travel(hum,45),a75=travel(hum,75),p18=travel(hand,18),p30=travel(hand,30),
          pair=travel(hum+pro,22),forearm=travel(pro,15),rev=np.abs(np.gradient(hum)))
def report(i,new=False):
    c=select(i);q,p,_=decode_take(c,new)
    dic={}
    for j,s in enumerate(sides):
        for k,a in limb(q,s).items():dic.setdefault(k,[]).append(a)
    dic={k:np.stack(a,1) for k,a in dic.items()}
    np.savez(DIR26/'data'/f"{'after' if new else 'before'}{i}.npz",**dic)
    print(i,c['title'], *[int(round(abs(dic[k]).max())) for k in ('roll','step','hum','a12','a24','a45','a75','pair','p18','p30','palm','forearm')],int((abs(dic['roll'])>135).sum()),flush=True)
if __name__=='__main__':
    for i in list(map(int,sys.argv[1:])) or list(items):report(i)
