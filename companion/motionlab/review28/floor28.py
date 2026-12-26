"""Supported sit, separate shin paths, and a travelling support leg."""
from studio28 import *
from scipy.spatial import ConvexHull

def basis(to,front):
    y=-unit(to);x=unit(np.cross(y,front))
    return R.from_matrix(np.stack((x,y,np.cross(x,y)),axis=-1))
def ik(a,b,to,pole):
    l,m=norm(a),norm(b)
    def angles(v):
        d=norm(v)
        assert d.max()<l+m+1e-6 and d.min()>abs(l-m), (d.min(),d.max(),l+m)
        return np.arccos(np.clip((d*d+l*l-m*m)/(2*d*l),-1,1)),np.arccos(np.clip((d*d+m*m-l*l)/(2*d*m),-1,1))
    r,s=angles(a+b);u,v=angles(to)
    rest=basis(a+b,a)*R.from_euler('x',-r)
    w=basis(to,pole)*R.from_euler('x',-u)*rest.inv()
    joint=rest*R.from_euler('x',u+v-r-s)*rest.inv()
    return w,joint
def curve(t,pairs,k=.85):
    a=np.array(pairs,float)
    v=Pchip(a[:,0],a[:,1:])(np.clip(t,*a[[0,-1],0]))
    y=blur(v,k,axis=0,mode='nearest') if k else v
    return y[:,0] if y.shape[1]==1 else y
def progress(t,x,y):
    z=np.clip((t-x)/(y-x),0,1)
    return z*z*z*(10+z*(-15+6*z))
def floor(r,s):
    return (r.as_matrix()[:,1]@hulls[s].T).min(1)
def mksole():
    # Match the visible pumps, using both parts of each PMX shoe.
    meshes=read(WORK/'rig.json')['skins'];out={}
    q,p,_=readmotion('124','review')
    rest,_=positions({k:R.identity(1) for k in q},np.zeros((1,3)))
    for s in sides:
        pts=np.vstack([meshes[s+x] for x in ('足首D','足先EX')])*scale-rest[s+'足首'][0]
        out[s]=pts[ConvexHull(pts).vertices]
    return out
hulls=mksole()
def write(key,q,p):
    raw=original(key).read_bytes()
    n=int.from_bytes(raw[50:54],'little')
    keys0=np.frombuffer(raw,offset=54,count=n,dtype=dt)
    edited=legs+['センター','下半身']+['Tail.'+str(i) for i in range(5)]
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

def choreograph(key):
    cloud=key.endswith('264')
    q,p,_=readmotion(key,'review')
    n=len(p);frame=np.arange(n)
    # Rising starts with uncrossing, followed by a rock toward the support foot.
    t=np.minimum(frame,n-1-frame).astype(float)
    end=frame>(n-1)*.5
    q['下半身']=R.identity(n)
    pose=np.array([[0,0,1.06375,-.009],[4,0,1.06375,-.009],
          [13,-.008,1.012,-.048],[24,-.034,.813,-.122],[34,-.045,.594,-.192],
          [43,-.037,.376,-.285],[51,-.013,.211,-.373],[59,.014,.141,-.424],
          [67,.025,.15,-.437],[80,.011,.147,-.43],[91,.006,.147,-.429]])
    H=curve(t,pose,1.3)
    H[:,1]+=.0106*(1-progress(t,5,18))
    H[:,1]-=.033*progress(t,43,61)
    H[:,2]+=end*.047*progress(t,10,34)*(1-progress(t,34,67))
    H[:,0]-=end*.015*progress(t,14,38)*(1-progress(t,38,72))
    if cloud:H+=progress(t,51,83)[:,None]*[.009,.008,-.005]
    z0,w0=positions(q,np.zeros_like(p))
    p=(H-(z0['右足']+z0['左足'])/2)/(scale*units)
    z,w=positions(q,p)
    for s,sign in zip(sides,[-1,1]):
        right=s=='右'
        h=z[s+'足']
        a=offsets[s+'ひざ']*scale;b=offsets[s+'足首']*scale
        # Right foot carries the crouch. Left foot steps forward before
        # touchdown. The rear shin only folds after the pelvis settles.
        intro=progress(t,18,44)
        step=progress(t,27,54)
        tuck=progress(t,54,77) if right else progress(t,66,90)
        turn=progress(t,31,71) if right else progress(t,33,71)
        goal=np.zeros((n,3))
        goal[:,0]=sign*.0977
        goal[:,2]=-.09
        if right:
            goal[:,0]+=(.103 if not cloud else .118)*tuck
            goal[:,2]+=(.040 if not cloud else .064)*tuck
        else:
            goal[:,0]+=.029*step-(.119 if not cloud else .025)*tuck
            goal[:,2]+=(.320 if not cloud else .316)*step+(.005 if not cloud else .002)*tuck
        lift=(.032*4*step*(1-step) if not right else .0)+.016*4*tuck*(1-tuck)
        swing=progress(t,4,37)
        opening=progress(t,40,80) if right else progress(t,51,84)
        lateral=sign*((.45 if right else .42)*swing+(1.48 if right else (.02 if cloud else 1.48))*opening)
        elevate=.28*swing+((.06 if right else (.63 if cloud else .79))-.28)*opening
        pole=np.column_stack((lateral,elevate,1-.33*opening))
        sit=R.from_euler('YXZ',np.column_stack((sign*2*swing,(24 if right else (28 if cloud else 18))*swing,sign*1.5*swing)),degrees=True)
        plant=R.from_euler('YXZ',np.column_stack((sign*(14 if right else 9)*intro,
            (0*step if right else 6*4*step*(1-step)),0*step)),degrees=True)
        goal[:,1]=-floor(plant,s)+.0013+lift
        def guided(calf):
            r=calf.inv()*mix(plant,calf*sit,turn)
            ang=r.as_euler('YXZ',degrees=True)
            # A planted shoe can roll onto its outer edge. Share the turn with
            # the whole leg before reaching an extreme ankle roll.
            am=np.abs(ang);lo=np.array([13.,24.,13.])
            over=np.array([7.,11.,10.])
            angles=np.sign(ang)*(np.minimum(am,lo)+over*np.tanh(np.maximum(0,am-lo)/over))
            return calf*R.from_euler('YXZ',angles,degrees=True)
        for _ in range(12):
            thigh,knee=ik(a,b,goal-h,pole)
            calf=thigh*knee
            foot=guided(calf)
            height=-floor(foot,s)+.0013+lift
            goal[:,1]+=.67*(height-goal[:,1])
        thigh,knee=ik(a,b,goal-h,pole)
        foot=guided(thigh*knee)
        q[s+'足']=w[parents[s+'足']].inv()*thigh
        q[s+'ひざ']=knee
        q[s+'足首']=(thigh*knee).inv()*foot
    # The model's own tail curls behind the supporting arm before sitting.
    for j,angles in enumerate([(54,16,0),(-1,6,0),(-23,5,0),(-12,-5,0),(-7,-6,0)]):
        q['Tail.'+str(j)]=R.from_euler('XYZ',progress(t,21,58)[:,None]*angles,degrees=True)
    rest_hands(key,q,p,t)
    write(key,q,p)
changedArms=[s+b for s in sides for b in ('腕','ひじ','手捩','手首')]
def move(r,target,env):
    # Keep a consistent quaternion branch through each reach and release.
    v=aligned(r.inv()*target)
    if v[np.argmax(env),3]<0:v=-v
    angle=2*np.arctan2(norm(v[:,:3]),v[:,3])
    return r*R.from_rotvec(unit(v[:,:3])*(angle*env)[:,None])
def rest_hands(key,q,p,t):
    cloud=key.endswith('264')
    z,w=positions(q,p);frame=np.arange(len(p))
    for s,sign in zip(sides,[-1,1]):
        right=sign<0
        env=progress(t,55 if right else 52,92 if right else 89)
        if right and key.startswith('S'):
            cue=144 if cloud else 114
            env*=1-progress(frame,cue-12,cue+16)*(1-progress(frame,cue+65,cue+94))
        shoulder=z[s+'腕'];hip=z[s+'足'];kn=z[s+'ひざ']
        a=(offsets[s+'腕捩']+offsets[s+'ひじ'])*scale
        b=(offsets[s+'手捩']+offsets[s+'手首'])*scale
        # Set the palm across the thigh, with the elbow out of the skirt.
        span=(.56 if right else .57)
        goal=hip*(1-span)+kn*span+np.array([sign*.018,.147 if not right else .124,.009])
        if not right and cloud:
            goal=kn+np.array([.005,.102,-.038])
        goal[:,1]+=(.035 if right else .135)*4*env*(1-env)
        pole=np.tile([sign*.75,-.45,-.78],(len(p),1))
        if not right and cloud:pole[:]=[.55,-1.,-.64]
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
        facing=np.array([-sign*.53,-.45,.77])
        if not right and cloud:facing=np.array([-.49,-.29,.88])
        palm=basis(facing,np.array([-sign,0.,0.]))*basis(along,edge).inv()
        joint=forearm.inv()*palm
        axis=unit(b)
        vals=joint.as_quat();vals*=np.where(vals[:,3:4]<0,-1.,1.)
        theta=2*np.arctan2(vals[:,:3]@axis,vals[:,3])
        roll=R.from_rotvec(axis*np.clip(theta,-1.23,1.23)[:,None])
        wrist=(roll.inv()*joint).as_rotvec()
        wrist=R.from_rotvec(wrist/np.maximum(1,norm(wrist)/.68)[:,None])
        for k,new in [('腕',w[s+'肩C'].inv()*dest),('ひじ',bend),('手捩',roll),('手首',wrist)]:
            q[s+k]=move(q[s+k],new,env)
        if not right:
            arc=progress(t,57,73)*(1-progress(t,73,90))
            # Carry the hand around the outside of the knee on both passes.
            spread=R.from_euler('z',arc*(.50 if cloud else .47))
            clav=w[s+'肩C']
            q[s+'腕']=clav.inv()*spread*clav*q[s+'腕']
if __name__=='__main__':
    for key in keys:choreograph(key)
