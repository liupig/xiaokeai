"""Route each arm around the head, keeping elbow bend and wrist articulation."""
from bones import *
from scipy.optimize import minimize

def cloud(pos,s):
    # Cuff, forearm, palm, index/thumb/little fingers. Probe between joints too.
    e,t,m=[pos[s+n] for n in ['ひじ','手首','中指２']]
    a=[(e*(1-b)+t*b,r) for b,r in zip([0,.2,.4,.6,.8,1],[.154,.162,.168,.168,.164,.157])]
    a.extend([((t+m)/2,.14),(m,.133)])
    for key in ('人指先','親指先','小指先'):
        tip=pos[s+key]
        a.extend([((t+tip)*.5,.132),(tip,.124)])
    return np.stack([p for p,r in a],axis=1),np.array([r for p,r in a])
def clearance_axis(pos,w):
    return pos['頭']+w['頭'].apply([0,.078,.012])

def route(pos,w,s):
    # In the local head frame use the inverse rotation: rotate the center of
    # the obstacle about the shoulder and hold every arm landmark fixed.
    c=clearance_axis(pos,w)
    arm,radii=cloud(pos,s)
    shoulder=pos[s+'腕']
    head=w['頭'].as_matrix()
    rel=(arm-shoulder[:,None])@head
    vector=w['頭'].inv().apply(c-shoulder)
    dist=norm(vector)
    orig=unit(vector)
    bad=(norm(rel-vector[:,None])-radii).min(1)
    valid=maximum_filter1d((bad<0).astype(float),size=37)>0
    out=np.zeros_like(c)
    for a,b in np.flatnonzero(np.diff(np.r_[0,valid,0])).reshape(-1,2):
        # Solve the complete movement through a proximity event, with a
        # smooth entry/exit and no per-frame switches between front and back.
        ix=slice(a,b)
        u=orig[ix];v=rel[ix];length=dist[ix,None]
        side=unit(np.cross(u,np.array([0.,0.,1.])))
        front=np.cross(side,u)
        amp=np.clip(-bad[ix]+.022,0,.17)
        # Gaussian spreading is a velocity and acceleration prior. Use the
        # transpose (reflecting boundaries) in the gradient as well.
        def spread(x):
            return gaussian_filter1d(x,2.65,axis=0,mode='reflect')
        def axis(x):
            d=spread(x.reshape(-1,2))
            v=u*length+d[:,0:1]*side*.84+d[:,1:2]*front
            return unit(v),norm(v)[:,None]
        def objective(x):
            n,r=axis(x)
            g=n[:,None]*length[:,None]-v
            d=norm(g)
            hit=np.minimum(d-radii-.004,0)
            f=.5*x@x+30*(hit*hit).sum()
            dv=60*np.sum(g*(hit/np.maximum(d,.00001))[:,:,None],axis=1)
            dv=(dv-n*dot(dv,n)[:,None])*(length/r)
            return f,x+spread(np.column_stack([.84*dot(dv,side),dot(dv,front)])).ravel()
        guess=np.zeros((b-a,2))
        best=None
        for push in ([0,-1,1] if bad[ix].min()<-.038 else [0]):
            guess[:,1]=push*maximum_filter1d(amp,7)
            res=minimize(objective,guess.ravel(),jac=True,method='L-BFGS-B',options={'maxiter':52,'ftol':1e-7,'maxcor':6})
            if best is None or res.fun<best.fun:best=res
        n,_=axis(best.x)
        cross=np.cross(n,u)
        out[ix]=unit(cross)*np.arctan2(norm(cross),dot(n,u))[:,None]
    return w['頭'].apply(out)

def protect(q,p):
    pos,w=fk(q,p)
    for s in '右左':
        delta=route(pos,w,s)
        local=w[parents[s+'腕']].inv().apply(delta)
        q[s+'腕']=R.from_rotvec(local)*q[s+'腕']
