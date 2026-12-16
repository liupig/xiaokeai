"""Reconstruction of individual fox brushes from two calibrated silhouettes."""
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter,gaussian_filter1d
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from model import native,unit,pmx,curve
from brushes import BRUSHES
from fox import joint_chain
from numba import njit

# The visible boundary in the side design; each polygon continues beneath
# the next brush to the sacrum. Trace both the hook and its returning edge.
SIDE=[
 [(407,443),(371,401),(325,371),(280,340),(248,311),(239,280),(229,235),(234,199),(242,166),(244,138),(237,117),(224,104),(206,99),(194,99),(212,91),(206,78),(210,72),(213,88),(226,90),(253,96),(272,107),(292,128),(307,153),(321,184),(320,219),(313,253),(317,297),(334,330),(370,369),(406,399),(426,426)],
 [(413,443),(364,390),(326,351),(298,316),(294,282),(303,247),(324,218),(340,188),(345,165),(340,143),(347,132),(366,127),(355,138),(353,153),(362,172),(374,190),(377,211),(372,230),(350,267),(339,289),(336,315),(347,346),(380,386),(406,405),(427,427)],
 [(418,441),(360,412),(313,405),(261,395),(215,375),(190,348),(174,316),(163,274),(168,238),(166,216),(155,201),(135,194),(115,198),(102,210),(93,206),(110,189),(125,184),(110,180),(101,164),(112,177),(131,179),(149,163),(176,160),(201,168),(226,185),(244,214),(254,246),(256,289),(270,323),(291,342),(334,364),(381,395),(423,421)],
 [(420,444),(358,428),(313,411),(278,392),(255,356),(244,325),(248,299),(257,268),(258,241),(246,212),(228,196),(214,193),(227,185),(250,189),(280,205),(308,240),(315,270),(312,303),(322,340),(351,366),(393,397),(425,422)],
 [(418,441),(357,468),(304,489),(259,501),(198,490),(148,468),(110,440),(87,406),(76,367),(80,337),(65,317),(47,315),(32,326),(24,345),(29,359),(15,350),(12,327),(16,306),(30,285),(62,269),(96,261),(122,264),(150,279),(171,310),(193,350),(222,380),(257,395),(298,402),(349,402),(404,410)],
 [(422,440),(367,469),(311,491),(258,515),(203,526),(168,518),(136,499),(115,473),(99,441),(94,410),(103,380),(104,358),(95,341),(73,326),(98,330),(127,344),(146,372),(166,400),(191,416),(224,426),(273,427),(323,420),(374,413),(418,416)],
 [(416,442),(363,488),(327,537),(291,576),(249,617),(213,640),(174,654),(137,655),(105,646),(83,631),(62,605),(51,580),(48,557),(42,536),(30,520),(15,517),(31,510),(52,517),(71,536),(83,553),(89,535),(83,506),(104,529),(113,555),(140,568),(168,566),(199,552),(232,522),(266,495),(310,468),(366,430),(417,424)],
 [(420,439),(367,475),(330,496),(279,514),(231,538),(182,549),(139,540),(109,520),(88,503),(68,493),(47,495),(31,511),(26,536),(39,551),(24,553),(12,542),(6,518),(8,492),(22,460),(39,438),(62,427),(88,423),(118,429),(153,446),(191,455),(227,452),(268,437),(328,418),(394,413)],
 [(413,444),(381,501),(350,563),(314,614),(283,646),(255,668),(236,702),(223,740),(225,763),(239,781),(264,786),(249,800),(217,795),(193,778),(174,756),(164,729),(161,701),(165,677),(179,655),(209,630),(246,595),(282,550),(313,505),(354,461),(397,426)],
 [(419,445),(404,504),(374,578),(348,630),(317,673),(291,710),(268,743),(258,763),(262,777),(277,783),(263,789),(243,785),(219,769),(212,745),(215,721),(223,694),(245,660),(266,615),(284,567),(319,511),(357,463),(397,429)]]
S=np.sin(np.deg2rad(56));C=np.cos(np.deg2rad(56))

def plate_mask(art,poly,cut):
    a=np.zeros(art.shape[:2],np.uint8);cv2.fillPoly(a,[np.array(poly,np.int32)],1)
    rgb=art.astype('f');white=(rgb.min(2)>218)&(rgb.max(2)-rgb.min(2)<21)
    a[(cut)&white]=0
    a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    cs,_=cv2.findContours(a,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    a.fill(0);cv2.drawContours(a,[max(cs,key=cv2.contourArea)],-1,1,-1)
    return a

def distance(mask):
    return cv2.distanceTransform(mask,cv2.DIST_L2,5)-cv2.distanceTransform(1-mask,cv2.DIST_L2,5)

def sections(mask,at):
    rows=np.arange(len(mask));valid=mask.any(1)
    lo=mask.argmax(1);hi=mask.shape[1]-1-mask[:,::-1].argmax(1)
    avg=lambda q:np.interp(at,rows,gaussian_filter1d(np.interp(rows,rows[valid],q[valid]),2.2))
    a,b=avg(lo),avg(hi)
    return a,b

@njit
def raster(out,uv,tri,values):
    h,w=out.shape[:2]
    for face in tri:
        a,b,c=face
        x0,y0=uv[a,0]*(w-1),uv[a,1]*(h-1)
        x1,y1=uv[b,0]*(w-1),uv[b,1]*(h-1)
        x2,y2=uv[c,0]*(w-1),uv[c,1]*(h-1)
        det=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(det)<1e-9 or max(x0,x1,x2)-min(x0,x1,x2)>w*.53:continue
        for y in range(max(0,int(min(y0,y1,y2))),min(h,int(max(y0,y1,y2))+2)):
            for x in range(max(0,int(min(x0,x1,x2))),min(w,int(max(x0,x1,x2))+2)):
                u=((y1-y2)*(x-x2)+(x2-x1)*(y-y2))/det
                v=((y2-y0)*(x-x2)+(x0-x2)*(y-y2))/det
                if u<-.001 or v<-.001 or u+v>1.001:continue
                out[y,x]=u*values[a]+v*values[b]+(1-u-v)*values[c]

def texread(art,xx,yy):
    h,w=art.shape[:2]
    return cv2.remap(art,(xx*w/683).astype('f'),(yy*h/1024).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')

def coat(st,i,uv,faces,p,n,sy,arts,mt):
    H,W=1024,1024;buf=np.zeros((H,W,8),np.float32)
    data=np.column_stack((p,n,sy,np.ones(len(p)))).astype('f')
    raster(buf,uv,faces,data)
    invalid=buf[:,:,-1]<.4
    if invalid.any():buf=buf[tuple(distance_transform_edt(invalid,return_distances=False,return_indices=True))]
    x,y,z=buf[:,:,0],buf[:,:,1],buf[:,:,2];ny=buf[:,:,4];nz=buf[:,:,5]
    side_x=467+1.074*(x*C-z*S)
    front=texread(arts[0],340+x,y);side=texread(arts[1],side_x,buf[:,:,6])
    tt,uu=np.mgrid[:H,:W]/np.array([H-1,W-1])[:,None,None]
    sample=np.array(st.ref(189,(680,680)))
    qx=(281+31*np.cos(2*np.pi*uu)+34*np.sin(3*tt)).astype('f')
    qy=(96+41*tt+9*np.cos(2*np.pi*uu)).astype('f')
    strand=cv2.remap(sample,qx,qy,cv2.INTER_CUBIC).astype('f')
    direction=uu+.038*np.sin(7*tt+9*uu+i)
    fibres=4*np.cos(direction*211+2*np.sin(4*tt))+1.8*np.sin(763*direction+5*tt)
    base=np.array([180,170,188])+((strand.mean(2)-173)*.43+fibres)[:,:,None]
    def valid(im):
        r,g,b=im.transpose(2,0,1)
        return np.maximum(np.clip((b-r+17)/17,0,1)*np.clip((b-g+3)/10,0,1),np.clip((b-g-10)/20,0,1)*np.clip((b-.72*r)/21,0,1))*np.clip((240-g)/19,0,1)
    wf=valid(front)*np.clip((abs(x)-np.interp(y,[120,260,355,450,542,692,840],[54,72,82,142,151,139,130]))/14,0,1)
    ws=valid(side)*np.clip((np.interp(buf[:,:,6],[70,238,329,430,508,656,780],[431,409,359,315,320,294,171])-side_x)/20,0,1)
    # The profile illumination occupies the flank, while both long faces retain
    # the silver to violet to rose transition of the frontal brush.
    rear=texread(arts[2],340-1.036*x,950+(y-950)*1.036)
    wr=valid(rear)*np.clip((abs(x)-np.interp(y,[120,280,390,478,550,695,850],[55,75,122,165,145,112,128]))/18,0,1)
    sideward=np.abs(buf[:,:,3]*S+nz*C)
    weight_s=ws*np.clip((sideward-.44)/.44,0,1)**2*.88
    weight_b=wr*np.clip((nz-.08)/.60,0,1)**2*(1-.82*weight_s)
    weight_f=wf*(1-weight_s)*(1-weight_b)
    # Cool coat and rose guard hairs originate in the individual reference
    # patches. Dilate pigment within the same brush for the turned-under edges.
    heats=np.clip((front[:,:,2]-front[:,:,1]-14)/37,0,1)*wf
    weight_f=np.maximum(weight_f,heats*(1-.65*weight_b))
    q=weight_s+weight_b+weight_f
    den=np.maximum(1,q)
    col=(base*np.maximum(0,1-q)[:,:,None]+rear*weight_b[:,:,None]+side*weight_s[:,:,None]+front*weight_f[:,:,None])/den[:,:,None]
    col+=fibres[:,:,None]*.10
    filename=f'brush-{i+1:02d}.png';Image.fromarray(np.uint8(np.clip(col,0,255))).save(st.tex/filename)
    return st.material(mt,filename,gloss=.026)

def reconstruct(st,i,arts,reduced):
    outline,spine,_=BRUSHES[i];side=SIDE[i];sgn=(-1,1)[i%2]
    yy,xx=np.mgrid[:1024,:683]
    A=plate_mask(reduced[0],outline,(abs(xx-340)>67))
    B=plate_mask(reduced[1],side,(xx<330))
    ays,axs=np.where(A);bys,bxs=np.where(B)
    ya,yb=ays.min(),ays.max();sa,sb=bys.min(),bys.max()
    # The neutral front and the side painting use different gesture heights.
    # Align roots and ends, preserving the side design's hooked profile.
    yref=np.array([ya,452,yb],float);yside=np.array([sa,433,sb],float)
    if yb<465:yref=np.array([ya,yb]);yside=np.array([sa,sb])
    if ya>423:yref=np.array([ya,yb]);yside=np.array([sa,sb])
    pitch=2.6
    X=np.arange(axs.min()-344,axs.max()-335,pitch)
    D=np.arange((467-bxs.max())/1.074-5,(467-bxs.min())/1.074+6,pitch)
    Y=np.arange(ya-5,yb+6,pitch)
    ys=np.interp(Y,yref,yside)
    ix=np.clip(np.rint(X+340).astype(int),0,682);ix2=np.clip(np.rint(467-D*1.074).astype(int),0,682)
    iy=np.clip(np.rint(Y).astype(int),0,1023);iy2=np.clip(np.rint(ys).astype(int),0,1023)
    fa=distance(A)[iy[:,None],ix[None,:]]
    fb=distance(B)[iy2[:,None],ix2[None,:]]/1.074
    aa,ab=sections(A,Y);ba,bb=sections(B,ys)
    xmid=(aa+ab)*.5-340;xr=np.maximum(2,(ab-aa)*.5)
    dm=(467-(ba+bb)*.5)/1.074;dr=np.maximum(2,(bb-ba)*.5/1.074)
    u=(X[None,:]-xmid[:,None])/xr[:,None]*sgn
    v=(D[None,:]-dm[:,None])/dr[:,None]
    rho=(.25+.67*np.exp(-((Y-451)/90)**2))[:,None,None]
    sq=(u[:,:,None]**2-2*rho*u[:,:,None]*v[:,None,:]+v[:,None,:]**2)/(1-rho**2)
    ell=(1-np.sqrt(np.maximum(0,sq)))*np.minimum(xr,dr)[:,None,None]
    field=np.minimum(ell,np.minimum(fa[:,:,None]+.4,fb[:,None,:]+.4)).astype('f')
    field=gaussian_filter(field,(.48,.45,.48));field[[0,-1],:,:]=-3
    field[:,[0,-1],:]=-3;field[:,:,[0,-1]]=-3
    pos,tri,gn,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False)
    py=pos[:,0]+Y[0];px=pos[:,1]+X[0];dd=pos[:,2]+D[0];ps=np.interp(py,yref,yside)
    z=(dd+px*C)/S
    # Keep the attachment inside the sash; it emerges towards the flank.
    fac=np.clip((abs(px)-13)/91,0,1);fac=fac*fac*(3-2*fac)
    z=40+(z-40)*fac
    # Sleeve roots sit forward of the spreading coat in the rear design.
    k=np.clip((195-abs(px))/95,0,1);k=k*k*(3-2*k)
    near=np.clip((py-267)/86,0,1)*np.clip((690-py)/120,0,1)
    z-=k*near*.76*np.maximum(0,z-35)
    p=np.column_stack((px,py,z))
    from fast_simplification import simplify
    from scipy.sparse import coo_matrix
    # Dampen voxel-scale ridges before quadric decimation; the implicit
    # silhouettes have already fixed the curled tips and component thickness.
    edges=np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]));edges=np.vstack((edges,edges[:,::-1]))
    adj=coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(len(p),len(p))).tocsr()
    div=np.asarray(adj.sum(axis=1)).flatten()[:,None]
    for factor in (.51,-.37,.49,-.36,.42):p+=factor*((adj@p)/np.maximum(div,1)-p)
    p,tri=simplify(p.astype('float64'),np.ascontiguousarray(tri,dtype='int32'),target_reduction=.69,agg=6)
    px,py,z=p.T;ps=np.interp(py,yref,yside);dd=z*S-px*C
    u=(px-np.interp(py,Y,xmid))/np.interp(py,Y,xr)*sgn
    v=(dd-np.interp(py,Y,dm))/np.interp(py,Y,dr)
    corr=np.interp(py,Y,rho[:,0,0])
    angle=np.arctan2((v-corr*u)/np.sqrt(1-corr*corr),u)
    uv=np.column_stack((.5+angle/(2*np.pi),(py-ya+5)/(yb-ya+10))).clip(0,1)
    co=native(p);fvec=np.cross(co[tri[:,2]]-co[tri[:,0]],co[tri[:,1]]-co[tri[:,0]])
    extreme=np.abs(px-np.interp(py,Y,xmid))>.66*np.interp(py,Y,xr)
    norm=np.zeros_like(co)
    for k in range(3):np.add.at(norm,tri[:,k],fvec)
    if np.sum(norm[extreme,0]*(px-np.interp(py,Y,xmid))[extreme])<0:tri=tri[:,::-1].copy();norm=-norm
    norm=unit(norm)
    directions=norm.copy();tree=cKDTree(p);_,neighbors=tree.query(p,k=23)
    dots=np.einsum('nki,ni->nk',directions[neighbors],directions)
    norm=unit(directions*.65+.35*(directions[neighbors]*np.maximum(dots,0)[:,:,None]**3).sum(1)/np.maximum(1,np.maximum(dots,0).__pow__(3).sum(1))[:,None])
    sp=curve(spine,np.linspace(0,1,201));_,ixf=cKDTree(sp).query(np.column_stack((px+340,py)));along=ixf/200
    knots=curve(spine,np.linspace(0,1,6));zkn=[]
    for xk,yk in knots:
        delta=(px+340-xk)**2+(py-yk)**2;ids=np.argpartition(delta,min(55,len(delta)-1))[:55];zkn.append(np.median(z[ids]))
    knots=np.column_stack((knots[:,0]-340,knots[:,1],zkn))
    tag=('右','左')[i%2];level=i//2+1;names=[]
    for j in range(5):names.append(st.bone(f'尾{tag}{level}·{j+1}',names[-1] if names else '下半身',knots[j],knots[j+1]))
    joint_chain(st,names,knots,.022)
    import xatlas
    atlas=xatlas.Atlas()
    atlas.add_mesh(np.ascontiguousarray(co,dtype='f'),np.ascontiguousarray(tri,dtype='uint32'))
    pack=xatlas.PackOptions();pack.resolution=1024;pack.padding=5
    opt=xatlas.ChartOptions();opt.max_iterations=1
    atlas.generate(opt,pack)
    remap,tri,uv=atlas[0];tri=np.ascontiguousarray(tri,dtype=np.int32)
    co,p,norm,along,ps=[q[remap] for q in (co,p,norm,along,ps)]
    mat=coat(st,i,uv,tri,p,norm,ps,arts,f'霜绒 · {tag}{level}尾与焰尖')
    base=len(st.model.vertices);weights=[st.chain(names,t) for t in along]
    for pt,no,tc,wt in zip(co.tolist(),norm.tolist(),uv.tolist(),weights):
        vert=pmx.Vertex();vert.co,vert.normal,vert.uv,vert.weight,vert.edge_scale=pt,no,tc,wt,0.
        st.model.vertices.append(vert)
    st.faces[mat].append(tri+base)
    from foxfire import add as add_foxfire
    add_foxfire(st,i,arts[0],A,sp,p,along,names)
    rng=np.random.default_rng(189+i)
    keep=np.flatnonzero((along>.28)&(along<.96)&(abs(norm[:,0])>.42))
    for idx in rng.choice(keep,150,replace=False):
        t=along[idx];j=np.clip(int(t*200),1,199)
        vec=sp[j+1]-sp[j-1];tangent=unit(np.r_[vec,0.38*np.linalg.norm(vec)])
        outward=norm[idx]*[1,-1,1];direct=unit(tangent-outward*np.dot(tangent,outward))
        edge=unit(np.cross(direct,outward));s=np.linspace(0,1,5);w=np.linspace(-1,1,3)
        path=p[idx]+s[:,None]*direct*rng.uniform(6,16)+(-1+s**1.3*3)[:,None]*outward
        mesh=path[:,None,:]+edge*rng.uniform(.7,1.7)*(1-s[:,None,None])**.8*w[None,:,None]
        tc=np.broadcast_to(uv[idx],(5,3,2)).copy();tc[:,:,1]+=.011*s[:,None];tc[:,:,0]+=.002*w
        st.grid(mat,mesh,tc,[weights[idx]]*15,outward)

def brushes(st):
    ns=[187,186,185];arts=[np.array(Image.open(st.refs[n]).convert('RGB')) for n in ns]
    reduced=[np.asarray(st.ref(n,(683,1024))) for n in ns]
    for i in range(10):reconstruct(st,i,arts,reduced)
