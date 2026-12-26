"""Paired swept ears, silver groom and articulated flame-tipped fox brushes."""
import numpy as np
from PIL import Image
import cv2
from scipy.ndimage import distance_transform_edt
from model import curve, param, mix, native, unit, pmx
from textures import sample, HEAD_Y, ART_Y

PI=np.pi


def fibers(st):
    rng=np.random.default_rng(187)
    h,w=960,768
    t,u=np.mgrid[:h,:w]/np.array([h-1,w-1])[:,None,None]
    drift=.018*np.sin(2*PI*u*3+6*t)+.012*np.sin(15*t+2*PI*u*4)
    f=u+drift
    grain=np.zeros_like(t)
    for freq,amplitude in [(9,.03),(17,.023),(41,.014),(94,.012),(209,.014),(301,.009)]:
        grain+=amplitude*np.sin(2*PI*freq*f+np.sin(t*12+u*2*PI*3)*2.8+rng.uniform(0,6))
    grain+=rng.normal(0,.006,t.shape)
    roots=np.sin(2*PI*f*7+4.5*t)
    shade=grain+.031*roots+.045*np.cos(2*PI*f*2.0+4*t)
    hair=np.array([208,200,208])[None,None,:]*(1+shade[:,:,None])
    hair+=np.exp(-((t-.31+.048*np.sin(2*PI*f*3))/.08)**2)[:,:,None]*12
    Image.fromarray(np.uint8(np.clip(hair,0,255))).save(st.tex/'silver.png')
def joint_chain(st,chain,path,max_angle=.03):
    def body(name,bone,pos,moving):
        r=pmx.Rigid();r.name=r.name_e=name
        r.bone=st.bones[bone];r.type=0;r.mode=1 if moving else 0
        r.collision_group_number=13;r.collision_group_mask=0
        r.location=native(pos).tolist();r.rotation=[0.]*3
        r.size=[max(.32,np.linalg.norm(native(path[-1])-native(path[-2]))*.30) if moving else .18,0.,0.]
        r.mass=.035 if moving else 0.;r.friction=.3;r.bounce=0.
        r.velocity_attenuation=.90;r.rotation_attenuation=.92
        st.model.rigids.append(r)
        return len(st.model.rigids)-1
    # Long proximal segments carry the spread silhouette; only the distal
    # hinge is simulated. All five segments remain available for hand posing.
    prev=body(chain[-2]+'·锚',chain[-2],path[-2],False)
    for i,name in enumerate(chain[-1:],len(chain)-1):
        center=mix(path[i],path[min(i+1,len(path)-1)],.38)
        cur=body(name,name,center,True)
        j=pmx.Joint();j.name=j.name_e=name;j.src_rigid=prev;j.dest_rigid=cur
        j.location=native(path[i]).tolist()
        j.rotation=j.minimum_location=j.maximum_location=j.spring_constant=[0.]*3
        ang=max_angle*(.66+.25*i)
        j.minimum_rotation=[-ang]*3;j.maximum_rotation=[ang]*3
        j.spring_rotation_constant=[4.,4.,4.]
        st.model.joints.append(j);prev=cur


def fox(st):
    fibers(st)
    hair=st.material('月银 · 顺丝长发','silver.png',gloss=.082)


    gold='香槟金 · 鎏线'
    face_tex,face_uv=sample(st,199,(40,85,901,627),'fringe',(940,940))
    fringe=np.array(Image.open(st.tex/face_tex).convert('RGBA'))
    fringe[:,:,3]=(np.clip((246-fringe[:,:,:3].min(2).astype(float))/20,0,1)*255).astype('uint8')
    Image.fromarray(fringe).save(st.tex/face_tex)
    bangs=st.material('月银 · 中分掠鬓',face_tex,alpha=.999,gloss=.065)
    # The scalp shares the centre part but carries only silver hair underneath
    # the swept locks, including the area occluded by the forehead in the art.
    rgb=fringe[:,:,:3].astype(float)
    missing=(rgb[:,:,0]-rgb[:,:,1]>13)|(fringe[:,:,3]<245)|(rgb.min(2)<90)
    nearest=distance_transform_edt(missing,return_distances=False,return_indices=True)
    rootcoat=rgb[tuple(nearest)].astype('uint8')
    Image.fromarray(rootcoat).save(st.tex/'silver-part.png')
    part=st.material('月银 · 分缝发根','silver-part.png',gloss=.055)
    ear_tex,ear_uv=sample(st,197,(15,15,380,424),'inner-ear',(400,450))
    ear_mat=st.material('玄尖 · 朱砂耳绒',ear_tex,gloss=.044)
    rng=np.random.default_rng(197)
    # Crown section tapers to the forehead in front and over the nape at back.
    for front in (True,False):
        t,u=param(32,53);a=PI*(u-.5)+(0 if front else PI)
        phi=t*((.97 if front else 1.34)+.44*abs(np.sin(a))**1.3+.56*(1-np.cos(a)))
        x=34.5*np.sin(phi)*np.sin(a)
        y=201-46*np.cos(phi)
        z=16-40*np.sin(phi)*np.cos(a)
        p=np.stack((x,y,z),2)
        if front:
            px=x*.02825*240
            py=np.clip(np.interp((950-y)*.02825,HEAD_Y,ART_Y),139,321+.46*abs(px)**1.1)
            limit=np.interp(py,[139,165,200,250,350,510],[83,129,170,193,210,240])
            tc=face_uv(469+np.clip(px,-limit,limit),py)
            st.grid(part,p,tc,'頭',p-[0,202,16])
        else:st.grid(hair,p,np.stack((u,t),2),'頭',p-[0,202,16])

    # Individual tapered locks lie on an overlapping envelope rather than a tube.
    def lock(path,width,depth,mat,weights,phase=0):
        ts=np.linspace(0,1,len(path))
        tangent=unit(np.gradient(path,axis=0))
        broad=unit(np.cross(tangent,[0,0,1]))
        normal=unit(np.cross(broad,tangent))
        t,u=param(len(path),13);a=u*2*PI
        offset=broad[:,None]*((width[:,None]*np.cos(a))[:,:,None])+normal[:,None]*((depth[:,None]*np.sin(a))[:,:,None])
        ws=weights if isinstance(weights,str) else [v for v in weights for _ in range(u.shape[1])]
        st.grid(mat,path[:,None]+offset,np.stack(((u+phase)%1 if phase else u,t),2),ws,offset)
    from groom import hair as groom_hair
    groom_hair(st,lock,hair,gold)
    from fringe import fringe as frontal_hair
    frontal_hair(st)
    for sign in (-1,1):
        # Curved cheek locks and hanging front strands.
        for j in range(6):
            ts=np.linspace(0,1,27)
            path=curve([(sign*(15+j*1.5),166+j,5+j*1.2),
                        (sign*(29+j*.9),194,1+j*1.5),(sign*(27+j),228,3+j*1.7),
                        (sign*(25+j*1.5),253,1+j),(sign*(32+j*.8),278+j*2,-10+j*2),
                        (sign*(27-j*.8),297+j*5,-26+j*1.4),
                        (sign*(20-j*.6),301+j*5,-25+j*1.3)],ts)
            wid=curve([1.1,2.7,2.2,1.9,.95,.03],ts)
            lock(path,wid,wid*.62,hair,'頭')
        # Convex pointed ear with a textured concha and a silver/black reverse.
        base=np.array([sign*25.,178.,18.]);tip=np.array([sign*56.,117.,24.])
        name=st.bone('耳'+('左' if sign==1 else '右'),'頭',base,tip)
        t,u=param(29,33)
        r=curve([.12,5.4,11.2,13.7,12.2,6.],t)
        cx=mix(tip[0],base[0],t*.91+.09*t**3);cy=mix(tip[1],base[1],t)
        for front in [True,False]:
            a=(u-.5)*PI;xi=np.sin(a);zside=-1 if front else 1
            p=np.stack((cx+sign*r*xi,cy+xi*4*t,21+zside*((6+4*t)*np.sin(t*PI/2)**.65*np.cos(a))),2)
            px=mix(366,234,t)+r*xi*(2.6+1.8*t)
            py=mix(35,322,t)+xi*12*t
            if not front:px=mix(88,91,t)+r*xi*2.55;py=mix(25,269,t)
            st.grid(ear_mat,p,ear_uv(px,py),name,[0,0,zside])
        # Narrow, irregular silver tufts follow the lower, outer auricle edge.
        for j in range(7):
            t,u=param(9,5);dy=j*2.05;dx=1.25*j
            cx=sign*(31+dx+(3.9+.9*np.sin(j))*t)
            cy=178-dy+(.8*np.cos(j)-2.5)*t
            w=(1-t)**.8*(1.3+.35*np.sin(j))
            p=np.stack((cx+sign*(u-.5)*w,cy+(u-.5)*w*1.3,17-t*1.3-.65*np.sin(np.pi*u)),2)
            st.grid(ear_mat,p,ear_uv(225+dx*2.7+8*t,302-dy*1.4-5*t+(u-.5)*5),name,[0,0,-1])
        # Temple crescent, gold flights, hanging red-crystal earrings.
        a=np.linspace(0,2*PI,43)
        path=np.stack((sign*(26.6+.85*np.cos(a)),226+1.6*np.sin(a),-1+.52*np.cos(a)),1)
        st.tube(gold,path,.28,'頭',6,width_axis=[0,1,0])
        path=np.array([[sign*26.6,y,-1.2] for y in (227.5,230,234,237.5,244.5,250.5,252)])
        st.tube(gold,path[:4],[.19,.24,.58,.29],'頭',8)
        st.tube('朱砂 · 耳坠',path[3:],[.27,.83,1.05,.035],'頭',7)

    from brushes import brushes
    brushes(st)
