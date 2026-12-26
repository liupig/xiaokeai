"""Hang the front and back overskirts from their waist seams, on the fitted model."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter, distance_transform_edt

from armhole_fit import Mannequin, ORIGIN, SC, cord
from model import pmx
from skirt_tailoring import Fitting, fade, field, front_depth, grid, knots, mix, sample, wine
from wardrobe_patterns import sheet_path

PI = np.pi


def blend(a, b, s):
    return a + (b-a)*s


def bind_rigid(model, name, bone, location, radius, mode, group, mask):
    r=pmx.Rigid()
    r.name=r.name_e=name
    r.bone=bone
    r.location=np.asarray(location).tolist()
    r.rotation=[0.]*3
    r.type=0
    r.size=[radius,0.,0.]
    r.mode=mode
    r.mass=.26 if mode else 0.
    r.velocity_attenuation=.92
    r.rotation_attenuation=.97
    r.friction=.32
    r.bounce=0.
    r.collision_group_number=group
    r.collision_group_mask=mask
    model.rigids.append(r)
    return len(model.rigids)-1


def hinge(model, label, first, second, at, limit):
    j=pmx.Joint()
    j.name=j.name_e=label
    j.src_rigid=first
    j.dest_rigid=second
    j.location=at.tolist()
    j.rotation=[0.]*3
    j.minimum_location=j.maximum_location=j.spring_constant=[0.]*3
    j.maximum_rotation=[limit*.6,.066,limit*.33]
    j.minimum_rotation=[-limit*.6,-.066,-limit*.33]
    j.spring_rotation_constant=[.25,.4,.25]
    model.joints.append(j)


class Drape:
    def __init__(self, source, runtime):
        self.runtime=runtime
        self.f=f=Mannequin(runtime)
        self.cfg=json.loads((source/'xiaokeai-pbr.json').read_text('utf8'))
        self.rest=f.p.copy()
        self.dirty=set()
        self.bones={b.name:i for i,b in enumerate(f.m.bones)}
        self.pelvis=self.bones['下半身']
        skin=np.concatenate([f.groups[k] for k in (13,15,17)])
        arm=np.array([any(s in f.m.bones[k].name for s in ('腕','ひじ','手首','指')) for k in f.palette])
        self.skin=skin[f.w[skin][:,:,arm].sum(2).mean(1)<.15]
        self.leg=front_depth(f.p,self.skin,(165,334,373,735),pad=3)
        self.back_leg=front_depth(f.p*[1,1,-1],self.skin,(170,355,371,752),pad=4)
        self.names={}
        self.heights={}
        for k,label,ys in [(88,'前裙',[373,452,532,605,657]),(87,'后裙',[375,463,552,640,711])]:
            source_ids=f.ids[k].reshape(-1,39 if k==88 else 41)
            center=f.p[source_ids[:,source_ids.shape[1]//2]]
            cloud=np.stack([np.interp(ys,center[:,1],center[:,axis]) for axis in (0,1,2)],-1)
            cloud[:,1]=ys
            cloud[:,2]=([-32,-36,-39,-37,-32] if k==88 else [51,56,57,59,63])
            self.names[k]=self.chain(label,cloud)
            self.heights[k]=np.array(ys)
        self.leg_contacts()
        targets=[68,77,78,83,84,85,86,87,88,89,90,91,92,93,94,111,112,114,116,158,159,160,161,162,163,178,180,181,195,196,197]
        used=np.unique(np.concatenate([f.ids[k] for k in targets]))
        f.palette=np.unique(np.r_[f.palette,f.bi[used].ravel(),self.names[87],self.names[88]])
        self.cols={b:i for i,b in enumerate(f.palette)}

    def chain(self, label, chart):
        f=self.f
        parent=self.pelvis
        M=f.bones[parent]
        points=np.linalg.solve(M[:,:3],(((chart-ORIGIN)/SC)-M[:,3]).T).T
        last=bind_rigid(f.m,label+'·承重点',parent,points[0],.12,0,11,0)
        controls=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            bone=pmx.Bone()
            bone.name=bone.name_e=label+'·布褶'+str(i+1)
            bone.parent=parent
            bone.location=a.tolist()
            bone.displayConnection=(b-a).tolist()
            bone.isMovable=False
            bone.transAfterPhis=True
            f.m.bones.append(bone)
            parent=len(f.m.bones)-1
            f.bones=np.concatenate((f.bones,M[None]),axis=0)
            rid=bind_rigid(f.m,bone.name,parent,(a+b)*.5,.28,1,11,1<<12)
            hinge(f.m,bone.name,last,rid,a,[.16,.18,.22,.24][i])
            last=rid
            controls.append(parent)
        return controls

    def leg_contacts(self):
        # Overlapping thigh spheres give the free cloth a soft contact surface.
        for side in '左右':
            bone=self.bones[side+'足D']
            knee=self.bones[side+'ひざD']
            a,b=[np.array(self.f.m.bones[k].location) for k in (bone,knee)]
            for index,(s,r) in enumerate(((.27,.52),(.60,.45),(.88,.34))):
                bind_rigid(self.f.m,side+'腿·裙布接触'+str(index+1),bone,blend(a,b,s),r,0,12,1<<11)

    def weights(self,ids):
        f=self.f
        b=f.bi[ids].reshape(-1,4)
        a=f.bw[ids].reshape(-1,4)
        w=np.zeros((len(b),len(f.palette)))
        for col in range(4):
            np.add.at(w,(np.arange(len(b)),np.searchsorted(f.palette,b[:,col])),a[:,col])
        return w.reshape(*ids.shape,-1)

    def hung_weights(self,ids,h,k):
        start=self.weights(ids)
        change=fade((h-348)/100)*(.79+.16*fade((h-430)/88))
        nodes=self.heights[k]
        mids=(nodes[:-1]+nodes[1:])*.5
        target=np.zeros_like(start)
        for i,b in enumerate(self.names[k]):
            basis=np.interp(h,mids,np.eye(len(mids))[i])
            target[...,self.cols[b]]=basis
        return mix(start,target,change)

    def apply(self,k,ids,p,w=None,uv=None):
        self.f.set(ids,p,self.weights(ids) if w is None else w,uv)
        self.dirty.add(k)

    def side_fall(self):
        # Shape the nested side pieces together. A wavelength specified in
        # circumference keeps a turned hem and its lining on the same fold.
        f=self.f
        for k in (21,22,23,24,60,61,62,63,77,78,83,84,85,86,89,90,91,92,93,94,111,112,114,116,158,159,160,161,162,163,180,181,196,197):
            ids=f.ids[k]
            p=self.rest[ids].copy()
            x,h,z=p.T.copy()
            move=fade((h-346)/83)
            a=np.arctan2(x-267,8-z)
            phase=6.2*a+.45*np.sin((h-348)/151+.7*a)
            fold=move*(4.8*np.sin(phase)+2.4*np.sin(phase*1.97+.6))
            fold*=1-.74*fade((h-648)/90)
            p[:,0]+=np.sin(a)*fold
            p[:,2]-=np.cos(a)*fold
            # Release the rear from the seat. A monotone compression preserves
            # the front-to-back order of all inner returns.
            free=fade((h-359)/83)*(1-.57*fade((h-640)/99))
            excess=np.maximum(0,p[:,2]-32)
            p[:,2]-=free*(excess-21*np.tanh(excess/21))
            if k in (89,90,196,197,77,78,180,181):
                rows,cols=(65,41) if k in (89,90,196,197) else ((9,41) if k in (77,78) else (0,0))
                if rows:
                    t,u=grid((rows,cols))
                    t,u=t.ravel(),u.ravel()
                    t=np.ones_like(t) if rows==9 else t
                    p[:,1]+=fade((t-.53)/.47)*(-23*(1-u)**3-18*u**3+5*np.sin(2*PI*u-.35))
                    support=fade((h-348)/24)*(1-fade((h-516)/66))*(1-fade((u-.32)/.18))
                    margin=3.6 if k in (89,90) else 2.9
                    p[:,2]+=support*np.minimum(self.leg(p[:,0],h)-margin-p[:,2],0)
                elif k in (180,181):
                    support=fade((h-348)/24)*(1-fade((h-516)/66))
                    p[:,2]+=support*np.minimum(self.leg(p[:,0],h)-2.75-p[:,2],0)
            if k==84:
                t,u=grid((65,87))
                p[:,1]+=fade((t.ravel()-.49)/.51)*(-8+10*np.cos(4*PI*u.ravel()+.36))
                # Open both forward returns behind the leg, like a petticoat
                # cut away at the front. The calf can then move in the slit.
                edge=2*u.ravel()-1
                p[:,0]-=np.sign(edge)*abs(edge)**2.3*fade((h-370)/103)*26
                under=fade((h-374)/55)*(1-fade((abs(p[:,0]-267)-44)/36))
                back=-self.back_leg(p[:,0],h)+5.2
                p[:,2]+=under*np.maximum(0,back-p[:,2])
            self.apply(k,ids,p)

    def panel(self,k):
        f=self.f
        ids=f.ids[k].reshape(-1,39 if k==88 else 41)
        old=self.rest[ids]
        t,u=grid(ids.shape)
        if k==88:
            # The weave runs continuously to an oblique bias-cut hem. Its last
            # row spans the width of the panel rather than collapsing to a tip.
            yl=303+285*t
            yr=303+352*t
            xl=knots([303,342,375,405,450,492,535,568,588],[244,234,235,243,255,262,264,270,275],yl)
            xr=knots([303,342,375,416,458,500,546,581,611,633,655],[277,292,300,303,302,302,306,314,325,336,348],yr)
            x=blend(xl,xr,u)
            h=blend(yl,yr,u)+10.5*np.sin(PI*u)*t**3.8
            depth=knots([303,345,375,419,477,548,608,655],[-20,-23,-31,-33,-35,-35,-33,-30],h)
            phase=1.62*u-.16*np.sin(PI*t)+.11*t
            flute=(6.7*np.cos(2*PI*phase)+2.5*np.cos(2*PI*(phase*1.93+.12)))*fade((h-344)/88)
            sag=h-(339+31*np.sin(PI*(u*.92+.04))+6*u)
            gather=4.5*np.exp(-((sag-9)/6)**2)-3.9*np.exp(-((sag+1)/7)**2)+2.4*np.exp(-((sag+13)/6.5)**2)
            z=depth+flute+gather
            z=np.minimum(z,self.leg(x,h)-4.1)
            z=blend(z,gaussian_filter(z,(1.2,.75)),.65)
            p=np.stack((x,h,z),-1)
        else:
            x,h=old[...,0],old[...,1]
            mirror=np.array([1,1,-1])
            inner=np.concatenate([self.skin]+[f.groups[j] for j in (84,85,86,89,90,92,94,111,112,162,163)])
            limit=-front_depth(f.p*mirror,inner,(151,303,380,744),pad=2)(x,h)
            depth=knots([309,340,369,397,449,540,620,729],[25,39,48,50,51,52,54,61],h)
            phase=1.73*u+.19*np.sin(PI*t)-.13*t
            z=depth+(7.6*np.cos(2*PI*phase)+3.15*np.sin(2*PI*(1.91*phase+.28)))*fade((h-338)/82)
            # Support the panel on the high points; do not stamp every inner
            # crease through to the outer silk.
            z+=gaussian_filter(np.maximum(limit+2.3-z,0),(2.2,2.2))
            z=np.maximum(z,limit+1.5)
            p=np.stack((x,h,z),-1)
        q=mix(old,p,fade((old[...,1]-336)/37))
        w=self.hung_weights(ids,q[...,1],k)
        self.apply(k,ids,q,w,np.stack((u,t),-1))
        if k==87:
            lining=q.copy()
            lining[...,2]-=.52
            self.apply(195,f.ids[195].reshape(ids.shape),lining,w)
        else:
            # Keep the real gold stitches registered on the new grain and cut.
            source_uv=field(q[...,:2],np.stack((t,u),-1))
            vi=f.ids[178]
            xy=self.rest[vi,:2]
            par=np.clip(source_uv(xy),0,1)
            axes=(t[:,0],u[0])
            stitches=RegularGridInterpolator(axes,q)(par)
            stitches[:,2]-=.13
            self.apply(178,vi,stitches,RegularGridInterpolator(axes,w)(par))
            cord(f,68,[(q[:,0],w[:,0],.15,8),(q[:,-1],w[:,-1],.15,8)])
            self.dirty.add(68)
        return ids,q

    def slit_returns(self):
        f=self.f
        for k,fac in ((89,180),(90,181)):
            ids=f.ids[k].reshape(65,41)
            t,u=grid(ids.shape)
            p=f.p[ids].copy()
            x,h,z=p.transpose(2,0,1)
            area=fade((h-351)/28)*(1-fade((h-476)/59))*(1-fade((u-.25)/.22))
            soft=gaussian_filter(z,(2.2,1.75))
            # The outer satin bridges the supporting thigh. Skin triangles
            # must not emboss a rippled outline through its facing.
            clear=gaussian_filter(self.leg(x,h)-4.7,(1.9,1.6))
            p[...,2]=blend(z,np.minimum(soft,clear),area)
            delta=p-f.p[ids]
            self.apply(k,ids,p)
            lining=f.ids[196+k-89].reshape(ids.shape)
            self.apply(196+k-89,lining,f.p[lining]+delta)
            edge=f.ids[fac].reshape(2,52,13)
            v,s=grid(edge.shape[1:])
            start=.29 if k==89 else .32
            level=start+.23*v
            pleat=.004+.062*s*(.14+.86*np.sin(PI*v)**.62)
            par=np.stack((level,pleat),-1)
            axes=(t[:,0],u[0])
            lip=RegularGridInterpolator(axes,p)(par)
            w=RegularGridInterpolator(axes,self.weights(ids))(par)
            lip[...,2]+=1.05
            for layer,ind in enumerate(edge):
                turned=lip.copy()
                turned[...,2]+=.23*layer
                self.apply(fac,ind,turned,w)

    def scarves(self):
        f=self.f
        for is_back,slots in ((False,(91,93,158,159,160,161,21,22,60,61,62,63)),(True,(114,116))):
            sign=-1 if is_back else 1
            faces=np.concatenate([f.groups[k] for k in (83,84,87,88,89,90)])
            outer=front_depth(f.p*[1,1,sign],faces,(171,304,365,451),pad=1)
            for k in slots:
                ids=f.ids[k]
                p=f.p[ids].copy()
                x,h,z=p.T
                offset=2.7 if k in (91,93,21,22,114,116) else (1.9 if k in (158,160,60,62) else 1.)
                move=fade((h-324)/18)
                p[:,2]+=sign*move*np.minimum(outer(x,h)-offset-sign*z,0)
                self.apply(k,ids,p)

    def surface(self,k,q,art):
        rows,cols=q.shape[:2]
        t,u=grid((1200,465))
        p=RegularGridInterpolator((np.linspace(0,1,rows),np.linspace(0,1,cols)),q)(np.stack((t,u),-1))
        xy=p[...,:2].copy()
        if k==87:xy[...,0]=534-xy[...,0]
        rgb=sample(art,xy)
        r,g,b=rgb.transpose(2,0,1)
        valid=((r>1.24*g)&(r>1.11*b)&(r<235))|((r>g*1.13)&(g>b*1.12)&(r<236))
        _,ix=distance_transform_edt(~valid,return_indices=True)
        rgb=rgb[tuple(ix)]
        grain=.9*np.sin(2*PI*(u*143+.25*np.sin(t*11)))
        ground=wine(t,u)*[.93,.89,.93]+grain[...,None]
        amount=.16+.78*fade((xy[...,1]-(371 if k==88 else 391))/55)
        dye=ground+(rgb-ground)*amount[...,None]
        # Local occlusion follows the depressions in the actual weave chart.
        # Keep the embroidery and the bright side of each fold legible.
        z=p[...,2]*(-1 if k==88 else 1)
        valley=np.clip((gaussian_filter(z,(23,28))-z)/6.5,0,1)
        dye*=1-(.125*valley*fade((xy[...,1]-339)/46))[...,None]
        self.texture(k,'skirt-hanging-'+str(k)+'.jpg',dye)
        self.recipe([k],map='',tint=[1,.98,.98],roughness=.61,sheen=.43,
                    anisotropy=.4,specular=.29,metalness=.02,env=.25,coat=.02,fill=.11)

    texture=Fitting.texture
    recipe=Fitting.recipe


def build(source,runtime,references):
    if source.resolve()==runtime.resolve():raise ValueError('Choose a new edition')
    shutil.copytree(source,runtime,dirs_exist_ok=True)
    d=Drape(source,runtime)
    d.side_fall()
    d.slit_returns()
    for k,plate in ((88,200),(87,184)):
        ids,p=d.panel(k)
        d.surface(k,p,np.asarray(Image.open(sheet_path(references,plate)).convert('RGB')))
    d.scarves()
    f=d.f
    f.normals(sorted(d.dirty))
    f.m.faces=np.concatenate(f.groups).tolist()
    pmx.save(str(runtime/f.path.name),f.m)
    (runtime/'xiaokeai-pbr.json').write_text(json.dumps(d.cfg,ensure_ascii=False),'utf8')
    (runtime/'角色说明.txt').write_text('苏貔貅 · 垂褶绣裙\n前后绣片分设四段裙摆骨，裙腰沿用合腰版。\n'+
                                      '\n'.join((source/'角色说明.txt').read_text('utf8').splitlines()[2:]),'utf8')
    print('Draped slots',sorted(d.dirty),'bones',len(f.m.bones),'bodies',len(f.m.rigids),'joints',len(f.m.joints))


if __name__=='__main__':build(*(Path(x).resolve() for x in sys.argv[1:4]))
