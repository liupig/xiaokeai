"""Compact motion priors for the current PMX. All distances are metres, time is 30 Hz."""
from samples import *
from scipy.linalg import solveh_banded
from scipy.ndimage import maximum_filter1d

def plan(y,weight=1.,stiff=2.,jerk=.38):
    """Weighted fit of samples with a discrete acceleration and jerk cost.
    All channels share the same timing, but no channel shares positional values.
    """
    n=len(y);y=np.array(y);wt=np.broadcast_to(weight,(n,)).astype(float)
    bands=np.zeros((4,n));bands[0]=wt
    for factor,d in [(stiff,[1,-2,1]),(jerk,[-1,3,-3,1])]:
        count=n-len(d)+1
        for j,u in enumerate(d):
            for i in range(j,len(d)):bands[i-j,j:j+count]+=factor*u*d[i]
    return solveh_banded(bands,wt[:,None]*y.reshape(n,-1),lower=True,check_finite=False).reshape(y.shape)

def path_rotation(r,stiff=1.5,jerk=.52,weight=1.):
    return rot(plan(aligned(r),weight,stiff,jerk))

def bounded(vec,cap):
    return vec/np.maximum(1,norm(vec)/cap)[...,None]

def compress(profile,x):
    return (x-profile['center'])@profile['axes'].T

def restore(profile,scores):
    return scores@profile['axes']+profile['center']

def train_hand(q,side):
    # Learn coupled finger configurations, including non-uniform curl and
    # opposition of the thumb. No reference keyframes are stored in the prior.
    x=shorthand(side,q)
    center=x.mean(0)
    cov=np.cov(x.T)
    values,basis=np.linalg.eigh(cov)
    cum=values[::-1].cumsum()/values.sum()
    keep=int(np.searchsorted(cum,.992))+1
    basis=basis[:,-keep:][:,::-1].T
    scores=(x-center)@basis.T
    if np.corrcoef(scores[:,0],q[side+'中指２'].magnitude())[0,1]<0:
        basis[0]*=-1;scores[:,0]*=-1
    return dict(center=center,axes=basis,retained=float(cum[keep-1]),
                bounds=np.percentile(scores,[.1,99.9],axis=0),
                speed=np.percentile(abs(np.diff(scores,axis=0)),97,axis=0))

def hand_path(side,profile,q,pose=None):
    """Fit a whole gesture in the learned subspace. A target performance
    supplies consonant gestures only for an explicitly aligned dance.
    Without a paired target, keep the incoming hand intent and limit correction.
    """
    source=shorthand(side,q)
    scores=compress(profile,source)
    if pose is not None:
        goal=compress(profile,shorthand(side,pose))
        # Hold a clearly indicated shape, e.g. a raised index finger, even
        # if the monocular detector kept the hand in its neutral shape.
        index=pose[side+'人指２'].magnitude()
        other=pose[side+'中指２'].magnitude()
        accent=ease((abs(index-other)-.28)/.5)
        trust=.925+.065*accent
        scores+=trust[:,None]*(goal-scores)
    scores=plan(scores,1.,.97,.32)
    scores=np.clip(scores,*profile['bounds'])
    result=restore(profile,scores)
    if pose is None:
        result=source+bounded(result-source,.38)*.62
    else:
        # Retain a small performer-specific residual on the distal joints.
        result+=.13*bounded(source-restore(profile,compress(profile,source)),.55)
    for i,key in enumerate(keys):
        q[side+key]=R.from_rotvec(result[:,3*i:3*i+3])

def train_style(p,q,w):
    result={}
    for side in sides:
        fit=train_hand(q,side)
        bind=R.from_euler('z',-54.5 if side=='右' else 54.5,degrees=True)
        wrist=(bind.inv()*w[side+'ひじ'].inv()*w[side+'手首']*bind).as_euler('YXZ')
        # Choose bounded working ranges. Exclude atypical spins and IK clicks.
        fit['wrist_limits']=np.clip(np.percentile(abs(wrist),98.6,axis=0),[.91,.40,.72],[1.40,.57,1.14])
        fit['swing95']=np.array([np.percentile(turn_speed(w[side+k]),95) for k in ('手首','足首')])
        result[side]=fit
    return result
def write_style(style):
    data={'fps':30,'jointOrder':keys,'source':'gokuraku-jodo / single / PMX',
          'hands':{s:{k:np.round(v,7).tolist() for k,v in st.items()} for s,st in style.items()}}
    (HERE/'style.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

def read_style():
    d=json.loads((HERE/'style.json').read_bytes())
    assert d['jointOrder']==keys and d['fps']==30
    return {s:{k:np.asarray(v) for k,v in st.items()} for s,st in d['hands'].items()}

if __name__=='__main__':
    p,q,w,_=load('default')
    style=train_style(p,q,w)
    write_style(style)
    for s,v in read_style().items():print(s,len(v['axes']),v['retained'],np.degrees(v['wrist_limits']))
