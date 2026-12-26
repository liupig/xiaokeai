"""Drape sleeves in the relaxed fitting pose. Transfer their new positions back through existing weights."""
import numpy as np
from PIL import Image
from scipy.signal import savgol_filter
from scipy.ndimage import gaussian_filter
from model import pmx,native,curve
from study import matrices
from wardrobe_patterns import normalize

def finish_sleeves(m,groups,runtime,components):
    pose,inv,row=matrices(m);rest=np.array([v.co for v in m.vertices])
    A=np.linalg.inv(inv);tag_cache={}
    def ids(slot,k):
        if slot not in tag_cache:tag_cache[slot]=components(groups[slot])
        return np.unique(groups[slot][tag_cache[slot]==k])
    def desired(ind,new,norm=None):
        v=ind.ravel()
        delta=native(new.reshape(-1,3))-native(pose[v])
        co=rest[v]+np.einsum('nij,nj->ni',inv[row[v]],delta)
        for i,pt in zip(v,co.tolist()):m.vertices[i].co=pt
        if norm is not None:
            no=normalize(np.einsum('nji,nj->ni',A[row[v]],norm.reshape(-1,3)*[1,-1,1]))
            for i,n in zip(v,no.tolist()):m.vertices[i].normal=n
    def border(slot,k,line,radius,sides):
        ind=ids(slot,k).reshape(len(line),sides)
        tan=normalize(np.gradient(line,axis=0));seed=np.array([0.,0.,1.])
        e=normalize(np.cross(tan,seed));f=normalize(np.cross(tan,e));a=np.linspace(0,2*np.pi,sides)
        n=e[:,None]*np.cos(a)[None,:,None]+f[:,None]*np.sin(a)[None,:,None]
        desired(ind,line[:,None]+n*radius,n)
    def grid_shape(p,ind,desired_normal):
        n=normalize(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
        n=np.where((n*desired_normal).sum(-1)[:,:,None]<0,-n,n)
        desired(ind,p,n)
    def smooth_grid(slot,k,shape):
        ind=ids(slot,k).reshape(shape);old=pose[ind]
        out=old
        for axis,limit in [(0,15),(1,9)]:
            win=min(limit,shape[axis] if shape[axis]%2 else shape[axis]-1)
            if win>=5:out=savgol_filter(out,win,2,axis=axis,mode='interp')
        nd=np.array([m.vertices[i].normal for i in ind.ravel()]).reshape(*shape,3)*[1,-1,1]
        grid_shape(out,ind,nd)
        return out
    def coords(r,c):
        return np.meshgrid(np.linspace(0,1,r),np.linspace(0,1,c),indexing='ij')
    from scipy.spatial import cKDTree
    from wardrobe_register import SCALE
    body=pose[np.unique(np.concatenate([groups[i] for i in (13,17)]))]
    chest_y=765+(body[:,1]-950)*SCALE
    strip=body[(chest_y>179)&(chest_y<326)&(abs(body[:,0])>22)&(abs(body[:,0])<130)]
    skin_tree=cKDTree(strip[:,:2])
    for k,side in enumerate((-1.,1.)):
        t,u=coords(48,55);ang=2*np.pi*(u-.5);s,c=np.sin(ang),np.cos(ang)
        from wardrobe_register import stage_xy
        from sleeve_cut import cuff, shoulder_panel
        def cut(slot_ids, panel, facing, uvs):
            grid_shape(panel,slot_ids,facing)
            for vi,uv in zip(slot_ids.ravel(),uvs.reshape(-1,2)):
                m.vertices[vi].uv=uv.tolist()
        p=cuff(t,u,side)
        outward=np.stack((side*s,c*0,-c),2)
        cut(ids(36,k).reshape(48,55),p,outward,np.stack((u,t),2))
        border(19,6+17*k,p[-1],.35,8)
        border(20,6+k,p[-1]*.45+p[-2]*.55,.23,8)
        it,iu=coords(8,55)
        inside=cuff(1-.85*it,iu,side)
        inside-=outward[-8:][::-1]*(.63+2.1*np.sin(np.pi*it)[:,:,None])
        cut(ids(32,k*2).reshape(8,55),inside,-outward[-8:][::-1],np.stack((iu,it),2))
        for j in range(8):
            rear=j>=4;level=j%4;t,u=coords(37,21)
            p=shoulder_panel(t,u,side,level,rear)
            _,near=skin_tree.query(p[:,:,:2].reshape(-1,2),k=36)
            skin_z=strip[near,2]
            near_z=np.percentile(skin_z,8,axis=1).reshape(t.shape)
            far_z=np.percentile(skin_z,94,axis=1).reshape(t.shape)
            if rear:
                p[:,:,2]=far_z+2.0+1.8*level+3.1*np.sin(np.pi*u)+2.8*np.sin(np.pi*t)
                if level==0:
                    # Roll the outside tip round the arm and bring its inner
                    # end back to the same point as the front shoulder strap.
                    around=np.clip((u-.035)/.32,0,1);around=around*around*(3-2*around)
                    p[:,:,2]-=(far_z-near_z+6)*around*(1-t)**2.8
            else:
                release=3.5+3.4*t+2*np.sin(np.pi*t)*np.sin(np.pi*u)
                p[:,:,2]=near_z-release-(3-level)*1.35
                # At the elbow the gathered satin lies over the skin and
                # beneath the gauze. Keep the gauze on the outside of both.
                lower=np.clip((765+(p[:,:,1]-950)*SCALE-271)/22,0,1)
                p[:,:,2]-=lower*(15+1.3*(3-level))
            idx=(ids(37,4*k+2*rear+level//2) if level%2==0
                 else ids(31,4+6*k+2*rear+level//2))
            cut(idx.reshape(37,21),p,np.broadcast_to([side*.30,0,1 if rear else -1],p.shape),np.stack((u,t),2))
            # The two gilt bands follow the sweep. The top rim encircles the arm.
            path=p[:,0] if not rear else (p[0] if level==0 else p[:,-1])
            if len(path)!=37:
                path=curve(path,np.linspace(0,1,37))
            border(19,7+17*k+j,path,.33 if level<2 else .18,8)
        # Both spherical bells hang outside the opening. Place them in the fitting pose and invert skinning.
        for j,px,py,radius in [(18,165.6,388.1,5.05),(19,146.7,374.0,4.65)]:
            bx,by=stage_xy(px if side<0 else 534-px,py)
            vv,uu=coords(13,20);ns=np.stack((np.sin(np.pi*vv)*np.cos(2*np.pi*uu),np.cos(np.pi*vv),np.sin(np.pi*vv)*np.sin(2*np.pi*uu)),2)
            desired(ids(19,j+k*17).reshape(13,20),[bx,by,-24]+ns*radius,ns)
        # Shoulder straps span from the bust point over the human shoulder to the back panel.
        orig=ids(20,2+k).reshape(32,8);old=pose[orig].mean(1)
        chest_ids=np.unique(groups[23]).reshape(45,93);bx=chest_ids[0,19 if side<0 else 73]
        back_ids=np.unique(groups[24]).reshape(45,93);ex=back_ids[0,73 if side<0 else 19]
        def projected(idx):
            delta=np.asarray(m.vertices[idx].co)-rest[idx]
            return pose[idx]+(A[row[idx]]@delta)/[.02825,-.02825,.02825]
        start,end=projected(bx),projected(ex)
        guide=curve([start,[side*34.5,295,-21],[side*31.5,277,-4],[side*32,276,16],[side*35,291,36],end],np.linspace(0,1,32))
        border(20,2+k,guide,.62,8);border(19,k,guide+[side*.72,0,0],.27,8)
        # Preserve each pointed, trailing panel, suppressing the old screen-space ripples.
        for slot,idx,sh in [(30,k,(65,41)),(33+k,0,(77,28)),(27,k+2,(65,41)),(31,k*2+1,(65,41))]:
            panel=smooth_grid(slot,idx,sh)
            if slot==30:
                ind=ids(22,k+2).reshape(9,41);base=panel[-1];r,v=coords(9,41)
                rev=base[None]+r[:,:,None]*np.stack((-side*(4+5*np.sin(np.pi*v)),6+4*np.sin(np.pi*v),9+3*np.sin(np.pi*v)),2)
                grid_shape(rev,ind,np.broadcast_to([0,.3,-1],rev.shape))
        for slot,ix,sh in [(64+2*k,0,(54,35)),(65+2*k,0,(54,35)),(68+2*k,0,(54,35)),(69+2*k,0,(54,35)),(32,k*2+1,(45,19)),(31,8+k*6,(45,19))]:
            if slot in (32,31):
                # The inner veils hang from the bell opening behind the hand. Trace the long fold
                # that turns at the knee, independently of the hip scarves crossing in front.
                from sleeve_cut import wrist_turn
                tt,uu=coords(*sh)
                panel=wrist_turn(tt,uu,side,slot==32)
                ind=ids(slot,ix).reshape(sh)
                grid_shape(panel,ind,np.broadcast_to([side*.19,0,-1],panel.shape))
                for vi,uv in zip(ind.ravel(),np.stack((uu,tt),2).reshape(-1,2)):m.vertices[vi].uv=uv.tolist()
            elif slot in (64+2*k,65+2*k):
                from sleeve_cut import trailing
                tt,uu=coords(*sh)
                panel=trailing(tt,uu,side,slot==65+2*k)
                cut(ids(slot,ix).reshape(sh),panel,np.broadcast_to([side*.3,0,-1],panel.shape),np.stack((uu,tt),2))
            else:
                panel=smooth_grid(slot,ix,sh)
            if slot==64+2*k:
                border(19,62+3*k,panel[:,-1],.28,7);border(19,63+3*k,panel[-1],.31,7)
            elif slot==65+2*k:border(19,64+3*k,panel[:,0],.23,7)
            elif slot in (68+2*k,69+2*k):border(19,68+2*k+int(slot==69+2*k),panel[:,0],.22,7)
            else:border(19,15+17*k+int(slot==31),panel[:,0],.25,7)
    from wardrobe_finish import restore_straps
    restore_straps(m,groups,ids,pose,border)
    # Only the left foot wears the broad ivory crescent. Its section tapers to two tips.
    ind=ids(20,9).reshape(41,9);origin=pose[ind].mean((0,1))
    t=np.linspace(0,1,41);a=np.deg2rad(103+289*t)
    line=origin+np.stack((4.1*np.cos(a),5.15*np.sin(a),.22*np.sin(2*a)),1)
    varying=(.12+1.18*np.sin(np.pi*t)**.83)[:,None,None]
    u=np.linspace(0,2*np.pi,9);rad=np.stack((np.cos(a),np.sin(a),np.zeros_like(a)),1)
    n=rad[:,None]*np.cos(u)[None,:,None]+np.array([0,0,1])[None,None,:]*np.sin(u)[None,:,None]
    desired(ind,line[:,None]+n*varying,n)
    texdir=runtime/'textures'
    for slot,color,name in [(36,[229,216,201],'ivory-bell'),(37,[193,169,196],'lilac-organza'),(32,[232,193,185],'rose-lining')]:
        yy,xx=np.mgrid[0:640,0:640];u=xx/639;v=yy/639
        grain=.50*np.sin(2*np.pi*xx/3.1)+.31*np.sin(2*np.pi*(yy*.43+xx*.12))
        fold=2*np.pi*(2.3*u+.14*np.sin(v*2.5)+.09*v)
        fall=5.5*np.cos(fold)-4.3*np.cos(2*fold+.4)+1.4*np.sin(3*u+v)+grain
        rgb=np.array(color)+fall[:,:,None]
        file=texdir/(name+'.png');Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(file)
        tex=pmx.Texture();tex.path=str(file);m.materials[slot].texture=len(m.textures);m.textures.append(tex)
