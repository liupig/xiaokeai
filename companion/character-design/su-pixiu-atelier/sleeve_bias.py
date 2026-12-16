"""Cut the sleeves from the 200 standing plate, with 192 for the armhole and 190 for satin.

The front half of a bias strip runs from the shoulder fastening *around* the
arm to its turned tip. The second half continues behind the arm and sews back
into that same fastening. Fabric width runs across each strip.
"""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator, RBFInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from armhole_fit import Mannequin, RadialSurface, cord, oriented_grid
from model import pmx, unit
from shoulder_200 import plan, curve, material_maps, skin_depth
from wardrobe_patterns import sheet_path


def ease(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)


def weight_of(fig, indices):
    return np.stack([np.sum((fig.bi[indices]==b)*fig.bw[indices],axis=-1) for b in fig.palette],axis=-1)


def local(fig,side):
    joint,elbow=[fig.joints[side+b] for b in ('腕','ひじ')]
    ax=unit(elbow-joint); ez=unit(np.array([0.,0.,-1])-ax*(-ax[2]))
    ex=unit(np.cross(ax,ez))*(1 if side=='右' else -1)
    def frame(h):
        o=joint+np.asarray(h)[...,None]*ax
        return o,*[np.broadcast_to(v,o.shape) for v in (ax,ex,ez)]
    def polar(p):
        d=p-joint;xx=d@ex;zz=d@ez
        return d@ax,np.arctan2(xx,zz),np.hypot(xx,zz)
    arm_bones=np.array([fig.m.bones[b].name.startswith(side) and any(s in fig.m.bones[b].name for s in ('腕','ひじ','手捩','手首')) for b in fig.palette])
    body=fig.groups[13]
    arm=body[fig.w[body][:,:,arm_bones].sum(2).mean(1)>.17]
    surf=RadialSurface(fig,arm,np.arange(2.,140.,1.25),frame,36,far=False)
    return frame,polar,surf


def frontsides(side,lvl,t,u):
    xy=plan(lvl,t,u)
    if side=='左':
        # The opposite shoulder on 200 has a sharper top rim and a longer
        # second turn. The heights and outside points were read separately.
        anchor=1.2
        dx=[-3.5,1.3,1.5,-1.1][lvl]
        xy[...,0]+=anchor*(1-t)**2+dx*ease(t)
        xy[...,1]+=[-.7,.5,.9,.4][lvl]*t
    return xy


def attach(fig,side,refs,depth):
    frame,polar,surf=local(fig,side)
    mirror=(side=='左')
    strap=fig.ids[fig.slots[side+'吊带·珠光边']]
    center=fig.p[strap].reshape(-1,8,3).mean(1)
    nearest=np.argmin(np.linalg.norm(center[:len(center)//2,:2]-[298 if mirror else 235.5,209.5],axis=1))
    start=center[nearest]; sw=weight_of(fig,strap.reshape(-1,8)[nearest]).mean(0)
    def weights(p):
        h,a,r=polar(p);w=surf.sample(h,a)[3]
        anchor=1-ease(np.linalg.norm(p-start,axis=-1)/29)
        w=w*(1-anchor[...,None])+sw*anchor[...,None]
        return w/np.maximum(w.sum(-1,keepdims=True),1e-10)
    rows,cols=47,25
    t,u=np.meshgrid(np.linspace(0,1,rows),np.linspace(0,1,cols),indexing='ij')
    measured=[]
    for lvl,ch in enumerate('一二三四'):
        xy=frontsides(side,lvl,t,u)
        # Support the film on the actual dressed arm, soften the ray envelope
        # where the cloth leaves the silhouette, and round the free selvedge.
        zfront=depth(xy,0); zback=depth(xy,1)
        arm_x=np.interp(xy[...,1],[205,292,371],[222,200,157])
        outside=arm_x-xy[...,0]
        roll=ease((outside-11)/22)*(.40+.40*ease(t))
        z=zfront*(1-roll)+np.clip((zfront+zback)*.5,4,13)*roll
        z-=([.9,2.7,1.8,.65][lvl]+(1.2+1.4*np.sin(np.pi*u))*np.sin(np.pi*t))
        z+=2.8*np.sin(np.pi*t)*np.cos(np.pi*u)*ease((outside-8)/16)
        if lvl==3:z-=1.2*ease((xy[...,1]-272)/31)
        fore=np.dstack((xy,z))
        if mirror:fore[...,0]=534-fore[...,0]
        # The narrow bias gusset at the strap seats on the same actual joint
        # weights, so the armhole stays joined as the wearer lifts an arm.
        front_anchor=fore[0].mean(0);gap=start-front_anchor
        k=(1-ease(t/.135))
        fore+=k[...,None]*gap*[.65,.55,.93]
        # Ease the outer edge back into the air to create a visible folded lip.
        if lvl in (1,2):
            fore[...,2]+=2.5*ease((t-.78)/.22)*np.cos(np.pi*u)
        h0,a0,r0=polar(fore[-1]);h1,a1,r1=polar(fore[0])
        direction=-1 if lvl==3 else 1
        turn=direction*np.mod(direction*(a1-a0),2*np.pi)
        turn=np.where(abs(turn)<1.9,turn+direction*2*np.pi,turn)
        s=t
        ang=a0[None]+turn[None]*s
        # Route the broad upper return behind the shoulder. Along the armpit
        # it rises back to the strap and never draws a duplicate hem across
        # the front panel visible in the standing view.
        ay=np.linspace(0,1,cols)
        mid=[(23,39),(30,62),(37,72),(40,79)][lvl]
        h=PchipInterpolator([0,.24,.53,.77,1],
            np.stack([h0,.72*h0+.28*np.linspace(*mid,cols),np.linspace(*mid,cols),
                      .65*np.linspace(*mid,cols)+.35*h1,h1]))(t[:,0])
        o,dr,skin,w=surf.sample(h,ang)
        shell=skin+1.15+.8*np.sin(np.pi*u)*np.sin(np.pi*s)
        natural=shell+np.maximum(0,r0-shell[0])[None]*(1-ease(s/.40))
        natural+=np.maximum(0,r1-shell[-1])[None]*ease((s-.76)/.24)
        rear=o+dr*natural[...,None]
        rear+=((fore[-1]-rear[0])[None]*(1-ease(s/.15))[...,None]
               +(fore[0]-rear[-1])[None]*ease((s-.84)/.16)[...,None])
        # The outside turns double back behind the front petal. A polar arc
        # here projects a rectangular tab outside the reference silhouette.
        follow=(1-ease((s-.15)/.28))*[.35,1.,1.,.5][lvl]
        retrace=fore[::-1,:,:2].copy()
        retrace[:,:,0]+=(-1 if mirror else 1)*1.4*np.sin(np.pi*s)
        retrace[:,:,1]+=.45*np.sin(np.pi*s)
        rear[:,:,:2]+=follow[...,None]*(retrace-rear[:,:,:2])
        rear[0]=fore[-1];rear[-1]=fore[0]
        fw,bw=weights(fore),weights(rear);bw[0]=fw[-1];bw[-1]=fw[0]
        # Use independent index storage because the previous cut shared its
        # two long edges. Those old indices no longer describe the new seams.
        cloth=[];cords=[]
        for back in (False,True):
            label=side+('后' if back else '前')+'肩纱'+ch
            slot=next(i for n,i in fig.slots.items() if n.startswith(label+'·') and n.endswith(('面料','薄绡')))
            cloth.append(slot);cords.append((fig.slots[label+'·金线'],fig.slots.get(label+'·卷边')))
        # Allocate all newly authored fabric in one piece. Both joins are real
        # common PMX vertices, including at the fingertip-sized shoulder pin.
        size=(rows*2-2)*cols
        first=len(fig.m.vertices);fig.m.vertices.extend(pmx.Vertex() for _ in range(size))
        fig.p=np.vstack((fig.p,np.zeros((size,3))))
        ids=np.arange(first,first+size).reshape(-1,cols)
        frontids=ids[:rows];backids=np.vstack((frontids[-1],ids[rows:],frontids[0]))
        tex=np.dstack((u,t));fig.set(frontids,fore,fw,tex)
        fig.set(backids[1:-1],rear[1:-1],bw[1:-1],np.dstack((u,1-t))[1:-1])
        frontnorm=np.broadcast_to([0.,0.,-1.],fore.shape)
        fig.faces(cloth[0],oriented_grid(frontids,fore,frontnorm))
        rearfaces=oriented_grid(backids,rear,dr)
        # The strip is traversed without reversing its width axis at the seam.
        f0=fig.groups[cloth[0]]
        def winding(f,edge):
            a,b=edge
            return any(np.any((f[:,j]==a)&(f[:,(j+1)%3]==b)) for j in range(3))
        if winding(f0,frontids[-1,:2])==winding(rearfaces,frontids[-1,:2]):rearfaces=rearfaces[:,::-1]
        fig.faces(cloth[1],rearfaces)
        fig.normals(cloth)
        # Gold follows the long *bias* line. The outer and turned edges are
        # narrow mauve silk; only the two upper front leaves carry warm gold.
        for i,(pp,ww) in enumerate(((fore,fw),(rear,bw))):
            gold,rolled=cords[i]
            seam=pp[:,-1]; binding=ww[:,-1]
            if lvl==1 and not i:
                path=curve([(229,213.7),(226,221),(224.7,230.1),(221.4,243.8),
                            (214.7,256.7),(205.9,267.6),(196.2,276.4),(184.1,282.4),
                            (171.3,287.9),(161.3,293.3)],np.linspace(0,1,75))
                if mirror:
                    path[:,0]=534-path[:,0]-1.25
                    path[:,1]+=.50*np.linspace(0,1,len(path))
                flat=pp.reshape(-1,3)
                height=LinearNDInterpolator(flat[:,:2],flat[:,2])(path)
                nearest=cKDTree(flat[:,:2]).query(path)[1]
                seam=np.column_stack((path,np.where(np.isfinite(height),height,flat[nearest,2])-.21))
                binding=weights(seam)
            cord(fig,gold,[(seam,binding,[.44,.29,.16,.14][lvl] if not i else .16,8)])
            if rolled is not None:
                paths=[(pp[:,0],ww[:,0],.26 if lvl==0 else .22,7),
                       (pp[-1],ww[-1],.23,7)]
                if lvl==0:
                    a=pp[0,0];l=np.linspace(0,1,12)[:,None]
                    line=a+(start-a)*l;line[:,1]+=.68*np.sin(np.pi*l[:,0])
                    paths.append((line,ww[0,0]*(1-l)+sw*l,.28,7))
                cord(fig,rolled,paths)
        if lvl==3:
            # A narrow return of the innermost petal shows below its round
            # purple hem. It shares a line of stitches with the existing edge.
            sel=slice(5,19);top=fore[-1,sel]; topids=frontids[-1,sel]
            tip=np.array([534-211.2 if mirror else 211.2,326.4,9.])
            v=np.linspace(0,1,16)[:,None,None]; frac=np.linspace(-1,1,len(top))[None,:]
            gore=(1-v)*top+v*tip
            gore[:,:,2]+=3.8*np.sin(np.pi*v[:,:,0])+2.4*np.sin(np.pi*v[:,:,0])*(1-frac**2)
            # End in one vertex so the free corner remains pointed in profile.
            first=len(fig.m.vertices);sz=(len(v)-2)*len(top)+1
            fig.m.vertices.extend(pmx.Vertex() for _ in range(sz));fig.p=np.vstack((fig.p,np.zeros((sz,3))))
            inner=np.arange(first,first+sz-1).reshape(-1,len(top));end=first+sz-1
            gi=np.vstack((topids,inner));fig.set(inner,gore[1:-1],weights(gore[1:-1]),np.dstack((np.broadcast_to(np.linspace(.24,.76,len(top)),inner.shape),np.broadcast_to(np.linspace(.98,.83,len(v))[1:-1,None],inner.shape))))
            fig.set(np.array([end]),tip[None],weights(tip[None]),np.array([[.5,.82]]))
            ff=oriented_grid(gi,gore[:-1],np.broadcast_to([0,0,-1],gore[:-1].shape))
            fi=np.column_stack((gi[-1,:-1],gi[-1,1:],np.full(len(top)-1,end)))
            fig.faces(cloth[1],np.vstack((fig.groups[cloth[1]],ff,fi)));fig.normals(cloth)
        measured.append((side+ch,np.round(fore[-1,[0,-1],:2],1).tolist()))
    return measured


def cuff(fig,side):
    mirror=side=='左'
    outer=fig.slots[side+'象牙白阔袖·面料'];ids=fig.ids[outer].reshape(48,55)
    cloud=fig.p[ids].copy();lip=cloud[-1].copy()
    if mirror:lip[:,0]=534-lip[:,0]
    j=np.array([0,3,6,9,12,15,18,21,24,27,30,33,36,39,42,45,48,51])
    target=np.array([[159,470],[166.5,452],[178.5,432],[185.7,409.4],[182.3,398],
        [176.8,386.3],[170.7,373.8],[164.2,361.7],[156.4,352.7],[148.2,346.5],[139.3,343.2],
        [133.3,343.9],[129.1,346.1],[127.1,350.2],[129.9,362.4],[140.3,388.4],
        [152.8,418.5],[158.6,451.6]],float)
    if mirror:
        target+=np.array([[1,1],[.8,-.6],[-1,-1.0],[-.2,-1.5],[.7,-.4],[1,.3],[1.8,.4],
            [2.7,.1],[2.7,-.3],[3.3,-.3],[3.2,-.1],[3.4,-.3],[3.6,-.4],[3.2,.1],[2.5,0],[1.8,-.5],[.8,-.5],[1,0]])
    pins=np.array([[195,285],[200,295],[208,309],[166,313],[197,335],[207,343],[117,465],[136,541],
                   [121,522],[151,520],[209,391],[146,425],[127,458]],float)
    positions=np.vstack((lip[j,:2],pins));delta=np.vstack((target-lip[j,:2],np.zeros((len(pins),2))))
    field=RBFInterpolator(positions,delta,smoothing=1.4)
    slots=[]
    for name,slot in fig.slots.items():
        if name.startswith(side) and any(s in name for s in ('阔袖','袖口','垂袖后襟','腕后飘纱')):slots.append(slot)
    for slot in slots:
        ix=fig.ids[slot]
        q=fig.p[ix].copy();local=q[:,:2].copy()
        if mirror:local[:,0]=534-local[:,0]
        shift=field(local)*ease((local[:,1]-283)/35)[:,None]
        q[:,0]+=shift[:,0]*(-1 if mirror else 1);q[:,1]+=shift[:,1]
        fig.set(ix,q,weight_of(fig,ix))
    # Bias-cut gold ribbon lies flat on the satin lip. The secondary cord
    # behind it stays round and casts the fine second line visible on 190.
    band=fig.slots[side+'象牙白阔袖·金线']
    cloth=fig.p[ids]; opening=cloth[-1]; inside=cloth[-2]
    across=unit(np.roll(opening,-1,axis=0)-np.roll(opening,1,axis=0))
    n=unit(np.cross(across,inside-opening))
    axis=opening-opening.mean(0)
    n*=np.where((n*axis).sum(1)>=0,1.,-1.)[:,None]
    tape=np.stack([opening+.15*n,opening+.71*(inside-opening)+.17*n])
    tapeweights=np.stack([weight_of(fig,ids[-1]),.29*weight_of(fig,ids[-1])+.71*weight_of(fig,ids[-2])])
    fig.capacity(band,2*len(opening))
    tapeids=fig.ids[band][:2*len(opening)].reshape(2,-1)
    uv=np.stack(np.meshgrid(np.linspace(0,1,len(opening)),[0.,1.]),axis=-1)
    fig.set(tapeids,tape,tapeweights,uv)
    fig.faces(band,oriented_grid(tapeids,tape,np.broadcast_to(n,tape.shape)))
    fig.normals(slots)
    return fig.p[ids].copy()


def texture_bell(fig,side,p,profile,runtime,painting):
    slot=fig.slots[side+'象牙白阔袖·面料'];mat=fig.m.materials[slot]
    ids=fig.ids[slot].reshape(48,55)
    uv=np.array([fig.m.vertices[k].uv for k in ids.flat]).reshape(48,55,2)
    # Interpolate the PMX UV chart on the standing reference to register the
    # warp highlights with the real diagonal opening and jacquard grain.
    h,w=768,768;v,u=np.mgrid[0:h,0:w];uv_query=np.dstack(((u+.5)/w,(v+.5)/h))
    points=LinearNDInterpolator(uv.reshape(-1,2),p.reshape(-1,3))(uv_query)
    idx=cKDTree(uv.reshape(-1,2)).query(uv_query)[1]
    points=np.where(np.isfinite(points),points,p.reshape(-1,3)[idx])
    x,y,z=np.moveaxis(points,2,0)
    sx=x if side=='右' else 534-x
    # This mask contains only the exterior satin. The shoulder organza, arm,
    # bracelets, lining and the dark skirt retain their independent materials.
    poly=np.array([(128,348),(134,340),(151,329),(168,315),(179,306),(188,299),
                   (197,300),(202,307),(210,314),(214,326),(209,350),(205,368),
                   (197,390),(188,407),(181,391),(172,370),(162,354),(149,345),(138,341)],np.float32)
    if side=='左':poly[:,0]+=1.8
    mask=np.zeros((800*2,534*2),np.uint8)
    cv2.fillPoly(mask,[np.rint(poly*2).astype('i')],255)
    alpha=cv2.remap(cv2.GaussianBlur(mask,(0,0),3),(sx*2).astype('f'),(y*2).astype('f'),cv2.INTER_LINEAR)/255
    alpha*=ease((17-z)/18)
    scale=painting.shape[0]/800
    sampled=cv2.remap(painting,(x*scale).astype('f'),(y*scale).astype('f'),cv2.INTER_CUBIC).astype('f')
    prior=np.array(Image.open(fig.m.textures[mat.texture].path).convert('RGB').resize((w,h),Image.LANCZOS),dtype='f')
    prior=.68*prior+.32*np.array([217,198,193])
    # Albedo keeps the woven relief and broad pearl roll of the 190 close-up;
    # the stage lights supply the travelling specular and reflected fill.
    local=sampled-cv2.GaussianBlur(sampled,(0,0),8)
    source=sampled*.80+.20*np.array([223,207,203])+local*.30
    color=prior+alpha[...,None]*.94*(source-prior)
    # The narrow facing between the two gilt rows is bias cut from blush
    # satin. Measure along the fabric rather than painting a horizontal band.
    lengths=np.linalg.norm(np.diff(p,axis=0),axis=2)
    distance=np.vstack((np.zeros(len(p[0])),np.cumsum(lengths[::-1],axis=0)))[::-1]
    hem=LinearNDInterpolator(uv.reshape(-1,2),distance.ravel())(uv_query)
    hem=np.nan_to_num(hem,nan=1000.)
    facing=ease((6.1-hem)/.75)*ease((hem-.45)/.65)
    color+=facing[:,:,None]*[-12.,-25.,-23.]
    file='satin-sleeve-'+('r' if side=='右' else 'l')+'.png'
    Image.fromarray(np.uint8(np.clip(color,0,255))).save(runtime/'textures'/file)
    tex=pmx.Texture();tex.path=str(runtime/'textures'/file);fig.m.textures.append(tex);mat.texture=len(fig.m.textures)-1


def lining_maps(fig,side,runtime,painting):
    # Register only the exposed fabric islands on 200. The polygon gaps keep
    # every finger, bracelet and bell out of the lining texture. Hidden fabric
    # retains the continuous weave of the sleeve detail plate.
    islands=[
        [(128.0,350.5),(134,346.5),(144.8,350),(142,354.2),(142.8,364.8),(137.7,372.5),(133,366.4)],
        [(142.5,353.4),(149.9,347.9),(158,354.4),(154.5,362.3),(148.4,366.1),(145.4,360.4)],
        [(157.7,357.8),(162,359.8),(172,376),(182.7,398.4),(186.2,408.2),(179.9,416.3),(174.6,421.4),(169.9,420.1),(169.2,410.4),(171.2,401.3),(169.3,389.8),(166.8,376.3)],
        [(158.2,405),(163.9,395.1),(168.1,401.1),(167.8,414),(162.2,427.2),(158.1,450.2),(155.8,470.1),(149.8,480.7),(138.1,497.2),(120,510.6),(120.3,489.5),(132.1,458.2),(144.9,434.3),(151.9,418.5)],
        [(121.8,486.7),(132,476.3),(148.3,468.5),(156.5,459.5),(152,481.2),(142.3,510.5),(135.1,531.1),(126.8,518.8),(119.7,505.4)]]
    stencil=np.zeros((1600,1068),np.uint8)
    for shape in islands:
        cv2.fillPoly(stencil,[np.rint(np.array(shape)*2).astype('i')],255)
    stencil=cv2.GaussianBlur(stencil,(0,0),1.6)
    for label,slug in [('象牙白阔袖·桃绡','lining'),('袖口桃绡·桃绡','turn')]:
        slot=fig.slots[side+label];mat=fig.m.materials[slot];ids=fig.ids[slot]
        uv=np.array([fig.m.vertices[k].uv for k in ids])
        h,w=768,512;yy,xx=np.mgrid[:h,:w];query=np.dstack(((xx+.5)/w,(yy+.5)/h))
        pos=LinearNDInterpolator(uv,fig.p[ids])(query)
        ix=cKDTree(uv).query(query)[1]
        pos=np.where(np.isfinite(pos),pos,fig.p[ids][ix])
        x,y,z=np.moveaxis(pos,2,0);sx=x if side=='右' else 534-x-1.2
        old=np.array(Image.open(fig.m.textures[mat.texture].path).convert('RGBA').resize((w,h),Image.LANCZOS),float)
        alpha=cv2.remap(stencil,(sx*2).astype('f'),(y*2).astype('f'),cv2.INTER_LINEAR)/255.
        scale=len(painting)/800
        sample=cv2.remap(painting,(x*scale).astype('f'),(y*scale).astype('f'),cv2.INTER_LINEAR).astype(float)
        # Under the mouth a cool cut plane turns into the warmer rose return.
        # Base color compensates for the warm stage fill on the real lining.
        shade=ease((171-sx)/16)*ease((394-y)/20)
        old[:,:,:3]+=shade[:,:,None]*([7,12,21] if slug=='turn' else [4,8,18])
        sample+=.37*(sample-cv2.GaussianBlur(sample,(0,0),4))
        fac=alpha*(.90 if slug=='turn' else .82)
        old[:,:,:3]+=fac[:,:,None]*(sample-old[:,:,:3])
        name='satin-'+slug+'-'+('r' if side=='右' else 'l')+'.png'
        dest=runtime/'textures'/name
        Image.fromarray(np.uint8(np.clip(old,0,255))).save(dest)
        tx=pmx.Texture();tx.path=str(dest);fig.m.textures.append(tx);mat.texture=len(fig.m.textures)-1


def build(source,runtime,refs):
    if source.resolve()==runtime.resolve():raise ValueError('Use a separate edition')
    shutil.copytree(source,runtime,dirs_exist_ok=True)
    fig=Mannequin(runtime);cfgpath=runtime/'xiaokeai-pbr.json';cfg=json.loads(cfgpath.read_text('utf8'))
    surface=[13,15,17,fig.slots['右象牙白阔袖·面料']]
    pose=lambda ids: np.einsum('nw,nwij->nij',fig.bw[ids],fig.bones[fig.bi[ids]])
    depth=skin_depth(fig.m,fig.groups,pose,surface)
    painting=np.array(Image.open(sheet_path(refs,200)).convert('RGB'))
    changes=set()
    for side in ('右','左'):
        print('Registered leaf tips',attach(fig,side,refs,depth),flush=True)
        cloth=cuff(fig,side);texture_bell(fig,side,cloth,cfg,runtime,painting)
        lining_maps(fig,side,runtime,painting)
    material_maps(runtime,refs)
    for recipe in cfg['finishes']:
        name=recipe['materials'][0]
        if name.endswith('象牙白阔袖·面料'):recipe.update(roughness=.58,sheen=.49,sheenRough=.46,specular=.39,metalness=.05,coat=.055,fill=.07)
        if '肩纱' in name and name.endswith(('薄绡','面料')):
            recipe.update(roughness=.66,specular=.25,anisotropy=.35,env=.19,fill=.088)
        if name.endswith('象牙白阔袖·桃绡'):recipe.update(tint=[.81,.77,.81],roughness=.64,fill=.045)
        if name.endswith('袖口桃绡·桃绡'):recipe.update(tint=[.83,.71,.69],roughness=.63,fill=.046)
        if name.endswith('象牙白阔袖·金线'):recipe.update(tint=[.76,.59,.38],roughness=.48,metalness=.49,fill=.055)
    for level in (1,2,3):
        for rear in (False,True):
            f=runtime/'textures'/('200-leaf-'+str(level)+('-reverse' if rear else '-face')+'.png')
            pixels=np.array(Image.open(f),dtype=float)
            v,u=np.mgrid[0:1:complex(pixels.shape[0]),0:1:complex(pixels.shape[1])]
            dye=ease((v-.28)/.46)*(1 if not rear else .42)
            if rear and level==3:dye+=.80*ease((v-.79)/.065)*ease((u-.15)/.13)*ease((.86-u)/.12)
            pixels[:,:,:3]*=1-.082*dye[:,:,None]
            pixels[:,:,3]+=23*dye
            Image.fromarray(pixels.clip(0,255).astype('uint8')).save(f)
    for name,ix in fig.slots.items():
        if any(n in name for n in ('肩纱','阔袖','袖口','腕后飘纱','垂袖后襟')):
            changes.update(fig.ids[ix].tolist())
    for morph in fig.m.morphs:
        if isinstance(morph,pmx.VertexMorph) and morph.name in ('RearStudy','ProfileStudy'):
            morph.offsets=[o for o in morph.offsets if o.index not in changes]
    fig.m.faces=np.concatenate(fig.groups).tolist();pmx.save(str(fig.path),fig.m)
    cfg['sleevePattern']='200-bias'
    cfgpath.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    notes=runtime/'角色说明.txt'
    notes.write_text('苏貔貅 · 斜裁叠袖版\n正面袖型按 200，纱质与白缎依据 192、190。两侧闭合袖身、束口、内衬、垂袖及腕饰保留独立装配。\n'+'\n'.join(notes.read_text('utf8').splitlines()[1:])+'\n','utf8')


if __name__=='__main__':build(*(Path(p).resolve() for p in sys.argv[1:4]))
