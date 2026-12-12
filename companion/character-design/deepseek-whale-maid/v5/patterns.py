"""Cut the outfit on matched front and profile elevations, in reference pixels."""
import sys,json
from pathlib import Path
import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator,LinearNDInterpolator
from scipy.ndimage import distance_transform_edt,map_coordinates
from PIL import Image

here=Path(__file__).resolve().parent
cache=here.parent/'work'/'v5-patterns';cache.mkdir(exist_ok=True)
src=np.asarray(Image.open(sys.argv[1]).convert('RGB'))
pi=np.pi
regions={}
def register(name,front,side,cut=()):
    masks=[]
    for outlines in (front,side):
        m=np.zeros(src.shape[:2],np.uint8)
        for poly in outlines:cv2.fillPoly(m,[np.array(poly,np.int32)],1)
        for x,y,r in cut:cv2.circle(m,(x,y),r,0,-1)
        rr,gg,bb=src.astype('int16').transpose(2,0,1)
        skin=(rr>gg+10)&(rr>bb-1)
        if name in ('sleeve','petticoat','cuff','bodice','frill','shoulder'):m[skin]=0
        if name=='bodice' and outlines is front:
            for x in (405,519):cv2.ellipse(m,(x,203),(12,28),0,0,360,0,-1)
            cv2.fillPoly(m,[np.array([(436,180),(490,180),(496,212),(478,217),(463,203),(452,215),(433,211)],np.int32)],0)
        if name=='skirt':
            yy=np.arange(src.shape[0])[:,None]
            m[~(((bb>rr+16)&(bb>gg+13))|((yy>450)&(rr>gg)&(gg>bb)))]=0
        if name=='petticoat':
            m[(bb<rr+3)|(bb-rr>62)|(rr<91)]=0
            if outlines is side:cv2.fillPoly(m,[np.array([(956,464),(1007,465),(1006,519),(959,514)],np.int32)],0)
        m=cv2.erode(m,np.ones((3,3),np.uint8))
        masks.append(m)
    regions[name]=masks

def reflect(poly):
    return [(924-x,y) for x,y in poly]
sr=[(524,242),(538,249),(565,261),(565,272),(556,284),(560,303),(570,324),(588,343),(605,354),(610,374),(603,384),(588,394),(578,396),(564,387),(554,375),(550,353),(539,335),(529,318),(526,295),(521,282),(515,269),(516,256)]
register('sleeve',[sr,reflect(sr)],[[(952,248),(969,255),(1005,251),(1009,267),(1004,278),(998,288),(996,324),(1004,349),(1005,377),(999,392),(979,389),(965,390),(956,380),(952,371),(957,342),(960,296),(955,284),(947,271)]])
register('bodice',[[(434,185),(488,185),(506,211),(517,228),(523,242),(521,256),(514,269),(504,276),(503,301),(421,301),(419,277),(408,267),(402,252),(404,231),(414,214)]],[[(940,194),(953,205),(945,227),(946,244),(954,267),(950,284),(960,304),(905,307),(905,277),(893,270),(884,259),(884,240),(891,229),(910,219),(924,213)]],cut=[(464,y,5) for y in (201,217,235,260)]+[(x,y,6) for x in (445,480) for y in (280,297)]+[(463,190,16)])
register('skirt',[[(383,352),(389,354),(377,383),(378,408),(386,428),(407,447),(429,456),(462,462),(490,454),(520,444),(538,425),(546,401),(544,374),(548,366),(568,390),(577,429),(609,469),(617,480),(584,489),(534,496),(493,497),(461,499),(422,495),(377,496),(347,486),(311,477),(334,444),(354,412)]],[[(948,328),(955,343),(950,375),(944,390),(934,409),(924,429),(941,448),(959,443),(964,484),(1003,483),(1006,432),(1036,402),(1052,412),(1067,423),(1085,432),(1123,480),(1102,487),(1060,497),(1016,500),(965,499),(915,497),(856,486),(882,449),(906,402)]],cut=[(561,415,23),(941,417,23)])
register('petticoat',[[(301,495),(313,482),(339,489),(374,499),(399,499),(432,501),(462,502),(489,505),(526,501),(559,499),(591,491),(617,484),(630,501),(609,514),(575,520),(543,516),(517,521),(486,526),(463,521),(429,523),(393,520),(363,521),(333,512)]],[[(850,511),(858,489),(889,497),(926,500),(967,505),(1019,503),(1063,500),(1100,493),(1128,485),(1149,506),(1122,516),(1095,520),(1048,524),(1008,518),(965,527),(914,521),(878,522)]])
register('apron',[[(419,323),(504,323),(513,341),(519,368),(523,390),(520,404),(510,421),(490,432),(467,437),(448,435),(428,430),(411,418),(401,404),(399,383),(403,357)]],[[(905,325),(938,326),(928,346),(917,374),(903,401),(892,424),(879,437),(878,424),(886,386),(895,353)]])
register('frill',[[(412,324),(417,329),(406,354),(398,382),(399,407),(410,421),(431,433),(454,439),(477,439),(502,428),(514,416),(523,395),(520,369),(511,341),(509,328),(522,329),(532,350),(539,371),(542,397),(537,416),(525,434),(504,449),(484,455),(459,456),(436,452),(419,448),(400,437),(388,420),(381,406),(378,384),(385,362),(393,342)]],[[(946,328),(951,328),(941,350),(926,378),(912,404),(898,430),(880,450),(865,451),(874,434),(890,411),(907,377),(925,344)]])
register('belt',[[(420,307),(504,307),(505,320),(491,324),(427,322),(419,320)]],[[(904,309),(959,310),(958,322),(908,326)]])
register('whitebow',[[(399,299),(408,299),(420,305),(419,324),(404,340),(399,333)],[(507,304),(524,297),(529,304),(528,333),(523,335),(507,324)]],[[(995,311),(1012,302),(1036,297),(1041,306),(1039,344),(1032,348),(1005,338),(1016,346),(1076,393),(1060,415),(1015,365),(992,337)]])
register('collar',[[(438,168),(451,173),(462,181),(454,189),(439,186)],[(466,179),(486,168),(490,177),(490,186),(474,189)]],[[(950,169),(974,161),(983,173),(968,187),(955,186)]])
register('bow',[[(438,181),(450,181),(463,188),(480,181),(488,183),(489,197),(483,199),(495,211),(478,215),(465,198),(461,197),(453,214),(436,210),(446,198),(438,199)]],[[(934,190),(942,184),(948,192),(947,200),(934,208),(914,220),(923,207)]])
register('cuff',[[(586,394),(604,385),(614,383),(621,400),(640,422),(624,431),(611,436),(600,416)]],[[(964,391),(994,389),(998,407),(1006,432),(989,438),(966,432),(958,429),(964,414)]])
register('shoulder',[[(390,180),(407,187),(414,193),(410,215),(399,227),(390,220),(396,207)],[(521,187),(537,178),(534,201),(535,220),(528,224),(519,213)]],[[(944,196),(956,182),(975,172),(990,171),(1006,185),(1014,206),(1013,229),(1006,240),(999,241),(1006,216),(1002,195),(987,185),(975,184),(960,193),(950,216),(949,228),(943,225)]])
trim=[(520,227),(535,236),(559,246),(568,249),(568,257),(557,260),(537,252),(524,245),(518,239)]
register('sleeve_lace',[trim,reflect(trim)],[[(949,232),(959,240),(980,245),(1005,238),(1010,246),(1004,253),(981,259),(958,252),(948,245)]])
register('accent',[[(546,402),(554,402),(561,407),(574,393),(580,396),(577,407),(571,413),(584,428),(582,438),(566,423),(560,438),(551,437),(557,417),(545,421)]],[[(922,400),(936,405),(944,398),(956,397),(954,415),(944,417),(950,438),(942,440),(937,422),(928,442),(923,435),(930,414),(921,416)]])

fields={}
def getfield(name,view):
    key=(name,view)
    if key not in fields:
        m=regions[name][view];y,x=np.nonzero(m)
        top,bottom,left,right=y.min(),y.max()+1,x.min(),x.max()+1
        part=m[top:bottom,left:right];nearest=distance_transform_edt(part==0,return_distances=False,return_indices=True)
        fields[key]=(src[top:bottom,left:right][tuple(nearest)],left,top)
    return fields[key]
def project(name,view,xx,zz):
    img,x,y=getfield(name,view)
    coords=np.array([zz-y,xx-x])
    return np.stack([map_coordinates(img[:,:,i].astype('f'),coords,order=1,mode='nearest') for i in range(3)],-1)

axis=lambda a: np.linspace(0,1,a)
def grid(h,w):return np.meshgrid(axis(h),axis(w),indexing='ij')
def interp(z,points):return PchipInterpolator(np.array(points)[:,0],np.array(points)[:,1:],axis=0)(z)
def pack(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
parts=[]
def hem_colour(T,u,shape):
    # Follow the actual embroidered line, even around the backs of the pleats.
    from scipy.ndimage import median_filter,gaussian_filter1d
    xs=np.arange(330,600);guess=np.interp(xs,[330,357,385,416,438,460,481,502,527,553,579,599],[472,476,475,488,482,484,488,481,478,475,478,469])
    line=[]
    for col,center in zip(xs,guess):
        ys=np.arange(round(center)-7,round(center)+8);rgb=src[ys,col].astype(float)
        score=rgb[:,0]-rgb[:,2]-.5*abs(ys-center)
        line.append(ys[np.argmax(score)] if score.max()>4 else center)
    line=gaussian_filter1d(median_filter(line,3),.65)
    a=(u-.5)*2*pi;X=np.clip(T[:,:,0],xs[0],xs[-1]);hem=shape(np.ones_like(u),u)[:,:,2]
    d=hem-T[:,:,2];Z=np.interp(X,xs,line)+11.4-d
    painted=np.stack([cv2.remap(src[:,:,j],X.astype('f'),Z.astype('f'),cv2.INTER_LINEAR) for j in range(3)],-1)
    # Continue the trim at its physical repeat length around the side panels.
    # A front elevation alone would stretch one flower across an entire side.
    arc=434+43*((a*22/(2*pi)+.66)%1)
    zz=np.interp(arc,xs,line)+np.minimum(8.5,11.4-d)
    side=np.stack([cv2.remap(src[:,:,j],arc.astype('f'),zz.astype('f'),cv2.INTER_LINEAR) for j in range(3)],-1)
    blend=np.clip((abs(a)-.80)/.39,0,1)[:,:,None]
    return painted*(1-blend)+side*blend,np.clip((39-d)/9,0,1)[:,:,None]
def part(name,kind,shape,binding,precision=(94,145),tex=(430,760),reflect_side=False):
    v,u=grid(*precision);P=shape(v,u)
    v,u=grid(*tex);T=shape(v,u)
    face=project(kind,0,T[:,:,0],T[:,:,2]);side=project(kind,1,T[:,:,1],T[:,:,2])
    # Independent, permanently bound UVs. Blend profiles at the side seam.
    normal=np.cross(np.gradient(T,axis=0),np.gradient(T,axis=1))
    normal/=np.maximum(.00001,np.linalg.norm(normal,axis=-1,keepdims=True))
    sf=abs(normal[:,:,0])**6;ff=abs(normal[:,:,1])**3
    if kind in ('skirt','petticoat','sleeve','bodice','belt'):
        a=(u-.5)*2*pi
        sf=abs(np.sin(a))**8;ff=abs(np.cos(a))**2.3
    if kind in ('frill','apron','accent','bow','sleeve_lace','shoulder','collar','whitebow','cuff'):
        sf*=.32
    k=sf/(sf+ff+.0001)
    if kind=='apron':k*=.52
    color=face*(1-k[:,:,None])+side*k[:,:,None]
    if kind=='skirt':
        tile,band=hem_colour(T,u,shape);color=color*(1-band)+tile*band
    if kind=='accent':
        tail=name.endswith('1')
        edge=abs(2*u-1) if tail else abs(np.sin((u-.5)*2*pi))
        stitch=np.exp(-((edge-(.75 if tail else .79))/(.10 if tail else .095))**2)
        silk=np.array([52,46,92])*(.84+.21*(.5+.5*np.cos(2*pi*u))+.06*np.sin(4*v))[:,:,None]
        color=silk*(1-stitch[:,:,None])+np.array([208,164,103])*stitch[:,:,None]
    if kind=='bodice':
        # Source locks, tie and collar occlude the yoke. Continue the underlying
        # ivory pintucks and the blue side panel into this covered region.
        x=T[:,:,0];z=T[:,:,2]
        row=project(kind,0,np.clip(462+(x-462)*.59,434,491),226+.09*(z-188))
        navy=project(kind,0,np.zeros_like(u)+415,np.zeros_like(u)+252)
        width=np.interp(z,[170,183,195,209,222],[17,25,30,36,44])
        frontpanel=(np.clip((width-abs(x-462)+1)/2,0,1)*np.clip(np.cos((u-.5)*2*pi)*8,0,1))[:,:,None]
        under=row*frontpanel+navy*(1-frontpanel)
        # Only the front bib is hidden in the source. Preserve the continuous
        # navy panel on the profile from the shoulder down to the bust seam.
        a=(u-.5)*2*pi
        amount=(np.clip((226-z)/15,0,1)*np.clip((np.cos(a)-.18)/.57,0,1))[:,:,None]
        color=color*(1-amount)+under*amount
    Image.fromarray(np.uint8(np.clip(color,0,255))).save(cache/(name+'.png'))
    np.savez_compressed(cache/(name+'.npz'),xyz=P.astype('f'))
    parts.append((name,kind,binding))
    return P

def tubular(rows,kind):
    def shape(v,u):
        t=rows[0][0]+v*(rows[-1][0]-rows[0][0]);c,r,near,far=np.moveaxis(interp(t,rows),-1,0)
        a=(u-.5)*2*pi;ca=np.cos(a);sa=np.sin(a)
        if kind=='bodice':
            x=462+r*sa;y=(near+far)/2-(far-near)/2*ca
            bust=np.exp(-((t-243)/25)**2);y-=bust*6*ca.clip(0)**2*np.exp(-((abs(x-462)-30)/17)**2)
            y+=ca.clip(0)**3*.75*np.cos((x-462)*.64)*np.exp(-((t-237)/33)**4)
            return pack(x,y,t)
        # The skirt hangs in broad flutes. Most folds run in depth; the outer
        # layer's hem height has only a few pixels of undulation.
        phase=13*a+.45*np.sin(3*a)+.33*np.sin(t*.018+a*2)
        amplitude=(1.2+(7.5 if kind=='skirt' else 8.8)*v**.85)
        flute=amplitude*(.68*np.cos(phase)+.28*np.cos(phase*2+.33))
        if kind=='petticoat':flute+=2.3*np.cos(a*27+.22)
        x=462+(r+flute)*sa;y=(near+far)/2-((far-near)/2+flute)*ca
        z=t-(14 if kind=='skirt' else 16)*sa**2*v**2+(2.7*np.cos(phase)+1.5*np.sin(3*a)+7.5*sa**6-11*np.maximum(-ca,0)**3)*v**3
        if kind=='skirt':
            y+=7*np.clip(ca,0,1)**6*np.exp(-((t-418)/38)**4)
        return pack(x,y,z)
    return shape

bod=tubular([(171,0,19,946,991),(180,0,35,940,1003),(190,0,54,930,1007),(203,0,59,916,1007),(219,0,59,898,1007),(237,0,63,884,1009),(252,0,61,885,1011),(269,0,53,895,1011),(277,0,47,902,1010),(296,0,44,902,1010),(308,0,46,902,1012),(321,0,48,902,1014)],'bodice')
shirt=part('01_胸衣','bodice',bod,'chest')
sk=tubular([(308,0,43,908,1010),(323,0,47,903,1020),(347,0,58,897,1031),(375,0,79,890,1050),(407,0,102,881,1070),(445,0,125,872,1093),(474,0,143,863,1114),(497,0,149,857,1126)],'skirt')
skirt=part('02_钟形外裙','skirt',sk,'pelvis',(125,221),(580,1050))
def lining(v,u):
    hem=sk(np.ones_like(v),u);a=(u-.5)*2*pi
    s=np.interp(v,[0,.42,.76,1],[.85,.962,1.014,1.047])
    ripple=(2.4*np.cos(27*a+.54*np.sin(5*a))+1.8*np.sin(9*a))*v
    return pack(462+(hem[:,:,0]-462)*s+ripple*np.sin(a),987+(hem[:,:,1]-987)*s-ripple*np.cos(a),
                hem[:,:,2]-14+38*v+v*(2.6*np.cos(27*a)+1.7*np.cos(4*a)))
part('03_褶衬裙','petticoat',lining,'pelvis',(58,241))
def front_surface(mesh):
    half=mesh[:,mesh.shape[1]//4:mesh.shape[1]*3//4+1].reshape(-1,3)
    return LinearNDInterpolator(half[:,[0,2]],half[:,1])
sk_front=front_surface(skirt);bod_front=front_surface(shirt)
def fy(fn,x,z,fallback):return np.nan_to_num(fn(x,z),nan=fallback)
apron_rows=np.array([321,333,347,361,374,383,391,407,419,430,436,448,457])
seam_depth=np.array([942,939,930,922,916,909,904,896,890,882,874,869,866])
def apron_depth(x,z):
    near=np.interp(z,apron_rows,[901,897,892,889,885,883,880,877,875,873,872,868,865])
    far=np.interp(z,apron_rows,seam_depth)
    radius=np.interp(z,apron_rows,[42,48,54,59,62,62,61,56,47,29,.1,.1,.1])
    f=np.clip(abs(x-462)/radius,0,1)
    return near+(far-near)*(1-np.sqrt(np.maximum(0,1-.91*f*f)))/.70
def apron(v,u):
    w=2*u-1;bottom=382+54*np.sqrt(np.maximum(0,1-w*w))
    z=322+(bottom-322)*v;x=462+w*(42+20*np.sin(.5*pi*v))
    y=apron_depth(x,z)-2.7*(1-v)**2*np.cos(15*w+.3)-1.1*np.sin(v*pi)*np.cos(7*w)
    return pack(x,y,z)
part('04_绣鲸围裙','apron',apron,'pelvis',(110,161),(620,710))
def apron_edge(t):
    # One continuous seam follows both sides and the entire rounded bottom.
    v=np.ones_like(t);u=np.zeros_like(t)
    left=t<.22;right=t>.78;bot=~(left|right)
    v[left]=t[left]/.22;v[right]=(1-t[right])/.22;u[right]=1;u[bot]=(.5-.5*np.cos(pi*(t[bot]-.22)/.56))
    return apron(v,u)
def frill(t,w):
    p=apron_edge(t);d=apron_edge(np.clip(t+.0001,0,1))-apron_edge(np.clip(t-.0001,0,1))
    norm=np.maximum(.00001,np.hypot(d[:,:,0],d[:,:,2]));nx=-d[:,:,2]/norm;nz=d[:,:,0]/norm
    # Equal arc-length folds avoid a dense fringe at the curved corners.
    steps=axis(700);pts=apron_edge(steps[:,None].repeat(2,axis=1))[:,0,:]
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    a=np.interp(t,steps,L)*.46
    wide=(17.1+2*np.cos(a)+np.cos(2*a))*(.57+.43*np.sin(pi*t)**.4)
    x=p[:,:,0]+nx*w*wide;z=p[:,:,2]+nz*w*wide
    at=np.interp(z,apron_rows,seam_depth)
    y=at+11*w*np.clip(abs(x-462)/54,0,1)**1.7-1.4*np.cos(a)*w-.7
    return pack(x,y,z)
part('05_围裙抽褶','frill',frill,'pelvis',(290,22),(950,72))
def waist(v,u):
    a=(u-.5)*2*pi;r=44.8+2.0*np.sin(v*pi)
    return pack(462+r*np.sin(a),956.7-(54.5+1.9*np.sin(pi*v))*np.cos(a),305+17*v+1.5*np.cos(2*a+.6)*v)
part('06_腰封','belt',waist,'spine',(30,132),(80,640))

sleeve_rows=[(247,82,19,951,1006),(254,83,23,947,1008),(267,84,25,945,1009),(277,83,22,949,1005),(286,84,14,957,997),(296,88,15.5,958,998),(318,97,17,956,998),(339,108,19,953,1001),(357,123,20,951,1004),(374,131,20,951,1006),(383,135,17,955,1001),(393,138,12,960,997)]
def sleeve(s,v,u):
    z=247+146*v;c,r,near,far=np.moveaxis(interp(z,sleeve_rows),-1,0);a=(u-.5)*2*pi
    wr=(1.1+1.8*np.exp(-((z-269)/12)**2)+2*np.exp(-((z-380)/11)**2))*np.cos(8*a+.9*np.sin(v*6)+v*3)
    r=r+wr
    offset=r*np.sin(a);slope=.56*np.exp(-(v/.21)**2)-.55*np.exp(-((v-1)/.25)**2)
    return pack(462+s*(c+offset),(near+far)/2-((far-near)/2+wr)*np.cos(a),z+slope*offset+1.2*np.sin(a*5+v*5)*np.sin(pi*v))
for s,label in [(1,'R'),(-1,'L')]:
    part('07_泡袖_'+label,'sleeve',lambda v,u:sleeve(s,v,u),'arm'+label,(115,135),(560,650))
    def upper_trim(v,u):
        p=sleeve(s,np.zeros_like(v),u);a=(u-.5)*2*pi
        dr=v*(3.7+2*np.sin(19*a));p[:,:,0]+=s*dr*np.sin(a);p[:,:,1]-=dr*np.cos(a)
        p[:,:,2]+=3-v*(10+1.5*np.cos(19*a));return p
    part('08_露肩荷叶_'+label,'sleeve_lace',upper_trim,'upper'+label,(22,199),(72,600))
    def cuff(v,u):
        a=(u-.5)*2*pi;c=138+12*v;r=np.interp(v,[0,.14,.20,.58,.64,1],[13,15,12.5,13,13,20])
        dr=1.9*np.cos(13*a)*np.maximum(np.clip((v-.61)/.39,0,1),np.clip((.18-v)/.18,0,1));x=(r+dr)*np.sin(a)
        return pack(462+s*(c+x),979-(r+dr)*np.cos(a),391+39*v-.55*x+dr*.57)
    part('09_翻边袖口_'+label,'cuff',cuff,'hand'+label,(61,151),(190,520))
    def strap(t,w):
        iy,iz,oy,oz=np.moveaxis(interp(t,[(0,961,246,950,251),(.13,955,226,942,230),(.23,957,207,943,206),(.36,965,193,950,186),(.46,974,187,961,177),(.55,983,185,978,171),(.64,993,189,994,173),(.73,998,199,1006,183),(.81,1001,214,1013,198),(.91,1001,231,1015,222),(1,998,244,1009,247)]),-1,0)
        folds=np.sin(2*pi*(9.5*t+.11*np.sin(4*pi*t)))
        edge=w*(.87+.20*folds*w)
        xx=67+6*np.sin(pi*t)+w*(3+2.6*folds)
        return pack(462+s*xx,iy+(oy-iy)*edge,iz+(oz-iz)*edge)
    part('10_肩部裙褶_'+label,'shoulder',strap,'chest',(150,25),(510,92))
    def rearbow(t,w):
        a=(w-.5)*2*pi;fold=np.sin(a);width=2.5+20*t**.85
        xx=37+25*np.sin(t*pi*.54)+(2.1+3.4*t)*np.cos(a)+2.3*t*np.cos(2*a)
        yy=994+44*t+1.8*t*fold-2.7*t**5*(1-np.cos(a))
        return pack(462+s*xx,yy,324-3*t+fold*width+2.2*t*np.sin(2*a))
    part('11_后腰蝴蝶结_'+label,'whitebow',rearbow,'pelvis',(60,42),(220,175))
    def stream(t,w):
        return pack(462+s*(35+27*t+(w-.5)*(9+16*t)),1016+59*t+(w-.5)*(5+10*t),
                    329+80*t+3*w+3*np.sin(pi*w)*t)
    part('12_后腰垂带_'+label,'whitebow',stream,'pelvis',(72,18),(320,90))
    def collar(t,w):
        a=t*pi;return pack(462+s*(3+(21+3*w)*np.sin(a)),969-(19+4*w)*np.cos(a),168+10*w+8*w*np.cos(a)**2+3*np.cos(a))
    part('13_翻领_'+label,'collar',collar,'neck',(77,20),(240,88))
    def bow(t,w):
        a=(w-.5)*2*pi;x=462+s*(2+23*t-3*t**5*(1-np.cos(a)));z=189+(2+7.5*np.sin(pi*t*.64))*np.sin(a)
        return pack(x,fy(bod_front,x,z,940)-3-3.8*np.cos(a),z)
    part('14_领结_'+label,'bow',bow,'chest',(45,34),(190,125))
    def tails(t,w):
        x=462+s*(3+16*t+(w-.5)*(6+10*t));z=192+21*t-3*w*t
        return pack(x,fy(bod_front,x,z,924)-3.5-np.sin(w*pi)*1.4,z)
    part('15_领结燕尾_'+label,'bow',tails,'chest',(40,18),(150,90))

def bow_piece(t,w,s,tail):
    a=(w-.5)*2*pi
    if tail:
        x=561+s*(2+(7+s*4)*t+(w-.5)*5.6);z=414+24*t+(w-.5)*3
    else:
        x=561+s*(2+13*t-2*t**5*(1-np.cos(a)));z=412-6*t+(1.5+5.4*t)*np.sin(a)
    return pack(x,939+(x-561)*1.28-4-(1 if tail else 2)*np.cos(a),z)
for s,label in ((-1,'L'),(1,'R')):
    for tail in (False,True):
        part('16_金边裙结_'+label+str(int(tail)),'accent',lambda t,w:bow_piece(t,w,s,tail),'pelvis',(42,28),(220,100))
(cache/'parts.json').write_text(json.dumps(parts,ensure_ascii=False),encoding='utf8')
np.savez_compressed(cache/'masks.npz',**{n+str(i):np.packbits(m) for n,ms in regions.items() for i,m in enumerate(ms)})
