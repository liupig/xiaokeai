"""Build the last, leatherwork and hardware in the same PMX rest space as the foot."""
import numpy as np
from functools import lru_cache
from scipy.interpolate import PchipInterpolator

TAU=2*np.pi
def unit(p):
    return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-10)
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def curve(x,y,z):
    return PchipInterpolator(x,y)(np.clip(z,x[0],x[-1]))

def build(p,faces,weights,names):
    # Horizontal intersections with the actual stocking, with interpolated skin weights.
    tri=faces[(p[faces][:,:,0].min(1)>0)&(p[faces][:,:,1].min(1)<2.8)]
    triangles=p[tri]; yy=triangles[:,:,1]
    @lru_cache(maxsize=512)
    def section(height):
        local=tri[(yy.min(1)<=height)&(yy.max(1)>height)]
        b=np.roll(local,-1,axis=1)
        ya,yb=p[local,1],p[b,1]
        cut=(ya<=height)!=(yb<=height)
        src,dst=local[cut],b[cut]
        frac=((height-p[src,1])/(p[dst,1]-p[src,1]))[:,None]
        q=p[src]+frac*(p[dst]-p[src]);w=weights[src]+frac*(weights[dst]-weights[src])
        return q[:,[0,2]].reshape(-1,2,2),w.reshape(-1,2,len(names))
    def contact(angle,h,offset=0):
        seg,ws=section(float(h))
        origin=np.array([1.205,min(1.01,.22+.72*h)])
        d=np.array([np.sin(angle),-np.cos(angle)])
        delta=seg[:,1]-seg[:,0];a=seg[:,0]-origin
        det=d[0]*delta[:,1]-d[1]*delta[:,0]
        safe=np.where(abs(det)>1e-9,det,1.)
        dist=(a[:,0]*delta[:,1]-a[:,1]*delta[:,0])/safe
        t=(a[:,0]*d[1]-a[:,1]*d[0])/safe
        ids=np.where((abs(det)>1e-9)&(t>=-1e-6)&(t<=1.000001)&(dist>0))[0]
        if not len(ids):raise ValueError(('missing foot section',angle,h))
        j=ids[np.argmax(dist[ids])];xz=origin+(dist[j]+offset)*d
        return np.array([xz[0],h,xz[1]]),ws[j,0]*(1-t[j])+ws[j,1]*t[j]
    def foot(q):
        w=np.zeros(q.shape[:-1]+(len(names),))
        toe=(1-smooth(-.27,.34,q[...,2]))*.90
        w[...,names.index('左足先EX')]=toe
        w[...,names.index('左足首D')]=1-toe
        return w
    parts=[]
    def grid(name,mat,q,expected,w=None,loop0=False,loop1=False):
        q=np.asarray(q);h,k=q.shape[:2];idx=np.arange(h*k).reshape(h,k)
        a=idx[:-1,:-1];b=idx[1:,:-1];c=idx[1:,1:];d=idx[:-1,1:]
        face=np.stack([a,b,c,a,c,d],-1).reshape(-1,3)
        def tangent(axis,cyclic):
            f=np.gradient(q,axis=axis)
            if cyclic:
                f=np.swapaxes(f,0,axis);v=np.swapaxes(q,0,axis)
                f[0]=f[-1]=(v[1]-v[-2])*.5
                f=np.swapaxes(f,0,axis)
            return f
        normal=unit(np.cross(tangent(0,loop0),tangent(1,loop1)))
        if (normal*expected).sum()<0:
            face=face[:,::-1];normal=-normal
        uv=np.stack(np.meshgrid(np.linspace(0,1,k),np.linspace(0,1,h)),axis=-1)
        if w is None:w=foot(q)
        parts.append((name,mat,q.reshape(-1,3),normal.reshape(-1,3),uv.reshape(-1,2),face,w.reshape(-1,len(names))))
    def tube(name,mat,points,radius,wt=None,closed=False,ns=8):
        tangent=unit(np.gradient(points,axis=0))
        if closed:tangent[0]=tangent[-1]=unit(points[1]-points[-2])
        up=np.broadcast_to([0,1,0],points.shape).copy()
        if abs(tangent[:,1]).max()>.97:up[:]=[1,0,0]
        u=unit(np.cross(tangent,up)); v=np.cross(tangent,u)
        a=np.linspace(0,TAU,ns+1)
        ray=u[:,None]*np.cos(a)[None,:,None]+v[:,None]*np.sin(a)[None,:,None]
        q=points[:,None]+radius*ray
        grid(name,mat,q,ray,None if wt is None else np.broadcast_to(wt[:,None],q.shape[:2]+(len(names),)),closed,True)
    def ellipsoid(name,mat,center,axes,radii,w):
        a,t=np.meshgrid(np.linspace(0,TAU,33),np.linspace(-np.pi/2+.001,np.pi/2-.001,15),indexing='ij')
        n=np.stack([np.cos(a)*np.cos(t),np.sin(t),np.sin(a)*np.cos(t)],-1)
        delta=(n*np.array(radii))@axes
        q=center+delta
        grid(name,mat,q,delta,np.broadcast_to(w,q.shape[:2]+(len(names),)),True)

    a=np.linspace(0,TAU,129); c=np.cos(a); sn=np.sin(a); t=(1-c)/2
    z=-1.04+2.73*t
    stations=[-1.04,-.98,-.83,-.55,-.23,.06,.29,.55,.83,1.10,1.34,1.51,1.62,1.69]
    widths=[0,.255,.395,.459,.466,.454,.425,.375,.319,.319,.325,.283,.185,0]
    half=np.sqrt(np.maximum(0,curve(stations,np.square(widths),z)))
    cx=1.21-.052*(1-smooth(-.83,.20,z))
    x=cx+np.sign(sn)*half
    base=curve([-1.04,-.80,-.35,.14,.37,.61,.86,1.11,1.38,1.69],
               [-.08,-.103,-.113,-.115,-.078,.096,.335,.565,.747,.818],z)
    perimeter=np.stack([x,base+.11,z],-1)
    outward=unit(np.stack([sn,np.zeros_like(a),-c],-1))
    rim_y=.335+.14*t+.96*smooth(.38,1,t)**1.5
    rim=np.array([contact(an,h,.029)[0] for an,h in zip(a,rim_y)])
    # A bevel turns up from the welt, then sweeps back across the toes into the low vamp.
    u=np.linspace(0,1,27)[None,:,None]
    q0=perimeter; q1=q0+.026*outward;q1[:,1]+=.19+.14*(1-t)
    q2=rim+(.075+.255*(1-t)**3)[:,None]*outward;q2[:,1]+=.035+.050*(1-t)
    vamp=((1-u)**3*q0[:,None]+3*(1-u)**2*u*q1[:,None]+3*(1-u)*u*u*q2[:,None]+u**3*rim[:,None])
    grid('整片漆皮鞋帮',22,vamp,outward[:,None]+[0,.3,0],loop0=True)
    tube('鞋口滚条',23,rim,.012,closed=True)
    # Welt and outsole have separate rolled edges. Close the underside across the shank.
    def edge_strip(name,mat,ys,insets):
        q=np.repeat(perimeter[:,None,:],len(ys),axis=1)
        q[:,:,1]=base[:,None]+np.array(ys)
        q+=outward[:,None]*np.array(insets)[None,:,None]
        grid(name,mat,q,outward[:,None],loop0=True)
    edge_strip('前掌鞋台',30,[.018,.026,.058,.087,.107,.115],[-.012,.006,.009,.008,.004,-.010])
    edge_strip('贴底耐磨层',26,[-.003,0,.009,.021,.030],[-.027,-.013,.001,.004,-.007])
    # Longitudinal ruled sole spans the two sides of the last.
    right=perimeter[:65].copy();left=perimeter[::-1][:65].copy()
    right[:,1]=left[:,1]=base[:65]-.002
    w=np.linspace(.005,.995,9)[None,:,None]
    sole=right[:,None]*(1-w)+left[:,None]*w
    grid('鞋底内腰',26,sole,np.array([0,-1,0]))
    tube('鞋台漆边',23,perimeter-.006*outward+[0,-.018,0],.0065,closed=True)
    # Tapered block heel with a small bevel and a replaceable dark top lift.
    ang=np.linspace(0,TAU,65)
    def heel(name,mat,levels,width,depth,zcent):
        sx=np.sign(np.cos(ang))*abs(np.cos(ang))**.48;sz=np.sign(np.sin(ang))*abs(np.sin(ang))**.50
        q=np.stack(np.broadcast_arrays(1.207+sx[:,None]*width,np.array(levels)[None,:],zcent+sz[:,None]*depth),-1)
        ex=np.stack([sx,np.zeros_like(sx),sz],-1)
        grid(name,mat,q,ex[:,None],loop0=True)
    heel('包漆方跟',22,[ -.059,-.046,.02,.40,.68,.80,.88],np.array([.163,.175,.177,.183,.205,.236,.23]),np.array([.113,.123,.124,.144,.172,.19,.18]),np.array([1.475,1.475,1.474,1.458,1.438,1.421,1.42]))
    heel('鞋跟天皮',26,[-.108,-.105,-.087,-.055,-.049],np.array([.001,.159,.173,.173,.162]),np.array([.001,.108,.117,.121,.112]),1.475)

    band_mid=2.44
    # Both band edges are traced on ankle cross-sections. Hardware inherits the
    # local band weights; the backstay interpolates through the ankle/shin joint.
    def band_surface(name,mat,angles,heights,pads,closed):
        points=[];ws=[]
        for angle in angles:
            row=[];weights_row=[]
            for h,pad in zip(heights,pads):
                q,w=contact(angle,h,pad);row.append(q);weights_row.append(w)
            points.append(row);ws.append(weights_row)
        q=np.array(points);w=np.array(ws)
        radial=np.stack([np.sin(angles),np.zeros_like(angles),-np.cos(angles)],-1)
        grid(name,mat,q,radial[:,None],w,closed)
        return q,w
    band,bandw=band_surface('贴踝一字带',24,a,band_mid+np.array([-.077,-.077,-.070,-.048,0,.048,.070,.077,.077]),
                            [.004,.017,.025,.029,.030,.029,.025,.017,.004],True)
    for j in (2,-3):tube('踝带封边'+str(j),23,band[:,j],.005,bandw[:,j],True)
    angles=np.linspace(np.pi-.23,np.pi+.23,17)
    band_surface('后跟提带',22,angles,np.linspace(1.36,band_mid,27),np.linspace(.018,.022,27),False)
    buckle_at=1.22
    anchor,bw=contact(buckle_at,band_mid,.049)
    rad=unit(np.array([np.sin(buckle_at),0,-np.cos(buckle_at)]))
    along=unit(np.array([np.cos(buckle_at),0,np.sin(buckle_at)])); vertical=np.array([0,1,0])
    arc=np.linspace(0,TAU,73)
    frame=(anchor+(.096*np.sign(np.cos(arc))*abs(np.cos(arc))**.40)[:,None]*along
           +(.093*np.sign(np.sin(arc))*abs(np.sin(arc))**.40)[:,None]*vertical)
    tube('圆角方扣',25,frame,.014,np.tile(bw,(len(frame),1)),True,12)
    prong=np.stack([anchor-.080*along,anchor+.010*rad,anchor+.090*along+.006*rad])
    tube('针扣',25,prong,.008,np.tile(bw,(3,1)))
    tail,tw=contact(buckle_at+.62,band_mid,.036)
    keeper=np.stack([tail-.078*vertical,tail+.078*vertical])
    tube('穿带袢',23,keeper,.018,np.tile(tw,(2,1)))

    # Double-fold grosgrain: continuous ribbon, open at the outer turn.
    xf=1.19;zf=-.31
    vv=vamp.reshape(-1,3); near=np.argsort((vv[:,0]-xf)**2+(vv[:,2]-zf)**2)[:5]
    bow=np.array([xf,vv[near,1].max()+.048,zf])
    axes=np.array([[1,0,0],[0,.86,-.51],[0,.51,.86]])
    ellipsoid('缝合结座',27,bow+[0,-.026,.003],axes,[.089,.061,.069],foot(bow))
    for sign in (-1,1):
        a2=np.linspace(0,TAU,81)
        stretch=(1-np.cos(a2))/2
        mid=bow+np.stack([sign*(.024+.337*stretch),.084*stretch+.017*np.sin(a2),.021*stretch+.078*np.sin(a2)],-1)
        wide=.026+.105*stretch**.60
        breadth=unit(np.stack([-.085*sign*stretch,.76+.09*stretch,.65-.10*stretch],-1))
        v=np.linspace(-1,1,17)
        ribbon=mid[:,None]+wide[:,None,None]*breadth[:,None]*v[None,:,None]
        ribbon[:,:,1]+=.019*(1-v*v)[None,:]*stretch[:,None]
        ribbon[:,:,2]-=.012*(1-v*v)[None,:]*stretch[:,None]
        # Both faces of a folded ribbon are visible from the front and side.
        ex=unit(np.cross(np.gradient(mid,axis=0),breadth))
        grid('折叠缎结'+str(sign),27,ribbon,ex[:,None],loop0=True)
        for j in (1,-2):
            tube('金丝织边'+str(sign)+str(j),25,ribbon[:,j],.0075,closed=True,ns=7)
    ellipsoid('宝石包镶',25,bow+[0,.027,-.023],axes,[.068,.049,.059],foot(bow))
    ellipsoid('蓝晶扣心',31,bow+[0,.047,-.041],axes,[.050,.044,.045],foot(bow))
    return parts
