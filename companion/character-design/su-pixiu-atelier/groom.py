"""Groom in rear and profile, with the half-up knot and open gold feather pin."""
import numpy as np
from model import curve,param
from textures import sample

def hair(st,lock,silver,gold):
    tex,uv=sample(st,184,(274,136,409,356),'silver-back')
    mantle=st.material('月银 · 后发与束绺',tex,gloss=.048)
    # Wide overlapping locks form the pointed centre; each has a distinct
    # end and a convex section with genuine depth in the profile view.
    t,u=param(43,17)
    for j in range(15):
        a=(j-7)/7;theta=a*1.62;sn,co=np.sin(theta),np.cos(theta)
        end=343-33*abs(a)**1.16+6*np.sin(j*2.1)
        lean=7*np.sin(j*2.71)
        path=curve([(sn*4,154+abs(sn)*4,14),(sn*24,172,37+13*co),
                    (sn*32,199,33+22*co),(sn*34,225,28+28*co),
                    (sn*32,251,15+42*co),(sn*42,280,23+58*co),
                    (sn*42+lean,312,28+77*co),(sn*(32+lean),end-9,40+73*co),
                    (sn*23+lean,end,44+79*co)],t[:,0])
        width=curve([3,9,11,10,11,10,7,4,.12],t[:,0])*(1+.15*np.sin(j*1.7))
        f=(2*u-1)*width[:,None]
        p=path[:,None]+np.stack((f*co,1.3*np.sin(t*6)*f*.15,
                   -sn*f+4.8*np.sin(np.pi*u)*np.minimum(1,width[:,None]/5)),2)
        qx=341-p[:,:,0]
        qy=np.interp(p[:,:,1],[154,180,210,260,290,345],[142,171,204,258,290,342])
        # Trace the centre of each artwork lock even where it turns edge-on.
        qx=341+(qx-341)*np.interp(qy,[142,165,248,291,324,344],[.43,.85,.82,.91,.65,.23])
        name=st.bone('鬓后%02d'%j,'頭',path[19],path[-1])
        w=[st.blend('頭',name,np.clip((q-.43)/.31,0,1)) for q in t.ravel()]
        st.grid(mantle,p,uv(qx,qy),w,[sn,0,co])
        if j%2==0:
            curl=path.copy();curl[-10:,0]+=np.linspace(0,6*np.cos(j),10)
            curl[:,2]+=1.3
            ws=[st.blend('頭',name,np.clip((q-.43)/.31,0,1)) for q in t[:,0]]
            lock(curl,width*.22,width*.14,silver,ws)
    for s in (-1,1):
        # The profile shows loose, wind-swept strands beyond the main knot.
        for j in range(9):
            v=np.linspace(0,1,37);offset=j*.75
            path=curve([(s*(29+offset),198+1.2*j,18+offset),(s*(31+offset),228,27+2*j),
                       (s*(30+offset),247+j*1.4,37+3*j),(s*(31+offset),271+j*1.5,53+4*j),
                       (s*(35+offset),291+j,77+4*j),(s*(40+j*.3),313+2*j,110+3*j),
                       (s*(34+j*.7),336+2.2*j,118+2*j),(s*(32+j*.7),342+2.4*j,109+2*j)],v)
            rad=curve([1.0,1.7,1.8,2.2,2.1,1.0,.5,.045],v)*(1+.25*np.sin(j))
            lock(path,rad,rad*.52,silver,'頭')
        # Twist the temple strands together above the ear and open them
        # toward the knot, where the three pin vanes thread through.
        for k in range(5):
            v=np.linspace(0,1,36)
            p=curve([(s*(7+2*k),158+2*k,11-k*1.1),(s*(25+k),170+3*k,8-k*2),
                     (s*(35+k*.4),189+k*3,6-k*1.7),(s*(36+k*.5),207+k*2,15+k),
                     (s*35,212+k,32+k*1.3),(s*29,205+2*k,48+k*.4),
                     (s*21,201+k*2,55)],v)
            r=curve([1.0,3.9,4.1,4.4,3.7,2.4,.17],v)
            lock(p,r,r*.46,silver,'頭')
        v=np.linspace(0,1,39)
        def vane(points,width):
            line=curve([(s*x,y,z) for x,y,z in points],v)
            st.tube(gold,line,width*(.10+.90*np.sin(np.pi*(.045+.925*v))**.55),'頭',8)
        vane([(37,210,22),(39,206,20),(40,200,17),(40,195,20),(40,193,25),(39,195,29)],1.04)
        for k in range(3):
            vane([(37.5,211.5,22),(39,206.5,25),(39,200+k*2,32),
                  (38,197+3*k,41),(35.8,194+3.5*k,47),(34,186+6*k,51+k*1.3)],.87-.1*k)
        vane([(38,208,20),(38.8,211,21),(38,213,22),(37.5,215,24)],1.45)
