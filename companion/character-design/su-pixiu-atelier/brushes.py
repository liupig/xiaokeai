"""Sculpt the ten separate brushes from their traced contours on plate 187."""
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import Delaunay, cKDTree
from model import curve, native, pmx, unit
from fox import joint_chain

# Each outline runs from the common root, over every individual flame tongue,
# down its trailing edge and back to the root. Left and right differ in the art.
BRUSHES=[
([(335,452),(191,331),(172,242),(185,197),(214,176),(227,143),(263,142),(255,183),(247,222),(256,253),(308,304),(325,361),(346,442)],[(335,452),(285,377),(230,308),(213,253),(216,212),(240,175),(232,146)],295),
([(340,452),(394,306),(416,229),(466,188),(495,168),(516,139),(541,139),(544,217),(509,246),(505,305),(490,345),(443,396),(352,456)],[(342,452),(406,365),(451,295),(464,246),(496,207),(520,172),(520,146)],286),
([(341,451),(254,460),(187,450),(142,429),(114,400),(101,372),(114,350),(102,315),(85,296),(62,277),(56,245),(74,240),(86,262),(92,229),(102,215),(126,221),(118,244),(143,247),(164,262),(194,303),(218,351),(274,390),(325,415)],[(335,451),(262,416),(202,386),(160,340),(142,303),(117,276),(80,270),(68,253)],365),
([(342,451),(403,375),(460,331),(502,279),(545,260),(564,244),(576,218),(604,216),(608,245),(601,269),(628,288),(649,288),(656,312),(629,330),(600,327),(573,348),(557,394),(529,419),(486,437),(403,451)],[(342,451),(429,400),(489,357),(526,310),(557,285),(584,276),(617,303),(644,300)],353),
([(339,452),(259,464),(211,499),(170,538),(129,562),(89,579),(71,571),(102,551),(69,546),(43,521),(30,476),(21,443),(29,416),(40,414),(46,387),(61,371),(72,353),(88,357),(89,377),(82,405),(96,422),(106,435),(133,453),(178,450),(219,437),(276,426)],[(336,451),(241,466),(177,488),(124,504),(86,485),(64,455),(60,418),(71,389),(79,367)],413),
([(341,451),(431,417),(484,423),(539,424),(563,436),(582,417),(586,389),(594,377),(587,351),(604,338),(623,347),(615,368),(638,388),(651,417),(635,465),(616,496),(586,521),(559,530),(510,524),(474,508),(410,474)],[(343,451),(449,461),(515,473),(563,476),(594,451),(614,415),(610,386),(600,359)],401),
([(339,452),(261,528),(209,590),(177,650),(146,677),(111,689),(77,680),(45,666),(24,649),(17,618),(11,596),(0,573),(0,548),(21,546),(38,535),(48,552),(44,575),(67,594),(93,600),(128,578),(165,549),(196,516),(256,472)],[(337,453),(271,502),(217,552),(167,600),(110,629),(68,624),(41,605),(29,575),(5,563)],386),
([(339,452),(435,488),(497,533),(550,563),(575,568),(603,556),(621,526),(620,499),(637,497),(652,517),(652,554),(659,568),(646,604),(615,630),(580,651),(546,654),(510,643),(472,613),(424,554),(371,495)],[(342,453),(417,508),(478,559),(531,598),(577,605),(610,588),(631,561),(634,535),(630,511)],382),
([(339,452),(296,566),(234,690),(191,757),(179,782),(196,795),(210,805),(187,811),(158,799),(130,774),(120,748),(125,720),(111,737),(117,693),(144,659),(185,638),(233,580),(278,504)],[(335,454),(277,552),(225,633),(176,690),(154,734),(157,766),(173,789),(199,800)],257),
([(342,452),(433,537),(492,612),(531,653),(578,672),(614,697),(624,722),(635,744),(638,768),(650,802),(632,803),(621,788),(623,814),(599,835),(571,844),(564,832),(587,815),(591,789),(570,770),(546,759),(508,744),(468,699),(430,635),(377,550)],[(344,453),(413,551),(465,630),(516,688),(564,714),(590,750),(608,791),(601,816),(578,832)],268)
]

def brush(st,index,outline,spine,reach,plate,large,grain):
    side=('右','左')[index%2];tier=index//2+1
    poly=np.array(outline,np.int32)
    x,y=np.maximum(poly.min(0)-3,0);x1,y1=np.minimum(poly.max(0)+4,[683,1024])
    crop=plate[y:y1,x:x1].astype(np.float32)
    h,w=crop.shape[:2];yy,xx=np.mgrid[y:y1,x:x1]
    local=poly-[x,y]
    mask=np.zeros((h,w),np.uint8);cv2.fillPoly(mask,[local.astype('int32')],1)
    sp=curve(spine,np.linspace(0,1,256))
    dist,ind=cKDTree(sp).query(np.stack((xx,yy),2))
    along=ind/255.
    r,g,b=crop.transpose(2,0,1)
    # Keep the editable proximal volume beneath fabric while allowing the distal
    # white negative spaces to cut actual forks into the solid.
    white=(r>221)&(g>218)&(b>218)&((np.maximum(r,b)-g)<17)
    mask[(np.abs(xx-340)>73)&white]=0
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((2,2),np.uint8))
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    contour=max(contours,key=cv2.contourArea)
    mask.fill(0);cv2.drawContours(mask,[contour],-1,1,-1)
    d=distance_transform_edt(mask);d=gaussian_filter(d,.9)
    contour=contour[:,0,:]
    fence=contour[::2]
    gy,gx=np.mgrid[2:h:4,2:w:4]
    fill=np.stack((gx,gy),2)[d[gy,gx]>2.4]
    xy=np.unique(np.concatenate((fence,fill)),axis=0)
    tri=Delaunay(xy).simplices
    tri_points=xy[tri]
    inside=np.ones(len(tri),bool)
    for a,b,c in ((1/3,1/3,1/3),(.49,.49,.02),(.02,.49,.49),(.49,.02,.49)):
        sample=(tri_points[:,0]*a+tri_points[:,1]*b+tri_points[:,2]*c).round().astype(int)
        inside &= mask[sample[:,1],sample[:,0]]>0
    tri=tri[inside];xxv,yyv=xy.T
    # Smooth longitudinal stationing across the full width, including side wisps.
    f=gaussian_filter(along,6)[yyv,xxv]
    depth_profile=np.array([
        [34,48,113,196,269,288,246],[34,57,103,141,185,204,163],
        [34,57,133,225,324,365,337],[34,46,96,155,207,235,197],
        [34,65,150,250,369,421,389],[34,57,131,205,276,305,267],
        [34,55,150,229,326,384,345],[34,52,100,177,259,290,241],
        [34,47,98,162,231,258,215],[34,53,110,195,268,319,288]])[index]
    z=curve(depth_profile,f)
    X=xxv+x-340
    sgn=-1 if index%2==0 else 1
    X=X+sgn*32*np.clip(1-abs(X)/95,0,1)**1.8
    dep=d[yyv,xxv]; rad=np.interp(f,[0,.2,.48,.71,.9,1],[8,31,46,39,18,5])
    thickness=np.sqrt(np.maximum(0,dep*(2*rad-np.minimum(dep,rad))))*.83
    boundary=d[yyv,xxv]<2.1;thickness[boundary]=.3
    coords=np.vstack([np.column_stack((X,yyv+y,z+sg*thickness)) for sg in (-1,1)])
    uv=np.tile(np.column_stack(((xxv+.5)/w,(yyv+.5)/h)),(2,1))
    chart=curve(spine,np.linspace(0,1,6))
    knots=np.column_stack((chart[:,0]-340+sgn*32*np.clip(1-abs(chart[:,0]-340)/95,0,1)**1.8,chart[:,1],curve(depth_profile,np.linspace(0,1,6))))
    from loft import loft
    loft(coords,knots,index,mask,x,y,f)
    native_co=native(coords);npts=len(xy)
    # PMX windings face away from the vertex normals.
    area=np.cross(xy[tri[:,1]]-xy[tri[:,0]],xy[tri[:,2]]-xy[tri[:,0]])
    tri[area>0]=tri[area>0,::-1]
    faces=[tri,tri[:,::-1]+npts]
    edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    _,idx,count=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    ea,eb=edges[idx[count==1]].T
    faces.extend([np.stack((eb,ea,ea+npts),1),np.stack((eb,ea+npts,eb+npts),1)])
    faces=np.concatenate(faces)
    norm=np.zeros_like(coords);ab=native_co[faces]
    fn=np.cross(ab[:,2]-ab[:,0],ab[:,1]-ab[:,0])
    for k in range(3):np.add.at(norm,faces[:,k],fn)
    norm=unit(norm)
    names=[]
    for j in range(5):names.append(st.bone(f'尾{side}{tier}·{j+1}',names[-1] if names else '下半身',knots[j],knots[j+1]))
    joint_chain(st,names,knots,.022)
    # Only visible coat and foxfire pixels contribute pigment. Where the full
    # figure occludes a root, weave an undercoat in the same local colour range.
    r,g,b=crop.transpose(2,0,1)
    mag=(b>g+12)&(b>r-35)
    neutral=(b>=r-6)&(b>=g+2)&(g>75)&(r<226)
    far=abs(xx-340)>np.interp(yy,[146,260,310,390,451,525,600,720,790,840],[64,82,90,120,153,157,145,164,145,140])
    good=(mask>0)&(mag|neutral)&far&~white
    if good.any():
        near=distance_transform_edt(~good,return_distances=False,return_indices=True)
        extended=crop[tuple(near)]
        softened=cv2.GaussianBlur(extended,(0,0),6.0)
        extended=np.where((~good)[:,:,None],softened,extended)
    else:extended=crop
    fallback=np.broadcast_to(np.array([178.,170.,184.]),crop.shape).copy()
    fallback+=grain[y:y1,x:x1,None]
    blend=np.clip(along/.44,0,1)*np.clip(1-distance_transform_edt(~good)/38,0,1)
    color=extended*blend[:,:,None]+fallback*(1-blend[:,:,None])
    filename=f'brush-{index+1:02d}.png'
    # Restore high-frequency pigment at the native resolution of the plate.
    scale=large.shape[0]/1024
    X0,Y0,X1,Y1=[int(round(v*scale)) for v in (x,y,x1,y1)]
    hi=large[Y0:Y1,X0:X1].astype('f')
    target=(hi.shape[1],hi.shape[0])
    albedo=cv2.resize(color.astype('f'),target,interpolation=cv2.INTER_CUBIC)
    detail=hi-cv2.GaussianBlur(hi,(0,0),1.45)
    paint=cv2.resize((blend*good).astype('f'),target)[:,:,None]
    Image.fromarray(np.uint8(np.clip(albedo+detail*paint,0,255))).save(st.tex/filename)
    mat=st.material(f'霜绒 · {side}{tier}尾与焰尖',filename,gloss=.025)
    base=len(st.model.vertices)
    weights=[st.chain(names,v) for v in f]
    for co,no,tc,wt in zip(native_co.tolist(),norm.tolist(),uv.tolist(),weights*2):
        vert=pmx.Vertex();vert.co,vert.normal,vert.uv,vert.weight,vert.edge_scale=co,no,tc,wt,0.
        st.model.vertices.append(vert)
    st.faces[mat].append(faces+base)
    # Lift tapered guard hairs tangentially from the root-to-tip flow. Their
    # roots share pigment and weights with the underlying coat in every view.
    rng=np.random.default_rng(291+index)
    tangents=unit(np.gradient(sp,axis=0));kd=cKDTree(xy)
    contour_ids=kd.query(contour)[1]
    visible=contour_ids[(f[contour_ids]>.20)&(f[contour_ids]<.91)]
    body_ids=np.where((f>.27)&(f<.85)&(dep>7))[0]
    for k in range(123):
        edge=k<69
        i=int(rng.choice(visible if edge else body_ids));j=i+(0 if k%2 else npts)
        normal=norm[j]*[1,-1,1]
        if np.linalg.norm(normal)<.5:continue
        tangent=tangents[min(255,round(255*f[i]))]
        zt=curve(depth_profile,min(1,f[i]+.015))-curve(depth_profile,max(0,f[i]-.015))
        direction=unit(np.r_[tangent,zt/12])
        ribbon=unit(np.cross(normal,direction))
        if np.linalg.norm(ribbon)<.4:continue
        length=rng.uniform(6,14) if edge else rng.uniform(8,21)
        radius=rng.uniform(1.0,2.5) if edge else rng.uniform(1.7,3.8)
        tt=np.linspace(0,1,6);uu=np.linspace(-1,1,4)
        p=coords[j]+tt[:,None]*direction*length+normal[None,:]*(-1.4+(3.2 if edge else 2.2)*tt**1.8)[:,None]
        mesh=p[:,None,:]+ribbon[None,None,:]*((1-tt[:,None])**.70*radius*uu[None,:])[:,:,None]
        chartuv=np.broadcast_to(uv[j],(*mesh.shape[:2],2)).copy()
        chartuv[:,:,0]+=(mesh[:,:,0]-coords[j,0])*.42/w;chartuv[:,:,1]+=(mesh[:,:,1]-coords[j,1])*.42/h
        st.grid(mat,mesh,chartuv,[weights[i]]*(6*4),normal)


def brushes(st):
    plate=np.array(st.ref(187,(683,1024)))
    large=np.array(Image.open(st.refs[187]).convert('RGB'))
    rng=np.random.default_rng(187);grain=cv2.GaussianBlur(rng.normal(0,8,plate.shape[:2]),(0,0),.7)
    for i,(outline,spine,reach) in enumerate(BRUSHES):brush(st,i,outline,spine,reach,plate,large,grain)
