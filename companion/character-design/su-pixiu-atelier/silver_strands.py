"""Comb Su Pixiu's centre part, pinned temples and tapered lengths in PMX bind space.

The millimetre-scale fibres, the diffuse undercoat and the editable Blender curves
all follow the same guides. The chart here is the 1024-high 187 reference.
"""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import shutil
import struct

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from model import native, pixels, pmx, unit, bdef
from restore_body import faces_by_material

ROWS = 44
T = np.linspace(0, 1, ROWS)
RNG = np.random.default_rng(196199)
PART, FRINGE, PIN, BACK, FRONT, WISPS, LOWER = (
    '月银 · 分缝发根', '月银 · 中分前发', '月银 · 簪下交拧发束', '月银 · 后发与束绺',
    '月银 · 耳簇与细鬓', '月银 · 顺丝长发', '月银 · 贴鬓发底与披发')


def bell(t):
    return np.sin(np.pi*np.clip(t,0,1))


def skull(a, theta):
    return np.array([37.5*np.sin(a), 199-44.5*np.cos(a)*np.cos(theta),
                     16+45*np.cos(a)*np.sin(theta)])


def underpart(u):
    """Map the sagittal part continuously to the temple and nape hairline."""
    phi=.001+(np.pi-.002)*u
    edge=np.interp(phi,[0,.23,.4,.64,.87,1.04,1.3,1.57,1.9,2.3,np.pi],
                   [192,189.8,195,204,213,219,222,226,233,238,239])
    beta=np.arccos((199-edge)/44)
    theta=-1.36+3.12*u
    root=np.array([0.,-np.cos(theta),np.sin(theta)])
    end=np.array([np.sin(phi)*np.sin(beta),-np.cos(beta),-np.cos(phi)*np.sin(beta)])
    points=[]
    for t in np.linspace(0,1,10):
        d=unit((1-t)*root+t*end+np.array([.35*np.sin(phi),0,.12*np.sin(phi)])*np.sin(np.pi*t))
        side=d[0]
        z=16+d[2]*(42.5+4.5*d[2])
        points.append([side*37.2,199+44.4*d[1],z])
    return points


def crown(u):
    theta=-1.08+2.61*u
    roots=[skull(a,theta+.16*np.sin(a)) for a in (0,.28,.59,.92,1.23)]
    # The side panels sweep around to the fastening behind the auricle.
    roots[0][0]=.18
    he=194+3.6*np.sin(1.8*theta)
    return roots+[[38.5,he,19+12*u],[37,196+4*u,33+10*u],
                  [35-3*u,194+8*u,44+10*u]]


def curtain(u):
    # Inside edge scallops away from the forehead; the outer ends turn up.
    theta=-1.34+1.06*u
    root=skull(0,theta);root[0]=.28
    return [root,[4+2*u,root[1]-2.7,root[2]-.8],
            [9+8*u,182-16*u,-28+19*u],
            [14+11*u,188-11*u,-29+15*u],
            [18+13*u,199-10*u,-26+15*u],[23+13*u,208-9*u,-22+16*u],
            [30+13*u,212-9*u,-15+16*u],[38+12*u,214-6*u,-8+20*u],
            [43+11*u,209-4*u,-1+23*u]]


def inner(u):
    theta=-1.43+.20*u
    root=skull(0,theta);root[0]=.25
    return [root,[2.7+u,184,-29],[6.6+3*u,181-2*u,-29.4],
            [10.2+4*u,182-2*u,-30],[12.7+4*u,189,-30+2*u],
            [13.4+3*u,197,-29+2*u],[11.5+7*u,204+1.6*u,-26+2*u]]


def temple(u):
    # A smooth sweep threads the crescent at its base. The folded portion
    # tapers into the fastening instead of stacking closed tubes at the ear.
    return [[18+5*u,173+9*u,-9-11*u],[26+3*u,180+11*u,-14-6*u],
            [33+2*u,190+14*u,-9-7*u],[36+2*u,194+16*u,1+2*u],
            [38+2*u,197+17*u,12+4*u],[39+1.2*u,198+12*u,25+2*u],
            [38,197+3*u,38+u],[34-2*u,193+9*u,52+4*u],
            [25-2*u,195+13*u,60+4*u]]


def mantle(u, layer):
    a=(u-.5)*2*1.53
    s,c=np.sin(a),np.cos(a)
    end=350-31*abs(s)**1.6-12*layer+4*np.sin(3*a+.5)
    sweep=-s*(9+7*layer)+4*np.sin(a*3+.2)
    return [[4*s,152.4+1.5*layer,23+3*c],[20*s,157+2*layer,21+23*c],
            [32*s,173+3*layer,22+38*c],[38*s,201,23+43*c+2*layer],
            [36*s,228,28+39*c+3*layer],[32*s,249,34+32*c+3*layer],
            [39*s,249+.35*(end-249),47+29*c+4*layer],[41*s+sweep*.18,249+.65*(end-249),59+24*c+5*layer],
            [32*s+sweep*.65,end-12,70+25*c+5*layer],
            [18*s+sweep,end,76+22*c+4*layer]]


def drape(u):
    # Two lengths beside each cheek follow a different side of the shoulder.
    branch=(1+np.tanh((u-.51)*9))*.5
    return [[28+3*u,200,7+9*u],[30+3*u,216,5+9*u],
            [27+4*u,233,4+8*u],[25+6*u,249,1+6*u],
            [25+7*u+2*branch,264,-9+7*u],[26+8*u+6*branch,277+3*u,-16+5*u],
            [25+9*u+8*branch,284+11*u,-21+3*u],[19+8*u+10*branch,290+19*u,-25+4*u]]


def breeze(u):
    return [[29+3*u,202,24+6*u],[34+4*u,228,29+6*u],
            [32+5*u,251,36+8*u],[37+5*u,269,49+9*u],
            [44+5*u,289,66+8*u],[49+7*u,309,84+9*u],
            [47+8*u,325,99+10*u],[41+5*u,339-5*u,106+11*u]]


def fastening(u):
    return [[35+u,201+6*u,22],[38+u,200+5*u,30],[38.3+u,198+3*u,38],
            [38-.8*u,194+9*u,45+2*u],[34-u,192+13*u,53+2*u],
            [26-u,193+13*u,61+u],[17+u,193+9*u,63],[8+u,197+2*u,62]]


def back_sweep(u):
    return [[3+15*u,158+11*u,36+3*u],[11+16*u,170+9*u,53-2*u],
            [16+17*u,197,65-8*u],[18+17*u,223,70-12*u],
            [17+18*u,247,71-10*u],[14+20*u,270,77-7*u],
            [10+17*u,294,85-6*u],[5+13*u,316-5*u,92-5*u],
            [-2+8*u,333-6*u,98-4*u],[-7+8*u,340-7*u,97-4*u]]


def cheek_flick(u):
    return [[18+2*u,185,-23+3*u],[24+u,197,-21+3*u],[28+2*u,206,-14+2*u],
            [30+4*u,215,-5+3*u],[35+4*u,219,3+5*u],[40+4*u,219-2*u,12+6*u],
            [44+3*u,215-3*u,17+8*u]]


class Groom:
    def __init__(self):
        self.xyz=[]; self.width=[]; self.dyes=[]; self.assign=[]
        self.card={}; self.families=[]
        self.chains=[['鬓后%02d'%j] for j in range(15)]+[['上半身2']]

    def lock(self, mat, family, fn, u0, u1, side, count, style, chain=0):
        rng=RNG
        u=np.linspace(u0,u1,9)
        anchors=np.asarray([fn(x) for x in u],float)
        anchors[:,:,0]*=side
        a=np.linspace(0,1,anchors.shape[1])
        # Lateral flow converges into an individual pointed lock. Keep the
        # transition gradual; whole-section flat cuts show up in silhouette.
        tangent=unit(np.gradient(anchors,axis=1))
        across=np.gradient(anchors,axis=0)
        normal=unit(np.cross(tangent,across))
        outward=anchors-[0,200,20]
        normal*=np.where((normal*outward).sum(2).mean()<0,-1.,1.)
        phase=rng.uniform(0,2*np.pi)
        extent={'front':1.4,'root':.7,'pin':1.,'long':2.2,'fringe':1.5,'wisp':1.9}[style]
        pivot=anchors[4]
        span=np.linspace(-1,1,9)[:,None,None]
        weight=(1-.90*a**3)[None,:,None]
        anchors=pivot+(anchors-pivot)*weight
        anchors+=normal*((.1+.75*(1-span**2))*bell(a)[None,:,None]*extent)
        # Vary the tips of neighbouring locks but preserve the centre part.
        curl=np.array([side*rng.uniform(-3,3),rng.uniform(-6.5,4.5),rng.uniform(-3,3)])
        if style=='fringe':curl[1]*=.73
        if style in ('root','pin'):curl*=.34
        anchors+=a[None,:,None]**2.6*curl[None,None]
        spl=CubicSpline(a,anchors,axis=1)
        sn=CubicSpline(a,normal,axis=1)
        def at(t,across_s):
            # Per-fibre parameter values preserve root order along the part.
            lo=np.minimum((across_s*8).astype(int),7); f=(across_s*8-lo)[:,None,None]
            def gather(spline):
                seg=np.minimum(np.maximum(np.searchsorted(a,t)-1,0),len(a)-2)
                dx=(t-a[seg])[:,:,None]
                def ev(i):
                    coef=spline.c[:,seg,i[:,None],:]
                    return ((coef[0]*dx+coef[1])*dx+coef[2])*dx+coef[3]
                return ev(lo)*(1-f)+ev(lo+1)*f
            return gather(spl),unit(gather(sn))
        f=(np.arange(count)+rng.random(count))/count
        # Ends release from the lock at different lengths, with just a few
        # flyaways growing past the guide. Variations are smooth along a fibre.
        if style in ('root','pin'):
            length=rng.uniform(.975,1.01,count)
        else:
            length=np.clip(rng.normal(.972,.034,count)-.095*(2*f-1)**2,.78,1.055)
        t=T[None,:]*length[:,None]
        p,n=at(t,f)
        hand=rng.normal(.15,.32,count)[:,None]
        wv=rng.uniform(0,6.28,count)[:,None]
        relief=(hand+(.18+.38*bell(t))*np.sin(6*t+wv)+.18*np.sin(13*t+wv))*np.minimum(1,t*12)
        p+=n*relief[:,:,None]
        lift=rng.normal(0,1,(count,1,3))*[1.5,1.,1.6]
        p+=lift*(T**4)[None,:,None]
        free=(rng.random(count)<.032)[:,None,None]
        p+=free*rng.uniform(-2.1,2.1,(count,1,3))*bell(.9*T)[None,:,None]**2
        w=rng.uniform(.078,.134,count)[:,None]*(.78+.25*bell(T*.81+.15))*np.maximum(.014,1-T**2.8)**.82
        w*=.32+.68*np.minimum(1,T/.073)
        # Pigment is shared by stage and Blender, with a lilac-grey root and a
        # pearl midlength. Directional specular comes from the strand tangent.
        v=rng.normal(0,4.6,count)[:,None]+4*np.sin(6.5*t+phase)
        v+=8.0*(1-(2*f[:,None]-1)**2)-3
        mid=(u0+u1)/2
        crest=.29+.12*np.sin(2.1*mid+1.2)
        v+=28*np.exp(-((t-crest)/.15)**2)-20*np.exp(-t/.16)
        v+=12*np.cos(mid*29+4*t)+7*np.sin(mid*16-5*t)
        v+=4*np.cos(phase)
        if style in ('long','wisp','front'):
            v+=10*bell(t)-17*np.exp(-((t-.45)/.18)**2)
        else:
            v+=13*np.exp(-((t-.78)/.13)**2)-13*np.exp(-((t-.61)/.11)**2)
        base=np.array([160,153,162])+({'root':-1,'pin':-13,'front':4,'fringe':15,'long':-10,'wisp':-5}[style])
        if family=='贴鬓底发':base-=27
        if family=='背部覆发':base+=9
        rgb=np.uint8(np.clip(base+v[:,:,None],0,255))
        alpha=np.full((*rgb.shape[:2],1),255,np.uint8)
        self.xyz.append(p);self.width.append(w);self.dyes.append(np.concatenate((rgb,alpha),2))
        self.assign.extend([chain]*count)
        self.families.append((family,count))
        # The PMX undercoat is made of tapered, fibre-textured narrow ribbons.
        # Their last few millimetres sit under the independently split ends.
        ct=np.linspace(0,.97 if style in ('root','pin') else .91,26)
        ucard=np.linspace(.015,.985,5)
        cp,cn=at(np.broadcast_to(ct,(5,len(ct))),ucard)
        shrink=np.clip((ct-.58)/(ct[-1]-.58),0,1)**2
        cp=(cp-cp[2])*(1-.97*shrink[None,:,None])+cp[2]
        cp-=cn*(.27+.25*bell(ct))[None,:,None]
        self.card.setdefault(mat,[]).append((cp,cn,chain))

    def group(self,mat,name,fn,nlocks,n,style,side,chains=False):
        for j in range(nlocks):
            u0=max(0,(j-.10)/nlocks);u1=min(1,(j+1.10)/nlocks)
            chain=1+round(14*((j+.5)/nlocks)) if chains else 16 if name in ('颊侧长发','耳后散发') else 0
            self.lock(mat,name,fn,u0,u1,side,n,style,chain)

    def comb(self):
        # Rear to front also determines the stable translucent compositing order.
        for layer in (0,1):
            self.group(LOWER if layer==0 else BACK,'内披发' if layer==0 else '外披发',
                       lambda u:mantle(u,layer),23 if layer==0 else 20,79,'long',1,True)
        for side in (-1,1):
            self.group(PART,'贴鬓底发',underpart,44,76,'root',side)
            rot=np.array([side,1,1])
            grid=np.asarray([CubicSpline(np.linspace(0,1,10),underpart(u))(T)*rot for u in np.linspace(0,1,65)])
            normal=unit(np.cross(np.gradient(grid,axis=1),np.gradient(grid,axis=0)))
            normal*=np.where(np.sum(normal*(grid-[0,199,16]),axis=2,keepdims=True)<0,-1.,1.)
            self.card[PART].append((grid-.48*normal,normal,0))
            self.group(BACK,'背部覆发',back_sweep,9,78,'long',side)
            self.group(WISPS,'耳后散发',breeze,5,60,'wisp',side)
            self.group(FRONT,'颊侧长发',drape,6,68,'front',side)
            self.group(PART,'中分冠发',crown,28,82,'root',side)
            self.group(PIN,'簪下回梳',temple,10,62,'pin',side)
            self.group(PIN,'簪后挽发',fastening,9,59,'pin',side)
            self.group(WISPS,'鬓边碎发',cheek_flick,5,39,'wisp',side)
            self.group(FRINGE,'外翻刘海',curtain,9,82,'fringe',side)
            self.group(FRINGE,'额前碎发',inner,4,49,'front',side)


def atlas(runtime):
    rng=np.random.default_rng(824)
    h,w=768,192
    v,u=np.mgrid[0:h,0:w]; u=(u+.5)/w;v=(v+.5)/h
    phase=53*u+.45*np.sin(3.9*v+u*8)+.2*np.sin(7*v-5*u)
    freq=2*np.pi*phase
    density=.92+.06*np.cos(freq)+.025*np.cos(freq*1.91)
    density*=np.clip((.5-np.abs(u-.5))/.075,0,1)
    density*=np.clip((1.08-v+.075*np.sin(freq))/.15,0,1)
    k=np.interp(u,np.linspace(0,1,55),rng.normal(0,4,55))+3*np.sin(freq)+1.6*np.sin(freq*1.91)
    rgb=np.array([162,155,165])+k[:,:,None]+(6*bell(v)-6*(1-v)**4)[:,:,None]
    out=np.dstack((rgb,255*density))
    Image.fromarray(np.uint8(np.clip(out,0,255))).save(runtime/'textures/combed-undercoat.png')


def reference_dye(g, refs):
    """Transfer the pearl/lilac colour bands, omitting skin, metal and paper."""
    def plate(index,crop,size):
        im=Image.open(next(refs.glob('*_'+str(index)+'_*'))).convert('RGB')
        w,h=im.size
        im=im.crop(tuple(round(n*(w if j%2==0 else h)) for j,n in enumerate(crop)))
        a=np.asarray(im.resize(size,Image.LANCZOS),dtype='f')
        r,gc,b=np.moveaxis(a,2,0);value=a.mean(2)
        keratin=(value>94)&(value<230)&(r-b<22)&(b-gc>-3)&(a.max(2)-a.min(2)<35)
        weights=gaussian_filter(keratin.astype('f'),2.1)
        filtered=gaussian_filter(a*keratin[:,:,None],(2.1,2.1,0))/np.maximum(weights[:,:,None],.001)
        def sample(x,y):
            points=[y,x]
            color=np.stack([map_coordinates(filtered[:,:,i],points,order=1,mode='nearest') for i in range(3)],2)
            valid=map_coordinates(weights,points,order=1,mode='nearest')
            valid*=np.clip(x/6,0,1)*np.clip((size[0]-1-x)/6,0,1)*np.clip(y/6,0,1)*np.clip((size[1]-1-y)/6,0,1)
            return color,np.clip((valid-.20)/.65,0,1)
        return sample
    front=plate(199,(0,0,1,1),(440,440))
    profile=plate(196,(0,0,.51,.68),(367,490))
    rear=plate(184,(.2,.07,.86,.46),(440,390))
    for k,((name,_),p,dye) in enumerate(zip(g.families,g.xyz,g.dyes)):
        x,y,z=np.moveaxis(p,2,0); color=dye[:,:,:3].astype('f')
        if name in ('外翻刘海','额前碎发','鬓边碎发','中分冠发','贴鬓底发'):
            fy=np.interp(y,[152,162,176,191,204,215.84,232],[48,70,107,151,193,231,284])
            sampled,valid=front(220+3.56*x,fy)
            mix=.62*valid*np.clip((25-z)/28,0,1)
            color+=mix[:,:,None]*(sampled-color)
        if name in ('内披发','外披发','背部覆发'):
            sampled,valid=rear(200-1.16*x,47+(y-155)*1.17)
            mix=.43*valid*np.clip((z-34)/35,0,1)
            color+=mix[:,:,None]*(sampled-color)
        sx=124+3.52*z;sy=186+(y-198)*3.92
        sampled,valid=profile(sx,sy)
        # The portrait shows a keyed profile light. Preserve the motion of
        # the runtime specular lobe by retaining the underlying pigment.
        mix=.61*valid*np.clip((abs(x)-6)/24,0,1)
        color+=mix[:,:,None]*(sampled-color)
        # The crown and mantle overlap physically. Dye their meeting line in
        # the same rear light, including hair whose growth starts on the part.
        back_color,confidence=rear(200-1.16*x,47+(y-155)*1.17)
        common=np.array([164,156,163])+(back_color-np.array([164,156,163]))*confidence[:,:,None]*.78
        blend=.78*np.clip((z-38)/20,0,1)*np.clip((244-y)/32,0,1)
        variation=(color-color.mean(axis=0,keepdims=True))*.30
        color+=blend[:,:,None]*(common+variation-color)
        dye[:,:,:3]=np.uint8(np.clip(color,0,255))


class HeadEnvelope:
    def __init__(self,m,groups):
        self.center=np.array([0.,200.,16.]);self.scale=np.array([34.,43.,43.])
        h,w=140,280
        self.grid=np.zeros((h,w))
        co=pixels([v.co for v in m.vertices])
        tri=co[np.concatenate([f for mat,f in zip(m.materials,groups) if mat.name in ('Face_','QingyiScalp')])]
        for i in range(9):
            for j in range(9-i):
                a=i/8;b=j/8;p=(1-a-b)*tri[:,0]+a*tri[:,1]+b*tri[:,2]
                q=(p-self.center)/self.scale;r=np.linalg.norm(q,axis=-1)
                lat,lon=self.coords(q,r)
                np.maximum.at(self.grid,(np.rint(lat).astype(int),np.rint(lon).astype(int)%w),r)
        tile=np.tile(self.grid,(1,3))
        ids=distance_transform_edt(tile==0,return_distances=False,return_indices=True)
        full=tile[tuple(ids)]
        self.grid=gaussian_filter(full,(1.2,1.8))[:,w:2*w]

    def coords(self,q,r):
        h,w=self.grid.shape
        return (np.arccos(np.clip(q[...,1]/np.maximum(r,1e-8),-1,1))*(h-1)/np.pi,
                np.mod(np.arctan2(q[...,0],q[...,2])/(2*np.pi),1)*w)

    def project(self,p,pad):
        # Lay down the beginnings of the overlapping fringe on one rounded
        # surface. A raised cross-section at a part looks cut off in profile.
        p=p.copy()
        dome=199-44.5*np.sqrt(np.clip(1-(p[...,0]/39)**2-((p[...,2]-16)/46)**2,0,1))
        w=np.clip((178-p[...,1])/12,0,1)*np.clip((24-abs(p[...,0]))/10,0,1)
        p[...,1]+=w*np.maximum(0,dome-0.45-p[...,1])
        q=(p-self.center)/self.scale;r=np.linalg.norm(q,axis=-1)
        lat,lon=self.coords(q,r)
        boundary=map_coordinates(np.pad(self.grid,((0,0),(1,1)),mode='wrap'),[lat,lon+1],order=1,mode='nearest')
        extra=np.maximum(0,(boundary+pad-r))*np.clip((242-p[...,1])/9,0,1)
        return p+unit(q)*self.scale*extra[...,None]


def write_model(g,runtime,profile,m,groups):
    path=next(runtime.glob('*.pmx'))
    head=next(i for i,b in enumerate(m.bones) if b.name=='頭')
    bones=[head]+[next(i for i,b in enumerate(m.bones) if b.name==c[0]) for c in g.chains]
    tex=pmx.Texture();tex.path=str(runtime/'textures/combed-undercoat.png');m.textures.append(tex)
    dead=set()
    for mi,mat in enumerate(m.materials):
        if mat.name not in g.card:continue
        old=np.unique(groups[mi]);dead.update(old.tolist())
        # Reuse prior index space so every other mesh, weight and expression
        # keeps its original indices. No inactive face enters a draw call.
        count=sum(len(cp)*cp.shape[1] for cp,_,_ in g.card[mat.name])
        ids=old.tolist()
        while len(ids)<count:
            ids.append(len(m.vertices));m.vertices.append(pmx.Vertex())
        off=0; active=[]
        for cp,cn,chain in g.card[mat.name]:
            n,r=cp.shape[:2];loc=native(cp)
            ix=np.asarray(ids[off:off+n*r],np.int32).reshape(n,r);off+=n*r
            for i in range(n):
                for j in range(r):
                    v=m.vertices[ix[i,j]];v.co=loc[i,j].tolist();v.normal=(cn[i,j]*[1,-1,1]).tolist()
                    v.uv=[i/(n-1),j/(r-1)]; weight=float(np.clip(((j/(r-1))-.48)/.40,0,1))
                    v.weight=bdef([head,bones[chain]],[1-weight,weight]) if chain else bdef([head],[1])
                    v.edge_scale=0
            for i in range(n-1):
                for j in range(r-1):
                    faces=[[ix[i,j],ix[i+1,j],ix[i,j+1]],[ix[i+1,j],ix[i+1,j+1],ix[i,j+1]]]
                    if (np.cross(loc[i+1,j]-loc[i,j],loc[i,j+1]-loc[i,j])@(cn[i,j]*[1,-1,1]))>0:
                        faces=[f[::-1] for f in faces]
                    active.extend(faces)
        assert off==count
        groups[mi]=np.array(active,np.int32);mat.vertex_count=len(active)*3
        mat.texture=len(m.textures)-1;mat.diffuse=[1.,1.,1.,.999];mat.is_double_sided=True
        mat.specular=[.07,.065,.07];mat.shininess=27;mat.enabled_toon_edge=False
    for k in m.morphs:
        if k.type_index()==1:k.offsets=[v for v in k.offsets if v.index not in dead]
    m.faces=np.concatenate(groups).tolist();pmx.save(str(path),m)
    for recipe in profile['finishes']:
        hair=[n for n in recipe['materials'] if n in g.card]
        if hair:
            if len(hair)!=len(recipe['materials']):raise ValueError('shared hair recipe')
            recipe.update(map='',tint=[1,1,1],roughness=.56,metalness=.025,fill=.12,bump=0,
                          specular=.31,anisotropy=.44,coat=.04)
    return bones


def encode(g,runtime,profile):
    # XHS2 positions are in the right-handed stage basis. PMX's Z is reversed.
    xyz=native(np.concatenate(g.xyz)).astype('f')*[1,1,-1]
    rad=np.concatenate(g.width)*.02825
    low=xyz.min((0,1));span=xyz.max((0,1))-low
    count,rows=rad.shape
    data=np.empty((count,rows,4),dtype='<u2')
    data[:,:,:3]=np.rint(65535*(xyz-low)/span)
    rmax=rad.max();data[:,:,3]=np.rint(65535*rad/rmax)
    payload=struct.pack('<4sIII7f',b'XHS2',count,rows,0,*low,*span,rmax)+data.tobytes()+np.concatenate(g.dyes).tobytes()
    name='hair-'+hashlib.sha256(payload).hexdigest()[:16]+'.bin'
    (runtime/name).write_bytes(payload);profile['strandGroom']=name
    profile['solidStrandCores']=True
    profile['strandFallbackMaterials']=[BACK]
    profile['strandPhysics']=dict(chains=g.chains,first=.48,step=.40,assignment=base64.b64encode(bytes(g.assign)).decode())
    names={}
    for name,count in g.families:names[name]=names.get(name,0)+count
    runs=[];offset=0
    for name,size in g.families:
        if runs and runs[-1]['name']==name:
            runs[-1]['count']+=size
        else:
            runs.append(dict(name=name,start=offset,count=size))
        offset+=size
    profile['strandGroups']=runs
    print('Strands',len(g.assign),names,flush=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path)
    ap.add_argument('references',type=Path)
    args=ap.parse_args();source=args.source.resolve();out=args.output.resolve()
    if source==out:raise ValueError('use a separate edition')
    shutil.copytree(source,out,dirs_exist_ok=True)
    profile=json.loads((out/'xiaokeai-pbr.json').read_text('utf8'))
    g=Groom();g.comb();atlas(out)
    m=pmx.load(str(next(out.glob('*.pmx'))));groups=faces_by_material(m);head=HeadEnvelope(m,groups)
    g.xyz=[head.project(p,.032) for p in g.xyz]
    for slot,parts in g.card.items():
        g.card[slot]=[(head.project(p,.010),n,chain) for p,n,chain in parts]
    reference_dye(g,args.references)
    encode(g,out,profile);write_model(g,out,profile,m,groups)
    (out/'xiaokeai-pbr.json').write_text(json.dumps(profile,ensure_ascii=False),'utf8')
    notes=out/'角色说明.txt'
    original=notes.read_text('utf8').splitlines()[1:]
    notes.write_text('\n'.join(['苏貔貅 · 银丝发式','小可爱舞台读取同目录的发丝数据。Blender 的「头发」集合可按分区编辑单根曲线。',*original])+'\n','utf8')
    print('Finished',out,flush=True)

if __name__=='__main__':main()
