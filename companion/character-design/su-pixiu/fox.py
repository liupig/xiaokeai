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
    phase=t+.075*np.sin(2*PI*f*3+4*t)+.035*np.sin(2*PI*f*7+7*t)
    def smooth(k):
        k=np.clip(k,0,1);return k*k*(3-2*k)
    col=mix(np.array([197,188,203]),np.array([168,154,183]),smooth(t/.77)[:,:,None])
    col=mix(col,np.array([141,91,193]),smooth((phase-.45)/.28)[:,:,None])
    col=mix(col,np.array([249,121,202]),smooth((phase-.69)/.19)[:,:,None])
    hot=smooth((phase-.64)/.28)*np.maximum(0,np.cos(2*PI*f*5+10*t))**4
    col=mix(col,np.array([255,203,238]),(.63*hot)[:,:,None])
    col*=1+(grain+.038*roots)[:,:,None]
    # Lay short tapered guard hairs over the long undercoat in staggered rows.
    fur=np.uint8(np.clip(col,0,255))
    for _ in range(14500):
        x=int(rng.integers(0,w));y=int(rng.integers(0,h))
        length=int(rng.uniform(9,43));slope=4*np.sin(x/w*PI*8+y/h*8)+rng.uniform(-3,3)
        width=rng.uniform(.5,2.2)
        pts=np.array([(x-width,y),(x+width,y+2),(x+slope,y+length)],dtype=np.int32)
        color=np.uint8(np.clip(col[y,x]+rng.uniform(-19,17),0,255)).tolist()
        cv2.fillConvexPoly(fur,pts,color,cv2.LINE_AA)
    Image.fromarray(fur).save(st.tex/'fox-fur.png')
    # Secondary tongue of foxfire, with a painted core and feathered edges.
    a=np.clip(1-abs(2*u-1)**2,0,1)**.68*np.sin(t*PI)**.4
    fire=mix(np.array([150,100,224]),np.array([255,148,219]),t[:,:,None])
    fire+=26*np.exp(-((u-.48-.18*np.sin(7*t))/.11)**2)[:,:,None]
    Image.fromarray(np.uint8(np.clip(np.dstack((fire,237*a)),0,255))).save(st.tex/'foxfire.png')


def joint_chain(st,chain,path,max_angle=.03):
    def body(name,bone,pos,moving):
        r=pmx.Rigid();r.name=r.name_e=name
        r.bone=st.bones[bone];r.type=0;r.mode=2 if moving else 0
        r.collision_group_number=13;r.collision_group_mask=0
        r.location=native(pos).tolist();r.rotation=[0.]*3
        r.size=[max(.32,np.linalg.norm(native(path[-1])-native(path[-2]))*.30) if moving else .18,0.,0.]
        r.mass=.035 if moving else 0.;r.friction=.3;r.bounce=0.
        r.velocity_attenuation=.96;r.rotation_attenuation=.96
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
    fur=st.material('霜绒 · 狐尾','fox-fur.png',gloss=.048)
    fire=st.material('狐火 · 粉紫焰尖','foxfire.png',alpha=.87,gloss=.07)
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
    ear_tex,ear_uv=sample(st,197,(150,20,376,424),'inner-ear',(400,450))
    ear_mat=st.material('玄尖 · 朱砂耳绒',ear_tex,gloss=.044)
    rng=np.random.default_rng(197)
    # Crown section tapers to the forehead in front and over the nape at back.
    for front in (True,False):
        t,u=param(32,53);a=PI*(u-.5)+(0 if front else PI)
        phi=t*(1.34+.44*abs(np.sin(a))**1.3+.56*(1-np.cos(a)))
        x=34.5*np.sin(phi)*np.sin(a)
        y=200-48*np.cos(phi)
        z=14-43*np.sin(phi)*np.cos(a)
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
    for j in range(33):
        angle=(j/32-.5)*2.9
        s,c=np.sin(angle),np.cos(angle)
        drift=rng.uniform(-6,6);delay=rng.uniform(-9,8)
        ts=np.linspace(0,1,31)
        path=curve([(s*4,156+abs(s)*5,15),(s*23,169,35+12*c),
                    (s*32,195,32+25*c),(s*32,233,25+36*c),
                    (s*36,267,27+37*c),(s*39+drift,300+delay,43+36*c),
                    (s*28+drift,328+delay+25*c,43+36*c)],ts)
        path[:,0]+=np.sin(ts*6+j*.7)*ts*4
        width=curve([2.5,7.8,8.5,8,6,.09],ts)*(1+.13*np.cos(j))
        nm='鬓后%02d'%j
        st.bone(nm,'頭',path[13],path[-1])
        ws=[st.blend('頭',nm,np.clip((v-.43)/.35,0,1)) for v in ts]
        lock(path,width,width*.46,hair,ws)
    # front rails traced on the face identity close-up, converted to fitting space
    def from_portrait(x,y):
        wx=(x-469)/240
        wy=np.interp(y,ART_Y[::-1],HEAD_Y[::-1])
        # Skull depth progresses from the front part to the cheeks/temples.
        z=-35+31*np.clip(abs(wx)/1.02,0,1)**2+19*np.exp(-((y-106)/78)**2)
        return np.stack((wx/.02825,950-wy/.02825,z),-1)
    for sign in (-1,1):
        for j,(rail1,rail2) in enumerate([
            ([(473,144),(543,146),(650,217),(686,315),(736,395),(825,419)],
             [(472,159),(548,165),(628,235),(660,344),(738,417),(825,419)]),
            ([(471,156),(510,132),(607,160),(680,257),(717,369),(770,450),(880,460)],
             [(470,221),(521,200),(573,228),(622,333),(659,443),(754,520),(880,460)]),
            ([(472,193),(509,166),(572,185),(631,274),(661,391),(733,479),(843,467)],
             [(471,285),(511,242),(545,255),(583,322),(617,437),(719,505),(843,467)]),
            ([(472,248),(514,207),(551,220),(596,307),(614,402),(675,466),(728,466)],
             [(472,324),(501,282),(524,275),(552,322),(579,417),(635,466),(728,466)]),
            ([(632,331),(667,391),(700,457),(754,511),(823,505)],
             [(622,374),(645,433),(675,503),(745,538),(823,505)])]):
            t,u=param(28,11)
            a=curve(rail1,t[:,0]);b=curve(rail2,t[:,0])
            xy=mix(a[:,None],b[:,None],u[:,:,None])
            if sign==-1:xy[:,:,0]=938-xy[:,:,0]
            p=from_portrait(xy[:,:,0],xy[:,:,1])
            p[:,:,2]-=1.2+j*.61+1.6*np.sin(PI*u)
            st.grid(bangs,p,face_uv(xy[:,:,0],xy[:,:,1]),'頭',[0,0,-1])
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
            if not front:px=mix(359,208,t)+r*xi*.55;py=mix(40,283,t)
            st.grid(ear_mat,p,ear_uv(px,py),name,[0,0,zside])
        for j in range(17):
            ts=np.linspace(0,1,10)
            ofs=rng.uniform(-11,11);dy=rng.uniform(-5,5)
            path=curve([(sign*(28+ofs),178+dy,12),(sign*(32+ofs),174+dy,10),
                        (sign*(35+ofs),168+dy,11),(sign*(34+ofs),164+dy,12)],ts)
            width=2.1*np.sin(PI*(.12+.88*ts))**.8+.025
            lock(path,width,width*.63,hair,name)
        # Temple crescent, gold flights, hanging red-crystal earrings.
        for j in range(3):
            ts=np.linspace(0,1,24)
            path=curve([(sign*31,212,12),(sign*(35+j),206,16+j*2),
                        (sign*(39+j),202-4*j,22+j*2),(sign*(40+j),194-3*j,31+j*3)],ts)
            st.tube(gold,path,.48*np.sin(PI*(ts*.93+.06))**.45+.10,'頭',7)
        a=np.linspace(0,2*PI,43)
        path=np.stack((sign*(32+2.2*np.cos(a)),226+4.1*np.sin(a),6+.6*np.cos(a)),1)
        st.tube(gold,path,.51,'頭',6,width_axis=[0,1,0])
        path=np.array([[sign*32,y,5] for y in (230,234,237,240,248,252,253)])
        st.tube(gold,path[:4],[.4,.38,1.3,.48],'頭',8)
        st.tube('朱砂 · 耳坠',path[3:],[.35,1.15,1.4,.07],'頭',7)

    # The full front design shows five heights on each side. Each brush owns
    # its root, four deforming segments, directional fur and a separate flame.
    paths=[
        [(9,452,53),(40,420,100),(81,333,160),(114,248,198),(112,201,218),(102,170,222),(108,143,224)],
        [(9,452,53),(68,431,123),(123,381,191),(163,314,244),(206,270,274),(246,271,290),(267,248,300)],
        [(11,450,52),(77,459,111),(146,478,178),(215,469,212),(262,440,233),(274,400,243),(269,368,249)],
        [(8,450,52),(63,487,102),(135,548,146),(212,590,183),(274,599,213),(308,576,234),(315,542,241)],
        [(5,453,52),(52,501,98),(102,589,131),(151,677,156),(211,721,176),(261,750,195),(267,792,209),(252,820,218)]
    ]
    for side in (-1,1):
        for tier,pts in enumerate(paths):
            ts=np.linspace(0,1,66)
            ctrl=np.asarray(pts,float).copy()
            if side==1:
                ctrl[:,0]*=[1.25,1.13,.98,.95,1.04][tier]
                ctrl[-3:,1]+=[3,36,-15,-17,12][tier]
            ctrl[:,0]*=side
            path=curve(ctrl,ts)
            knots=curve(ctrl,np.linspace(0,1,6))
            names=[]
            for j in range(5):
                names.append(st.bone(f'尾{("左" if side==1 else "右")}{tier+1}·{j+1}',names[-1] if names else '下半身',knots[j],knots[j+1]))
            joint_chain(st,names,knots,.022)
            # Visible root tuft covers the junction between the spreading
            # brushes and the lower back when seen from behind.
            little=np.linspace(0,1,16)
            root=curve([(side*(2+tier),452+(tier-2)*1.3,44),
                        (side*6,451+(tier-2)*2,54),(side*(12+tier),450+(tier-2)*4,61),
                        (side*(21+tier),447+(tier-2)*6,68)],little)
            w=curve([5.5,8,6,.08],little)
            st.tube(hair,root,w,names[0],12,aspect=.83)
            tangent=unit(np.gradient(path,axis=0))
            broad=unit(np.cross(tangent,[0,0,1]));depth=unit(np.cross(broad,tangent))
            wid=curve([8,20,39,47,43,29,13,1.5,.1],ts)*(1-.021*tier)
            t,u=param(len(ts),43);a=2*PI*u
            undulate=1+.025*np.cos(7*a+14*t)+.017*np.sin(11*a-9*t)
            offset=(broad[:,None]*np.cos(a)[:,:,None]+.76*depth[:,None]*np.sin(a)[:,:,None])*(wid[:,None,None]*undulate[:,:,None])
            weights=[st.chain(names,v) for v in t.ravel()]
            st.grid(fur,path[:,None]+offset,np.stack((u,t),2),weights,offset)
            # Cards emerge tangentially from the volume. Each samples its own
            # part of the length gradient so the cuticle colour stays continuous.
            for j in range(112):
                t0=rng.uniform(.14,.89);length=rng.uniform(.055,.14)*(1-.35*t0)
                s=np.linspace(0,1,8);v=np.minimum(.997,t0+s*length)
                k=np.clip(np.rint(v*(len(ts)-1)).astype(int),0,len(ts)-1)
                ang=rng.uniform(0,2*PI)+.08*np.sin(s*3+j)
                radial=broad[k]*np.cos(ang)[:,None]+depth[k]*(.76*np.sin(ang))[:,None]
                rimdir=-broad[k]*np.sin(ang)[:,None]+depth[k]*(.76*np.cos(ang))[:,None]
                mid=curve(ctrl,v)+radial*(wid[k]*(.955+.14*s)+s**2*3.8)[:,None]
                fu,sideu=param(len(v),4)
                spread=(1-sideu*2)*(3.2+2.5*(1-t0))*(1-fu)**.66
                pts=mid[:,None]+rimdir[:,None]*spread[:,:,None]
                tc=np.stack((np.broadcast_to((ang/(2*PI))[:,None],fu.shape)+spread*.003,np.broadcast_to(v[:,None],fu.shape)),2)
                st.grid(fur,pts,tc,[st.chain(names,q) for q in np.broadcast_to(v[:,None],fu.shape).ravel()],radial[:,None])
            for j in range(3):
                t,u=param(29,7);v=mix(.59+j*.048,1.,t[:,0]);k=np.rint(v*(len(ts)-1)).astype(int)
                ang=.7+j*2.1+3.2*v;rad=broad[k]*np.cos(ang)[:,None]+depth[k]*(.76*np.sin(ang))[:,None]
                axis=-broad[k]*np.sin(ang)[:,None]+depth[k]*np.cos(ang)[:,None]
                lift=np.sin(t[:,0]*PI)**.8
                mid=curve(ctrl,v)+rad*(wid[k]*1.035+(8+2*j)*lift)[:,None]
                mid[:,0]+=side*(5+j)*np.sin(PI*2*t[:,0])*lift
                thread=(5.2+.7*j)*np.sin(PI*t)**.75*(1+.26*np.cos(13*t+j))
                p=mid[:,None]+axis[:,None]*((u*2-1)*thread)[:,:,None]
                st.grid(fire,p,np.stack((u,t),2),[st.chain(names,q) for q in np.broadcast_to(v[:,None],t.shape).ravel()],rad[:,None])
