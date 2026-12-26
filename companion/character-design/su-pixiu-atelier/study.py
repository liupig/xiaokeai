"""Pose the same skinned geometry for the three distinct standing studies."""
from pathlib import Path
import numpy as np,json,struct
from scipy.spatial.transform import Rotation
from model import pixels,native,pmx
from fitting import DressedPose

# Centre lines of the large visible rear tufts, traced on 185.
REAR=[
 [(337,450),(378,392),(426,321),(458,259),(463,179),(465,143),(482,119)],
 [(343,450),(302,396),(258,331),(225,272),(216,210),(239,165),(214,131)],
 [(339,452),(407,411),(486,365),(538,300),(561,253),(591,231),(622,216)],
 [(342,452),(270,412),(195,367),(151,301),(124,266),(84,256),(45,277)],
 [(340,451),(421,466),(496,471),(559,467),(603,440),(628,404),(656,395),(672,412)],
 [(341,451),(264,462),(192,477),(124,478),(78,456),(48,410),(19,402),(2,411)],
 [(343,452),(425,507),(490,551),(550,599),(585,607),(611,581),(622,554),(624,539)],
 [(339,451),(271,513),(202,555),(146,582),(105,618),(94,655),(113,696),(148,704)],
 [(342,452),(419,511),(491,559),(545,592),(576,607),(603,581),(617,555),(622,545)],
 [(340,452),(269,514),(202,558),(142,591),(104,624),(96,664),(116,696),(143,703)]]

def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def matrices(model):
    st=type('Rig',(),{})();st.model=model
    pose=DressedPose(st);mats=np.array([pose.skin(i) for i in range(len(model.bones))])
    rest=np.array([v.co for v in model.vertices])
    wcache={};row=[]
    for v in model.vertices:
        w=v.weight;k=(w.type,tuple(w.bones),tuple(w.weights))
        found=wcache.get(k)
        if found is None:
            if w.type==0:m=mats[w.bones[0]]
            else:
                ww=(w.weights[0],1-w.weights[0]) if len(w.bones)==2 else w.weights
                m=sum(a*mats[b] for a,b in zip(ww,w.bones) if a)
            found=len(wcache);wcache[k]=found,m
        row.append(found[0] if isinstance(found,tuple) else found)
    ms=np.array([i[1] for i in wcache.values()])
    which=np.array(row);T=ms[which]
    posed=np.einsum('nij,nj->ni',T[:,:3,:3],rest)+T[:,:3,3]
    return pixels(posed),np.linalg.inv(ms[:,:3,:3]),which

def material_ids(m):
    out={};f=np.array(m.faces);off=0
    for mat in m.materials:
        n=mat.vertex_count//3;out[mat.name]=np.unique(f[off:off+n]);off+=n
    return out

def morph(m,name,local,group=4):
    q=pmx.VertexMorph(name,name,group)
    for j in np.flatnonzero(np.linalg.norm(local,axis=1)>.00042):
        a=pmx.VertexMorphOffset();a.index=int(j);a.offset=local[j].tolist();q.offsets.append(a)
    m.morphs.append(q);m.display[1].data.append((1,len(m.morphs)-1))

def author(m):
    from scipy.interpolate import PchipInterpolator
    P,inv,wrow=matrices(m);groups=material_ids(m)
    lookup={b.name:j for j,b in enumerate(m.bones)}
    rear=P.copy();side=P.copy()
    for i,trace in enumerate(REAR):
        tag=('右','左')[i%2];lv=i//2+1
        boneids=[lookup[f'尾{tag}{lv}·{k}'] for k in range(1,6)]
        bs=[m.bones[j] for j in boneids]
        z0=np.array([pixels(b.location) for b in bs]);end=pixels(np.array(bs[-1].location)+bs[-1].displayConnection)
        knots=np.vstack((z0,end))
        old=knots.copy()
        raw=np.asarray(trace,float)
        xy=np.column_stack(((340-raw[:,0])/1.036,950+(raw[:,1]-950)/1.036))
        # Keep each original joint's relative arc-length station as it curls.
        param=np.r_[0,np.cumsum(np.linalg.norm(np.diff(old,axis=0),axis=1))];param/=param[-1]
        u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];u/=u[-1]
        # Align the projected centre lines, including the curled distal tuft,
        # while preserving transverse area and the original depth of each brush.
        ids=np.unique(np.concatenate([ids for n,ids in groups.items() if n.startswith(('霜绒','狐火')) and (f'{tag}{lv}尾' in n or f'尾{tag}{lv}' in n)]))
        row={b:j for j,b in enumerate(boneids)}
        times=[]
        for vid in ids:
            wt=m.vertices[vid].weight
            ww=[1.] if wt.type==0 else [wt.weights[0],1-wt.weights[0]]
            times.append(sum(row[b]*w for b,w in zip(wt.bones,ww))/4.)
        t=np.array(times)
        ss=np.linspace(0,1,28);axis=[]
        for a in ss:
            find=np.flatnonzero(abs(t-a)<.023)
            if not len(find):find=np.argsort(abs(t-a))[:18]
            axis.append(np.median(P[ids[find]],axis=0))
        axis=np.array(axis)
        from scipy.ndimage import gaussian_filter1d
        axis=gaussian_filter1d(axis,1.1,axis=0,mode='nearest')
        oldf=PchipInterpolator(ss,axis,axis=0)
        dest=PchipInterpolator(u,xy,axis=0)
        # Match the projected arclength of each material station to the study.
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(axis[:,:2],axis=0),axis=1))];arc/=arc[-1]
        tt=np.interp(t,ss,arc);cent=oldf(t);goal=dest(tt)
        fac=smooth(t/.22)
        shift=goal-cent[:,:2]
        shift*=fac[:,None]
        if lv<=3:shift*=.86
        if lv==5:shift*=.97
        tangent=oldf.derivative()(t)[:,:2];toward=dest.derivative()(tt)
        angle1=np.arctan2(tangent[:,1],tangent[:,0]);angle2=np.arctan2(toward[:,1],toward[:,0])
        rad=np.clip(np.arctan2(np.sin(angle2-angle1),np.cos(angle2-angle1)),-.47,.47)*fac
        lateral=P[ids,:2]-cent[:,:2]
        after=np.column_stack((np.cos(rad)*lateral[:,0]-np.sin(rad)*lateral[:,1],
                               np.sin(rad)*lateral[:,0]+np.cos(rad)*lateral[:,1]))
        if lv==5:after*=1-.17*fac[:,None]
        rear[ids,:2]=cent[:,:2]+shift+after
        if lv==5:rear[ids,2]-=52*fac
        # The oblique study has its own tail gesture. Rotate each cross-section
        # with its centreline so both the fur volume and the curl survive.
        from sweep import SIDE_SPINES,C,S
        from model import curve,unit
        traced=curve(SIDE_SPINES[i],ss)
        horizontal=(traced[:,0]-467)/1.074
        vertical=950+(traced[:,1]-963)/1.074
        dh=horizontal-(axis[:,0]*C-axis[:,2]*S)
        posed=axis+smooth(ss/.22)[:,None]*np.column_stack((dh*C,vertical-axis[:,1],-dh*S))
        target=PchipInterpolator(ss,posed,axis=0)
        forward=unit(oldf.derivative()(t));aim=unit(target.derivative()(t))
        turn=np.cross(forward,aim);angle=np.arctan2(np.linalg.norm(turn,axis=1),np.sum(forward*aim,axis=1))
        rot=Rotation.from_rotvec(unit(turn)*np.minimum(angle,1.55)[:,None])
        side[ids]=target(t)+rot.apply(P[ids]-cent)
    # The rear study has a narrow stance and the hands hang further out.
    leg=np.unique(np.concatenate([ids for n,ids in groups.items() if '腿与足背' in n or n in ('Down_Skin','Down_Nail','月白 · 珠面','香槟金 · 鎏线')]))
    mask=(P[leg,1]>490)&(P[leg,0]>0)&(P[leg,0]<122)
    ids=leg[mask];rear[ids,0]-=62*smooth((P[ids,1]-504)/396)
    arms=np.unique(np.concatenate([ids for n,ids in groups.items() if any(k in n for k in ('袖','腕','肩绡','香槟金','月白 · 珠面','Up_Skin','Up_Nail','透纱'))]))
    x,y,z=P[arms].T
    w=smooth((abs(x)-64)/28)*smooth((y-327)/160)*(1-smooth((y-700)/87))
    rear[arms,0]+=np.sign(x)*15*w
    # In the oblique portrait the head turns away from the near shoulder,
    # and the far foot advances independently of the rear train.
    heads=np.unique(np.concatenate([ids for n,ids in groups.items() if n.startswith(('Face','Eye','QingyiScalp','月银','玄尖','朱砂 · 耳坠','香槟金','Up_Skin'))]))
    x,y,z=P[heads].T;w=(1-smooth((y-236)/48))*(1-smooth((abs(x)-65)/15));ang=np.deg2rad(22)*w
    side[heads,0]=x*np.cos(ang)-(z-10)*np.sin(ang)
    side[heads,2]=10+x*np.sin(ang)+(z-10)*np.cos(ang)
    ids=leg[(P[leg,0]>0)&(P[leg,1]>499)&(P[leg,0]<122)]
    side[ids,2]-=36*smooth((P[ids,1]-498)/407)
    from drape_studies import cloth
    cloth(P,rear,side,groups)
    for name,dest in [('RearStudy',rear),('ProfileStudy',side)]:
        delta=(dest-P)*np.array([.02825,-.02825,.02825])
        morph(m,name,np.einsum('nij,nj->ni',inv[wrow],delta))
    return len(m.morphs)

def motion(filename,name,pose=None,disable_ik=False):
    # Standard VMD with one repeating static pose and a single morph weight.
    from model import BASE
    if pose is None:pose=json.loads((BASE/'preview-pose.json').read_text('utf8'))
    def sj(text,size):return text.encode('shift_jis',errors='replace')[:size].ljust(size,b'\0')
    records=[]
    for bone,(d,q,scale) in pose.items():
        if max(abs(a) for a in d)<1e-6 and sum(abs(q[i]) for i in range(3))<1e-6:continue
        for fr in (0,150):
            records.append(sj(bone,15)+struct.pack('<I7f',fr,d[0],d[1],-d[2],-q[0],-q[1],q[2],q[3])+bytes([20,20,107,107]*16))
    with filename.open('wb') as f:
        f.write(sj('Vocaloid Motion Data 0002',30)+sj('Su Pixiu',20)+struct.pack('<I',len(records)))
        for b in records:f.write(b)
        f.write(struct.pack('<I',2 if name else 0))
        if name:
            for frame in (0,150):f.write(sj(name,15)+struct.pack('<If',frame,1.))
        f.write(struct.pack('<4I',0,0,0,int(disable_ik)))
        if disable_ik:
            names=[s+n for s in ('右','左') for n in ('足ＩＫ','つま先ＩＫ')]
            f.write(struct.pack('<IBI',0,1,len(names)))
            for key in names:f.write(sj(key,20)+b'\0')
