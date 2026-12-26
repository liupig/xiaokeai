"""Fit the native dress around the torso and hips, including the returns visible in plates 184 and 186."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree

from model import pmx, bdef
from restore_body import faces_by_material
from wardrobe_patterns import normalize, sheet_path
from fitting import DressedPose


def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def spline(h, heights, values):
    return PchipInterpolator(heights, values)(np.clip(h, heights[0], heights[-1]))


def skin_sections(points, faces):
    triangles = points[faces]
    triangles = triangles[np.max(np.abs(triangles[:,:,0]), axis=1) < 2.22]
    h = np.linspace(10.1, 18.75, 201)
    angle = np.linspace(-np.pi, np.pi, 321)
    ray = np.stack([np.sin(angle), -np.cos(angle)], -1)
    table = []
    for y in h:
        cut = triangles[(triangles[:,:,1].min(1) <= y) & (triangles[:,:,1].max(1) > y)]
        edge = np.roll(cut, -1, axis=1) - cut
        hit = (cut[:,:,1] > y) != ((cut+edge)[:,:,1] > y)
        t = (y-cut[:,:,1]) / np.where(hit, edge[:,:,1], 1)
        segments = (cut + t[:,:,None]*edge)[hit].reshape(-1,2,3)[:,:,[0,2]] - [0,.28]
        start = segments[:,0]; delta = segments[:,1]-start
        det = ray[:,0,None]*delta[:,1]-ray[:,1,None]*delta[:,0]
        det = np.where(abs(det)<1e-9, np.nan, det)
        r = (start[:,0]*delta[:,1]-start[:,1]*delta[:,0])/det
        s = (start[:,0]*ray[:,1,None]-start[:,1]*ray[:,0,None])/det
        table.append(np.max(np.where((s>=0)&(s<=1)&(r>0),r,0),axis=1))
    # Bridge the narrow gap between the thighs below the crotch with a cloth envelope.
    table = np.asarray(table)
    hip = table[np.argmin(abs(h-12.6))]
    table = np.maximum(table, hip[None,:]*smooth((13-h)/2)[:,None]*.97)
    wide = gaussian_filter(maximum_filter(table,(3,5),mode=('nearest','wrap')),(2.3,2.1),mode=('nearest','wrap'))
    interp = RegularGridInterpolator((h,angle),np.maximum(table,wide))
    return lambda y,a: interp(np.stack((np.clip(y,h[0],h[-1]),(a+np.pi)%(2*np.pi)-np.pi),-1))


def cut_atlas(image, left, right, out, size=(600,1200)):
    # The piece boundaries follow the visible fabric, excluding adjacent skin, veils and paper.
    im = np.asarray(image.convert('RGB')); hh,ww = im.shape[:2]
    width,height = size; t=np.linspace(0,1,height);u=np.linspace(0,1,width)
    def rail(pts):
        return PchipInterpolator(np.linspace(0,1,len(pts)),pts,axis=0)(t)
    l,r=rail(left),rail(right);xy=l[:,None,:]*(1-u[None,:,None])+r[:,None,:]*u[None,:,None]
    rgb=cv2.remap(im,(xy[:,:,0]*ww).astype('f'),(xy[:,:,1]*hh).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    Image.fromarray(rgb).save(out,quality=96,subsampling=0)


def build(runtime, refs, output):
    pmx_path=next(runtime.glob('*.pmx'))
    m=pmx.load(str(pmx_path)); groups=faces_by_material(m)
    cfgfile=runtime/'xiaokeai-pbr.json';cfg=json.loads(cfgfile.read_text('utf8'))
    parts=cfg['wardrobeParts'];names={s.name:i for i,s in enumerate(m.materials)}
    assert m.materials[79].name=='Moon_MagnoliaSatin' and m.materials[87].name=='后裙绣片·面料'
    verts=m.vertices; orig=np.array([v.co for v in verts]);pos=orig.copy()
    index=[np.unique(f) for f in groups]
    normal=np.array([v.normal for v in verts]);bones={b.name:i for i,b in enumerate(m.bones)}
    section=skin_sections(orig,np.concatenate([groups[i] for i in (13,15,17)]))
    def grid(slot,n):
        ids=index[slot].reshape(-1,n)
        return (ids,*np.meshgrid(np.linspace(0,1,ids.shape[0]),np.linspace(0,1,n),indexing='ij'))
    def ring(y,a,extra=0):
        rad=section(y,a)+extra
        return np.stack((rad*np.sin(a),y,.28-rad*np.cos(a)),-1)
    def dress(y,a,extra=0):
        h=np.maximum(y,12.45); fit=ring(h,a)
        t=np.maximum(12.45-y,0)/12.45
        back=(1-np.cos(a))/2
        folds=t*(.095+.09*t)*(np.cos(11*a+1.3*t)+.55*np.sin(17*a-1.8*t))
        x=fit[...,0]+np.sin(a)*(extra+folds+(.91+1.33*t)*t)
        z=fit[...,2]-np.cos(a)*(extra+folds+(.44+.56*t)*t)+2.55*t**1.65*back
        return np.stack((x,y,z),-1)
    def store(slot,xyz,ids,uv=None):
        pos[ids]=xyz
        if uv is not None:
            for i,p in zip(ids.ravel(),uv.reshape(-1,2).tolist()):verts[i].uv=p
    def transfer(slots,sources):
        src=np.unique(np.concatenate([index[k] for k in sources]))
        tree=cKDTree(orig[src]);shift=pos[src]-orig[src]
        for k in slots:
            ids=index[k];d,j=tree.query(orig[ids],k=5)
            w=1/(d*d+.00002)**1.5;w/=w.sum(1,keepdims=True)
            pos[ids]=orig[ids]+np.sum(shift[j]*w[:,:,None],axis=1)
    def tex(slot,filename):
        tx=pmx.Texture();tx.path=str(runtime/'textures'/filename);m.textures.append(tx)
        mat=m.materials[slot];mat.texture=len(m.textures)-1;mat.diffuse=[1,1,1,mat.diffuse[3]]
    def update_finish(slots,**values):
        keys={m.materials[i].name for i in slots}
        for f in list(cfg['finishes']):
            matching=keys.intersection(f['materials'])
            if matching:
                f['materials']=[s for s in f['materials'] if s not in matching]
                cfg['finishes'].append(dict(f,materials=sorted(matching),**{} ) | values)
        cfg['finishes']=[f for f in cfg['finishes'] if f['materials']]
    # Sew the registered frontal charts to two fitted back returns. Give the
    # central bust a lightly bridged valley and the back neckline a deep V.
    for front,back,cols,ease in [(79,80,93,.088),(81,82,85,.17)]:
        fi,t,u=grid(front,cols);bi,_,_=grid(back,cols)
        y=orig[fi,1]; a=np.pi*(u-.5)
        p=ring(y,a,ease)
        orig_front=orig[fi]
        edge=smooth((np.abs(np.sin(a))-.65)/.35)
        p[:,:,0]=p[:,:,0]*edge+orig_front[:,:,0]*(1-edge)
        p[:,:,2]=np.minimum(p[:,:,2],orig_front[:,:,2])*(1-edge)+p[:,:,2]*edge
        store(front,p,fi)
        a=np.pi*(u+.5)
        center=np.sin(np.pi*u)
        if front==79:
            by=(1-t)*(17.86-1.48*center**1.6)+t*(15.82-.10*center)
        else:
            by=(1-t)*(16.42-.40*center**2)+t*(14.95-.31*np.sin(np.pi*(u+.12))**2)
        join=smooth(np.minimum(u,1-u)/.24)
        by=join*by+(1-join)*((1-u)*p[:,-1:,1]+u*p[:,:1,1])
        pb=ring(by,a,ease);pb[:,0]=p[:,-1];pb[:,-1]=p[:,0]
        store(back,pb,bi,np.stack((u,t),-1))
    transfer([64], [79]);transfer([65],[80]);transfer([75],[81]);transfer([76],[82])
    transfer(list(range(168,174)),[79]);transfer(list(range(174,178))+[194],[81])
    # Preserve physical placement of clasp and strap ends after the refit.
    clasp_slots=[i for i,mat in enumerate(m.materials) if '花扣' in mat.name]
    transfer(clasp_slots,[81])
    def red_panel(slot,n,a0,a1,top,bottom,offset):
        ids,t,u=grid(slot,n);a=a0(t,u)*(1-u)+a1(t,u)*u
        y=(1-t)*top(u)+t*bottom(u);q=dress(y,a,offset(t,u))
        store(slot,q,ids,np.stack((u,t),-1));return ids,q
    full=lambda x:lambda t,u:np.full_like(t,x)
    # Both slit edges curve around the thighs. The outer panels lap over the
    # central back gore. The underdress is continuous around the seat.
    ids,t,u=grid(83,89);a=np.pi*(2*u-1)
    slit=2.78*np.exp(-((np.abs(a)-.53)/.28)**2)
    y=(1-t)*(15.48+.07*np.cos(a))+t*(10.65+slit+.18*np.cos(2*a))
    store(83,dress(y,a,.055),ids,np.stack((u,t),-1))
    ids,t,u=grid(84,87)
    aperture=.18+.66*smooth(t/.32)
    a=aperture+(2*np.pi-2*aperture)*u
    y=(1-t)*15.32+t*(.64+1.85*(.5+.5*np.cos(a))+.32*np.sin(3*a+.5))
    store(84,dress(y,a,.075),ids,np.stack((u,t),-1))
    for k,sign in [(89,-1),(90,1)]:
        ids,t,u=grid(k,41)
        a=sign*((.18+.59*smooth(t/.32)+.06*np.sin(4*t))*(1-u)+(2.64+.14*t)*u)
        y=(1-t)*(15.45+.05*np.cos(np.pi*u))+t*(2.54+.67*np.cos(2*np.pi*u+.2)-.54*u)
        p=dress(y,a,.145+.035*np.sin(np.pi*u));store(k,p,ids,np.stack((u,t),-1))
        hem,ht,hu=grid(77 if k==89 else 78,41)
        ret=p[-1:]+ht[:,:,None]*np.stack((-sign*.03*np.ones_like(hu),-.11+.02*np.sin(np.pi*hu),-.055*np.cos(a[-1:])*np.ones_like(hu)),-1)
        store(77 if k==89 else 78,ret,hem)
    ids,t,u=grid(87,41)
    a=np.pi+(u-.5)*(1.78+.48*t)+.15*t**1.3
    bottom=.63+.85*(1-u)+.66*np.sin(1.64*np.pi*u+.55)
    y=(1-t)*(15.46-.09*np.sin(np.pi*u))+t*bottom
    store(87,dress(y,a,.215+.035*np.sin(np.pi*u)),ids,np.stack((u,t),-1))
    # Refit the embroidered flying front. Retain its traced edge while easing
    # its waist and upper thigh onto the front of the underdress.
    ids,t,u=grid(88,39);p=orig[ids].copy()
    front_dim=dress(p[:,:,1],np.full_like(t,np.pi/2),.19)[:,:,0]
    angle=np.arcsin(np.clip(p[:,:,0]/front_dim,-.98,.98))
    fitted=dress(p[:,:,1],angle,.21)
    w=smooth((p[:,:,1]-9.4)/3.7)
    p[:,:,2]+=w*(fitted[:,:,2]-p[:,:,2])
    store(88,p,ids);transfer([68,178,179,180,181],[88])
    # Seat the train heads underneath the waist and behind the side gores.
    # A free curling hem is retained on each of the four independent layers.
    for slot,cols,sign,depth in [(111,28,-1,0),(112,28,1,0),(85,41,-1,-.07),(86,41,1,-.07),
                                 (92,41,-1,.045),(94,41,1,.045),(162,30,1,-.12),(163,30,-1,-.12)]:
        assert any(s in m.materials[slot].name for s in ('曳地','里纱')),m.materials[slot].name
        ids,t,u=grid(slot,cols);old=orig[ids];h=(1-t)*(15.22-.12*u)+t*old[-1:,:,1]
        a=sign*(1.48+.74*u+.10*np.sin(np.pi*t))
        q=dress(h,a,.105+depth);w=smooth((t-.15)/.75)[:,:,None]
        q=q*(1-w)+old*w
        store(slot,q,ids)
    # Plate 184 shows flat bias-cut silk crossed over the sash. Recut the five
    # protruding bow elements in place so PMX material controls remain valid.
    for slot,sign,long in [(113,-1,False),(115,1,False),(114,-1,True),(116,1,True)]:
        ids,t,u=grid(slot,21)
        a=np.pi+sign*((-.57+.34*u)*(1-t)+(1.10+.33*u)*t)
        if long:
            y=(1-t)*(15.51+.14*u)+t*(10.20+.74*u)
            e=.27+.11*np.sin(np.pi*t)*np.sin(np.pi*u)
        else:
            y=(1-t)*(15.95+.27*u)+t*(14.18+.44*u)
            e=.23+.075*(1 if sign==1 else 0)+.055*np.sin(np.pi*u)
        q=dress(y,a,e)
        store(slot,q,ids,np.stack((u,t),-1))
    for slot,source in [(23,114),(24,116)]:
        ids,t,u=grid(slot,8);edge=pos[grid(source,21)[0]][:,0]
        tan=normalize(np.gradient(edge,axis=0));v=normalize(np.cross(tan,[0,0,1]));o=normalize(np.cross(tan,v))
        store(slot,edge[:,None,:]+.009*(v[:,None]*np.cos(2*np.pi*u)[:,:,None]+o[:,None]*np.sin(2*np.pi*u)[:,:,None]),ids)
    ids,t,u=grid(117,20);a=np.pi+(u-.5)*.20
    y=15.41+.21*(1-t)
    store(117,dress(y,a,.14+.025*np.sin(np.pi*t)),ids,np.stack((u,t),-1))
    # The pale hip stoles begin at the front edges of the sash. Turn the cloth
    # around the hips gradually, lifting the folds away from the underdress.
    for slot in [91,93,158,160,159,161]:
        cols=41 if slot in (91,93) else 35;ids,t,u=grid(slot,cols)
        old=orig[ids];q=old.copy();sign=-1 if slot in (91,158,159) else 1
        a=sign*((.46+.33*u)+(.62 if slot in (91,93) else .72)*t)
        target=dress(old[:,:,1],a,.27+.035*np.sin(np.pi*u))
        fade=smooth((old[:,:,1]-9.4)/3.7)[:,:,None]
        q=q*(1-fade)+target*fade
        q[:,:,2]+=.23*np.sin(np.pi*u)*np.sin(np.pi*t)+.16*np.sin(t*5)*u
        store(slot,q,ids)
    for edge_slot,surface_slot in [(21,91),(22,93),(60,158),(61,159),(62,160),(63,161)]:
        if edge_slot>=60:
            matches=[i for i,v in enumerate(m.materials) if v.name.split('·')[0]==m.materials[surface_slot].name.split('·')[0] and v.name.endswith('·金线')]
            if not matches:continue
            edge_slot=matches[0]
        transfer([edge_slot],[surface_slot])
    # Stays and piping share one skinning field across all pattern seams.
    body_curve=[('下半身',14.05),('上半身',15.0),('上半身1',16.15),('上半身2',17.55)]
    weights_cache={}
    def cloth_weights(p):
        x,y,z=p
        anchors=[v for _,v in body_curve]; j=np.clip(np.searchsorted(anchors,y)-1,0,2)
        f=float(smooth((y-anchors[j])/(anchors[j+1]-anchors[j])))
        d={body_curve[j][0]:1-f,body_curve[j+1][0]:f}
        movable=float(smooth((14.20-y)/2.5))
        if movable:
            d={k:v*(1-movable) for k,v in d.items()}
            side=float(smooth((x+1.15)/2.30))
            lower=np.interp(y,[2.47,6.37,10.45,14.22],[3,2,1,0]);n=min(2,int(lower));end=lower-n
            # Follow each thigh modestly during ordinary motions. The lower
            # back train retains more independent movement than the front slit.
            leg=.22+.37*float(smooth((.80-z)/2.1))
            for s,v in [('右',1-side),('左',side)]:
                for tag,w in [(s+'足D',leg),('裾'+s+str(n),(1-leg)*(1-end)),('裾'+s+str(n+1),(1-leg)*end)]:
                    d[tag]=d.get(tag,0)+movable*v*w
        d=sorted(((bones[n],w) for n,w in d.items() if w>.0005),key=lambda x:-x[1])[:4]
        vals=np.round(np.array([w for _,w in d])/sum(w for _,w in d),4);vals[0]+=1-sum(vals)
        key=tuple((b,float(w)) for (b,_),w in zip(d,vals))
        if key not in weights_cache:weights_cache[key]=bdef([b for b,_ in key],[w for _,w in key])
        return weights_cache[key]
    garment_slots=[]
    for i,mat in enumerate(m.materials):
        part=parts.get(mat.name,{})
        if part.get('collection') in ('裙片与拖裾','胭脂红腰封','象牙白胸衣','腰纱与飘带','背腰结') or '腰' in part.get('piece','') or '胸' in part.get('piece',''):
            garment_slots.append(i)
    for i in np.unique(np.concatenate([index[j] for j in garment_slots])):
        verts[i].weight=cloth_weights(pos[i])
    # Pin the upper organza to the shoulder strap, blend to arm along the
    # drape, and invert its new skinning in the same fitting pose.
    rig=DressedPose(type('Rig',(),{'model':m})());trans=np.array([rig.skin(i) for i in range(len(m.bones))])
    def matrix(w):
        a=[1.] if w.type==0 else ([w.weights[0],1-w.weights[0]] if len(w.bones)==2 else w.weights)
        return sum(v*trans[i] for i,v in zip(w.bones,a) if v)
    points_to_bind={}
    for slot,mat in enumerate(m.materials):
        if '肩纱' not in mat.name and '吊带' not in mat.name:continue
        side='右' if mat.name.startswith('右') else '左'
        for i in index[slot]:
            if i in points_to_bind:continue
            p=orig[i];old=matrix(verts[i].weight);posed=old[:3,:3]@p+old[:3,3]
            x=abs(p[0]);f=float(smooth((x-1.12)/1.62))
            hand=float(smooth((x-3.75)/1.4))*.24 if '肩纱' in mat.name else 0
            shoulder=(1-f)*float(smooth((x-.7)/.85))*.54
            d=[(bones['上半身2'],1-f-shoulder),(bones[side+'肩'],shoulder),(bones[side+'腕'],f*(1-hand)),(bones[side+'ひじ'],f*hand)]
            d=[v for v in d if v[1]>.00002];tot=sum(v for _,v in d);w=bdef([b for b,_ in d],[v/tot for _,v in d])
            new=matrix(w);pos[i]=np.linalg.solve(new[:3,:3],posed-new[:3,3]);verts[i].weight=w;points_to_bind[i]=True
    # Use the same front-to-back cloth texture placement in rest and motion.
    dst=runtime/'textures';back=Image.open(sheet_path(refs,184));sk=Image.open(sheet_path(refs,195))
    cut_atlas(back,[(.495,.422),(.480,.49),(.455,.56),(.430,.64),(.409,.72),(.371,.81),(.344,.889)],
                   [(.517,.427),(.55,.50),(.554,.57),(.548,.64),(.547,.72),(.541,.80),(.490,.868)],dst/'184-rear-brocade.jpg')
    tex(87,'184-rear-brocade.jpg')
    cut_atlas(sk,[(.680,.012),(.71,.15),(.685,.31),(.73,.43),(.81,.56),(.925,.703)],
                 [(.731,.012),(.763,.15),(.807,.31),(.848,.43),(.912,.56),(.971,.703)],dst/'195-side-brocade.jpg')
    for i in (89,90):tex(i,'195-side-brocade.jpg')
    # Warp/fill from real swatches purely along the material UV, avoiding
    # stripes copied from the old projected side and back patterns.
    for filename,base,contrast in [('liner-garnet',(92,33,43),5),('184-crossed-sash',(109,32,39),6),('184-white-back',(222,207,198),4),('184-blush-gauze',(226,203,208),3)]:
        vv,uu=np.mgrid[0:820,0:480];x=uu/479;y=vv/819
        grain=.6*np.sin(uu*2.57+vv*.11)+.32*np.cos(vv*2.13)
        fall=contrast*(.64*np.sin(x*10.+y*3.3)+.28*np.cos(x*15.-y*2.8)+.12*np.cos(x*31+y))+grain
        Image.fromarray(np.uint8(np.clip(np.array(base)+fall[:,:,None],0,255))).save(dst/(filename+'.jpg'),quality=95)
    for i in (83,84):tex(i,'liner-garnet.jpg')
    for i in (82,113,115,117):tex(i,'184-crossed-sash.jpg')
    tex(80,'184-white-back.jpg')
    for i in (114,116):
        tex(i,'184-blush-gauze.jpg');m.materials[i].diffuse[3]=.55
    update_finish([80,82,83,84,87,89,90,113,115,117],map='',roughness=.49,metalness=.032,sheen=.34,sheenTint='#e4b7b2',sheenRough=.55,anisotropy=.32,specular=.30,env=.24,fill=.075,bump=0)
    update_finish([114,116],map='',roughness=.42,metalness=.012,sheen=.38,opacity=1,layeredGauze=True,fill=.075,bump=0)
    # The model keeps independently removable garments and the original body.
    # Rename only the old bow controls which now refer to flat back returns.
    rename={'右背腰结耳':'右后腰交襟','左背腰结耳':'左后腰交襟','右背腰垂带':'右后腰披纱','左背腰垂带':'左后腰披纱','背腰结心':'后腰暗扣'}
    def newname(name):
        for old,new in rename.items():name=name.replace(old,new)
        return name
    for mat in m.materials:mat.name=newname(mat.name);mat.name_e=newname(mat.name_e)
    for mm in m.morphs:mm.name=newname(mm.name);mm.name_e=newname(mm.name_e)
    cfg['meshLayers']={newname(k):v for k,v in cfg['meshLayers'].items()}
    cfg['wardrobeParts']={newname(k):dict(v,piece=newname(v['piece']),collection='后腰交襟与披纱' if v['collection']=='背腰结' else v['collection']) for k,v in parts.items()}
    for recipe in cfg['finishes']:recipe['materials']=[newname(s) for s in recipe['materials']]
    changed=np.linalg.norm(orig-pos,axis=1)>1e-7
    assert not changed[np.unique(np.concatenate(groups[:19]))].any()
    # Reorient the recut continuous surfaces using the real exterior as a guide.
    # Original UV seams retain duplicate vertices, which are averaged spatially below.
    edited=set(garment_slots)|{i for i,mat in enumerate(m.materials) if '肩纱' in mat.name or '吊带' in mat.name}
    solids={79,80,81,82,83,84,87,88,89,90,113,114,115,116,117}
    for j in edited:
        ids=index[j];f=groups[j]
        if not changed[ids].any():continue
        tri=pos[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        aim=(tri.mean(1)-[0,0,.28])*[1,0,1] if j in solids else normal[f].mean(1)
        if np.sum(np.einsum('ij,ij->i',cross,aim))>0:
            f=f[:,::-1].copy();groups[j]=f;cross=-cross
        sm=np.zeros((len(ids),3));local=np.searchsorted(ids,f)
        for col in local.T:np.add.at(sm,col,-cross)
        s=normalize(sm);ok=np.linalg.norm(s,axis=1)>.1;normal[ids[ok]]=s[ok]
    for i in np.flatnonzero(changed):
        verts[i].co=pos[i].tolist();verts[i].normal=normal[i].tolist()
    m.faces=np.concatenate(groups).tolist()
    assert np.isfinite(pos).all()
    cfgfile.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    pmx.save(str(pmx_path),m)
    output.mkdir(exist_ok=True,parents=True)
    with ZipFile(output/'苏貔貅-立体裁衣-PMX.zip','w',ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(runtime.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(runtime))
    print('Changed cloth vertices:',int(changed.sum()),'rebuilt back returns and skirt; human meshes preserved.',flush=True)


if __name__=='__main__':
    import sys
    build(*(Path(v).resolve() for v in sys.argv[1:4]))
