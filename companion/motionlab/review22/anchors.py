"""Post-IK support pinning, with a bounded tracking slack for travelling steps."""
from common import *
from footwork import align_axis
from scipy.linalg import solveh_banded

def anchor_adjust(q,p,c):
    # Check the interpolated motion against the same support mask used to
    # validate it. Work on a short arc of the thigh, keeping the bend and
    # orientation of the foot; no root translation in the horizontal plane.
    src,initial,_=decode_take(c)
    names=[s+k for s in sides for k in ('足','足首','ひざ')]
    base,ori=fk(src,initial,names)
    pos,w=fk(q,p,names)
    root=w['センター']
    for j,s in enumerate(sides):
        hip,knee,ankle=s+'足',s+'ひざ',s+'足首'
        shoe=base[ankle][:,None]+sole(ori[ankle])
        new=pos[ankle][:,None]+sole(w[ankle])
        y=shoe[:,:,1];vel=norm(np.diff(shoe[:,:,::2],axis=0))
        hold=ease((.037-np.maximum(y[1:],y[:-1]))/.015)*ease((.015-vel)/.006)
        # A planted shoe can rotate about either the ball or heel. Downweight
        # the end that's lifted to allow toe rolls and retain the original stride.
        alpha=64.*hold*ease((.064-np.maximum(new[1:,:,1],new[:-1,:,1]))/.036)
        diff=np.diff(new[:,:,::2],axis=0)
        g=(alpha[:,:,None]*diff).sum(1)
        rhs=np.zeros_like(pos[ankle][:,::2])
        rhs[:-1]+=g;rhs[1:]-=g
        weight=alpha.sum(1)
        diag=1+np.r_[weight,0]+np.r_[0,weight]
        correction=solveh_banded(np.stack([diag,-np.r_[weight,0]]),rhs,lower=True)
        # Protect the jump and the bend plane at deep crouches; smooth the
        # entry and release to avoid position steps at contact boundaries.
        correction=bounded(correction,.028)
        correction=plan(correction,1.,.62,.18)
        u=pos[ankle]-pos[hip]
        strength=ease((-u[:,1]-.24)/.4)
        v=u.copy();v[:,::2]+=correction*strength[:,None]
        v[:,1]=-np.sqrt(np.maximum(.01,dot(u,u)-dot(v[:,::2],v[:,::2])))
        angle=align_axis(u,v,.052)*strength[:,None]
        q[hip]=R.from_rotvec(root.inv().apply(angle))*q[hip]
        q[ankle]=(root*q[hip]*q[knee]).inv()*w[ankle]
