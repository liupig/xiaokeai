"""A compact crossed-ankle sit and an asymmetric side fold on the same idle rig."""
from studio29 import *
trunk=['上半身','上半身2','首']
def soften(q,t,cloud):
    # Open the chest before the knees pass the torso. Keep a slight bow
    # and a soft follow-through in the neck as the weight settles.
    pitch=curve(t,[(0,0),(12,7),(26,19),(34,19.5),(42,7.5),(51,-3),(59,-6),(72,-3),(86,1)],1.9)
    wt=1-progress(t,68,92)
    old=(q['上半身']*q['上半身2']).as_euler('XYZ',degrees=True)
    delta=pitch-old[:,0]
    for nm,share in [('上半身',.66),('上半身2',.34)]:
        x=q[nm].as_euler('XYZ',degrees=True)
        x[:,0]+=delta*wt*share
        x[:,1]+=(-6 if cloud else 7)*share*progress(t,28,87)
        x[:,2]+=((-.85 if cloud else 2.5)*progress(t,20,57)+2.2*progress(t,40,85))*share
        q[nm]=R.from_euler('XYZ',x,degrees=True)
    head=q['首'].as_euler('XYZ',degrees=True)
    head[:,0]-=delta*wt*.58
    head[:,1]+=(-2 if not cloud else 4)*progress(t,41,84)
    q['首']=R.from_euler('XYZ',head,degrees=True)
def write(key,q,p):
    raw=original(key).read_bytes()
    n=int.from_bytes(raw[50:54],'little')
    keys0=np.frombuffer(raw,offset=54,count=n,dtype=dt)
    edited=legs+trunk+['センター','下半身']+['Tail.'+str(i) for i in range(5)]
    edited += [k for k in ['右腕','左腕','右ひじ','左ひじ','右手首','左手首','右手捩','左手捩'] if k in changedArms]
    blocked=[x.encode('cp932') for x in edited]
    groups=[keys0[~np.isin(keys0['name'],blocked)]]
    for name in edited:
        a=np.zeros(len(p),dtype=dt)
        a['name']=name.encode('cp932');a['t']=np.arange(len(p))
        a['q']=aligned(q[name])*[-1,-1,1,1]
        if name=='センター':a['p']=p*[1,1,-1]
        elif name=='Tail.0':
            # Rotate about the attachment hidden under the back of the skirt.
            socket=np.array([0.,.128,-.058])
            a['p']=(socket-q[name].apply(socket))/scale*[1,1,-1]
        a['curve']=keys0['curve'][0]
        assert np.isfinite(a['q']).all() and np.isfinite(a['p']).all()
        groups.append(a)
    allkeys=np.concatenate(groups)
    clip(key).write_bytes(raw[:50]+len(allkeys).to_bytes(4,'little')+allkeys.tobytes()+raw[54+keys0.nbytes:])

def plan(key):
    cloud=key.endswith('264')
    q,p,_=readmotion(key,'review')
    n=len(p);f=np.arange(n)
    t=np.minimum(f,n-1-f).astype(float)
    end=f>(n-1)*.5
    settle=progress(t,31,81);soft=progress(t,6,37)
    face=(-1 if cloud else 1)
    q['下半身']=R.from_euler('y',face*settle*(.32 if cloud else .15))
    pose=[[0,0,1.06375,-.009],[4,0,1.06375,-.009],
        [13,.004,1.018,-.046],[24,.015,.823,-.123],[34,.025,.604,-.207],
        [43,.010,.379,-.304],[52,-.007,.189,-.387],[60,-.022,.116,-.426],
        [69,-.028,.124,-.431],[84,-.027,.12,-.427],[92,-.027,.12,-.427]]
    H=curve(t,pose,1.65)
    H[:,0]*=-face
    H[:,1]+=.0106*(1-progress(t,5,18))
    H[:,2]+=end*.036*progress(t,9,33)*(1-progress(t,33,65))
    H[:,0]+=face*end*.013*progress(t,12,33)*(1-progress(t,33,71))
    soften(q,t,cloud)
    z0,_=positions(q,np.zeros_like(p))
    p=(H-(z0['右足']+z0['左足'])/2)/(scale*units)
    z,w=positions(q,p)
    for s,sign in zip(sides,[-1,1]):
        r=s=='右'
        h=z[s+'足'];a=offsets[s+'ひざ']*scale;b=offsets[s+'足首']*scale
        step=progress(t,18,42)
        fold=progress(t,38,65)
        sweep2=progress(t,59,82)
        goal=np.zeros((n,3));goal[:,0]=sign*.0977;goal[:,2]=-.09
        if cloud:
            if r:
                goal[:,0]+=.128*fold;goal[:,2]+=.312*step
                angle=-5*soft-22*progress(t,27,52)-47*progress(t,48,85)
                lift=.028*4*step*(1-step)+.003*4*fold*(1-fold)
            else:
                goal[:,0]+=.127*progress(t,48,79);goal[:,2]+=.194*fold
                angle=1*soft-29*progress(t,27,52)-37*progress(t,48,85)
                lift=.018*4*fold*(1-fold)
        else:
            if r:
                goal[:,0]+=.123*progress(t,50,81);goal[:,2]+=.182*fold
                angle=-1*soft+17*progress(t,28,54)+27*progress(t,53,85)
                lift=.021*4*fold*(1-fold)
            else:
                goal[:,0]-=.009*step+.051*progress(t,58,84);goal[:,2]+=.424*step
                angle=3*soft+13*progress(t,26,53)+20*progress(t,53,85)
                lift=.034*4*step*(1-step)+.010*4*sweep2*(1-sweep2)
        def resolve(target):
            d=unit(target)
            across=unit(np.array([[1.,0.,0.]])-d[:,0:1]*d)
            front=unit(np.cross(d,across))
            alpha=np.radians(angle)[:,None]
            return ik(a,b,target,np.cos(alpha)*front+np.sin(alpha)*across)
        turn=progress(t,32,77)
        plant=R.from_euler('y',np.radians(sign*3*soft+face*7*progress(t,22,52)))
        sit=R.from_euler('x',np.radians((28 if cloud else 24)*soft))
        def shoe(calf):
            local=calf.inv()*mix(plant,calf*sit,turn)
            ang=local.as_euler('YXZ',degrees=True)
            am=np.abs(ang);lo=np.array([12.,25.,12.]);over=np.array([7.,11.,10.])
            angles=np.sign(ang)*(np.minimum(am,lo)+over*np.tanh(np.maximum(0,am-lo)/over))
            return calf*R.from_euler('YXZ',angles,degrees=True)
        goal[:,1]=-floor(plant,s)+.0013+lift
        for _ in range(14):
            thigh,knee=resolve(goal-h)
            height=-floor(shoe(thigh*knee),s)+.0013+lift
            goal[:,1]+=.69*(height-goal[:,1])
        thigh,knee=resolve(goal-h)
        q[s+'足']=w[parents[s+'足']].inv()*thigh
        q[s+'ひざ']=knee
        q[s+'足首']=(thigh*knee).inv()*shoe(thigh*knee)
    for j,angles in enumerate([(54,16,0),(-1,6,0),(-23,5,0),(-12,-5,0),(-7,-6,0)]):
        q['Tail.'+str(j)]=R.from_euler('XYZ',progress(t,21,58)[:,None]*angles,degrees=True)
    hands(key,q,p,t)
    write(key,q,p)
def hands(key,q,p,t):
    cloud=key.endswith('264')
    z,w=positions(q,p);frame=np.arange(len(p))
    for s,sign in zip(sides,[-1,1]):
        right=sign<0
        env=progress(t,9 if right else 12,32 if right else 33)
        if right and key.startswith('S'):
            cue=144 if cloud else 114
            env*=1-progress(frame,cue+5,cue+28)*(1-progress(frame,cue+58,cue+82))
        shoulder=z[s+'腕']
        a=(offsets[s+'腕捩']+offsets[s+'ひじ'])*scale
        b=(offsets[s+'手捩']+offsets[s+'手首'])*scale
        phase=progress(t,57 if right else 57,85 if right else 95)
        # The inside wrist floats just above the leading knee. The other
        # hand follows on a separate arc after the weight settles.
        if right:
            guide=curve(t,[(0,-.15,-.43,.04),(17,-.115,-.37,.18),(30,-.068,-.28,.282),
                (39,-.054,-.165,.327),(47,-.056,-.048,.342),(56,-.045,.003,.350),
                (67,-.012,-.014,.338),(85,.01,-.09,.304)],1.8)
            if cloud:
                guide[:,0]-=.142*progress(t,27,49)*(1-progress(t,57,83))
                guide[:,1]+=.062*progress(t,36,46)*(1-progress(t,53,78))
                rest=np.array([-.31,.312,-.199])
            else:
                guide[:,1]+=.063*progress(t,36,47)*(1-progress(t,57,83))
                rest=np.array([.132,.478,-.226])
        else:
            guide=curve(t,[(0,.15,-.43,.02),(17,.14,-.39,.073),(31,.152,-.39,.105),
                (44,.217,-.352,.048),(57,.176,-.387,-.025),(64,.16,-.356,.012),
                (74,.212,-.228,.153),(82,.194,-.105,.23),(91,.155,-.124,.25)],1.8)
            if cloud:rest=np.array([-.113,.401,-.136])
            else:rest=np.array([.324,.476,-.165])
        goal=(shoulder+guide)*(1-phase[:,None])+rest*phase[:,None]
        goal[:,1]+=(.065 if right else .082)*4*phase*(1-phase)
        pole=np.tile([sign*.84,-.85,-.57],(len(p),1))
        d=goal-shoulder
        length=np.minimum(norm(d),norm(a)+norm(b)-.004)
        axis=unit(np.array([-.58,-sign*.815,0.]))
        flex=np.arccos(np.clip((length*length-norm(a)**2-norm(b)**2)/(2*norm(a)*norm(b)),-1,1))
        neutral=np.arctan2(np.cross(a,b)@axis,a@b)
        bend=R.from_rotvec(axis*(flex-neutral)[:,None])
        dest=basis(d,pole)*basis(a+bend.apply(b),a).inv()
        forearm=dest*bend
        along=offsets[s+'中指１']
        edge=offsets[s+'人指１']-offsets[s+'小指１']
        dir0=np.array([.36,-.44,.87]) if right else np.array([.18,-.98,.08])
        if cloud:restDir=([-.14,-.296,.94] if right else [-.77,-.34,.57])
        else:restDir=([.78,-.11,.61] if right else [-.36,-.52,.76])
        facing=unit(dir0+(np.array(restDir)-dir0)*phase[:,None])
        edgeDir=np.tile([-sign,0.,0.],(len(t),1))
        palm=basis(facing,edgeDir)*basis(along,edge).inv()
        joint=forearm.inv()*palm
        axis=unit(b)
        vals=joint.as_quat();vals*=np.where(vals[:,3:4]<0,-1.,1.)
        theta=2*np.arctan2(vals[:,:3]@axis,vals[:,3])
        roll=R.from_rotvec(axis*np.clip(theta,-1.23,1.23)[:,None])
        wrist=(roll.inv()*joint).as_rotvec()
        wrist=R.from_rotvec(wrist/np.maximum(1,norm(wrist)/.68)[:,None])
        for k,new in [('腕',w[s+'肩C'].inv()*dest),('ひじ',bend),('手捩',roll),('手首',wrist)]:
            q[s+k]=move(q[s+k],new,env)
        if right and key=='S264':
            # Lift from the outside of the resting hand before turning the palm.
            arc=progress(frame,147,158)*(1-progress(frame,158,173))+progress(frame,202,217)*(1-progress(frame,217,228))
            q[s+'腕']=R.from_rotvec(arc[:,None]*[-.18,-.30,0.])*q[s+'腕']

if __name__=='__main__':
    for k in keys:plan(k)
