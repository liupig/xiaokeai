"""Smooth sculpted brushes with elliptical sections fitted in two view planes."""
import numpy as np,cv2
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from model import native,unit,pmx,curve,param
from brushes import BRUSHES
from hull import plate_mask,SIDE,S,C,coat
from fox import joint_chain
from PIL import Image

SIDE_SPINES=[
 [(415,435),(359,398),(310,347),(284,288),(277,231),(278,183),(271,148),(252,114),(228,96),(211,78)],
 [(416,434),(368,401),(335,363),(317,323),(317,282),(332,242),(354,207),(359,176),(350,153),(357,133)],
 [(416,434),(354,407),(295,387),(244,349),(214,306),(205,260),(202,222),(184,194),(158,178),(130,184),(102,202)],
 [(416,435),(367,413),(320,386),(289,352),(279,309),(281,276),(271,243),(254,216),(230,196)],
 [(418,434),(353,437),(295,454),(229,454),(176,435),(134,399),(114,355),(101,311),(77,288),(50,294),(27,315),(23,352)],
 [(415,436),(352,456),(299,478),(248,491),(201,486),(160,464),(130,429),(121,391),(111,356),(86,328)],
 [(418,439),(364,475),(313,525),(268,569),(218,601),(168,617),(121,608),(85,582),(69,550),(52,526),(23,515)],
 [(419,438),(363,461),(306,479),(252,494),(197,494),(153,475),(108,457),(70,458),(41,477),(25,512),(34,550)],
 [(414,440),(367,496),(324,563),(286,615),(247,657),(212,693),(194,726),(195,757),(217,782),(250,793)],
 [(415,439),(381,498),(345,568),(308,631),(275,680),(247,726),(237,754),(245,780),(270,785)]]

def outline_width(mask,path,direction,t):
    rs=np.arange(1,68,dtype=float)[None,:]
    rounded=[]
    for sgn in (-1,1):
        q=np.rint(path[:,None,:]+sgn*direction[:,None,:]*rs[:,:,None]).astype(int)
        inside=mask[np.clip(q[:,:,1],0,1023),np.clip(q[:,:,0],0,682)]>0
        vals=np.where(np.all(inside,axis=1),67,np.argmax(~inside,axis=1)+1)
        rounded.append(gaussian_filter1d(vals.astype(float),3.))
    # Return the continuous pile even across a thin separate curl in the mask.
    avg=np.mean(rounded,axis=0);manual=curve([5,13,25,39,46,43,34,22,10,3,.20],t)
    weight=np.clip((avg-3)/12,0,1)*np.clip(t/.26,0,1)*np.clip((1-t)/.06,0,1)
    return np.clip(avg*weight+manual*(1-weight),.23,58),.31*(rounded[1]-rounded[0])*weight

def build(st,i,art,small):
    ctrl,spine,_=BRUSHES[i];side=SIDE[i]
    yy,xx=np.mgrid[:1024,:683]
    A=plate_mask(small[0],ctrl,abs(xx-340)>68);B=plate_mask(small[1],side,xx<332)
    nt,nu=106,54;t=np.linspace(0,1,nt);phi=2*np.pi*np.linspace(0,1,nu+1)
    f=curve(spine,t);s=curve(SIDE_SPINES[i],t)
    nf=unit(np.gradient(f,axis=0)[:,::-1]*[-1,1])
    ns=unit(np.gradient(s,axis=0)[:,::-1]*[-1,1])
    rf,of=outline_width(A,f,nf,t);rs,os=outline_width(B,s,ns,t)
    f+=of[:,None]*nf;s+=os[:,None]*ns
    # The proximal tail leaves the belt laterally before it fills with undercoat.
    side_sign=(-1,1)[i%2]
    x=f[:,0]-340+side_sign*24*np.exp(-(t/.17)**2)
    z=((467-s[:,0])/1.074+x*C)/S
    root=np.clip(t/.31,0,1);root=root*root*(3-2*root)
    z=39*(1-root)+z*root
    p=np.column_stack((x,f[:,1],z))
    tangent=unit(np.gradient(p,axis=0))
    front=unit(np.column_stack((-np.gradient(p[:,1]),np.gradient(p[:,0]),np.zeros(nt))))
    other=unit(np.cross(tangent,front))
    proj=p[:,0]*C-p[:,2]*S
    vn=unit(np.column_stack((-np.gradient(p[:,1]),np.gradient(proj))))
    reference_side=np.column_stack((C*vn[:,0],vn[:,1],-S*vn[:,0]))
    a=np.sum(front*reference_side,1);b=np.sum(other*reference_side,1)
    rs=rs/1.074
    k=np.clip(a*(rs-rf)*b/(b*b+.14),-.6*rf,.6*rf)
    l=np.sqrt(np.maximum((.42*rs)**2,rs**2-(rf*a+k*b)**2))/np.maximum(.46,abs(b))
    l=np.clip(l,.38*rf,1.65*np.maximum(rf,rs))
    l=gaussian_filter1d(l,2.0);k=gaussian_filter1d(k,2)
    t0,u=param(nt,nu+1)
    hollow=1+.025*np.sin(5*phi[None,:]+10*t0)+.016*np.sin(9*phi[None,:]-6*t0)
    dx=rf[:,None]*np.cos(phi)*hollow;dz=(k[:,None]*np.cos(phi)+l[:,None]*np.sin(phi))*hollow
    mesh=p[:,None,:]+dx[:,:,None]*front[:,None,:]+dz[:,:,None]*other[:,None,:]
    # A tiny closure at each end avoids a flat cap visible in the foxfire.
    mesh[0]=p[0]+(mesh[0]-p[0])*.23;mesh[-1]=p[-1]+(mesh[-1]-p[-1])*.12
    co=native(mesh).reshape(-1,3);grid=np.arange(nt*(nu+1)).reshape(nt,nu+1)
    ia,ib,ic,id=[q.flatten() for q in (grid[:-1,:-1],grid[:-1,1:],grid[1:,1:],grid[1:,:-1])]
    tri=np.concatenate((np.stack((ia,ib,ic),1),np.stack((ia,ic,id),1)))
    g=co[tri];fn=np.cross(g[:,2]-g[:,0],g[:,1]-g[:,0])
    outward=(mesh-p[:,None,:]).reshape(-1,3)*[1,-1,1]
    if np.sum(fn*outward[tri[:,0]])<0:tri=tri[:,::-1].copy();fn=-fn
    norm=np.zeros_like(co)
    for q in range(3):np.add.at(norm,tri[:,q],fn)
    norm=norm.reshape(mesh.shape);norm[:,0]=norm[:,-1]=norm[:,0]+norm[:,-1];norm=unit(norm.reshape(-1,3))
    uv=np.stack((u,t0),2).reshape(-1,2);pflat=mesh.reshape(-1,3)
    sy=np.repeat(s[:,1],nu+1)+(pflat[:,1]-np.repeat(p[:,1],nu+1))*1.074
    tag=('右','左')[i%2];lv=i//2+1;mat=coat(st,i,uv,tri,pflat,norm,sy,art,f'霜绒 · {tag}{lv}尾与焰尖')
    knots=curve(p,np.linspace(0,1,6));names=[]
    for j in range(5):names.append(st.bone(f'尾{tag}{lv}·{j+1}',names[-1] if names else '下半身',knots[j],knots[j+1]))
    joint_chain(st,names,knots,.022)
    base=len(st.model.vertices)
    weight=[st.chain(names,v) for v in t]
    for pt,no,tc,wt in zip(co.tolist(),norm.tolist(),uv.tolist(),[w for w in weight for _ in range(nu+1)]):
        vv=pmx.Vertex();vv.co,vv.normal,vv.uv,vv.weight,vv.edge_scale=pt,no,tc,wt,0.;st.model.vertices.append(vv)
    st.faces[mat].append(tri+base)
    rng=np.random.default_rng(197+i)
    normal=norm.reshape(mesh.shape)*[1,-1,1]
    for j in range(165):
        it=int(rng.uniform(.24,.93)*nt);iu=rng.integers(0,nu)
        tg=tangent[it];n=normal[it,iu];edge=unit(np.cross(tg,n))
        v=np.linspace(0,1,6);w=np.linspace(-1,1,4)
        line=mesh[it,iu]+v[:,None]*tg*rng.uniform(8,19)+(-.6+v**1.7*rng.uniform(3,6))[:,None]*n
        shape=line[:,None,:]+edge*rng.uniform(1,2.8)*(1-v[:,None,None])**.7*w[None,:,None]
        tc=np.zeros((6,4,2));tc[:,:,0]=iu/nu+.010*w;tc[:,:,1]=it/(nt-1)+.032*v[:,None]
        st.grid(mat,shape,tc,[weight[it]]*24,n)
    # Follow the same arclength on both halves of the flame. Limiting the
    # extra depth to the local distal radius prevents a sideways flying sheet.
    from foxfire import add
    add(st,i,art[0],A,curve(spine,np.linspace(0,1,201)),pflat,t0.ravel(),names,p,rf,l)

def brushes(st):
    ns=[187,186,185];arts=[np.array(Image.open(st.refs[n]).convert('RGB')) for n in ns]
    small=[np.asarray(st.ref(n,(683,1024))) for n in ns]
    for i in range(10):build(st,i,arts,small)
