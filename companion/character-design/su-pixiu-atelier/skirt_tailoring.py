"""Fit the separate sash and skirt gores on the posed body in plate 200's coordinates."""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates, minimum_filter
from scipy.spatial import cKDTree

from armhole_fit import Mannequin, RadialSurface, cord, oriented_grid
from model import pmx, unit
from wardrobe_patterns import sheet_path, triangulate

PI=np.pi

def fade(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def mix(a,b,t):
    return a+(b-a)*t[...,None]

def knots(k,v,x):
    return PchipInterpolator(k,v)(np.clip(x,k[0],k[-1]))

def grid(shape):
    return np.meshgrid(*(np.linspace(0,1,n) for n in shape),indexing='ij')

def frame(h):
    h=np.asarray(h);o=np.stack((np.full_like(h,267.),h,np.full_like(h,8.)),axis=-1)
    return (o,*[np.broadcast_to(v,o.shape) for v in ([0,1,0],[1,0,0],[0,0,-1])])

def polar(p):
    return np.arctan2(p[...,0]-267,8-p[...,2])

def field(coords,values):
    coords=coords.reshape(-1,2)
    values=values.reshape((len(coords),-1))
    mesh=LinearNDInterpolator(coords,values)
    tree=cKDTree(coords)
    def read(q):
        result=mesh(q)
        bad=~np.isfinite(result).all(-1)
        if bad.any():result[bad]=values[tree.query(q[bad])[1]]
        return result
    return read

def front_depth(p,faces,bounds=(188,347,345,693),pad=0):
    x0,y0,x1,y1=bounds
    depth=np.full((y1-y0+1,x1-x0+1),np.inf)
    tris=p[faces]
    tris=tris[(tris[:,:,1].min(1)<=y1)&(tris[:,:,1].max(1)>=y0)]
    for a,b,c in tris:
        box=np.array([a,b,c])[:,:2]
        lo=np.maximum(np.floor(box.min(0)).astype(int),[x0,y0])
        hi=np.minimum(np.ceil(box.max(0)).astype(int),[x1,y1])
        if (hi<lo).any():continue
        e=b-a;g=c-a;det=e[0]*g[1]-e[1]*g[0]
        if abs(det)<1e-7:continue
        x,y=lo;xx,yy=hi;j,i=np.ogrid[y:yy+1,x:xx+1]
        u=((i-a[0])*g[1]-(j-a[1])*g[0])/det
        v=((j-a[1])*e[0]-(i-a[0])*e[1])/det
        out=depth[y-y0:yy-y0+1,x-x0:xx-x0+1]
        np.minimum(out,np.where((u>=-.001)&(v>=-.001)&(u+v<=1.001),a[2]+e[2]*u+g[2]*v,np.inf),out=out)
    dist,idx=distance_transform_edt(~np.isfinite(depth),return_indices=True)
    z=depth[tuple(idx)]+np.minimum(dist,70)*.55
    z=np.minimum(z+.28,gaussian_filter(z,2.))
    if pad:z=minimum_filter(z,size=2*pad+1,mode='nearest')
    return lambda x,y:map_coordinates(z,[y-y0,x-x0],order=1,mode='nearest')

class Fitting:
    def __init__(self,runtime):
        self.f=f=Mannequin(runtime)
        self.old=f.p.copy();self.used=set()
        self.cfg=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))
        skin=np.concatenate([f.groups[i] for i in (13,15,17)])
        arms=np.array([any(s in f.m.bones[j].name for s in ('腕','ひじ','手首','指')) for j in f.palette])
        skin=skin[f.w[skin][:,:,arms].sum(2).mean(1)<.2]
        self.skin_faces=skin.copy()
        self.leg=front_depth(f.p,skin,pad=3)
        # A radial ray passing through a waist UV seam can reach the far arm.
        # Use the first torso crossing and discard disconnected arm sections.
        mid=f.p[skin].mean(1)
        width=np.interp(mid[:,1],[252,277,294,312,330,352,382,408],[46,41,39,46,54,61,63,64])
        skin=skin[abs(mid[:,0]-267)<width]
        h=np.arange(252.,406.,.85)
        self.body=RadialSurface(f,skin,h,frame,70,far=False)
        self.safe=np.maximum(self.body.raw,self.body.radius)
        bod=RadialSurface(f,np.concatenate([f.groups[k] for k in (79,80,*range(168,174))]),
                          h,frame,71)
        self.support=np.maximum(self.safe,np.where(bod.valid,bod.raw,0))
        # Keep every existing lower-skirt driver when changing positions in the fitted pose.
        allids=np.unique(np.concatenate([f.ids[k] for k in range(83,95)]))
        extra=np.setdiff1d(np.unique(f.bi[allids][f.bw[allids]>1e-7]),f.palette)
        self.extra=len(extra);f.palette=np.r_[f.palette,extra]
        self.runtime=runtime
    def weights(self,ids):
        f=self.f
        return np.stack([np.sum((f.bi[ids]==j)*f.bw[ids],axis=-1) for j in f.palette],axis=-1)
    def surf(self,h,a,ease,belt=False):
        o,n,r,w=self.body.sample(h,a,self.support if belt else self.safe)
        if self.extra:w=np.pad(w,[(0,0)]*(w.ndim-1)+[(0,self.extra)])
        return o+n*(r+ease)[...,None],w
    def front(self,x,h,ease,belt=False):
        # Invert projected x on the front circumference, including the first quadrant of the hip.
        sign=np.sign(x-267);lo=np.zeros_like(x);hi=np.full_like(x,PI*.495)
        for _ in range(12):
            mid=(lo+hi)*.5
            o,n,r,_=self.body.sample(h,mid*sign,self.support if belt else self.safe)
            dx=np.sin(mid)*(r+ease)
            lo=np.where(dx<abs(x-267),mid,lo);hi=np.where(dx<abs(x-267),hi,mid)
        return self.surf(h,(lo+hi)*.5*sign,ease,belt)
    def put(self,k,ids,p,w,uv=None):
        self.f.set(ids,p,w,uv);self.used.add(k)
    def fitted_old(self,k,ease,amount):
        f=self.f;ids=f.ids[k];p=self.old[ids];a=polar(p)
        q,w=self.surf(p[:,1],a,ease)
        b=amount(p[:,1])
        self.put(k,ids,mix(p,q,b),mix(self.weights(ids),w,b))
    def uv(self,ids):
        return np.array([self.f.m.vertices[i].uv for i in ids.ravel()]).reshape(*ids.shape,2)
    def recipe(self,slots,**edits):
        names={self.f.m.materials[k].name for k in slots}
        recipes=self.cfg['finishes']
        for r in list(recipes):
            hit=names.intersection(r['materials'])
            if not hit:continue
            if hit==set(r['materials']):r.update(edits)
            else:
                r['materials']=[n for n in r['materials'] if n not in hit]
                subset=dict(r,materials=sorted(hit))
                subset.update(edits)
                recipes.append(subset)
    def texture(self,k,filename,arr):
        p=self.runtime/'textures'/filename
        image=Image.fromarray(np.uint8(np.clip(arr,0,255)))
        image.save(p,quality=95,subsampling=0) if p.suffix=='.jpg' else image.save(p)
        tex=pmx.Texture();tex.path=str(p);self.f.m.textures.append(tex)
        mat=self.f.m.materials[k];mat.texture=len(self.f.m.textures)-1;mat.diffuse=[1,1,1,1]
    def belt(self):
        f=self.f
        front=f.ids[81].reshape(42,85);back=f.ids[82].reshape(42,85)
        t,u=grid(front.shape);arc=(u-.5)*PI;old=self.old[front]
        h=old[...,1].copy()
        # Both upper corners and the pointed underlap live in the actual wrap.
        self.chart=field(self.uv(front),np.stack((h,arc),-1))
        side=(1-np.cos(PI*u))*.5
        hb=self.old[back][...,1].copy()
        hb+=(h[:,-1:]-hb[:,:1])*(1-side)+(h[:,:1]-hb[:,-1:])*side
        gaps=[]
        for k,ids,hh,a in [(81,front,h,arc),(82,back,hb,PI*.5+u*PI)]:
            p,w=self.surf(hh,a,2.75,True);self.put(k,ids,p,w)
            before=self.old[ids][0];target,_=self.surf(before[:,1],polar(before),0,True)
            gaps.extend(np.linalg.norm(before-target,axis=-1))
            # The inner turn closes the lip even when the camera is overhead.
            # Reuse the burgundy material and sew the facing into the top edge.
            topw=w[0];inside,_=self.surf(hh[0]+.7,a[0],.30,True)
            inds=np.arange(len(f.m.vertices),len(f.m.vertices)+len(inside))
            f.m.vertices.extend(pmx.Vertex() for _ in inds)
            f.p=np.vstack((f.p,np.zeros_like(inside)))
            f.set(inds,inside,topw,self.uv(ids)[0])
            border=np.stack((inds,ids[0]));gp=np.stack((inside,p[0]))
            add=oriented_grid(border,gp,np.broadcast_to([0,-1,0],gp.shape))
            f.faces(k,np.vstack((f.groups[k],add)))
            hem=75+(k-81);cord(f,hem,[(p[-1],w[-1],.20,8)]);self.used.add(hem)
        for k,lift in [(174,3.05),(175,3.45),(176,3.98),(177,4.46)]:
            ids=f.ids[k];n=len(ids)//2
            hh,a=self.chart(self.uv(ids[:n])).T
            for section,d in [(ids[:n],lift),(ids[n:],lift-.18)]:
                q,w=self.surf(hh,a,d,True);self.put(k,section,q,w)
        for k in (49,194):
            ids=f.ids[k];p=self.old[ids]
            target,w=self.front(p[:,0]-1.8,p[:,1]+4.0,4.85,True)
            # Retain the hammered relief and real depth of the pin.
            target[:,2]+=(p[:,2]-np.median(p[:,2]))*(.14 if k==194 else .19)
            self.put(k,ids,target,w)
        print('Previous top lip radial distance to dressed torso, chart pixels P50/P95',np.percentile(gaps,[50,95]),flush=True)
    def inner(self):
        f=self.f;ids=f.ids[83].reshape(36,89);t,u=grid(ids.shape)
        a=(u-.5)*2*PI
        h=(1-t)*301+t*(368+22*(1-np.cos(a))/2+13*np.sin(a)**2)
        p,w=self.surf(h,a,.69+.28*np.sin(PI*t));self.put(83,ids,p,w)
        # Place rear returns and train heads beneath the sash; preserve their floor spread.
        for k in (84,85,86,87,92,94,111,112,114,116,162,163,195,23,24):
            self.fitted_old(k,1.30 if k not in (195,162,163) else .97,lambda y:1-fade((y-312)/65))
        for k in (113,115,117):
            self.fitted_old(k,3.32,lambda y:np.ones_like(y))
        # Open the undergown behind the two slits. The old forward selvedges
        # crossed in front of the outer fabric and shortened the embroidered point.
        ids=f.ids[84].reshape(65,87);t,u=grid(ids.shape)
        a=.45+u*(2*PI-.9);h=302+t*(401+18*abs(2*u-1)+17*np.sin(2*PI*u)**2)
        q,sw=self.surf(h,a,.82)
        breadth=knots([302,370,440,510,590,665,745],[36,48,52,54,64,83,105],h)
        xx=267+breadth*np.sin(a)
        zz=knots([302,367,440,570,740],[0,2,17,25,39],h)+(.5-.5*np.cos(a))*knots([302,450,740],[30,37,51],h)
        zz+=3.5*np.sin(PI*(9*u+.27*t))*fade((h-372)/120)
        free=fade((h-337)/69)
        self.put(84,ids,mix(q,np.stack((xx,h,zz),-1),free),mix(sw,self.weights(ids),fade((h-345)/72)))
        for slot in (87,195):
            ii=f.ids[slot];old=f.p[ii].copy();low=old[:,1]>585
            old[:,1]-=fade((old[:,1]-584)/174)*(18+12*np.exp(-((old[:,0]-267)/61)**2))
            self.put(slot,ii[low],old[low],self.weights(ii[low]))
    def fore(self,t,u):
        ys=[303,327,350,375,390,415,450,480,510,540,565,590,612,633,647,655]
        left=[244,236,235,237,241,248,258,264,268,271,273,277,285,304,329,347.8]
        right=[277,285,293,298,300,300,298,297,299,302,307,315,325,336,343,348.8]
        y=303+352*t
        x=knots(ys,left,y)*(1-u)+knots(ys,right,y)*u
        p,w=self.front(x,np.minimum(y,400),1.85)
        d=knots([346,390,430,505,560,615,655],[-17,-23,-26,-23,-18,-7,7],y)
        fold=(4.2*np.sin(2*PI*(u*1.34+.26*t))+
              2.6*np.sin(2*PI*(u*2.5-.20*t)))*fade((y-350)/88)*fade((655-y)/23)
        z=np.minimum(d+fold,self.leg(x,y)-2.0)
        free=np.stack([x,y,z],-1)
        cut=mix(p,free,fade((y-344)/55))
        clearance=self.leg(cut[...,0],cut[...,1])-3.4
        contact=fade((y-350)/15)*(1-fade((y-448)/65))
        cut[...,2]+=contact*np.minimum(0.,clearance-cut[...,2])
        return cut,w,np.stack([x,y],-1)
    def front_skirt(self,art):
        f=self.f;ids=f.ids[88].reshape(70,39);t,u=grid(ids.shape);p,w,_=self.fore(t,u)
        w=mix(w,self.weights(ids),fade((p[...,1]-350)/62))
        self.put(88,ids,p,w,np.stack((u,t),-1))
        cord(f,68,[(p[:,0],w[:,0],.18,8),(p[:,-1],w[:,-1],.18,8)]);self.used.add(68)
        h,b=1000,336;tv,uv=grid((h,b))
        # Interpolation in the actual cut chart registers embroidery and albedo on one surface.
        _,_,ref=self.fore(t,u)
        fi=RegularGridInterpolator((t[:,0],u[0]),ref)
        points=fi(np.stack((tv,uv),-1))
        rgb=sample(art,points);red=clean_wine(rgb,tv,uv)
        # The clasp, crossing sash and hip organza are separate objects.
        # The exposed fabric below them is the first clean colour sample.
        region=fade((points[...,1]-372)/22)
        red=wine(tv,uv)+region[...,None]*(red-wine(tv,uv))
        self.texture(88,'skirt-front-200.jpg',red)
        self.recipe([88],map='',roughness=.56,metalness=.025,anisotropy=.37,bump=0,sheen=.34,coat=.025,fill=.095,env=.21,specular=.28)
        # Raised stitches use the actual featherwork in the standing drawing.
        rr,gg,bb=rgb.astype(float).transpose(2,0,1)
        mask=(gg>57)&(gg>rr*.52)&(rr-gg>9)&(gg-bb>9)&(points[...,1]>403)&(points[...,1]<646)&(uv>.023)&(uv<.983)
        mask=cv2.morphologyEx(mask.astype('uint8'),cv2.MORPH_CLOSE,np.ones((3,2),np.uint8))
        coords,faces=triangulate(mask,7)
        ut=coords/[b-1,h-1];vals=np.stack((ut[:,1],ut[:,0]),-1)
        axes=(t[:,0],u[0]);xyz=RegularGridInterpolator(axes,p)(vals)
        sw=RegularGridInterpolator(axes,w)(vals);xyz[:,2]-=.19
        f.capacity(178,len(xyz));ii=f.ids[178][:len(xyz)];self.put(178,ii,xyz,sw,ut)
        tri=xyz[faces];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        faces[normal[:,2]>0]=faces[normal[:,2]>0,::-1];f.faces(178,ii[faces])
        gold=f.m.materials[178];gold.texture=-1;gold.diffuse=[.78,.57,.33,1]
        self.recipe([178],map='',roughness=.43,metalness=.55,fill=.075,specular=.3)
    def sides(self,art):
        f=self.f
        for k,mirror in ((89,False),(90,True)):
            ids=f.ids[k].reshape(65,41);t,u=grid(ids.shape);sg=1 if mirror else -1
            a=sg*(.34+u*2.43)
            h=302+t*(354+15*np.sin(PI*u)+11*u-11*np.exp(-((u-.48)/.115)**2))
            z=np.sin(PI*u)
            lo=knots([302,350,385,425,480,526,560,597,628,656],[245,232,226,221,218,216,207,192,179,174],h)
            out=knots([302,350,385,425,480,526,560,597,628,670,686],[236,209,201,196,191,183,173,157,139,117,132],h)
            end=knots([302,375,470,560,630,680],[249,235,230,223,218,224],h)
            # One continuous fabric width runs from slit edge round the outside and into the back.
            x=(1-u)*lo+u*end-(.5*(lo+end)-out)*z**.88
            x=534-x if mirror else x
            if mirror:x+=2.5*np.sin(PI*t)-12*fade((h-460)/207)*np.sin(PI*u)**1.3
            # The leading edge overlaps the fore panel until the apex of each slit.
            # Both slits are cut on a bias, with the wearer's left side opening lower.
            hk=[350,375,390,400,408,419,434,450,470]
            rail=knots(hk,([290,294,296,296.8,297.5,298.5,303,310,314] if mirror else
                           [239,242,246,247,245,235,225,221,219]),h)
            edge=534-lo+2.5*np.sin(PI*t) if mirror else lo
            x+=(rail-edge)*(1-fade(u/.45))*fade((h-342)/22)*(1-fade((h-445)/36))
            depth=(1-u)*knots([302,385,470,545,620,670],[-14,-18,-14,-10,-1,-11],h)+u*knots([302,400,540,680],[20,32,50,84],h)
            depth+=(3.8*np.sin(PI*(5.2*u-.48*t))+.9*np.cos(PI*(10*u+.6*t)))*fade((h-355)/100)
            depth=np.where(u<.33,np.minimum(depth,self.leg(x,h)-1.55+fade(u/.33)*10),depth)
            q,w=self.surf(h,a,1.24);factor=fade((h-327)/62)
            p=mix(q,np.stack((x,h,depth),-1),factor)
            contact=fade((h-350)/15)*(1-fade((h-447)/60))*(1-fade((u-.29)/.16))
            p[...,2]+=contact*np.minimum(0.,self.leg(p[...,0],p[...,1])-2.9-p[...,2])
            w=mix(w,self.weights(ids),fade((h-350)/66))
            self.put(k,ids,p,w,np.stack((u,t),-1))
            lining=196+(k-89);li=f.ids[lining].reshape(ids.shape)
            n=unit(np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)))
            toward=np.stack((sg*np.sin(PI*u),np.zeros_like(u),-np.cos(PI*u)),-1)
            n=np.where((n*toward).sum(2)[:,:,None]>=0,n,-n)
            self.put(lining,li,p-n*.45,w)
            ret=77+(k-89);ri=f.ids[ret].reshape(9,41)
            v,uu=grid(ri.shape);turned=p[-1][None,:,:]-n[-1][None,:,:]*(.42+v[...,None]*1.1)
            turned[:,:,1]-=v*(1.15+.65*np.sin(PI*uu));self.put(ret,ri,turned,np.broadcast_to(w[-1],(*ri.shape,w.shape[-1])))
            # Preserve the actual return on the slit instead of a detached red patch on the thigh.
            edge=180+(k-89);ii=f.ids[edge];old=self.old[ii]
            fr=RegularGridInterpolator((t[:,0],u[0]),p);wg=RegularGridInterpolator((t[:,0],u[0]),w)
            tt=np.clip((old[:,1]-302)/354,0,1)
            uu=.018+.093*(old[:,0]-old[:,0].min())/max(1.,np.ptp(old[:,0]))
            par=np.stack((tt,uu),-1);fold=fr(par);fold[:,2]+=.55;self.put(edge,ii,fold,wg(par))
            tt,uu=grid((870,480));par=np.stack((tt,uu),-1);target=fr(par)[...,:2]
            rgb=sample(art,target);pic=clean_wine(rgb,tt,uu)
            front=1-fade((uu-.43)/.20)
            base=wine(tt,uu)
            front*=fade((target[...,1]-432)/32)*.62
            dye=base+(pic-base)*front[...,None]
            # The low side hem carries its own gold scroll. Sample just this
            # strip of brocade from 200, isolated from the flame and overskirt.
            hv=np.clip((tt-.824)/.176,0,1)
            vv=np.clip(uu/.51,0,1)
            sy=613+45*hv+3*(1-vv)
            xout=knots([610,624,644,663],[153,141,127,118],sy)
            xin=knots([610,624,644,663],[182,178,175,170],sy)
            sx=xin+(xout-xin)*vv
            if mirror:sx=534-sx-7.
            swatch=sample(art,np.stack((sx,sy),-1))
            band=clean_wine(swatch,tt,uu)
            fac=fade((tt-.81)/.074)*(1-fade((uu-.42)/.17))
            dye+=fac[...,None]*(band-dye)
            self.texture(k,'skirt-flank-'+str(k)+'.jpg',dye)
            self.recipe([k],map='',roughness=.60,metalness=.038,specular=.30,sheen=.38,fill=.085,env=.24)
    def hip_silk(self,art):
        f=self.f
        fabric=front_depth(f.p,np.concatenate([f.groups[k] for k in (83,84,87,88,89,90)]),(178,301,355,454))
        for side in (0,1):
            # Each little stole has a distinct front, turned lip and pointed end.
            # Read the two sides separately: the flower pins the wearer's right
            # side lower; the opposite side emerges from the higher overlap.
            if side:
                inner=[(280,311),(284,329),(289,347),(297,369),(307,390),(318,410),(333,432)]
                outer=[(300,315),(309,333),(316,352),(322,373),(328,392),(332,412),(334,432)]
            else:
                inner=[(237,334),(235,345),(233,358),(227,374),(218,393),(208,412),(197,433)]
                outer=[(220,337),(214,349),(209,364),(205,381),(201,399),(198,418),(196,433)]
            pieces=[(91+2*side,21+side,65,41,0),(158+2*side,60+2*side,54,35,1),(159+2*side,61+2*side,54,35,2)]
            for slot,edge,rows,cols,kind in pieces:
                ids=f.ids[slot].reshape(rows,cols);t,u=grid(ids.shape)
                st=t
                if kind==0:
                    st=.09+.37*t+.18*u+.055*np.sin(PI*u)*t
                elif kind==2:
                    st=.39+.61*t
                rails=np.linspace(0,1,len(inner))
                a=PchipInterpolator(rails,inner)(st);b=PchipInterpolator(rails,outer)(st)
                fraction=(.70+.30*u) if kind==2 else u
                xy=mix(a,b,fraction)
                x,h=xy.transpose(2,0,1);q,w=self.front(x,h,2.4)
                facing=fabric(x,h)-[2.1,1.26,.42][kind]-.9*np.sin(PI*u)*np.sin(PI*t)
                loose=np.stack((x,h,facing),-1)
                q=mix(q,loose,fade((h-(312 if side else 333))/12))
                self.put(slot,ids,q,w,np.stack((u,t),-1))
                cord(f,edge,[(q[:,0],w[:,0],.18 if kind==0 else .15,7)]);self.used.add(edge)
                yy,xx=grid((580,190))
                crest=10*np.sin(PI*xx)+9*np.cos(3*PI*(xx+.2*yy))+9*np.exp(-((xx-.19-.1*yy)/.04)**2)
                reference=RegularGridInterpolator((t[:,0],u[0]),xy)(np.stack((yy,xx),-1))
                dye=sample(art,reference)
                # Pigment comes from this side of the painting. Cap pale background
                # samples at the colour of a pearl highlight along the silk selvedge.
                default=np.array([150,121,134] if side else [126,86,96])
                dye=np.clip(dye,default-[59,53,53],default+[48,53,51])
                color=.57*dye+.43*default+crest[...,None]
                alpha=(.58 if kind==0 else .64)+.17*np.cos(2*PI*xx)**6
                if kind==0:alpha*=1-.92*fade((yy-.74)/.26)
                self.texture(slot,'skirt-hip-silk-'+str(slot)+'.png',np.dstack((color,255*alpha)))
                self.recipe([slot],map='',tint=[1.,.96,.98],opacity=.89,layeredGauze=True,roughness=.55,metalness=.025,fill=.09,specular=.32)
        k=179;ids=f.ids[k];p=self.old[ids];q,w=self.front(p[:,0],p[:,1],2.98);self.put(k,ids,q,w)
    def back_skirt(self,art):
        f=self.f
        mirror=np.array([1.,1.,-1.])
        base=(83,84,85,86,89,90,92,94,111,112,162,163)
        # Work on the physical rear envelope, in the same on-body coordinates as the
        # front. The registered back photograph is plate 184, facing the other way.
        mesh=np.concatenate([f.groups[k] for k in base]+[self.skin_faces])
        depth=front_depth(f.p*mirror,mesh,(146,297,388,749),pad=1)
        ids=f.ids[87].reshape(64,41);t,u=grid(ids.shape)
        farhem=729-11*u-57*u**3.7
        h=308+t*(farhem-308)
        hs=[308,337,370,405,454,510,559,614,659,693,729]
        l=knots(hs,[261,243,235,228,222,216,212,204,196,185,172],h)
        r=knots(hs,[285,292,297,299,300,299,298,300,299,298,295],h)
        x=l+(r-l)*u;world=534-x
        z=-depth(world,h)+2.35+3.3*np.sin(PI*u)**2+2.4*fade((h-399)/165)*np.sin(PI*(4.5*u+.33*t))
        p=np.stack((world,h,z),-1);sw=self.weights(ids);a=polar(p)
        _,w=self.surf(h,a,1.4);w=mix(w,sw,fade((h-349)/64))
        self.put(87,ids,p,w,np.stack((u,t),-1))
        back=f.ids[195].reshape(ids.shape);lining=p.copy();lining[...,2]-=.7;self.put(195,back,lining,w)
        def read_cut(slot,p,tex,default=None):
            rows,cols=p.shape[:2];tt,uu=grid((1050,410) if slot==87 else (570,255))
            par=np.stack((tt,uu),-1);xy=RegularGridInterpolator((np.linspace(0,1,rows),np.linspace(0,1,cols)),p[...,:2])(par)
            xy[...,0]=534-xy[...,0];rgb=sample(art,xy)
            if default is None:
                # Keep pale gold thread inside the Wine-coloured panel; constrain
                # exposed white along the edge of the source silhouette.
                bad=(rgb.min(2)>167)&(np.ptp(rgb,axis=2)<32)
                if bad.any() and (~bad).any():
                    _,ix=distance_transform_edt(bad,return_indices=True);rgb=rgb[tuple(ix)]
                cloth=wine(tt,uu)
                if slot==87:amount=.10+.89*fade((xy[...,1]-396)/74)
                else:amount=np.full_like(tt,.84)
                texels=cloth+(rgb-cloth)*amount[...,None]
            else:
                c=np.array(default)
                value=np.clip(rgb,c-[66,58,55],c+[55,56,59])
                texels=np.dstack((.84*value+.16*c,255*(.70+.14*np.exp(-((uu-.08)/.06)**2))))
            self.texture(slot,tex,texels)
        read_cut(87,p,'skirt-back-184.jpg')
        self.recipe([87],map='',tint=[1.,.95,.98],roughness=.56,metalness=.03,fill=.15,env=.26,specular=.28,sheen=.35)
        belt=f.ids[82][:3570].reshape(42,85)
        read_cut(82,f.p[belt],'skirt-waist-back-184.jpg')
        self.recipe([82],map='',tint=[1.,.95,.98],roughness=.51,metalness=.06,fill=.12,env=.26,specular=.3)
        envelope=front_depth(f.p*mirror,np.concatenate([mesh,f.groups[87],f.groups[113],f.groups[115]]),(170,298,362,441),pad=1)
        for k in (114,116):
            ids=f.ids[k].reshape(39,21);t,u=grid(ids.shape)
            if k==114:
                inner=[(286,313),(275,336),(258,358),(238,381),(215,403),(194,425)]
                outer=[(282,317),(246,341),(219,351),(207,370),(199,400),(194.3,425)]
            else:
                inner=[(284,335),(288,348),(298,360),(311,371),(327,382)]
                outer=[(289,335),(302,346),(315,355),(325,368),(328,382)]
            kx=np.linspace(0,1,len(inner))
            xy=mix(PchipInterpolator(kx,inner)(t),PchipInterpolator(kx,outer)(t),u)
            sx,h=xy.transpose(2,0,1);xx=534-sx
            z=-envelope(xx,h)+1.44+.72*np.sin(PI*u)
            p=np.stack((xx,h,z),-1);_,w=self.surf(h,polar(p),2.)
            self.put(k,ids,p,w,np.stack((u,t),-1))
            read_cut(k,p,'skirt-rear-organza-'+str(k)+'.png',[165,133,140] if k==114 else [154,118,125])
            self.recipe([k],map='',tint=[1,.96,.98],opacity=.91,layeredGauze=True,roughness=.55,fill=.14,specular=.3)
    def hip_weights(self):
        f=self.f
        skin=np.unique(self.skin_faces);p=f.p[skin]
        skin=skin[(p[:,1]>330)&(p[:,1]<506)]
        nearest=cKDTree(f.p[skin])
        palette={int(b):col for col,b in enumerate(f.palette)}
        for k in self.used.copy():
            ii=np.unique(f.groups[k]);p=f.p[ii]
            mask=(p[:,1]>345)&(p[:,1]<487)
            if not mask.any():continue
            ii=ii[mask];p=p[mask]
            d,n=nearest.query(p,k=12)
            coef=1/(d*d+5);coef/=coef.sum(1)[:,None]
            sw=np.einsum('ij,ijk->ik',coef,f.w[skin[n]])
            if self.extra:sw=np.pad(sw,((0,0),(0,self.extra)))
            # Across both slit crowns and the overlaid scarves the same patch
            # of cloth must follow the same proximal thigh during a step.
            amt=fade((p[:,1]-345)/22)*(1-fade((p[:,1]-438)/49))*(1-fade((d[:,0]-16)/29))
            current=np.zeros_like(sw)
            for row,vertex in enumerate(ii):
                bind=f.m.vertices[vertex].weight
                values=[1.] if bind.type==0 else [bind.weights[0],1-bind.weights[0]] if len(bind.bones)==2 else bind.weights
                for bone,weight in zip(bind.bones,values):
                    if weight>0:current[row,palette[bone]]+=weight
            self.put(k,ii,p,mix(current,sw,.97*amt))


    def trains(self,art):
        f=self.f
        for k,cols in [(85,41),(86,41),(111,28),(112,28),(92,41),(94,41),(162,30),(163,30)]:
            ids=f.ids[k].reshape(-1,cols);p=f.p[ids].copy();t,u=grid(ids.shape)
            fll=fade((p[...,1]-613)/145)
            p[...,1]-=fll*(11.5+2.5*np.sin(PI*u));p[...,2]+=fll*4*np.sin(PI*u)
            # The upper portion has already been bound on the hip skin.
            # Translate the hem in bind space under its original train weights only.
            low=p[...,1]>585;self.put(k,ids[low],p[low],self.weights(ids[low]))
            if k in (111,112,85,86):
                self.put(k,ids[low],p[low],self.weights(ids[low]),np.stack((u,t),-1)[low])
                # Use a single coherent warp chart all the way up the train.
                for ix,tc in zip(ids.flat,np.stack((u,t),-1).reshape(-1,2)):f.m.vertices[ix].uv=tc.tolist()
                tt,uu=grid((850,390));pos=RegularGridInterpolator((t[:,0],u[0]),p)(np.stack((tt,uu),-1))
                pic=clean_wine(sample(art,pos[...,:2]),tt,uu);base=wine(tt,uu)
                amount=.54*fade((tt-.54)/.25)
                val=base+amount[...,None]*(pic-base)
                if k in (85,86):val=val*[.76,.79,.87]
                self.texture(k,'skirt-train-'+str(k)+'.jpg',val)
                self.recipe([k],map='',roughness=.61,metalness=.035,sheen=.37,env=.22,specular=.28,fill=.07)

def sample(art,xy):
    k=art.shape[0]/800
    return cv2.remap(art,(xy[...,0]*k).astype('f'),(xy[...,1]*k).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(float)

def wine(t,u):
    fold=(10*np.cos(PI*(u*3.1+.25*np.sin(t*6)))+5*np.sin(PI*(u*5.5-t)))*(.55+.45*t)
    return np.array([117.,42.,47.])+fold[...,None]*[1.,.83,.78]

def clean_wine(rgb,t,u):
    r,g,b=np.moveaxis(rgb,-1,0)
    valid=(r>g*1.30)&(r>b*1.16)&(g<135)&(r<230)
    valid|=(r>g*1.15)&(g>b*1.17)&(g<140)&(r<220)
    if not valid.any():return wine(t,u)
    dist,idx=distance_transform_edt(~valid,return_indices=True)
    tex=rgb[tuple(idx)]
    base=wine(t,u)
    keep=(1-fade(dist/29))*(.88+.12*np.sin(PI*u))*(.48+.52*fade((t-.095)/.18))
    return base+(tex-base)*keep[...,None]

def build(source,runtime,refs):
    if source.resolve()==runtime.resolve():raise ValueError('Use a separate edition')
    shutil.copytree(source,runtime,dirs_exist_ok=True)
    fit=Fitting(runtime);f=fit.f
    art=np.array(Image.open(sheet_path(refs,200)).convert('RGB'))
    fit.belt();print('Waist fitted',flush=True)
    fit.inner();fit.front_skirt(art);print('Front skirt and raised embroidery fitted',flush=True)
    fit.sides(art);fit.hip_silk(art);fit.trains(art)
    fit.back_skirt(np.array(Image.open(sheet_path(refs,184)).convert('RGB')))
    fit.hip_weights()
    fit.recipe([83,84,195,196,197],roughness=.67,metalness=.035,fill=.075,env=.19,specular=.26)
    changed=np.unique(np.concatenate([f.ids[i] for i in fit.used]));affected=set(changed.tolist())
    for morph in f.m.morphs:
        if isinstance(morph,pmx.VertexMorph) and morph.name in ('RearStudy','ProfileStudy'):
            morph.offsets=[o for o in morph.offsets if o.index not in affected]
    f.normals(sorted(fit.used))
    f.m.faces=np.concatenate(f.groups).tolist()
    pmx.save(str(f.path),f.m)
    (runtime/'xiaokeai-pbr.json').write_text(json.dumps(fit.cfg,ensure_ascii=False),'utf8')
    note=runtime/'角色说明.txt';note.write_text('苏貔貅 · 合腰绣裙\n腰封、裙头及左右开衩按完整人体拟合，裙片依据 200 号设定，后裙金纹和披纱依据 184，腰部纹样依据 191。\n'+'\n'.join(note.read_text('utf8').splitlines()[1:])+'\n','utf8')
    print('Completed skirt materials',sorted(fit.used),flush=True)

if __name__=='__main__':build(*(Path(x).resolve() for x in sys.argv[1:4]))
