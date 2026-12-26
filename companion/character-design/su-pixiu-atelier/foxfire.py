"""Terminal guard hairs and their translucent rose/lilac foxfire pigment."""
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree,Delaunay
from model import native,unit,pmx

def add(st,i,plate,mask,sp,p,along,names,centres=None,rf=None,rd=None):
    h,w=plate.shape[:2]
    small=cv2.resize(plate,(683,1024),interpolation=cv2.INTER_AREA)
    rgb=small.astype('f');r,g,b=rgb.transpose(2,0,1)
    # This separate coat stratum follows fine, dyed guard hairs only. Near-
    # neutral undercoat is already present on the solid reconstructed brush.
    col=(b-g>15)&(r>g+4)&(b>.80*r)&(r>118)&(b>160)
    ay,ax=np.where(mask>0)
    xy=np.column_stack((ax,ay));_,idx=cKDTree(sp).query(xy)
    take=(idx>int(.41*len(sp)))&col[ay,ax]
    if not take.any():return
    sub=np.zeros_like(mask);sub[ay[take],ax[take]]=1
    sub=cv2.morphologyEx(sub,cv2.MORPH_CLOSE,np.ones((2,2),np.uint8))
    # Preserve the disconnected fire filaments, including their tapered ends.
    cs,_=cv2.findContours(sub,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cs=[c for c in cs if cv2.contourArea(c)>6]
    if not cs:return
    sub.fill(0);cv2.drawContours(sub,cs,-1,1,-1)
    yy,xx=np.where(sub);x0,x1=xx.min()-2,xx.max()+3;y0,y1=yy.min()-2,yy.max()+3
    x0=max(0,x0);x1=min(683,x1);y0=max(0,y0);y1=min(1024,y1)
    crop=plate[round(y0*h/1024):round(y1*h/1024),round(x0*w/683):round(x1*w/683)].astype('f')
    rr,gg,bb=crop.transpose(2,0,1)
    alpha=np.clip((bb-gg-8)/17,0,1)*np.clip((245-gg)/19,0,1)
    name=f'flame-fibre-{i:02d}.png';Image.fromarray(np.uint8(np.clip(np.dstack((crop,alpha*249)),0,255))).save(st.tex/name)
    mat=st.material('狐火 · '+names[0].split('·')[0]+'绒尖',name,alpha=.98,gloss=.02)
    tree=cKDTree(p[:,:2])
    for cont in cs:
        outline=cont[:,0,:];xmin,ymin=outline.min(0);xmax,ymax=outline.max(0)
        if xmax-xmin<2 or ymax-ymin<2:continue
        iy,ix=np.mgrid[ymin+1:ymax:2,xmin+1:xmax:2]
        interior=np.stack((ix,iy),-1)[sub[iy,ix]>0]
        verts=np.unique(np.vstack((outline[::2],interior)),axis=0)
        if len(verts)<4:continue
        tris=Delaunay(verts).simplices;v=verts[tris];ok=np.ones(len(tris),bool)
        for bary in ((.333,.333,.334),(.49,.49,.02),(.49,.02,.49),(.02,.49,.49)):
            test=np.rint(np.sum(v*np.array(bary)[None,:,None],axis=1)).astype(int);ok&=sub[test[:,1],test[:,0]]>0
        tris=tris[ok]
        if not len(tris):continue
        xy=verts-[340,0];dist,ids=tree.query(xy,k=24)
        zz=p[ids,2]
        lo=np.percentile(zz,12,axis=1);hi=np.percentile(zz,88,axis=1)
        if centres is not None:
            from scipy.ndimage import gaussian_filter
            # Paint the missing outer filament on a smooth extension of the
            # current skin. A close return must follow the same branch of a curl.
            _,station=cKDTree(centres[:,:2]).query(xy)
            localmid=centres[station,2];reach=np.minimum(9.,rd[station]*.34)
            lo=np.clip(lo,localmid-reach,localmid+reach)
            hi=np.clip(hi,localmid-reach,localmid+reach)
            gx,gy=np.mgrid[xmin:xmax+1,ymin:ymax+1];gridxy=np.stack((gx-340,gy),axis=-1)
            near=cKDTree(xy).query(gridxy)[1];xx=verts[:,0]-xmin;yy0=verts[:,1]-ymin
            lo=gaussian_filter(lo[near],3.5)[xx,yy0];hi=gaussian_filter(hi[near],3.5)[xx,yy0]
        radius=distance_transform_edt(sub)[verts[:,1],verts[:,0]]
        uv=(verts-[x0,y0])/[x1-x0,y1-y0]
        _,k=cKDTree(sp).query(verts);weights=[st.chain(names,t) for t in k/(len(sp)-1)]
        for sg in (-1,1):
            z=(lo if sg==-1 else hi)+sg*(1.1+np.minimum(3.8,.37*radius))
            positions=native(np.column_stack((xy,z)));tri=tris.copy()
            face=positions[tri];norm=np.cross(face[:,2]-face[:,0],face[:,1]-face[:,0])
            flip=norm[:,2]*sg<0;tri[flip]=tri[flip,::-1];norm[flip]*=-1
            normals=np.zeros_like(positions)
            for j in range(3):np.add.at(normals,tri[:,j],norm)
            normals=unit(normals);base=len(st.model.vertices)
            for xyz,no,tc,wt in zip(positions.tolist(),normals.tolist(),uv.tolist(),weights):
                q=pmx.Vertex();q.co,q.normal,q.uv,q.weight,q.edge_scale=xyz,no,tc,wt,0.;st.model.vertices.append(q)
            st.faces[mat].append(tri+base)
