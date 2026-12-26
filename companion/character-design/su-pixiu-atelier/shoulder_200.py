"""Bias-cut shoulder leaves traced in the fitted front view of drawing 200."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, minimum_filter
from scipy.spatial.distance import cdist

from fitting import DressedPose
from model import UNIT, bdef, pmx
from restore_body import faces_by_material
from tailor_volume import smooth
from wardrobe_patterns import normalize, sheet_path


# Rails run from the shoulder strap to each distinct free edge. The third
# curve is the turned edge between the two rails, running outside to inside.
LEAVES = [
    ([(232.9,206.8),(229.6,209.3),(222.4,211.6),(215.2,213.7),(206.7,215.7),
      (200.1,218.0),(194.6,221.0),(191.6,224.5)],
     [(227.3,213.4),(224.5,217.5),(219.6,222.6),(213.8,228.6),(206.8,235.7),(199.1,243.0)],
     [(191.6,224.5),(192.2,226.1),(194.4,230.1),(197.4,237.0),(199.1,243.0)]),
    ([(229.0,213.6),(222.8,220.4),(213.4,230.0),(204.7,238.5),(199.1,243.0),
      (198.4,248.4),(196.1,254.3),(191.7,261.7),(188.0,266.9),(179.8,276.6),
      (169.7,286.4),(162.9,291.4),(160.5,294.3)],
     [(231.0,213.6),(227.9,224.8),(223.2,239.5),(216.2,255.2),(207.4,267.9),
      (196.0,277.4),(186.5,282.8),(180.9,285.6),(176.0,294.1),(169.2,304.2)],
     [(160.5,294.3),(160.3,296.3),(161.6,299.1),(164.7,302.0),(169.2,304.2)]),
    ([(230.0,214.2),(224.6,230.4),(217.0,249.6),(206.7,264.6),(196.5,277.3),
      (183.0,284.6),(178.0,294.1),(173.7,302.1),(170.8,310.0),(168.2,315.7)],
     [(231.8,215.2),(226.5,235.7),(221.6,251.7),(214.0,271.3),(207.1,282.8),
      (200.0,290.9),(193.6,296.5),(185.6,301.4)],
     [(168.2,315.7),(170.7,311.8),(174.5,307.3),(179.6,304.2),(185.6,301.4)]),
    ([(231.7,215.1),(228.5,232.5),(224.6,246.7),(222.0,260.0),(220.3,272.6),
      (220.6,287.0),(222.7,298.0),(223.7,307.0)],
     [(229.0,215.1),(223.3,234.5),(216.2,254.1),(207.1,270.5),(198.5,283.9),(195.5,294.3)],
     [(223.7,307.0),(223.0,308.7),(220.3,310.0),(216.3,310.0),(210.9,308.2),
      (203.9,303.5),(198.8,298.6),(195.5,294.3)])
]
SCALE = .852 / UNIT
ORIGIN = np.array([267.,765.,0.])


def curve(points, t):
    p=np.asarray(points)
    length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return PchipInterpolator(length/length[-1],p,axis=0)(np.clip(t,0,1))


def plan(level,t,u):
    outside,inside,end=LEAVES[level]
    a,b=curve(outside,t),curve(inside,t)
    q=a*(1-u[...,None])+b*u[...,None]
    chord=(1-u[...,None])*end[0]+u[...,None]*end[-1]
    q+=(curve(end,u)-chord)*smooth((t-.53)/.47)[...,None]
    if level==0:
        pin=[outside[0],(232.5,209.2),(231.3,212.0),(229.6,214.0),(228.4,214.2),inside[0]]
        base=(1-u[...,None])*pin[0]+u[...,None]*pin[-1]
        q+=(curve(pin,u)-base)*(1-smooth(t/.23))[...,None]
    return q


def skin_depth(m,groups,pose,slots,clearance=0):
    # A ray envelope through the actual naked arm. Extend only its depth past
    # the silhouette, so the free fabric can curl into the air independently.
    vox=np.full((162,125),np.inf);back=np.full_like(vox,-np.inf)
    tri=np.concatenate([groups[j] for j in slots])
    vi,local=np.unique(tri,return_inverse=True)
    co=np.array([m.vertices[j].co for j in vi])
    matrices=pose(vi);xyz=np.einsum('nij,nj->ni',matrices[:,:,:3],co)+matrices[:,:,3]
    xyz=xyz*[SCALE,-SCALE,SCALE]+ORIGIN
    f=xyz[local.reshape(-1,3)]
    # Working pixels are numbered in the 533 x 800 design view.
    f=f[(f[:,:,0].min(1)<252)&(f[:,:,0].max(1)>132)&(f[:,:,1].min(1)<343)&(f[:,:,1].max(1)>184)]
    for a,b,c in f:
        x0=max(132,int(np.floor(min(a[0],b[0],c[0]))));x1=min(256,int(np.ceil(max(a[0],b[0],c[0]))))
        y0=max(182,int(np.floor(min(a[1],b[1],c[1]))));y1=min(343,int(np.ceil(max(a[1],b[1],c[1]))))
        if x0>x1 or y0>y1:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
        e=b-a;v=c-a;det=e[0]*v[1]-e[1]*v[0]
        if abs(det)<1.e-8:continue
        h=((xx-a[0])*v[1]-(yy-a[1])*v[0])/det
        k=(e[0]*(yy-a[1])-e[1]*(xx-a[0]))/det
        inside=(h>=0)&(k>=0)&(h+k<=1)
        z=a[2]+h*e[2]+k*v[2]
        box=np.s_[y0-182:y1-181,x0-132:x1-131]
        vox[box]=np.minimum(vox[box],np.where(inside,z,np.inf))
        back[box]=np.maximum(back[box],np.where(inside,z,-np.inf))
    miss=~np.isfinite(vox)
    ix=distance_transform_edt(miss,return_distances=False,return_indices=True)
    fields=[gaussian_filter(a[tuple(ix)],1.5) for a in (vox,back)]
    if clearance:
        fields[0]=gaussian_filter(minimum_filter(vox[tuple(ix)],size=clearance),3.6)
    def read(q,side):
        return map_coordinates(fields[side],[q[...,1]-182,q[...,0]-132],order=1,mode='nearest')
    return read


def material_maps(runtime,refs):
    art=np.asarray(Image.open(sheet_path(refs,200)).convert('RGB')).astype('f')
    height,width=768,288
    y,x=np.mgrid[:height,:width]
    t=y/(height-1);u=x/(width-1)
    # Actual shell yarn, rose silk, lilac organza and its deeper lining.
    dyes=np.array([[197,161,179],[184,133,140],[160,122,167],[140,99,149]])
    texture=runtime/'textures'
    for lvl in range(4):
        xy=plan(lvl,t,u)
        actual=cv2.remap(art,(xy[:,:,0]*art.shape[0]/800).astype('f'),
                         (xy[:,:,1]*art.shape[0]/800).astype('f'),cv2.INTER_CUBIC)
        def stitch(waypoints, width):
            line=curve(waypoints,np.linspace(0,1,220))
            sheet=np.zeros((620,440),np.uint8)
            cv2.polylines(sheet,[np.rint((line-[145,180])*4).astype('int32')],False,255,
                          max(1,round(width*4)),cv2.LINE_AA)
            return cv2.remap(sheet,((xy[:,:,0]-145)*4).astype('f'),((xy[:,:,1]-180)*4).astype('f'),
                             cv2.INTER_LINEAR).astype('f')/255
        thread=np.zeros(t.shape)
        if lvl==1:
            thread=stitch([(228.2,214.4),(224.7,224.8),(218.1,237.1),(209.7,249.3),(201.1,256.5),
                           (191.8,261.7)],.66)
            thread+=.8*stitch([(224.7,230.1),(221.4,243.8),(214.7,256.7),(205.9,267.6),
                                (196.2,276.4),(184.1,282.4),(171.3,287.9),(161.3,293.3)],.47)
        elif lvl==2:
            thread=stitch([(225.3,235.5),(220.2,250.8),(212.9,266.1),(204.0,278.9),
                           (194.9,287.9),(185.3,294.6),(181.7,296.5)],.63)
        elif lvl==3:
            thread=.8*stitch([(218.1,252.1),(215.0,261.0),(213.5,270.6),(213.9,279.7),
                              (216.2,286.9),(219.7,291.6),(222.8,295.2)],.45)
        lum=actual@np.array([.22,.65,.13])
        broad=gaussian_filter(lum,12)
        raised=np.clip(lum-broad,-27,34)
        # Neutral high-frequency details inside the traced pattern transfer
        # stitching and tiny woven scrolls without copying the body or fur.
        clean=smooth(t/.20)*smooth((1-u)/.12)*smooth(u/.09)
        detail=clean*raised
        shade=(np.clip(broad-np.median(broad),-49,57)*.90+detail*1.38)
        weave=.65*np.cos(2.3*x+.15*np.sin(y*.16))+.37*np.sin(1.9*y+.12*x)
        for rear in (False,True):
            # UV t increases from the strap on either face.
            ray=np.sin(np.pi*u)
            light=shade*(.36 if rear else .88)+3*ray+.72*weave
            rgb=dyes[lvl]+light[:,:,None]*[1,.91,1.04]
            opacity=([.44,.64,.70,.76] if not rear else [.18,.22,.26,.30])[lvl]+.06*ray
            # The rolled bias tape under the top lip follows the long cut,
            # catching two narrow highlights with a shadow in between.
            if lvl==0:
                fold=np.exp(-((u-.19)/.088)**2)*smooth(t/.11)
                fleck=np.exp(-((u-.062)/.025)**2)+.8*np.exp(-((u-.30)/.022)**2)
                rgb+=((14*fleck-30*fold)*(.48+.52*t))[:,:,None]*[1,.98,1.02]
                opacity+=.23*fold+.21*fleck
            if lvl==1:
                tip=smooth((t-.60)/.32)*(1-.63*smooth((u-.37)/.44))
                rgb+=tip[:,:,None]*[42,51,53]
                opacity+=.07*tip
            if lvl==3:
                dark=smooth((t-.42)/.31)*np.sin(np.pi*(u*.9+.06))**2
                rgb-=dark[:,:,None]*[14,16,12]
            if not rear:
                # Transfer the jacquard and pearled crescents only inside the
                # free hems. The cloth still transmits the actual stage behind it.
                ornament=smooth((xy[:,:,1]-267)/18)*smooth(t/.40)
                if lvl>0:
                    local=lum-gaussian_filter(lum,24)
                    rgb+=ornament[:,:,None]*np.clip(local,-39,53)[:,:,None]*[1.48,1.48,1.51]
                    opacity+=ornament*np.clip(local/100,-.14,.30)
                silk=np.clip(thread,0,1)
                if lvl==1:thread_color=np.array([200,158,124])
                else:thread_color=np.array([244,216,236])
                rgb=rgb*(1-.56*silk[:,:,None])+thread_color*.56*silk[:,:,None]
                opacity+=.19*silk
            # The woven selvedge has its own opacity and is continuous around
            # the rounded tip. The narrow physical piping is modelled separately.
            edge=np.maximum(np.exp(-(u/.034)**2),np.exp(-((1-u)/.028)**2))
            tiprim=np.exp(-((1-t)/.012)**2)
            hem=np.maximum(edge,tiprim)*smooth(t/.12)
            rgb=rgb*(1-.31*hem[:,:,None])+np.array([227,196,195])*.31*hem[:,:,None]
            opacity=np.clip(opacity+.18*hem+.075*clean*np.clip(raised/23,-1,1),.12,.85)
            slug='200-leaf-'+str(lvl)+('-reverse' if rear else '-face')
            arr=np.dstack([np.clip(rgb,0,255),255*opacity])
            Image.fromarray(arr.astype('uint8'),'RGBA').save(texture/(slug+'.png'))
            detailmap=np.stack([126+3.5*weave+13*hem+.39*detail,
                                147+6*weave-20*hem-.23*detail,6+38*hem],axis=-1)
            Image.fromarray(np.uint8(np.clip(detailmap,0,255))).save(texture/('yuexiao-'+slug+'-finish.png'))


def build(runtime,refs):
    path=next(runtime.glob('*.pmx'));m=pmx.load(str(path));groups=faces_by_material(m)
    index=[np.unique(f) for f in groups];names={a.name:i for i,a in enumerate(m.materials)}
    rig=DressedPose(type('Figure',(),{'model':m})());rig.pose=json.loads((runtime/'preview-pose.json').read_text('utf8'))
    bones=np.array([rig.skin(i)[:3] for i in range(len(m.bones))]);bybone={b.name:i for i,b in enumerate(m.bones)}
    def pose(ids):
        out=[]
        for vi in ids:
            w=m.vertices[vi].weight
            ww=[1.] if w.type==0 else ([w.weights[0],1-w.weights[0]] if len(w.bones)==2 else w.weights)
            out.append(np.einsum('w,wij->ij',ww,bones[w.bones]))
        return np.array(out)
    depth=skin_depth(m,groups,pose,(13,15,17))
    support=[i for i,a in enumerate(m.materials)
             if a.name.startswith(('右象牙白阔袖','右垂袖后襟'))]
    worn_depth=skin_depth(m,groups,pose,(13,15,17,*support),clearance=11)
    cfgpath=runtime/'xiaokeai-pbr.json';cfg=json.loads(cfgpath.read_text('utf8'))
    texids={}
    def tex(name):
        if name not in texids:
            tx=pmx.Texture();tx.path=str(runtime/'textures'/(name+'.png'))
            texids[name]=len(m.textures);m.textures.append(tx)
        return texids[name]
    def put(slot,q,weights,coords=None):
        ids=index[slot]
        for vi,w in zip(ids,weights):m.vertices[vi].weight=w
        matrix=pose(ids)
        p=(q.reshape(-1,3)-ORIGIN)/[SCALE,-SCALE,SCALE]
        co=np.linalg.solve(matrix[:,:,:3],(p-matrix[:,:,3])[:,:,None])[:,:,0]
        face=np.searchsorted(ids,groups[slot]);tri=co[face]
        n=-np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ns=np.zeros_like(co)
        for col in face.T: np.add.at(ns,col,n)
        for vi,x,no in zip(ids,co,normalize(ns)):
            m.vertices[vi].co=x.tolist()
            if np.linalg.norm(no)>.2:m.vertices[vi].normal=no.tolist()
        if coords is not None:
            for vi,uv in zip(ids,coords.reshape(-1,2)):m.vertices[vi].uv=uv.tolist()
    def binding(slot,paths):
        positions=[];weights=[]
        for line,support,radius,sectors in paths:
            tangent=normalize(np.gradient(line,axis=0))
            a=normalize(np.cross(tangent,[.12,.3,1.]));b=normalize(np.cross(tangent,a))
            angle=np.linspace(0,2*np.pi,sectors)
            positions.extend(line[:,None,:]+radius*(a[:,None]*np.cos(angle)[None,:,None]+b[:,None]*np.sin(angle)[None,:,None]))
            weights.extend(m.vertices[v].weight for v in np.repeat(support,sectors))
        put(slot,np.array(positions),weights)
    def fasten(slot,side,start,support):
        tie=index[names[side+'吊带·珠光边']]
        mat=pose(tie);co=np.array([m.vertices[j].co for j in tie])
        cloud=(np.einsum('nij,nj->ni',mat[:,:,:3],co)+mat[:,:,3])*[SCALE,-SCALE,SCALE]+ORIGIN
        aim=np.array([239.2 if side=='右' else 294.8,203.7])
        end=int(np.argmin(np.linalg.norm(cloud[:,:2]-aim,axis=1)))
        t=np.linspace(0,1,17);line=start+(cloud[end]-start)*t[:,None]
        line[:,2]-=.8*np.sin(np.pi*t)
        along=normalize(np.gradient(line,axis=0));a=normalize(np.cross(along,[.13,.24,1.]))
        b=normalize(np.cross(along,a));angle=np.linspace(0,2*np.pi,9)
        surface=line[:,None,:]+(.43-.17*t[:,None,None])*a[:,None]*np.cos(angle)[None,:,None]+.21*b[:,None]*np.sin(angle)[None,:,None]
        ids=np.arange(len(m.vertices),len(m.vertices)+surface.size//3).reshape(surface.shape[:2])
        for tt in t:
            for i in range(len(angle)):
                vertex=pmx.Vertex();vertex.edge_scale=0
                vertex.weight=m.vertices[support if tt<.5 else tie[end]].weight
                vertex.uv=[i/(len(angle)-1),tt];m.vertices.append(vertex)
        mat=pose(ids.ravel())
        p=(surface.reshape(-1,3)-ORIGIN)/[SCALE,-SCALE,SCALE]
        local=np.linalg.solve(mat[:,:,:3],(p-mat[:,:,3])[:,:,None])[:,:,0]
        row,tip=ids[:-1],ids[1:]
        tri=np.stack([row[:,:-1],row[:,1:],tip[:,:-1],tip[:,:-1],row[:,1:],tip[:,1:]],axis=-1).reshape(-1,3)
        f=tri-ids[0,0];v=local[f];n=-np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        ns=np.zeros_like(local)
        for c in f.T:np.add.at(ns,c,n)
        for j,p,n in zip(ids.flat,local,normalize(ns)):
            m.vertices[j].co=p.tolist();m.vertices[j].normal=n.tolist()
        groups[slot]=np.vstack((groups[slot],tri));m.materials[slot].vertex_count+=tri.size
    material_maps(runtime,refs)
    t,u=np.meshgrid(np.linspace(0,1,37),np.linspace(0,1,21),indexing='ij')
    # Bias-cut organza spans a hollow smoothly. A ray-depth field by itself
    # carries the discontinuity at the biceps silhouette into the silk. Fit
    # one bounded-slope support surface for all four overlapping leaves.
    charts=[plan(i,t,u) for i in range(4)]
    samples=np.concatenate([c.reshape(-1,2) for c in charts])
    arm_surface=depth(samples,0)
    clearance=smooth((samples[:,1]-258)/18)
    required=arm_surface+clearance*np.minimum(0,worn_depth(samples,0)-arm_surface)
    surfaces=[]
    for c in charts:
        bound=(required[None,:]+.65*cdist(c.reshape(-1,2),samples)).min(1).reshape(t.shape)
        surfaces.append(gaussian_filter(bound,(1.25,1.4))-1.6)
    tags={}
    for side in ('右','左'):
        for lvl,ch in enumerate('一二三四'):
            xy=charts[lvl]
            z=surfaces[lvl]-[2.6,5.8,4.4,2.8][lvl]-2.5*np.sin(np.pi*u)*np.sin(np.pi*t)
            # The turned outside rim rolls away from the arm before coming
            # forward at the free edge. The cut has depth in a profile view.
            z+=1.7*np.sin(np.pi*t)*np.cos(np.pi*u)
            z-=smooth((t-.72)/.28)*(1.7-1.4*np.cos(2.1*np.pi*u))
            fore=np.dstack([xy,z])
            for rear in (False,True):
                label=side+('后' if rear else '前')+'肩纱'+ch
                slot=next(j for n,j in names.items() if n.startswith(label+'·') and n.endswith(('面料','薄绡')))
                ids=index[slot].reshape(t.shape)
                if rear:
                    # Carry the cut around the arm. Near the free edge the two
                    # faces turn into one another. Above the elbow the return
                    # wraps across the back and seats on the rear strap.
                    q=fore[::-1].copy()
                    h=smooth(t/.81);v=1-t
                    q[:,:,0]+=h*(np.sin(np.pi*v)*[7.,11.,8.,5.][lvl]+(226-xy[0,:,0])[None,:]*t)
                    q[:,:,1]+=h*(7.+8*u+lvl*1.8)
                    if lvl==3:
                        spear=17*np.exp(-((t-.113)/.087)**2)*np.exp(-((u-.41)/.17)**2)*smooth(t/.087)
                        q[:,:,1]+=spear
                    q[:,:,2]=q[:,:,2]*(1-h)+h*(depth(q[:,:,:2],1)+2.4+3*np.sin(np.pi*u))
                    q[0]=fore[-1]
                else:q=fore.copy()
                ax=q[:,:,0];yy=q[:,:,1]
                arm=.14+.84*smooth((yy-213)/55.+(225-ax)/40.)
                scap=.59*(1-arm)
                elbow=.20*smooth((yy-273)/49)
                weights=[bdef([bybone[n] for n in ('上半身2',side+'肩',side+'腕',side+'ひじ')],
                              [1-ar-sc,sc,ar*(1-el),ar*el]) for ar,sc,el in zip(arm.flat,scap.flat,elbow.flat)]
                if side=='左':q[:,:,0]=534-q[:,:,0]
                put(slot,q,weights,np.stack([u,1-t if rear else t],axis=-1))
                # One narrow antique-gold bias edge catches the light on the
                # upper turn. The other leaves have finer, muted silk piping.
                radius=[.40,.30,.26,.23][lvl]
                binding(names[label+'·金线'],[(q[:,-1],ids[:,-1],radius,8)])
                if not rear:
                    binding(names[label+'·卷边'],[(q[-1],ids[-1],.32,7),
                        (np.vstack([q[::-1,0],q[0,1:]]),np.r_[ids[::-1,0],ids[0,1:]],.31,7)])
                    hem=m.materials[names[label+'·卷边']]
                    hem.diffuse=([.89,.76,.81,1.] if lvl<2 else [.80,.64,.78,1.])
                    if lvl==0:fasten(names[label+'·卷边'],side,q[0,0],ids[0,0])
                slug='200-leaf-'+str(lvl)+('-reverse' if rear else '-face')
                mat=m.materials[slot];mat.texture=tex(slug);mat.diffuse=[1,1,1,.98]
                tags[mat.name]=slug
    for f in list(cfg['finishes']):
        selected=[n for n in f['materials'] if n in tags]
        if not selected:continue
        f['materials']=[n for n in f['materials'] if n not in tags]
        for slug in {tags[n] for n in selected}:
            cfg['finishes'].append(dict(f,materials=[n for n in selected if tags[n]==slug],
                map=slug,tint=[1,.98,1],fill=.105,roughness=.90,metalness=.015,sheen=.20,
                sheenRough=.81,specular=.16,anisotropy=.16,bump=.00007,coat=0,env=.065,layeredGauze=True))
    cfg['finishes']=[f for f in cfg['finishes'] if f['materials']]
    cfgpath.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    m.faces=np.concatenate(groups).tolist()
    pmx.save(str(path),m)
    print('Recut 16 shoulder surfaces from the registered drawing. Repiped 24 borders.',flush=True)


if __name__=='__main__':
    import sys
    build(*(Path(v).resolve() for v in sys.argv[1:3]))
