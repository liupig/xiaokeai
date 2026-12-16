"""Fit closed organza sleeves and the six silk bodice panels to the posed V37 skin."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree
from PIL import Image

from fitting import DressedPose
from model import bdef, pmx, unit
from restore_body import faces_by_material
from shoulder_200 import ORIGIN, SCALE

SC = np.array([SCALE, -SCALE, SCALE])


class Mannequin:
    def __init__(self, runtime):
        self.path = next(runtime.glob('*.pmx'))
        self.m = m = pmx.load(str(self.path))
        self.groups = faces_by_material(m)
        self.slots = {a.name:i for i,a in enumerate(m.materials)}
        self.ids = [np.unique(g) for g in self.groups]
        rig = DressedPose(type('Figure', (), {'model':m})())
        rig.pose = json.loads((runtime/'preview-pose.json').read_text('utf8'))
        self.bones = np.array([rig.skin(i)[:3] for i in range(len(m.bones))])
        self.joints = {b.name:rig.posed(i)[:3,3]*SC+ORIGIN for i,b in enumerate(m.bones)}
        n = len(m.vertices)
        self.bi = np.zeros((n,4),'i'); self.bw = np.zeros((n,4),'f')
        for i,v in enumerate(m.vertices):
            b=v.weight
            vals=[1.] if b.type==0 else [b.weights[0],1-b.weights[0]] if len(b.bones)==2 else b.weights
            self.bi[i,:len(vals)]=b.bones
            self.bw[i,:len(vals)]=vals
        self.skin = np.unique(np.concatenate([self.groups[i].ravel() for i in (13,15,17)]))
        used=np.unique(self.bi[self.skin][self.bw[self.skin]>.00001])
        self.palette=used
        self.keepers={}
        self.w=np.zeros((n,len(used)),np.float32)
        for k,ix in enumerate(used):
            self.w[self.skin,k]=np.sum((self.bi[self.skin]==ix)*self.bw[self.skin],axis=1)
        co=np.array([v.co for v in m.vertices])
        self.p=np.empty_like(co)
        for a in range(0,n,30000):
            s=slice(a,min(n,a+30000))
            ma=np.einsum('nw,nwij->nij',self.bw[s],self.bones[self.bi[s]])
            self.p[s]=(np.einsum('nij,nj->ni',ma[:,:,:3],co[s])+ma[:,:,3])*SC+ORIGIN

    def set(self, ids, points, weights, uv=None):
        ids=ids.ravel(); points=points.reshape(-1,3); weights=weights.reshape(len(ids),-1)
        k=weights.argsort(axis=1)[:,-4:][:,::-1]
        w=np.take_along_axis(weights,k,axis=1)
        w=np.maximum(w,0); w/=np.maximum(w.sum(1)[:,None],1e-12)
        b=self.palette[k]
        ma=np.einsum('nw,nwij->nij',w,self.bones[b])
        native=(points-ORIGIN)/SC
        co=np.linalg.solve(ma[:,:,:3],(native-ma[:,:,3])[:,:,None])[:,:,0]
        self.p[ids]=points
        for i,pos,bo,bw in zip(ids,co,b,w):
            self.m.vertices[i].co=pos.tolist(); self.m.vertices[i].weight=bdef(bo.tolist(),bw.tolist())
        if uv is not None:
            for i,tc in zip(ids,uv.reshape(-1,2)):self.m.vertices[i].uv=tc.tolist()

    def faces(self, slot, faces):
        faces=np.asarray(faces,dtype=np.int32).reshape(-1,3)
        self.groups[slot]=faces; self.m.materials[slot].vertex_count=faces.size

    def normals(self, slots):
        allfaces=np.concatenate([self.groups[k] for k in slots])
        ids,inv=np.unique(allfaces,return_inverse=True); f=inv.reshape(-1,3)
        co=np.array([self.m.vertices[i].co for i in ids]);tri=co[f]
        n=-np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); total=np.zeros_like(co)
        for col in f.T:np.add.at(total,col,n)
        for i,v in zip(ids,unit(total)):self.m.vertices[i].normal=v.tolist()

    def capacity(self,slot,count):
        previous=self.ids[slot];extra=count-len(previous)
        if extra<=0:return
        start=len(self.m.vertices)
        self.m.vertices.extend(pmx.Vertex() for _ in range(extra))
        self.p=np.vstack((self.p,np.zeros((extra,3))))
        self.ids[slot]=np.r_[previous,np.arange(start,start+extra)]


class RadialSurface:
    """Intersect actual skin triangles with planes, retaining their barycentric bone weights."""
    def __init__(self, fig, faces, heights, frame, limit, *, far=True):
        self.heights=heights; self.frame=frame
        cols=160; self.cols=cols
        theta=np.arange(cols)*2*np.pi/cols
        dx,dz=np.sin(theta)[:,None],np.cos(theta)[:,None]
        tri=fig.p[faces]; wc=len(fig.palette)
        radius=np.full((len(heights),cols),np.nan); weights=np.zeros((len(heights),cols,wc),'f')
        origins,axes,outer,front=frame(heights)
        for row,(o,ax,ex,ez) in enumerate(zip(origins,axes,outer,front)):
            h=(tri-o)@ax
            take=(h.min(1)<=0)&(h.max(1)>0)
            ii=np.flatnonzero(take)
            if not len(ii):continue
            h=h[ii];f=tri[ii]; k=np.arange(len(ii))
            # A plane cuts two edges incident on the lone vertex on its side.
            pos=h>0; odd=np.where(pos.sum(1)[:,None]==1,pos,~pos).argmax(1)
            j=(odd+1)%3; l=(odd+2)%3
            b=h[k,odd]/(h[k,odd]-h[k,j]); c=h[k,odd]/(h[k,odd]-h[k,l])
            A=f[k,odd]*(1-b[:,None])+f[k,j]*b[:,None]-o
            B=f[k,odd]*(1-c[:,None])+f[k,l]*c[:,None]-o
            x,z=A@ex,A@ez; vx,vz=(B-A)@ex,(B-A)@ez
            det=dx*vz-dz*vx
            det=np.where(abs(det)>1e-10,det,np.nan)
            dist=(x*vz-z*vx)/det; along=(x*dz-z*dx)/det
            ok=(along>=-1e-6)&(along<=1.000001)&(dist>1)&(dist<limit)
            valid=ok.any(1)
            sel=np.where(ok,dist,-np.inf if far else np.inf)
            pick=(sel.argmax(1) if far else sel.argmin(1))[valid]
            v=along[valid,pick]; corners=faces[ii[pick]]
            aa=b[pick]*(1-v);bb=c[pick]*v
            radius[row,valid]=dist[valid,pick]
            weights[row,valid]=(fig.w[corners[np.arange(len(pick)),odd[pick]]]*(1-aa-bb)[:,None]
                                +fig.w[corners[np.arange(len(pick)),j[pick]]]*aa[:,None]
                                +fig.w[corners[np.arange(len(pick)),l[pick]]]*bb[:,None])
        self.valid=np.isfinite(radius)
        if not self.valid.any():raise ValueError('No intersections in fitting volume')
        # Periodic fill also handles the continuous skin where the arm joins the axilla.
        rr=np.tile(radius,(1,3)); wp=np.tile(weights,(1,3,1))
        nearest=distance_transform_edt(~np.isfinite(rr),return_distances=False,return_indices=True)
        self.raw=rr[tuple(nearest)][:,cols:2*cols]
        self.radius=gaussian_filter(self.raw,(.9,1.25),mode=('nearest','wrap'))
        self.weights=wp[tuple(nearest)][:,cols:2*cols]

    def sample(self,h,a, radius=None):
        h,a=np.broadcast_arrays(h,a); shp=h.shape
        y=np.clip((h.flatten()-self.heights[0])/(self.heights[1]-self.heights[0]),0,len(self.heights)-1)
        x=(a.flatten()*self.cols/(2*np.pi))%self.cols
        i=y.astype(int);j=x.astype(int); u=(x-j)[:,None];v=(y-i)[:,None]
        def interp(grid):
            q=grid if grid.ndim==3 else grid[:,:,None]
            return ((1-v)*((1-u)*q[i,j]+u*q[i,(j+1)%self.cols])+
                    v*((1-u)*q[np.minimum(i+1,len(q)-1),j]+u*q[np.minimum(i+1,len(q)-1),(j+1)%self.cols]))
        r=interp(self.radius if radius is None else radius).reshape(shp)
        w=interp(self.weights).reshape(*shp,-1)
        o,_,ex,ez=self.frame(h)
        dr=ex*np.sin(a)[...,None]+ez*np.cos(a)[...,None]
        return o,dr,r,w


def grid_faces(ids):
    a,b,c,d=ids[:-1,:-1],ids[:-1,1:],ids[1:,:-1],ids[1:,1:]
    return np.stack((a,b,c,c,b,d),axis=-1).reshape(-1,3)


def oriented_grid(ids,p,exterior):
    faces=grid_faces(np.arange(ids.size).reshape(ids.shape))
    pts=p.reshape(-1,3)[faces]
    # Chart Y is down, so its oriented area has the opposite handedness to PMX.
    dot=(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])*exterior.reshape(-1,3)[faces].mean(1)).sum(1)
    if np.median(dot)<0:faces=faces[:,::-1]
    return ids.ravel()[faces]


def cord(fig,slot,paths):
    fig.capacity(slot,sum(len(p)*n for p,_,_,n in paths))
    ids=fig.ids[slot]; pieces=[]; offset=0
    for line,w,rad,sectors in paths:
        tangent=unit(np.gradient(line,axis=0))
        # Parallel transport the cross section round the bias binding.
        normal=np.empty_like(line)
        seed=np.eye(3)[np.argmin(abs(tangent[0]))]
        normal[0]=unit(np.cross(tangent[0],seed))
        for i in range(1,len(line)):normal[i]=unit(normal[i-1]-tangent[i]*np.dot(tangent[i],normal[i-1]))
        if np.linalg.norm(line[0]-line[-1])<.03:normal[-1]=normal[0];tangent[-1]=tangent[0]
        second=unit(np.cross(tangent,normal));angle=np.arange(sectors)*2*np.pi/sectors
        dr=normal[:,None]*np.cos(angle)[None,:,None]+second[:,None]*np.sin(angle)[None,:,None]
        size=len(line)*sectors;grid=ids[offset:offset+size].reshape(len(line),sectors);offset+=size
        points=line[:,None]+rad*dr
        fig.set(grid,points,np.repeat(w[:,None],sectors,axis=1))
        wrap=lambda v:np.concatenate([v,v[:,0:1]],axis=1)
        pieces.append(oriented_grid(wrap(grid),wrap(points),wrap(dr)))
    fig.faces(slot,np.vstack(pieces));fig.normals([slot])


ANGLES=np.array([-90,-62,-35,0,35,65,90,122,158,189,225,250,270])
TOP=[31,16,4.8,8,14,21,24,23,19,22,30,33,31]
HEMS=[
    [40,23,12,23,33,40,43,40,32,32,38,41,40],
    [50,33,36,63,87,107,112,101,72,49,46,49,50],
    [68,43,46,75,101,119,124,108,82,62,59,65,68],
    [94,103,109,102,88,79,74,78,87,98,108,104,94],
]


def sleeve(fig,side):
    sign=-1 if side=='右' else 1
    joint,elbow,wrist=[fig.joints[side+s] for s in ('腕','ひじ','手首')]
    upper=unit(elbow-joint); lower=unit(wrist-elbow); length=np.linalg.norm(elbow-joint)
    def frame(h):
        h=np.asarray(h);v=h[...,None]
        # Rounded elbow transition of the measured arm axis.
        turn=np.clip((v-length+9)/18,0,1)
        bend=np.where(v<length-9,0,np.where(v>length+9,v-length,(v-length+9)**2/36))
        o=joint+v*upper+bend*(lower-upper);axis=unit(upper+(lower-upper)*turn)
        ez=unit([0.,0.,-1.]+axis*axis[...,2:3])
        ex=unit(np.cross(axis,ez))*(-sign)
        return o,axis,ex,ez
    body=fig.groups[13]
    bone_mask=np.array([fig.m.bones[j].name.startswith(side) and any(s in fig.m.bones[j].name for s in ('腕','ひじ','手捩','手首')) for j in fig.palette])
    arm=body[fig.w[body][:,:,bone_mask].sum(2).mean(1)>.17]
    levels=np.arange(3.,137.,1.5)
    base=RadialSurface(fig,arm,levels,frame,33,far=False)
    support=np.maximum(base.radius, base.raw-.22)
    # Seat the upper seam of the bell sleeve under the organza. Its opening
    # and pearl facing at the wrist retain their existing cut and binding.
    cuffslot=fig.slots[side+'象牙白阔袖·面料']
    cuff=fig.ids[cuffslot].reshape(48,55)
    head=cuff[:23];old=fig.p[head].copy()
    hh=(old-joint)@upper
    for _ in range(3):
        o,ax,ex,ez=frame(hh);hh+=((old-o)*ax).sum(2)
    o,ax,ex,ez=frame(hh);rel=old-o
    raw_angle=np.unwrap(np.arctan2((rel*ex).sum(2),(rel*ez).sum(2)),axis=1)
    turn=np.sign(np.median(raw_angle[:,-1]-raw_angle[:,0])) or 1.
    clean_angle=raw_angle[:,0:1]+np.linspace(0,turn*2*np.pi,55)
    mix=np.linspace(0,1,len(head))[:,None];mix=mix*mix*(3-2*mix)
    a=raw_angle+(1-mix)*np.angle(np.exp(1j*(clean_angle-raw_angle)))
    hh=hh*mix+(1-mix)*(83.0+1.9*np.sin(a))
    o,dr,rr,ww=base.sample(hh,a,support)
    desired=o+dr*(rr+.52)[...,None]
    q=desired*(1-mix[...,None])+old*mix[...,None]
    orig_w=np.zeros_like(ww)
    for k,b in enumerate(fig.palette):orig_w[...,k]=((fig.bi[head]==b)*fig.bw[head]).sum(2)
    w=ww*(1-mix[...,None])+orig_w*mix[...,None]
    fig.set(head[:-1],q[:-1],w[:-1]);fig.normals([cuffslot])
    # The cuff crown has now been fitted. A smooth, slowly widening envelope
    # supports the organza above it without imprinting its cut edge in silk.
    bell=RadialSurface(fig,fig.groups[cuffslot],levels,frame,40)
    brow=np.where(bell.valid,bell.raw,support)
    extra=np.maximum(0,brow-support)
    extra=gaussian_filter(extra,(4.,3.5),mode=('nearest','wrap'))
    support+=np.clip((levels-78)/23,0,1)[:,None]*np.minimum(extra,8)
    ang=np.linspace(-np.pi/2,3*np.pi/2,41)
    u=np.linspace(0,1,37)[:,None]
    a=np.broadcast_to(ang,(37,len(ang)))
    x=np.rad2deg(ang)
    top=PchipInterpolator(ANGLES,TOP)(x)
    report=[]
    for level,ch in enumerate('一二三四'):
        start=top+level*.85; end=PchipInterpolator(ANGLES,HEMS[level])(x)
        h=(1-u)*start+u*end
        o,dr,r,w=base.sample(h,a,support)
        wave=(.5+.5*np.cos(2*a-.55))*np.sin(np.pi*u)
        outside=np.maximum(0,np.sin(a))
        slack=([1.6,1.16,.86,.64][level]+u**1.65*([5.8,8.0,4.3,2.0][level]+[3,8.7,4.5,1.4][level]*outside**2)
               +wave*[1.7,2.1,1.6,1.4][level])
        if level==0:
            slack=1.35+10.2*outside**2*(1-u)**1.45+.95*wave
        elif level==2:
            slack=.95+.92*wave+(2.25+2.65*outside**2)*u**1.65
        p=o+(r+slack)[...,None]*dr
        p[:,-1]=p[:,0];w[:,-1]=w[:,0]
        halves=[];slots=[]
        for rear,block in ((False,slice(0,21)),(True,slice(20,41))):
            label=side+('后' if rear else '前')+'肩纱'+ch
            s=next(i for n,i in fig.slots.items() if n.startswith(label+'·') and n.endswith(('薄绡','面料')))
            ids=fig.ids[s].reshape(37,21); q=p[:,block];sw=w[:,block]
            # S runs with the bias strip on both halves, continuous at both seams.
            v=np.broadcast_to(np.linspace(1,0,21) if rear else np.linspace(0,1,21),ids.shape)
            fig.set(ids,q,sw,np.stack((v,np.broadcast_to(u,ids.shape)),axis=-1))
            halves.append(ids.copy());slots.append(s)
            gold=fig.slots[label+'·金线']
            # Each hem follows a half circumference. The fore and aft bindings
            # meet at precisely the same point at the lateral and axillary seams.
            fine=np.linspace(0,20,37)
            line=PchipInterpolator(np.arange(21),q[-1],axis=0)(fine)
            ww=PchipInterpolator(np.arange(21),sw[-1],axis=0)(fine)
            cord(fig,gold,[(line,ww,[.30,.27,.22,.20][level],8)])
            if not rear:
                rolled=fig.slots[label+'·卷边']
                # Closed top binding, plus a short diagonal selvedge following
                # the most visible sweep of each petal on the front face.
                if level==0:
                    xp=np.linspace(0,40,49)
                    ln=PchipInterpolator(np.arange(41),p[0],axis=0)(xp)
                    ww=PchipInterpolator(np.arange(41),w[0],axis=0)(xp)
                else:ln=p[0];ww=w[0]
                # The diagonal is surface sampled, with interpolated skin weights.
                ix=np.arange(37); fraction=4+13*(u[:,0]**.85);j=fraction.astype(int);val=(fraction-j)[:,None]
                diagonal=q[ix,j]*(1-val)+q[ix,j+1]*val
                dw=sw[ix,j]*(1-val)+sw[ix,j+1]*val
                cord(fig,rolled,[(ln,ww,.28,7),(diagonal,dw,.16,7)])
                if level==0:
                    fig.keepers[side]=(rolled,[(ln,ww,.28,7),(diagonal,dw,.16,7)],q[0,:12].copy(),sw[0,:12].copy())
        # Share the actual PMX vertex indices at BOTH seams. Each cross section
        # has one closed loop of 40 edges, even with all other clothing hidden.
        halves[1][:,0]=halves[0][:,-1];halves[1][:,-1]=halves[0][:,0]
        for i,(ids,block) in enumerate(zip(halves,(slice(0,21),slice(20,41)))):
            fig.faces(slots[i],oriented_grid(ids,p[:,block],dr[:,block]))
        fig.normals(slots)
        edges=np.vstack([fig.groups[k] for k in slots])
        ed=np.vstack([edges[:,[0,1]],edges[:,[1,2]],edges[:,[2,0]]])
        _,counts=np.unique(np.sort(ed,axis=1),axis=0,return_counts=True)
        assert (counts==1).sum()==80 and (counts>2).sum()==0
        report.append((side+ch,round(float(slack[0].min()),2),round(float(slack[0].max()),2)))
    return report


def bodice(fig):
    def frame(h):
        h=np.asarray(h);o=np.zeros((*h.shape,3))
        o[...,0]=267.;o[...,1]=h;o[...,2]=np.clip(8+.13*(240-h),4,14)
        return (o,*[np.broadcast_to(v,o.shape) for v in ([0,1,0],[1,0,0],[0,0,-1])])
    faces=np.concatenate([fig.groups[i] for i in (13,15,17)])
    arm=np.array([any(s in fig.m.bones[j].name for s in ('腕','ひじ','手首','指')) for j in fig.palette])
    skin=faces[fig.w[faces][:,:,arm].sum(2).mean(1)<.26]
    body=RadialSurface(fig,skin,np.arange(183.,308.,.85),frame,54.)
    safe=np.maximum(body.raw-.08,body.radius)
    waistband=RadialSurface(fig,np.concatenate([fig.groups[i] for i in (81,82,174,175,176)]),
                            np.arange(246.,340.,1.1),frame,69)
    high=gaussian_filter1d(waistband.heights[waistband.valid.argmax(0)],2.2,mode='wrap')
    def belt_edge(a):
        return np.interp(a*waistband.cols/(2*np.pi),np.arange(waistband.cols),high,period=waistband.cols)
    def fitted(h,a,lift):
        o,n,r,w=body.sample(h,a,safe)
        return o+n*(r+lift)[...,None],n,w
    front,back=79,80
    tg,ug=np.meshgrid(np.linspace(0,1,45),np.linspace(0,1,93),indexing='ij')
    ids=fig.ids[front].reshape(tg.shape)
    uv=np.array([fig.m.vertices[k].uv for k in ids.flat]).reshape(45,93,2)
    ah=(ug-.5)*np.pi
    h=237+(uv[...,1]*800-373)*.143-1.3*(1-tg)**2*(2*np.abs(ug-.5))**4
    h+=tg**4*np.maximum(0,belt_edge(ah[-1])+6-h[-1])[None,:]
    # Keep the small valley at the centre front while carrying the underarm
    # elevation and full cup circumference into the back piece.
    back_a=np.pi/2+ug*np.pi
    c=(1-np.cos(ug*np.pi))*.5; end=(1-c)*h[:,-1:]+c*h[:,:1]
    arch=np.sin(ug*np.pi)**1.4
    back_h=(1-arch)*end+arch*(253.5*(1-tg)+286.5*tg)
    back_h+=tg**4*np.maximum(0,belt_edge(back_a[-1])+6-back_h[-1])[None,:]
    lines=[];grids=[]
    for slot,angle,height in ((front,ah,h),(back,back_a,back_h)):
        idx=fig.ids[slot].reshape(tg.shape)
        q,normal,sw=fitted(height,angle,.90)
        fig.set(idx,q,sw)
        fig.faces(slot,oriented_grid(idx,q,normal))
        lines.append((q[0],sw[0]));grids.append((q,sw))
    for slot,line in zip((64,65),lines):cord(fig,slot,[(*line,.18,8)])
    fig.normals([front,back])
    # All six face/lining pairs use the very same fitted chart. The ordered
    # normal relief gives each lap its own physical thickness and clean edge.
    coords=uv.reshape(-1,2);tree=cKDTree(coords)
    target=np.stack((h,ah),axis=-1).reshape(-1,2)
    interpolator=LinearNDInterpolator(coords,target)
    old_gaps=[];new_gaps=[]
    for level,slot in enumerate(range(168,174)):
        idx=fig.ids[slot];count=len(idx)//2
        face,inside=idx[:count],idx[count:]
        art=np.array([fig.m.vertices[j].uv for j in face])
        where=interpolator(art);missing=~np.isfinite(where[:,0])
        where[missing]=target[tree.query(art[missing])[1]]
        yy,aa=where.T
        o,dr,r,_=body.sample(yy,aa,safe)
        old_gaps.extend((np.linalg.norm((fig.p[face]-o)[:,[0,2]],axis=1)-r).tolist())
        lift=1.34+level*.31+.07*np.sin(art[:,0]*22+art[:,1]*8)
        q,_,w=fitted(yy,aa,lift)
        fig.set(face,q,w);fig.set(inside,q-dr*.18,w)
        # Original panel faces carry a shell wall as well as a fabric back.
        f=fig.groups[slot];outer=f[np.isin(f,face).all(axis=1)]
        tri=fig.p[outer]
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        expected=dr[np.searchsorted(face,outer)].mean(1)
        if np.median((n*expected).sum(1))<0:fig.faces(slot,f[:,::-1])
        fig.normals([slot])
        new_gaps.extend(lift.tolist())
    return lines,np.percentile(old_gaps,[50,95]),np.percentile(new_gaps,[50,95])


def shoulder_skin(fig):
    # Paired orthographic depth fields at sub-millimetre spacing. Selecting
    # the facing side explicitly keeps the tie outside the back of the deltoid.
    scale=2.5;x0,y0=215.,167.
    near=np.full((244,268),np.inf);far=-near.copy()
    skin=np.concatenate((fig.groups[13],fig.groups[17]))
    tri=fig.p[skin].copy();tri[:,:,0]=(tri[:,:,0]-x0)*scale;tri[:,:,1]=(tri[:,:,1]-y0)*scale
    lo=np.maximum(0,np.floor(tri[:,:,:2].min(1))).astype(int)
    hi=np.minimum([near.shape[1]-1,near.shape[0]-1],np.ceil(tri[:,:,:2].max(1))).astype(int)
    for (a,b,c),(x,y),(xx,yy) in zip(tri,lo,hi):
        if x>xx or y>yy:continue
        e=b-a;v=c-a;det=e[0]*v[1]-e[1]*v[0]
        if abs(det)<1e-8:continue
        gy,gx=np.ogrid[y:yy+1,x:xx+1]
        h=((gx-a[0])*v[1]-(gy-a[1])*v[0])/det; k=(e[0]*(gy-a[1])-e[1]*(gx-a[0]))/det
        z=a[2]+h*e[2]+k*v[2];ok=(h>=0)&(k>=0)&(k+h<=1)
        sl=np.s_[y:yy+1,x:xx+1];near[sl]=np.minimum(near[sl],np.where(ok,z,np.inf))
        far[sl]=np.maximum(far[sl],np.where(ok,z,-np.inf))
    valid=np.isfinite(near)
    crest=valid.argmax(0)/scale+y0
    index=distance_transform_edt(~valid,return_distances=False,return_indices=True)
    near=near[tuple(index)];far=far[tuple(index)]
    def depth(x,y,back):
        pos=[(y-y0)*scale,(x-x0)*scale]
        return map_coordinates(far if back else near,pos,order=1,mode='nearest')
    return lambda x:np.interp((x-x0)*scale,np.arange(len(crest)),gaussian_filter1d(crest,1.6)),depth


def straps(fig,lines):
    crest,depth=shoulder_skin(fig)
    swtree=cKDTree(fig.p[fig.skin])
    def weighted(points):
        d,j=swtree.query(points,k=6)
        w=1/(.55+d)**2;w/=w.sum(1)[:,None]
        return np.einsum('nk,nkb->nb',w,fig.w[fig.skin[j]])
    for side,pin in (('右',232.),('左',302.)):
        front_col=int(np.argmin((lines[0][0][:,0]-pin)**2+.15*(lines[0][0][:,1]-221)**2))
        slot=fig.slots[side+'吊带·珠光边']
        a=lines[0][0][front_col]
        back_col=int(np.argmin(abs(lines[1][0][:,0]-(239 if side=='右' else 295))))
        b=lines[1][0][back_col]
        t=np.linspace(0,1,77)
        mid=239.5 if side=='右' else 294.5
        x=PchipInterpolator([0,.5,1],[a[0],mid,b[0]])(t)
        cap=crest(x)
        y=cap+.18+(np.where(t<.5,a[1],b[1])-cap)*np.cos(t*np.pi)**2
        front=depth(x,y,False);back=depth(x,y,True)
        turn=np.clip((t-.465)/.07,0,1);turn=turn**2*(3-2*turn)
        z=front*(1-turn)+back*turn
        # Conservatively smooth only towards the air on each half of the strap.
        sm=gaussian_filter1d(z,1.3)
        z=np.where(t<.465,np.minimum(sm,z),np.where(t>.535,np.maximum(sm,z),sm))
        z+=(2*turn-1)*.90
        line=np.stack((x,y-.65*np.exp(-((t-.5)/.095)**2),z),axis=1)
        line[0]=a;line[-1]=b
        w=weighted(line)
        w[0]=lines[0][1][front_col];w[-1]=lines[1][1][back_col]
        cord(fig,slot,[(line,w,.55,8)])
        fine=line.copy();fine[:,0]+=.43 if side=='左' else -.43
        cord(fig,fig.slots[side+'吊带·金线'],[(fine,w,.13,8)])
        slot,paths,lip,weights=fig.keepers[side]
        i,j=np.unravel_index(np.argmin(np.linalg.norm(lip[:,None]-line[None,:30],axis=2)),(len(lip),30))
        t=np.linspace(0,1,13)[:,None]
        chord=lip[i]+t*(line[j]-lip[i])
        loop=chord.copy();loop[:,2]=np.minimum(chord[:,2],depth(chord[:,0],chord[:,1],False)-.8)
        loop[0]=lip[i];loop[-1]=line[j]
        cw=(1-t)*weights[i]+t*w[j]
        cord(fig,slot,paths+[(loop,cw,.32,7)])


def dye_overlap(runtime):
    for level in range(4):
        for rear in (False,True):
            f=runtime/'textures'/('200-leaf-'+str(level)+('-reverse' if rear else '-face')+'.png')
            im=np.array(Image.open(f).convert('RGBA'))
            v,u=np.meshgrid(np.linspace(0,1,im.shape[0]),np.linspace(0,1,im.shape[1]),indexing='ij')
            theta=(270-180*u) if rear else (-90+180*u)
            start=PchipInterpolator(ANGLES,TOP)(theta)+level*.85
            end=PchipInterpolator(ANGLES,HEMS[level])(theta)
            h=(1-v)*start+v*end
            if level:
                covered=np.maximum.reduce([PchipInterpolator(ANGLES,r)(theta) for r in HEMS[:level]])
                emerge=np.clip((h-covered+9)/16,0,1)
                alpha=.25+.75*emerge*emerge*(3-2*emerge)
                im[:,:,3]=(im[:,:,3]*alpha*(.63 if rear else .92)).astype('uint8')
            elif rear:im[:,:,3]=(im[:,:,3]*.68).astype('uint8')
            Image.fromarray(im).save(f)


def build(runtime):
    fig=Mannequin(runtime)
    for side in ('右','左'):print('Closed rings',sleeve(fig,side),flush=True)
    lines,old,new=bodice(fig);straps(fig,lines)
    dye_overlap(runtime)
    ignored=set()
    for name,slot in fig.slots.items():
        if '肩纱' in name:ignored.update(fig.ids[slot].tolist())
        if name.endswith('象牙白阔袖·面料'):ignored.update(fig.ids[slot].reshape(48,55)[:22].ravel().tolist())
    for morph in fig.m.morphs:
        if isinstance(morph,pmx.VertexMorph) and morph.name in ('RearStudy','ProfileStudy'):
            morph.offsets=[o for o in morph.offsets if o.index not in ignored]
    print('Petal radial clearance in drawing units, median/p95. Before:',old,'after:',new,flush=True)
    config=runtime/'xiaokeai-pbr.json';cfg=json.loads(config.read_text('utf8'))
    for name,info in cfg['wardrobeParts'].items():
        if '肩纱' in name:
            part=info['piece']
            info['piece']=part[0]+'环肩纱'+part[-1]
    config.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    fig.m.faces=np.concatenate(fig.groups).tolist()
    pmx.save(str(fig.path),fig.m)


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve())
