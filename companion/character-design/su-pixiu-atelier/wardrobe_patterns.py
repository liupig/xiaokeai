"""Fitted pattern geometry, hem thickness and reference-sheet relief models."""
from pathlib import Path
from collections import defaultdict
import json
import numpy as np
import cv2
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.spatial import Delaunay,cKDTree
from model import pmx,bdef

def normalize(x):
    return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))

def sheet_path(refs,number):
    return next(refs.glob(f'*_{number}_*.png'))

def triangulate(mask,step=9):
    """Sample the silhouette, holes and interior; reject triangles bridging a cutout."""
    mask=np.ascontiguousarray(mask,dtype=np.uint8)
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    lines=[c[:,0][::max(1,step//4)] for c in contours if len(c)>=5]
    yy,xx=np.mgrid[1:mask.shape[0]-1:step,1:mask.shape[1]-1:step]
    grid=np.column_stack((xx[mask[yy,xx]>0],yy[mask[yy,xx]>0]))
    pts=np.unique(np.vstack([grid,*lines]),axis=0);tri=Delaunay(pts).simplices
    corners=pts[tri];valid=np.ones(len(tri),bool)
    for bary in [(1/3,1/3,1/3),(.5,.5,0),(0,.5,.5),(.5,0,.5),(.18,.64,.18),(.64,.18,.18),(.18,.18,.64)]:
        a=np.rint(np.einsum('ijk,j->ik',corners,bary)).astype(int)
        valid&=mask[a[:,1],a[:,0]]>0
    tri=tri[valid];ids,inv=np.unique(tri,return_inverse=True)
    return pts[ids].astype(float),inv.reshape(-1,3)

def perimeter(f):
    edge=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    _,inv,count=np.unique(np.sort(edge,axis=1),axis=0,return_inverse=True,return_counts=True)
    return edge[count[inv]==1]

def chart(i,t,u):
    from wardrobe_register import torso_chart,front_skirt_chart
    if i in (23,25):return torso_chart(i,t,u)
    return front_skirt_chart(t,u)*[800/533,1200/800]

class Surface:
    def __init__(self,m,grid,chart_id):
        self.m=m;self.grid=grid
        t,u=np.meshgrid(np.linspace(0,1,grid.shape[0]),np.linspace(0,1,grid.shape[1]),indexing='ij')
        xy=chart(chart_id,t,u);self.chart=xy
        self.to_uv=LinearNDInterpolator(xy.reshape(-1,2),np.stack([t,u],-1).reshape(-1,2))
        self.tree=cKDTree(xy.reshape(-1,2));self.params=np.stack([t,u],-1).reshape(-1,2)
        self.boundary=np.vstack([xy[0],xy[1:,-1],xy[-1,-2::-1],xy[-2:0:-1,0]])
    def weights(self,points):
        uv=self.to_uv(points);bad=~np.isfinite(uv).all(1)
        if bad.any():uv[bad]=self.params[self.tree.query(points[bad])[1]]
        r,c=self.grid.shape;t,u=(uv*np.array([r-1,c-1])).T
        i=np.clip(np.floor(t).astype(int),0,r-2);j=np.clip(np.floor(u).astype(int),0,c-2)
        t=np.clip(t-i,0,1);u=np.clip(u-j,0,1)
        ids=np.stack((self.grid[i,j],self.grid[i,j+1],self.grid[i+1,j],self.grid[i+1,j+1]),1)
        ww=np.stack(((1-t)*(1-u),(1-t)*u,t*(1-u),t*u),1)
        return ids,ww

def curve_mask(anchors,size):
    mask=np.zeros(size,np.uint8)
    cv2.fillPoly(mask,[np.rint(anchors).astype(np.int32)],1)
    return mask

def sew_details(m,groups,base_slots,refs,runtime,register):
    texdir=runtime/'textures';native_p=np.asarray([v.co for v in m.vertices]);native_n=np.asarray([v.normal for v in m.vertices])
    morph_sources={}
    for mo in m.morphs:
        if mo.name in ('RearStudy','ProfileStudy'):
            delta=np.zeros_like(native_p,dtype='f')
            for o in mo.offsets:delta[o.index]=o.offset
            morph_sources[mo.name]=(mo,delta)
    shape={23:(45,93),25:(42,85),29:(70,39)}
    surf={i:Surface(m,np.unique(groups[i]).reshape(sh),i) for i,sh in shape.items()}
    photos={};textures={}
    for number,dims in [(193,(800,800)),(191,(800,800)),(200,(800,1200))]:
        original=Image.open(sheet_path(refs,number)).convert('RGB')
        a=np.asarray(original.resize(dims,Image.LANCZOS));photos[number]=a
        # Retain weave and pigment; soften photographed extremes under the live lights.
        rgb=np.asarray(original.resize((1200,round(1200*dims[1]/dims[0])),Image.LANCZOS)).astype(float)
        if number in (191,193):
            from wardrobe_finish import clean_chart
            rgb=clean_chart(rgb.astype(np.uint8),number).astype(float)
        file=texdir/f'cut-fabric-{number}.jpg';Image.fromarray(np.uint8(np.clip(rgb*.93+10,0,255))).save(file,quality=95,subsampling=0)
        tx=pmx.Texture();tx.path=str(file);textures[number]=len(m.textures);m.textures.append(tx)
    def panel(i,num,name,mask,height,thick,metal=False,part=None):
        s=surf[i];mask=mask*curve_mask(s.boundary,mask.shape)
        xy,tri=triangulate(mask,4 if metal else 7)
        ids,weights=s.weights(xy)
        loc=np.einsum('ij,ijk->ik',weights,native_p[ids]);norm=normalize(np.einsum('ij,ijk->ik',weights,native_n[ids]))
        exp=normalize(np.column_stack((loc[:,0],np.zeros(len(loc)),loc[:,2]-.35)))
        norm=np.where((np.sum(norm*exp,axis=1)<0)[:,None],-norm,norm)
        offset=height+(.003 if metal else .007)*np.sin(xy[:,0]*.024+xy[:,1]*.018)
        relief=norm.copy()
        if i in (23,25):relief=np.broadcast_to([0,0,-1],norm.shape)
        p=loc+relief*offset[:,None];uv=xy/[mask.shape[1]-1,mask.shape[0]-1];count=len(xy)
        face_normal=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
        flip=np.einsum('ij,ij->i',face_normal,norm[tri].mean(1))>0;tri[flip]=tri[flip,::-1]
        edges=perimeter(tri);a,b=edges.T
        fs=np.vstack([tri,tri[:,::-1]+count,np.column_stack((b,a,a+count)),np.column_stack((b,a+count,b+count))])
        binder=[]
        for corners,w in zip(ids,weights):
            acc=defaultdict(float)
            for vi,gain in zip(corners,w):
                bw=m.vertices[vi].weight
                vals=([1.] if len(bw.bones)==1 else [bw.weights[0],1-bw.weights[0]] if len(bw.bones)==2 else bw.weights)
                for bone,wgt in zip(bw.bones,vals):
                    if gain*wgt>.000001:acc[bone]+=wgt*gain
            pairs=sorted(acc.items(),key=lambda x:-x[1])[:4];total=sum(w for _,w in pairs)
            binder.append(bdef([b for b,w in pairs],[w/total for b,w in pairs]))
        first=len(m.vertices)
        for pos,no in [(p,norm),(p-relief*thick,-norm)]:
            for v,n,tc,w in zip(pos.tolist(),no.tolist(),uv.tolist(),binder):
                vert=pmx.Vertex();vert.co=v;vert.normal=n;vert.uv=tc;vert.weight=w;vert.edge_scale=0;m.vertices.append(vert)
        for mo,delta in morph_sources.values():
            d=np.einsum('ij,ijk->ik',weights,delta[ids])
            for j in np.flatnonzero(np.max(abs(d),axis=1)>1e-6):
                for start in (first,first+count):
                    off=pmx.VertexMorphOffset();off.index=int(start+j);off.offset=d[j].tolist();mo.offsets.append(off)
        mat=pmx.Material();mat.name=mat.name_e=name;mat.texture=textures[num];mat.diffuse=[1,1,1,1]
        mat.specular=[.35 if metal else .08]*3;mat.shininess=48;mat.ambient=[.022]*3;mat.edge_color=[0,0,0,0]
        register(mat,fs+first,part or name,None,dict(map='',tint=[.96,.93,.90] if metal else [.94,.90,.89],fill=.11,
                 roughness=.32 if metal else .42,metalness=.70 if metal else .045,sheen=.04 if metal else .39,
                 anisotropy=.5 if metal else .43,coat=.15 if metal else .04,env=.50 if metal else .25,bump=0,specular=.34))
    petals=[
      ('右胸后瓣',[(108,328),(141,267),(168,286),(191,311),(232,363),(274,435),(331,522),(366,614),(355,695),(174,654),(117,572)]),
      ('右胸中瓣',[(140,340),(166,286),(199,257),(230,258),(268,281),(320,331),(368,395),(410,498),(457,593),(371,699),(218,628),(147,506)]),
      ('左胸后瓣',[(366,516),(403,379),(449,326),(513,283),(570,253),(620,233),(641,242),(659,281),(678,363),(679,476),(630,599),(516,645)]),
      ('右胸前瓣',[(105,375),(132,342),(184,330),(241,335),(289,350),(332,379),(376,428),(413,502),(452,597),(402,692),(311,700),(226,657),(165,607),(123,527)]),
      ('左胸中瓣',[(277,696),(320,561),(370,451),(421,366),(472,317),(530,285),(586,269),(627,256),(684,251),(667,334),(633,423),(583,524),(487,637),(380,725)]),
      ('左胸前交叠瓣',[(260,728),(296,628),(346,511),(400,426),(456,362),(505,329),(557,314),(609,313),(654,329),(683,362),(708,427),(710,511),(684,572),(639,611),(579,638),(498,661),(396,701),(324,733)])]
    for level,(name,path) in enumerate(petals):
        panel(23,193,name,curve_mask(path,(800,800)),.012+.012*level,.009)
    straps=[
      ('腰封下交襟',[(186,115),(253,136),(333,171),(414,235),(501,291),(615,318),(646,351),(611,378),(552,372),(448,324),(360,277),(262,249),(207,223)]),
      ('腰封上交襟',[(160,327),(212,361),(260,374),(313,359),(373,298),(429,223),(489,157),(546,117),(589,100),(614,84),(610,145),(571,215),(506,270),(443,326),(384,388),(330,440),(283,464),(238,449),(188,408)])]
    brocade=curve_mask([(208,187),(272,194),(341,214),(396,236),(463,215),(539,197),(603,190),(606,247),(547,263),(479,289),(416,313),(373,283),(310,265),(252,264),(211,258)],(800,800))
    panel(25,191,'腰间织锦底带',brocade,.035,.012,False,'腰封盘金绣带')
    for level,(name,path) in enumerate(straps):panel(25,191,name,curve_mask(path,(800,800)),.045+.050*level,.019)
    # Real raised goldwork follows the visible band on both sides of the crossed sash.
    a=photos[191].astype(float);r,g,b=a.transpose(2,0,1)
    roi=curve_mask([(202,186),(275,194),(336,215),(376,238),(422,244),(497,215),(603,183),(611,244),(548,255),(475,287),(409,330),(365,363),(320,391),(232,407),(180,377),(170,337),(228,360),(298,351),(354,314),(399,258),(345,266),(274,267),(208,263)],(800,800))
    gilt=np.uint8((g>49)&(g>r*.46)&(r-b>23)&(g>b*1.11))*roi
    panel(25,191,'腰间盘金纹',gilt,.119,.006,True,'腰封盘金绣带')
    # The frontal skirt in plate 200 specifies placement. Preserve the openings between thread paths.
    a=photos[200].astype(float);r,g,b=a.transpose(2,0,1)
    gilt=np.uint8((r>105)&(g>73)&(g>r*.51)&(b<g*.91)&(r-b>32))
    gilt[:610]=0;gilt[1060:]=0
    panel(29,200,'前裙金羽绣线',gilt,.030,.007,True,'前裙凤羽金绣')

    # A separate narrow woven under-sash is visible between the red skirt and the pale right stole.
    # Its quadrilateral chart follows the bright diagonal band on the 191 waist close-up.
    from wardrobe_register import stage_xy,page_to_full
    from model import curve,native
    t,u=np.meshgrid(np.linspace(0,1,6),np.linspace(0,1,46),indexing='ij')
    top=curve([(362,392),(391,405),(429,425),(474,443),(515,454),(552,460)],u[0])
    hem=curve([(361,409),(388,425),(429,449),(474,470),(519,488),(557,497)],u[0])
    xy=top[None]*(1-t[:,:,None])+hem[None]*t[:,:,None]
    xf,yf=page_to_full(25,xy[:,:,0],xy[:,:,1]);xx,yy=stage_xy(xf,yf)
    z=-60.+8*(2*u-1)**2+.9*np.sin(3*u)
    co=native(np.stack((xx,yy,z),2))
    surface=surf[29];corner,weight=surface.weights((np.stack((xf,yf),2)*[800/533,1200/800]).reshape(-1,2))
    first=len(m.vertices);anchor=corner[np.arange(len(corner)),weight.argmax(1)]
    original=Image.open(sheet_path(refs,191)).convert('RGB').resize((800,800),Image.LANCZOS)
    chart=cv2.resize(xy.astype('f'),(612,96),interpolation=cv2.INTER_CUBIC)
    swatch=cv2.remap(np.array(original),chart[:,:,0],chart[:,:,1],cv2.INTER_CUBIC)
    Image.fromarray(swatch).save(texdir/'191-ivory-waist-piping.png')
    tex=pmx.Texture();tex.path=str(texdir/'191-ivory-waist-piping.png');m.textures.append(tex)
    for point,uv,j in zip(co.reshape(-1,3),np.stack((u,t),2).reshape(-1,2),anchor):
        v=pmx.Vertex();v.co=point.tolist();v.normal=[0,0,-1];v.uv=uv.tolist();v.weight=m.vertices[j].weight;v.edge_scale=0;m.vertices.append(v)
    ids=np.arange(u.size).reshape(u.shape)+first
    tr=np.vstack((np.stack((ids[:-1,:-1],ids[1:,:-1],ids[1:,1:]),2).reshape(-1,3),np.stack((ids[:-1,:-1],ids[1:,1:],ids[:-1,1:]),2).reshape(-1,3)))
    mat=pmx.Material();mat.name=mat.name_e='腰下月白斜绦';mat.diffuse=[1,1,1,1];mat.texture=len(m.textures)-1
    mat.specular=[.12]*3;mat.shininess=40;mat.ambient=[.04]*3;mat.is_double_sided=True;mat.edge_color=[0,0,0,0]
    register(mat,tr,mat.name,None,dict(tint=[1,.97,.97],map='',fill=.14,roughness=.36,metalness=.065,sheen=.35,anisotropy=.42,specular=.36,coat=.04,env=.30,bump=0))

    # The leg openings have facings. Their outer lips bound the visible thigh in plate 200.
    # The left-hand opening reveals plum silk; the opposite side turns the red-and-gold fabric back.
    fullart=np.array(Image.open(sheet_path(refs,200)).convert('RGB').resize((1599,2400),Image.LANCZOS))
    for side,lt,rt in [
      ('右',[(222,382),(223,392),(225,401),(230,412),(236,426),(243,441),(249,457),(255,473),(260,489)],
             [(234,381),(237,392),(240,402),(243,414),(247,429),(250,444),(254,458),(258,475),(261,489)]),
      ('左',[(294,380),(296,394),(297,405),(298,416),(298,427),(298,441),(298,453)],
             [(305,380),(307,393),(311,407),(315,421),(311,430),(304,444),(299,453)])]:
        t,u=np.meshgrid(np.linspace(0,1,52),np.linspace(0,1,13),indexing='ij')
        A=curve(lt,t[:,0]);B=curve(rt,t[:,0]);domain=A[:,None]*(1-u[:,:,None])+B[:,None]*u[:,:,None]
        xf,yf=domain.transpose(2,0,1);xx,yy=stage_xy(xf,yf)
        zz=-56+4*u+2.8*np.sin(t*3+u*2);q=native(np.stack((xx,yy,zz),2))
        ids4,ww=surf[29].weights((domain*[800/533,1200/800]).reshape(-1,2))
        bones=ids4[np.arange(len(ids4)),ww.argmax(1)]
        nm=normalize(np.cross(np.gradient(q,axis=0),np.gradient(q,axis=1)));nm=np.where((nm[:,:,2]>0)[:,:,None],-nm,nm)
        chart=cv2.resize(domain.astype('f'),(174,680),interpolation=cv2.INTER_CUBIC)
        fabric=cv2.remap(fullart,3*chart[:,:,0],3*chart[:,:,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        R,G,B=fabric.astype(float).transpose(2,0,1)
        good=(B>G*1.015)&(B>R*.90) if side=='右' else (R>G*1.30)&(R>B*1.24)
        if good.any():
            from scipy.ndimage import distance_transform_edt
            near=distance_transform_edt(~good,return_distances=False,return_indices=True);fabric=fabric[tuple(near)]
        filename='200-slit-facing-'+('plum' if side=='右' else 'crimson')+'.png'
        Image.fromarray(fabric).save(texdir/filename);tex=pmx.Texture();tex.path=str(texdir/filename);m.textures.append(tex)
        start=len(m.vertices);length=u.size
        for co,no in [(q,nm),(q-nm*.012,-nm)]:
            for x,n,tc,j in zip(co.reshape(-1,3),no.reshape(-1,3),np.stack((u,t),2).reshape(-1,2),bones):
                v=pmx.Vertex();v.co=x.tolist();v.normal=n.tolist();v.uv=tc.tolist();v.weight=m.vertices[j].weight;v.edge_scale=0;m.vertices.append(v)
        v=np.arange(length).reshape(u.shape)
        tri=np.vstack((np.stack((v[:-1,:-1],v[1:,:-1],v[1:,1:]),2).reshape(-1,3),np.stack((v[:-1,:-1],v[1:,1:],v[:-1,1:]),2).reshape(-1,3)))
        edges=perimeter(tri);i,j=edges.T
        faces=np.vstack((tri,tri[:,::-1]+length,np.column_stack((j,i,i+length)),np.column_stack((j,i+length,j+length))))
        mat=pmx.Material();mat.name=mat.name_e=side+'开衩翻里';mat.texture=len(m.textures)-1;mat.diffuse=[1,1,1,1]
        mat.ambient=[.04]*3;mat.specular=[.12]*3;mat.shininess=40;mat.edge_color=[0,0,0,0]
        register(mat,faces+start,side+'开衩侧裙',None,dict(tint=[.98,.96,.99],map='',roughness=.45,metalness=.04,sheen=.28,specular=.32,anisotropy=.42,coat=.03,env=.27,fill=.12,bump=0))

def make_samples(refs,out):
    out.mkdir(exist_ok=True,parents=True)
    items=[('凤月镂空饰',194,(64,77,401,390)),('绡尾金链甲',194,(410,145,630,286)),
           ('绡尾金链乙',194,(436,246,754,385)),('双角系链肩绡',194,(39,425,388,728)),
           ('回纹凤金锦带',194,(400,505,752,665)),('展翼凤纹绣样',188,(172,34,620,784))]
    entries=[]
    for j,(name,number,box) in enumerate(items):
        src=Image.open(sheet_path(refs,number)).convert('RGB').resize((1600,1600),Image.LANCZOS)
        rgb=np.asarray(src.crop(tuple(2*v for v in box)));a=rgb.astype(float);r,g,b=a.transpose(2,0,1)
        mask=np.uint8((a.max(2)-a.min(2)>9)|(a.mean(2)<222))
        # Isolate each drawing's extent where the two chain callouts meet.
        Y,X=np.mgrid[:mask.shape[0],:mask.shape[1]];X=X/2+box[0];Y=Y/2+box[1]
        if j==1:mask[(Y>251)&(X>573)]=0
        if j==2:mask[(Y<279)&(X<586)]=0
        n,lab,stat,_=cv2.connectedComponentsWithStats(mask)
        keep=np.flatnonzero(stat[:,cv2.CC_STAT_AREA]>=18);mask=np.isin(lab,keep[keep!=0]).astype('uint8')
        xy,tri=triangulate(mask,5 if j<5 else 6);h,w=mask.shape;xx,yy=xy.astype(int).T
        dt=cv2.distanceTransform(mask,cv2.DIST_L2,5)[yy,xx];col=a[yy,xx]
        gold=(col[:,0]-col[:,2]>16)&(col[:,1]>col[:,2]*1.04)
        uv=xy/[w-1,h-1];u,v=uv.T
        # Thin veils curl along the bias; metal has a convex chased section.
        z=np.zeros(len(uv))
        if j==0:z=.023*(u-.48)**2+.0024*np.sin(3*np.pi*v)
        if j in (1,2):z=.025*np.sin(2*np.pi*u+.4)*np.sin(np.pi*v)+.012*(v-.5)
        if j==3:z=.031*np.sin(3.8*np.pi*u+1.7*v)*(.25+.75*v)
        if j==4:z=.072*(2*u-1)**2+.007*v
        z-=np.minimum(dt/8,1)*np.where(gold,.0024,.0008)
        size=.44/max(w,h)
        pos=np.column_stack(((xy[:,0]-w/2)*size,z,(h/2-xy[:,1])*size))
        # Delaunay winding in screen coordinates maps to -Y after conversion.
        tri=tri[:,::-1];edge=perimeter(tri);ia,ib=edge.T;nv=len(pos)
        thick=np.where(gold,.0015,.00050);back=pos.copy();back[:,1]+=thick
        fs=np.vstack((tri,tri[:,::-1]+nv,np.column_stack((ib,ia,ia+nv)),np.column_stack((ib,ia+nv,ib+nv))))
        cloth=gold[tri].sum(1)<2
        surface=np.r_[cloth,cloth,~gold[ia],~gold[ia]].astype('int32')
        alpha=np.full((h,w),255,np.uint8)
        if j<4:
            lavender=(a[:,:,2]>a[:,:,0]*.98)&(a[:,:,2]>a[:,:,1]+1)
            alpha[lavender]=np.uint8(np.clip(112+(255-a[lavender].mean(1))*.68,122,214))
        Image.fromarray(np.dstack((rgb,alpha))).save(out/f'sample-{j}.png')
        np.savez_compressed(out/f'sample-{j}.npz',p=np.vstack((pos,back)),f=fs,uv=np.vstack((uv,uv)),mat=surface)
        entries.append({'name':name,'plate':number,'file':f'sample-{j}'})
    (out/'samples.json').write_text(json.dumps(entries,ensure_ascii=False),'utf8')
