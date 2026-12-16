"""Independent reverse skirt facings, and the drape of the two standing studies."""
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from model import Studio, curve, param, pixels, native
from pattern import Atelier, rails, strip
from finish import finish


def eased(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


def train(model,runtime,refs):
    st=Studio.__new__(Studio)
    st.model=model;st.out=runtime;st.tex=runtime/'textures'
    st.refs={int(f.stem.split('_')[-2]):f for f in refs.glob('*.png')}
    st.mats={};st.faces=defaultdict(list);st.bones={b.name:i for i,b in enumerate(model.bones)}
    st.textures={Path(t.path).name:i for i,t in enumerate(model.textures)}
    at=Atelier(st)
    left=[(318,457),(302,495),(284,552),(272,620),(266,693),(253,768),(230,832),(205,877),(169,914),(125,934),(79,945)]
    right=[(321,458),(316,501),(308,559),(299,628),(287,709),(278,773),(266,833),(253,897),(232,928),(181,946),(79,945)]
    descriptor=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'));recipes=[]
    for sign in (1,-1):
        mirror=lambda rail:[(x if sign==1 else 681-x,y) for x,y in rail]
        l,r=mirror(left),mirror(right)
        name=at.textile('绢绡 · '+('左' if sign==1 else '右')+'曳地里纱','reverse-train-'+str(sign),185,
                        lambda t,u:rails(l,r,t,.035+.93*u),size=(448,1040),alpha=.89)
        t,u=param(79,30);q=rails(l,r,t,u)
        z=curve([74,91,106,127,147,167,195,242,302,364,425],t)
        z+=9*np.sin(np.pi*u)*np.sin(t*9)+4*np.cos(u*4+t*8)
        x=(340-q[:,:,0])/1.036;y=950+(q[:,:,1]-950)/1.036
        p=np.stack((x,y,z),2)
        bones=['裾'+('左' if sign==1 else '右')+str(i) for i in range(4)]
        st.grid(name,p,np.stack((u,t),2),[st.chain(bones,np.clip((v-445)/480,0,1)) for v in y.ravel()],[0,0,1])
        mat=st.mats[name];faces=np.concatenate(st.faces[name]);mat.vertex_count=3*len(faces)
        model.faces.extend(faces.tolist());model.materials.append(mat)
        recipes.append(dict(materials=[name],map='',tint=[.88,.84,.87],roughness=.69,metalness=0.,bump=0.,
                            fill=.18,anisotropy=.3,sheen=.24,sheenTint='#e4d2d8',sheenRough=.66,coat=0.,coatRough=.46,specular=.28,env=.25,film=0))
    finish(st,recipes);descriptor['finishes'].extend(recipes)
    (runtime/'xiaokeai-pbr.json').write_text(json.dumps(descriptor,ensure_ascii=False),'utf8')


def refine_head(m,groups):
    for n,ids in groups.items():
        ear='玄尖' in n
        if not (ear or '月银' in n):continue
        p=pixels([m.vertices[j].co for j in ids]);x,y,z=p.T
        if ear:
            # The close-up has narrow black tips that incline toward the crown.
            x-=np.sign(x)*9.0*eased((183-y)/33)
        else:
            wing=eased((abs(x)-25)/13)*eased((y-188)/19)*(1-eased((y-232)/18))
            x+=np.sign(x)*2.8*wing
        for j,v in zip(ids,native(p).tolist()):m.vertices[j].co=v
    for b in m.bones:
        if b.name not in ('耳左','耳右'):continue
        d=np.array(b.displayConnection);d[0]-=np.sign(d[0])*9*.02825;b.displayConnection=d.tolist()


def cloth(p,rear,side,g):
    from sweep import C,S
    coats=np.unique(np.concatenate([ix for n,ix in g.items() if n.startswith('霜绒')]))
    xx=np.clip(np.rint(340+rear[coats,0]).astype(int),0,682);yy=np.clip(np.rint(rear[coats,1]).astype(int),0,1023)
    z=np.full((1024,683),-80,dtype='f');np.maximum.at(z,(yy,xx),rear[coats,2])
    z=gaussian_filter(maximum_filter(z,size=11),3.4)
    for n,ids in g.items():
        x,y,d=p[ids].T
        if any(a in n for a in ('垂袖后襟','腕后飘纱','背腰结')):
            a=rear[ids];xx=np.clip(np.rint(340+a[:,0]).astype(int),0,682);yy=np.clip(np.rint(a[:,1]).astype(int),0,1023)
            w=eased((y-(404 if '背腰结' in n else 374))/41)*(1-eased((y-633)/105))
            extra=np.clip(z[yy,xx]+4-a[:,2],0,121)*w
            rear[ids,2]+=extra
        trainred=('裙幅与曳地' in n or '绯缎 · 内层'==n)
        if trainred:
            # The train returns under the pearl chiffon in the rear pose.
            w=eased((y-779)/153)*eased((abs(x)-45)/67)
            rear[ids,0]-=x*.50*w;rear[ids,2]-=61*w
            rear[ids,1]-=29*w
        if '腿与足背' in n or n=='Down_Nail':
            # In 186 the two ankles overlap in projection.
            w=eased((y-479)/400)
            dx=np.where(x>0,-43.,47.)*w
            side[ids,0]+=dx*C;side[ids,2]-=dx*S
        red=any(v in n for v in ('侧开衩','内层','裙幅与曳地','折边里缎','后裙主片','前裙主片','曳地里纱'))
        scarf=any(v in n for v in ('腰侧长带','回折纱尖','背腰结','双面透纱','腕后飘纱','袖内绡'))
        if not(red or scarf):continue
        v=side[ids];xx=467+1.074*(v[:,0]*C-v[:,2]*S);yy=963+(v[:,1]-950)*1.074
        if scarf:
            edge=np.interp(yy,[450,560,650,750,840,900,957],[553,560,557,565,551,528,545])
            dx=-np.maximum(0,xx-edge)*.95
        else:
            h=[442,503,565,620,690,750,804,850,891,926,953]
            left=np.interp(yy,h,[408,394,377,365,343,302,266,216,232,118,19])
            thigh=np.interp(yy,h,[465,476,480,471,456,441,430,425,420,415,417])
            far=np.interp(yy,h,[531,543,546,543,535,529,531,531,529,543,601])
            if n=='鎏金火纹 · 前裙主片':
                dx=np.interp(yy,h,[0,6,5,3,-2,-7,-10,-6,-5,-5,-5])
            else:
                # Near and far gores pass to opposite sides of the leading thigh.
                # Their original fold depth remains in the lens-normal direction.
                near=(x<0)
                rim=np.where(near,thigh,far)
                dx=np.where(xx>rim,(rim-xx)*.94,0.)
                dx+=np.maximum(0,left-xx)*.93
                if '裙幅与曳地' in n or '曳地里纱' in n:
                    # Fans of white and red silk spread along the floor.
                    dx+=np.where(near,0,26*eased((yy-812)/121))
            if n=='绯缎 · 内层' or n=='流云金绣 · 后裙主片':
                # Roll the near lining clear of the forward shin.
                edge=np.interp(yy,h,[467,476,482,475,463,453,441,435,430,431,436])
                dx+=np.where(x<30,-np.maximum(0,xx+dx-edge)*.96,0.)
        dx*=eased((yy-433)/79)/1.074
        side[ids,0]+=dx*C;side[ids,2]-=dx*S
