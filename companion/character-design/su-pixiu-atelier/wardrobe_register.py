"""Registered front geometry and texture charts for the 193, 191 and 200 drawings."""
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
from scipy.interpolate import PchipInterpolator,RegularGridInterpolator
from model import native,UNIT,curve,pmx,BASE
from wardrobe_patterns import normalize,sheet_path
from restore_body import section_radius
from study import matrices

SCALE=.852
def stage_xy(x,y):return (x-267)/SCALE,950+(y-765)/SCALE
def page_to_full(i,x,y):
    if i==23:return (267+(x-400)*.143,237+(y-373)*.143)
    if i==25:return (266+(x-400)*.18,280+(y-170)*.18)
    raise ValueError(i)

def spline(x,xk,yk):
    return PchipInterpolator(xk,yk)(np.clip(x,xk[0],xk[-1]))

def torso_chart(i,t,u):
    if i==23:
        # Upper edge traverses all six visible tips and the medial notch on 193.
        x=(1-t)*(403+309*np.sin((u-.5)*np.pi))+t*(420+269*np.sin((u-.5)*np.pi))
        xp=[94,108,126,140,151,167,187,207,228,255,277,292,317,350,388,399,419,447,478,506,539,552,574,607,632,646,659,674,687,698,712]
        yp=[397,321,306,309,269,278,259,253,258,274,286,284,299,328,364,374,349,317,291,277,274,275,258,240,238,244,259,253,250,304,302]
        upper=spline(x,xp,yp)
        lower=spline(x,[94,151,209,270,334,399,461,514,563,611,636,683,712],[645,646,677,706,744,682,643,616,602,600,608,583,578])+17
    else:
        x=403+224*np.sin((u-.5)*np.pi)*(1-.13*np.sin(np.pi*t))
        xp=[178,192,205,242,292,332,360,375,400,438,476,515,551,579,600,621,630]
        yp=[135,128,127,134,145,157,169,162,142,118,96,85,82,91,96,83,100]
        upper=spline(x,xp,yp)
        lower=spline(x,[178,194,220,250,279,293,325,370,426,470,502,543,589,629],[357,387,417,443,461,459,439,407,363,324,325,348,372,365])
    return np.stack((x,upper*(1-t)+lower*t),-1)

def register_front(m,groups,components,refs,runtime):
    levels,angles,rr=section_radius(m.vertices,[g.tolist() for g in groups[:19]])
    rr=gaussian_filter(rr,(1.3,1.1),mode=('nearest','wrap'))
    radius=RegularGridInterpolator((levels,angles),rr,bounds_error=False,fill_value=None)
    def shell_r(y,angle):
        return radius(np.stack((np.clip(y,levels[0],levels[-1]),(angle+np.pi)%(2*np.pi)-np.pi),-1))
    def grid(r,c):return np.meshgrid(np.linspace(0,1,r),np.linspace(0,1,c),indexing='ij')
    def patch(ids,pts,normal):
        for i,p,n in zip(ids.ravel(),pts.reshape(-1,3).tolist(),normal.reshape(-1,3).tolist()):
            m.vertices[i].co=p;m.vertices[i].normal=n
    from wardrobe_depth import FrontDepth,smooth_min
    body_depth=FrontDepth(np.asarray([v.co for v in m.vertices]),np.concatenate(groups[:19]));chest_depth=None
    fitted={}
    for i,shape in [(23,(45,93)),(25,(42,85))]:
        t,u=grid(*shape);xy=torso_chart(i,t,u);xf,yf=page_to_full(i,xy[:,:,0],xy[:,:,1])
        sx,sy=stage_xy(xf,yf);xx=sx*UNIT;yy=(950-sy)*UNIT
        # Invert actual front sections to preserve the reference's horizontal coordinates on a volumetric shell.
        low=np.full_like(xx,-np.pi/2);high=-low.copy();ease=.083 if i==23 else .29
        for _ in range(17):
            a=(low+high)/2;r=shell_r(yy,a)+ease;px=r*np.sin(a)
            low=np.where(px<xx,a,low);high=np.where(px>=xx,a,high)
        a=(low+high)/2
        # An elliptic cross-section with softly separated bust apexes. Match the required front
        # depth to the original body's radial samples without propagating local scan facets.
        v=(np.sin((u-.5)*np.pi));cos=np.cos((u-.5)*np.pi)
        center_y=yy[:,yy.shape[1]//2]
        central=shell_r(center_y,np.zeros_like(center_y))
        if i==23:
            support=np.maximum(central,shell_r(center_y,np.zeros_like(center_y)+.54)*np.cos(.54))
            profile=(.28+support+.115)[:,None]*(.93+.12*np.exp(-((np.abs(v)-.46)/.26)**2))
        else:profile=(central+.36)[:,None]
        zz=.28-profile*cos**.90
        zz=smooth_min(zz,body_depth.read(xx,yy)-(.094 if i==23 else .19))
        if chest_depth is not None:zz=smooth_min(zz,chest_depth.read(xx,yy)-.135)
        a=np.arcsin(np.clip(v,-1.,1.))
        pp=np.stack((xx,yy,zz),2)
        nn=normalize(np.cross(np.gradient(pp,axis=0),np.gradient(pp,axis=1)))
        outward=np.stack((np.sin(a),a*0,-np.cos(a)),2)
        nn=np.where(((nn*outward).sum(2)<0)[:,:,None],-nn,nn)
        ids=np.unique(groups[i]).reshape(shape);patch(ids,pp,nn)
        for idx,tex in zip(ids.ravel(),(xy/800).reshape(-1,2)):m.vertices[idx].uv=tex.tolist()
        fitted[i]=(pp,nn)
        if i==23:chest_depth=FrontDepth(np.asarray([v.co for v in m.vertices]),groups[23])
        back_ids=np.unique(groups[i+1]).reshape(shape)
        back=np.array([m.vertices[idx].co for idx in back_ids.ravel()]).reshape(*shape,3)
        bn=np.array([m.vertices[idx].normal for idx in back_ids.ravel()]).reshape(*shape,3)
        # Each row is one continuous return around the back, joined to both front cut edges.
        phase=np.pi*u;w=(1+np.cos(phase))*.5
        xxback=pp[:,-1:,0]*w+pp[:,0:1,0]*(1-w)
        sideheight=pp[:,-1:,1]*w+pp[:,0:1,1]*(1-w)
        middle=np.sin(phase)**.9;by=sideheight*(1-middle)+back[:,:,1]*middle
        basez=pp[:,-1:,2]*w+pp[:,0:1,2]*(1-w)
        backz=basez*(1-middle)+(.28+shell_r(by,0*by+np.pi)+(.08 if i==23 else .17))*middle
        back=np.stack((xxback,by,backz),2)
        bn=normalize(np.cross(np.gradient(back,axis=0),np.gradient(back,axis=1)))
        outward=np.stack((np.cos(phase),phase*0,np.sin(phase)),2)
        bn=np.where(((bn*outward).sum(2)<0)[:,:,None],-bn,bn)
        patch(back_ids,back,bn)
    from wardrobe_fit import tube
    for slot,i,k,row,rad in [(20,23,0,0,.008),(20,24,1,0,.008),(22,25,0,-1,.016),(22,26,1,-1,.016)]:
        lineids=np.unique(groups[i]).reshape((45,93) if i<25 else (42,85))[row]
        line=np.array([m.vertices[j].co for j in lineids]);lab=components(groups[slot])
        ind=np.unique(groups[slot][lab==k]).reshape(len(line),-1)
        tube(m,ind,line,rad)
    return fitted

def front_skirt_rails():
    l=[(239,303),(235,331),(230,357),(232,384),(241,415),(251,451),(259,489),(265,523),(271,556),(275,580),(282,610),(296,632),(321,647),(345,657)]
    r=[(267,303),(280,329),(295,355),(300,386),(301,418),(301,454),(300,488),(303,520),(308,549),(315,574),(323,601),(332,626),(339,645),(346,657)]
    return l,r

def front_skirt_chart(t,u):
    l,r=front_skirt_rails()
    return curve(l,t)*(1-u[...,None])+curve(r,t)*u[...,None]

def dress_silhouette(m,groups,components,refs,runtime):
    posed,inv,row=matrices(m);rest=np.array([v.co for v in m.vertices])
    A=np.linalg.inv(inv);tags={}
    def ids(i,k):
        if i not in tags:tags[i]=components(groups[i])
        return np.unique(groups[i][tags[i]==k])
    def grid(r,c):return np.meshgrid(np.linspace(0,1,r),np.linspace(0,1,c),indexing='ij')
    def setpose(ix,p,normal):
        vv=ix.ravel();co=rest[vv]+np.einsum('nij,nj->ni',inv[row[vv]],native(p.reshape(-1,3))-native(posed[vv]))
        n=normalize(np.einsum('nji,nj->ni',A[row[vv]],normal.reshape(-1,3)*[1,-1,1]))
        for i,x,y in zip(vv,co.tolist(),n.tolist()):m.vertices[i].co=x;m.vertices[i].normal=y
    def rails(i,k,r,c,left,right,z,sign,frontage=True):
        t,u=grid(r,c);a=curve(left,t);b=curve(right,t);xy=a*(1-u[...,None])+b*u[...,None]
        if sign<0:xy[:,:,0]=534-xy[:,:,0]
        xx,yy=stage_xy(xy[:,:,0],xy[:,:,1]);p=np.stack((xx,yy,z(t,u)),2)
        norm=normalize(np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)))
        want=np.stack((np.full_like(t,-.16*sign),t*0,np.full_like(t,-1 if frontage else 1)),2)
        norm=np.where(((norm*want).sum(2)<0)[:,:,None],-norm,norm)
        ix=ids(i,k).reshape(r,c);setpose(ix,p,norm)
        return xy,p,ix
    original=Image.open(sheet_path(refs,200)).convert('RGB')
    image=np.array(original.resize((1066,1600),Image.LANCZOS))
    def atlas(slot,ix,xy,name,role):
        # Local chart with margin extrapolation excludes paper and anatomical pixels at the cut edge.
        rr,cc=ix.shape;coord=cv2.resize(xy.astype('f'),(440,1120),interpolation=cv2.INTER_CUBIC)
        dest=cv2.remap(image,(coord[:,:,0]*2).astype('f'),(coord[:,:,1]*2).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        if role=='red' and slot==29:
            # Use the higher resolution skirt below the crossed sash wherever 191 exposes the same fabric.
            ax=((coord[:,:,0]-266)/.18+400).astype('f');ay=((coord[:,:,1]-280)/.18+170).astype('f')
            detail=np.array(Image.open(sheet_path(refs,191)).convert('RGB').resize((800,800),Image.LANCZOS))
            sample=cv2.remap(detail,ax,ay,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
            r0,g0,b0=sample.astype(float).transpose(2,0,1)
            accept=(ay>475)&(ax>240)&(ax<610)&(r0>1.55*g0)&(r0>b0*1.18)
            blend=(accept*np.clip((800-ay)/40,0,1)*np.clip((ay-475)/35,0,1))[:,:,None]
            dest=np.uint8(dest*(1-blend)+sample*blend)
        r,g,b=dest.astype(float).transpose(2,0,1)
        if role=='red':
            ok=((r>1.48*g)&(r>b*1.13))|((g>48)&(b<g*.87)&(r>g*1.26))
        elif role=='train':
            ok=((r>1.35*g)&(r>b*.91))|((b>r*1.04)&(b>g*1.13))
        else:ok=(np.max(dest,axis=2)<245)&(np.max(dest,axis=2)-np.min(dest,axis=2)>6)
        if slot==29:
            # Pale ivory and rose embroidery within the cut boundary belongs to the red textile.
            ucoord=np.linspace(0,1,dest.shape[1])[None,:]
            ok|=(ucoord>.045)&(ucoord<.955)&(coord[:,:,1]>389)&(coord[:,:,1]<649)
        if ok.sum()>10:
            near=distance_transform_edt(~ok,return_distances=False,return_indices=True);repaired=dest[tuple(near)]
            dest=np.where(ok[:,:,None],dest,repaired)
        path=runtime/'textures'/(name+'.jpg');Image.fromarray(np.uint8(np.clip(dest.astype('f')*.94+6,0,255))).save(path,quality=94,subsampling=0)
        tx=pmx.Texture();tx.path=str(path);m.textures.append(tx);j=len(m.textures)-1
        t,u=grid(rr,cc)
        for v,uv in zip(ix.ravel(),np.stack((u,t),2).reshape(-1,2)):m.vertices[v].uv=uv.tolist()
        return j
    texture_slots={}
    from wardrobe_depth import FrontDepth
    front_belt=FrontDepth(np.asarray([v.co for v in m.vertices]),groups[25])
    def under_belt(ix,pts):
        native_p=native(pts)
        x,y,z=native_p.transpose(2,0,1);d=front_belt.outside(x,y)
        w=np.clip(1-d/.09,0,1);w=w*w*(3-2*w)
        pts=pts.copy();pts[:,:,2]+=w*np.maximum(0,front_belt.read(x,y)+.075-z)/UNIT
        n=normalize(np.cross(np.gradient(pts,axis=0),np.gradient(pts,axis=1)))
        n=np.where((n[:,:,2]>0)[:,:,None],-n,n)
        setpose(ix,pts,n)
    def on_plate(pts):
        a=np.array(pts);x,y=page_to_full(25,a[:,0],a[:,1]);return list(zip(x,y))
    def store(i,k,ix,xy,slug,role):texture_slots[i,k]=atlas(i,ix,xy,slug,role)
    l,r=front_skirt_rails()
    xy,p,ix=rails(29,0,70,39,l,r,lambda t,u:-45-12*np.sin(t*np.pi)-5*np.sin(5*u+3*t)+18*t*t,1)
    store(29,0,ix,xy,'200-front-skirt','red')
    # Preserve a moving, volumetric open side seam and a curled trailing hem on each side.
    for k,sign in enumerate((1,-1)):
        l=[(229,319),(215,353),(203,391),(202,436),(200,481),(198,527),(188,566),(173,600),(153,626),(129,648),(117,662)]
        r=[(241,332),(237,366),(231,404),(226,445),(223,484),(220,525),(210,562),(202,596),(192,626),(178,654),(137,679)]
        xy,p,ix=rails(30,k,65,41,l,r,lambda t,u:-20+100*u**1.7+26*t**1.6+6*np.sin(3*np.pi*u+2*t),sign)
        store(30,k,ix,xy,'200-flank-'+str(k),'red')
        rr,uu=grid(9,41);edge=p[-1];reverse=edge[None]+rr[:,:,None]*np.stack((sign*(3+2*np.sin(np.pi*uu)),4+4*np.sin(np.pi*uu),8+4*np.sin(np.pi*uu)),2)
        setpose(ids(22,k+2).reshape(9,41),reverse,np.broadcast_to([0,.4,-1],reverse.shape))
        l=[(225,351),(216,414),(207,480),(194,548),(170,614),(138,668),(111,692),(88,712),(62,716),(34,723),(7,737)]
        r=[(235,354),(230,417),(223,486),(215,556),(200,620),(186,679),(165,716),(145,747),(108,753),(55,750),(7,737)]
        depth=lambda t,u:24+265*t**2+22*np.sin(np.pi*u)*np.sin(np.pi*t)+7*np.sin(t*6+u*5)
        xy,p,ix=rails(33+k,0,77,28,l,r,depth,sign)
        store(33+k,0,ix,xy,'200-fire-train-'+str(k),'train')
        for i,cidx,rw,cl,dy,dz in [(27,2+k,65,41,2,5),(31,1+2*k,65,41,4,10)]:
            # Turn the lining back along the real train; keep the tip above the floor in the fitting pose.
            lt=[(x,y+dy) for x,y in l];rt=[(x,y+dy) for x,y in r]
            xy,p,ix=rails(i,cidx,rw,cl,lt,rt,lambda t,u:depth(t,u)+dz,sign)
        # The silk underturn shows at the tip of the outer train and returns behind the red satin.
        lining_l=[(x+4,y+1) for x,y in l];lining_r=[(x+5,y+2) for x,y in r]
        rails(73-k,0,79,30,lining_l,lining_r,lambda t,u:depth(t,u)+13,sign)
        if k==0:
            l=on_plate([(247,430),(237,467),(217,511),(187,556),(146,602),(122,649),(95,699),(69,753),(48,795)])
            r=on_plate([(279,447),(275,494),(269,544),(264,592),(256,623),(222,651),(191,680),(153,733),(134,798)])
            l+= [(194,433),(183,477),(169,508),(144,537),(115,557),(84,577),(55,601),(33,641)]
            r+= [(213,437),(205,479),(187,517),(166,547),(138,570),(101,587),(61,613),(33,641)]
        else:
            l=on_plate([(461,278),(478,316),(485,363),(497,414),(511,464),(530,521),(548,577),(567,629),(590,698),(619,764),(638,800)])
            r=on_plate([(522,295),(551,342),(590,389),(624,434),(656,484),(683,532),(709,585),(734,638),(758,696),(782,751),(798,795)])
            l+= [(319,432),(330,466),(351,502),(380,536),(411,563),(441,592),(466,625),(475,650)]
            r+= [(353,432),(368,467),(384,497),(410,525),(431,548),(450,575),(471,617),(475,650)]
        xy,p,ix=rails(68+2*k,0,54,35,l,r,lambda t,u:-80+28*t+6*u+3*np.sin(4*t+2*u),1)
        under_belt(ix,p)
        new_slot=68+2*k
        # Pearl organza has a pale body at grazing angles and transmits the red skirt near the waist.
        t0,u0=grid(54,35)
        for v,uv in zip(ix.ravel(),np.stack((u0,t0),2).reshape(-1,2)):m.vertices[v].uv=uv.tolist()
        detail=np.array(Image.open(sheet_path(refs,191)).convert('RGB').resize((800,800),Image.LANCZOS))
        tt,uu=np.meshgrid(np.linspace(0,1,1024),np.linspace(0,1,400),indexing='ij')
        left=curve([(480,314),(486,362),(498,429),(516,500),(541,582),(572,670),(607,754),(638,799)],tt[:,0])
        right=curve([(486,312),(518,365),(552,424),(597,500),(634,570),(678,660),(725,743),(750,799)],tt[:,0])
        coordinates=left[:,None]*(1-uu[:,:,None])+right[:,None]*uu[:,:,None]
        fabric=cv2.remap(detail,coordinates[:,:,0].astype('f'),coordinates[:,:,1].astype('f'),cv2.INTER_CUBIC).astype(float)
        lum=fabric@[.299,.587,.114];slope=(lum-lum.mean(axis=1)[:,None])*.42
        clr=np.clip(np.array([221,201,210])+slope[:,:,None]+7*np.sin(tt*9+uu*3)[:,:,None],0,255)
        coords=cv2.resize(xy.astype('f'),(400,1024),interpolation=cv2.INTER_CUBIC)
        ax=((coords[:,:,0]-266)/.18+400).astype('f');ay=((coords[:,:,1]-280)/.18+170).astype('f')
        detail=cv2.remap(detail,ax,ay,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(float)
        R,G,B=detail.transpose(2,0,1)
        # Separate the pale weave from the dark underdress in the drawing.
        a=.74;unlit=np.clip((detail-(1-a)*np.array([101.,45.,53.]))/a,0,255)
        allow=((ax>20)&(ax<788)&(ay>280)&(ay<791)&(R-G<70)&(B>G*.89)&(G>88))[:,:,None]
        mix=allow*np.clip((785-ay)/60,0,1)[:,:,None]
        clr=clr*(1-mix)+unlit*mix
        dst=runtime/'textures'/('191-pearl-hip-'+str(k)+'.png');Image.fromarray(clr.astype('uint8')).save(dst)
        tx=pmx.Texture();tx.path=str(dst);m.textures.append(tx);texture_slots[new_slot,0]=len(m.textures)-1
        l2=[(134,549),(108,553),(84,570),(58,589),(46,611),(43,638),(62,668)]
        r2=[(167,555),(146,575),(122,590),(98,603),(74,618),(62,642),(62,668)]
        xy,p,ix=rails(69+2*k,0,54,35,l2,r2,lambda t,u:-24+27*t+5*np.sin(5*t+2*u),sign)
        # Loose, folded traverses cross the main hip veil, as distinct layers visible on 191.
        if k==0:
            l3=on_plate([(245,434),(237,456),(217,478),(188,502),(157,523),(121,538),(93,545),(78,552),(74,559)])
            r3=on_plate([(277,450),(257,482),(229,520),(203,553),(172,579),(136,603),(101,623),(72,632),(59,622)])
        else:
            l3=on_plate([(496,303),(514,340),(548,381),(588,414),(628,439),(665,465),(687,486),(694,501)])
            r3=on_plate([(517,310),(540,352),(574,391),(613,422),(650,447),(680,470),(697,490),(701,507)])
        xy,q,ix=rails(31,2*k,65,41,l3,r3,lambda t,u:-83+18*t+3*np.sin(3*t+2*u),1);under_belt(ix,q)
        texcoord=cv2.resize(xy.astype('f'),(126,768),interpolation=cv2.INTER_CUBIC)
        ax=((texcoord[:,:,0]-266)/.18+400).astype('f');ay=((texcoord[:,:,1]-280)/.18+170).astype('f')
        im=np.array(Image.open(sheet_path(refs,191)).convert('RGB').resize((800,800),Image.LANCZOS))
        rgb=cv2.remap(im,ax,ay,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(float)
        raw=np.clip((rgb-.27*np.array([111,54,62]))/.73,0,255)
        path=runtime/'textures'/('191-hip-fold-'+str(k)+'.png');Image.fromarray(raw.astype('uint8')).save(path)
        tex=pmx.Texture();tex.path=str(path);m.textures.append(tex);texture_slots[31,2*k]=len(m.textures)-1
        tv,uv=grid(65,41)
        for vi,co in zip(ix.ravel(),np.stack([uv,tv],2).reshape(-1,2)):m.vertices[vi].uv=co.tolist()
        from wardrobe_fit import tube
        vv=ix[:,0];tube(m,ids(19,2+k).reshape(65,8),np.array([m.vertices[j].co for j in vv]),.010)
    # Reattach the hem piping to the recut front panel and to both front stoles.
    for slot,k,rows,cols,col,thread,tid,sides in [(29,0,70,39,0,20,4,8),(29,0,70,39,-1,20,5,8),
        (68,0,54,35,0,19,68,7),(69,0,54,35,0,19,69,7),(70,0,54,35,0,19,70,7),(71,0,54,35,0,19,71,7)]:
        vv=ids(slot,k).reshape(rows,cols)[:,col];line=np.array([m.vertices[i].co for i in vv])
        from wardrobe_fit import tube
        tube(m,ids(thread,tid).reshape(rows,sides),line,.008)
    return texture_slots
