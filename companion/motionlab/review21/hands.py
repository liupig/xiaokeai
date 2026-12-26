"""Joint-aware hand path planner. Uses local hinge/elbow and world palm targets."""
from style import *
from polish import limit,resolve
from contact import protect

def align_dir(u,v,limit):
    x,y=unit(u),unit(v)
    a=np.cross(x,y)
    return bounded(unit(a)*np.arctan2(norm(a),dot(x,y))[:,None],limit)

def wrist_path(q,p,side,fit,teacher):
    # Split roll between the forearm and the two remaining wrist degrees
    # of freedom in the PMX bind frame. Solve in SO(3), not wrapped Euler tracks.
    _,world=fk(q,p,[side+'ひじ',side+'手首'])
    bind=R.from_euler('z',-54.5 if side=='右' else 54.5,degrees=True)
    ref=bind.inv()*world[side+'ひじ'].inv()*teacher[side+'手首']*bind
    current=(bind.inv()*q[side+'手捩']*q[side+'手首']*bind).as_euler('YXZ')
    x=current.copy()
    caps=fit['wrist_limits']*[1.23,1.,1.09]
    for i in range(8):
        r=R.from_euler('YXZ',x)
        e=bounded((ref*r.inv()).as_rotvec(),.90)
        # Columns of the angular Jacobian in Y-X-Z order.
        axes=np.stack([np.broadcast_to([0.,1.,0.],x.shape),
                       R.from_euler('Y',x[:,0]).apply([1.,0.,0.]),
                       r.apply([0.,0.,1.])],axis=2)
        step=np.linalg.solve(axes.transpose(0,2,1)@axes+.19*np.eye(3),
             ((axes.transpose(0,2,1)@e[:,:,None])+.115*(current-x)[:,:,None]))[:,:,0]
        x=plan(np.clip(x+.84*step,-caps,caps),1.,1.4,.58)
    x=np.clip(x,-caps,caps)
    q[side+'手捩']=bind*R.from_euler('y',x[:,0])*bind.inv()
    q[side+'手首']=bind*R.from_euler('XZ',x[:,1:])*bind.inv()

def place_arm(q,p,side,ref):
    s=side
    arm,elbow,wrist=[s+k for k in ['腕','ひじ','手首']]
    pos,w=fk(q,p,[arm,elbow,wrist,'腰'])
    shoulder=pos[arm]
    actual=pos[wrist]-shoulder
    # The raised wrist should preserve both the silhouette about the waist
    # and the arc seen from the shoulder. Keep some of the recorded phrasing.
    target=ref[wrist]-ref[arm]+.65*((ref[arm]-ref['腰'])-(shoulder-pos['腰']))
    speed=norm(np.gradient(smooth(target,1.25),axis=0))
    accent=ease((speed-.049)/.073)
    goal=plan(actual+bounded(target-actual,.435)*(.76+.11*accent[:,None]),1.+accent,.94,.55)
    a=norm(pos[elbow]-shoulder)
    b=norm(pos[wrist]-pos[elbow])
    hinge=R.from_euler('z',-54.5 if s=='右' else 54.5,degrees=True)
    bend=np.arccos(np.clip((norm(goal)**2-a*a-b*b)/(2*a*b),-.85,.998))
    bend=plan(bend,1.,1.42,.52)
    q[elbow]=hinge*R.from_euler('x',-bend)*hinge.inv()
    pos,w=fk(q,p,[arm,elbow,wrist])
    parent=w[parents[arm]]
    delta=plan(align_dir(pos[wrist]-shoulder,goal,1.20),1.,1.45,.65)
    q[arm]=R.from_rotvec(parent.inv().apply(delta))*q[arm]
    pos,w=fk(q,p,[arm,elbow,wrist])
    axis=unit(pos[wrist]-shoulder)
    ray=pos[elbow]-shoulder
    tangent=np.cross(axis,ray)
    desired=ref[elbow]-ref[arm]
    twist=dot(desired-ray,tangent)/(.005+dot(tangent,tangent))
    theta=plan(np.clip(twist,-.93,.93)*.73,1.,4.65,1.7)
    q[arm]=R.from_rotvec(parent.inv().apply(axis)*theta[:,None])*q[arm]
    q[arm]=path_rotation(q[arm],1.65,.54)

def arms(q,p,ref,teacher,world,style):
    for s in sides:
        place_arm(q,p,s,ref)
        wrist_path(q,p,s,style[s],world)
        hand_path(s,style[s],q,teacher)
    limit(q)
    resolve(q,p,True)
    protect(q,p)
    for _ in range(2):resolve(q,p,True)
    limit(q)
