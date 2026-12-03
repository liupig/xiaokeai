"""Build garment patterns and cross sections in the coordinate system of the approved sheet."""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from skimage.measure import marching_cubes

source, rear, cache = map(Path, sys.argv[1:])
cache.mkdir(parents=True, exist_ok=True)
sheet = np.array(Image.open(source).convert('RGB'))
back = np.array(Image.open(rear).convert('RGB'))
assert sheet.shape == back.shape == (1024, 1536, 3)
pi = np.pi


def sample(img, u, v):
    shape = u.shape
    u, v = np.broadcast_arrays(u, v)
    return np.stack([map_coordinates(img[:, :, k], [v.flatten(), u.flatten()], order=1,
                                     mode='nearest').reshape(u.shape) for k in range(3)], -1).astype(float)


def background_fill(img, start, end):
    part = img[:, start:end].astype(float)
    bg = np.median(part[:, :24], axis=1, keepdims=True)
    delta = part-bg
    fg = np.sqrt((delta**2).sum(-1)) > 27
    fg[:8] = False
    fg[980:] = False
    nearest = distance_transform_edt(~fg, return_distances=False, return_indices=True)
    return part[tuple(nearest)].astype('uint8')


front = background_fill(sheet, 0, 780)
side = background_fill(sheet, 780, 1536)
rear_img = background_fill(back, 0, 1536)


def appearance(x, y, z, f, s, b, kind):
    cf = sample(front, 462+x, z)
    cs = sample(side, y-780, z)
    cb = sample(rear_img, 769-x, z)
    if kind == 'hair':
        valid = lambda c: np.clip((c[..., 2]-c[..., 0]-39)/34, 0, 1)
        f = f*valid(cf)
        s = s*valid(cs)
        b = b + .08
    if kind == 'bodice':
        s = s*np.clip((963-y)/19, 0, 1)
        # The side silhouette behind the sleeve is hidden by hair in the reference.
        cb = cf * [.75,.76,.86]
    if kind == 'skirt':
        # The profile hand occludes these folds. Borrow nearby fabric on that same row.
        blocked=np.clip((29-abs(y-979))/10,0,1)*np.clip((z-395)/21,0,1)
        clean=sample(side,np.where(y<979,944,1012)-780,z)
        cs=cs*(1-blocked[...,None])+clean*blocked[...,None]
    if kind in ('palm','finger'):
        skin = np.array([226,185,187])
        for c in [cf,cs,cb]:
            inside = np.clip((c[...,0]-c[...,2]+18)/25,0,1)[...,None]
            c[:] = inside*c + (1-inside)*skin
    if kind == 'shoe':
        b *= .8
    return np.clip((cf*f[...,None]+cs*s[...,None]+cb*b[...,None])/
                   np.maximum((f+s+b)[...,None],1.e-6),0,255).astype('uint8')


def emit(name, xyz, faces, color=None, uv=None):
    pts = np.asarray(xyz,float).reshape(-1,3).copy()
    pts[:,1] -= 978
    pts[:,2] = 978-pts[:,2]
    pts *= .0018
    np.savez_compressed(cache/(name+'.npz'), xyz=pts.astype('f'), faces=np.asarray(faces,'i'),
                        color=[] if color is None else color, uv=[] if uv is None else uv)


def pattern(name, rows, kind='', sign=1, folds=0, nu=96, nv=110):
    # Each row is height, lateral centre, half width, front depth, rear depth.
    rows=np.array(rows,float)
    interp=PchipInterpolator(rows[:,0], rows[:,1:], axis=0)
    def surface(u,v):
        a=(u-.5)*2*pi
        z=rows[0,0]+v*(rows[-1,0]-rows[0,0])
        c,w,near,far=np.moveaxis(interp(z),-1,0)
        ripple=1+folds*(.3+.7*v)*np.cos(a*16+.6*np.sin(v*4))
        x=sign*(c+w*np.sin(a)*ripple)
        y=(near+far)/2-(far-near)/2*np.cos(a)*ripple
        if kind=='head':
            # Localize the nasal bridge and chin rather than revolving the nose tip into a ridge.
            nose=np.interp(z,[27,109,125,131,139,148,161,174],[0,0,5,10,2,1,1,0])
            y+=nose*(1-np.exp(-(x/10)**2))*np.maximum(np.cos(a),0)
        if kind=='skirt':
            z=z+np.clip((v-.65)/.35,0,1)*(3*np.cos(16*a)+4*np.cos(2*a))
        return x,y,z,a
    v,u=np.meshgrid(np.linspace(0,1,nv),np.linspace(0,1,nu+1),indexing='ij')
    x,y,z,a=surface(u,v)
    idx=np.arange((nu+1)*nv).reshape(nv,nu+1)
    p,q,r,t=idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]
    faces=np.concatenate([np.stack([p,q,r],-1).reshape(-1,3),np.stack([p,r,t],-1).reshape(-1,3)])
    caps=[]
    for j in [0,nv-1]:
        for i in range(1,nu-1):
            caps.append([idx[j,0],idx[j,i],idx[j,i+1]])
    faces=np.vstack([faces,caps])
    emit(name,np.stack([x,y,z],-1),faces,uv=np.stack([u,1-v],-1).reshape(-1,2))
    h=max(64,min(768,int((rows[-1,0]-rows[0,0])*2.1)))
    width=768 if kind in ('head','skirt','bodice') else 384
    v,u=np.meshgrid((np.arange(h)+.5)/h,(np.arange(width)+.5)/width,indexing='ij')
    x,y,z,a=surface(u,v)
    f=np.maximum(np.cos(a),0)**3
    b=np.maximum(-np.cos(a),0)**3
    s=np.abs(np.sin(a))**3
    col=appearance(x,y,z,f,s,b,kind)
    if 'Stocking' in name:
        # Sample the unobstructed centre strip of the tights. The original fluke
        # occludes their inner edges in the front and rear reference elevations.
        c,w,near,far=np.moveaxis(interp(z),-1,0)
        front_tone=sample(front,462+sign*(c+.46*w*np.sin(a)),z)
        prof_tone=sample(side,.5*(near+far)-780+5*np.sin(a),z)
        shade=(.91+.09*np.cos(a-.35))[...,None]
        col=np.clip((.82*front_tone+.18*prof_tone)*shade,0,255).astype('uint8')
    if kind=='head':
        # Restrict profile colours to the lateral cheek and preserve the frontal eyes.
        face_front=np.maximum(np.cos(a),0)**1.15
        col=appearance(x,y,z,face_front,s**1.6,b,kind)
    Image.fromarray(col).save(cache/(name+'.png'))


pattern('01_Portrait',[(29,0,2,966,976),(36,0,26,948,1000),(52,0,45,930,1018),
 (78,0,54,919,1029),(99,0,55,916,1032),(112,0,49,925,1027),(124,0,44,931,1024),
 (132,0,43,926,1019),(137,0,40,930,1015),(146,0,32,935,1009),(157,0,20,939,1001),
 (163,0,10,942,991),(168,0,3,955,981)],'head')
pattern('02_Neck',[(143,0,16,950,987),(157,0,20,948,991),(169,0,18,951,991),
 (181,0,22,946,993),(193,0,36,934,999)])
pattern('03_Bodice',[(176,0,27,942,995),(186,0,64,937,1005),(199,0,70,927,1007),
 (214,0,64,910,1010),(231,0,64,887,1011),(248,0,65,883,1013),(265,0,58,890,1016),
 (275,0,50,901,1015),(288,0,48,902,1012),(306,0,45,903,1009),(322,0,51,902,1016),
 (343,0,62,898,1028)],'bodice')
pattern('04_Pleated_dress_and_apron',[(304,0,45,903,1012),(317,0,48,900,1019),
 (336,0,58,899,1031),(356,0,69,894,1044),(388,0,89,885,1064),(419,0,111,874,1081),
 (450,0,129,863,1100),(475,0,145,856,1115),(492,0,149,854,1120)],'skirt',folds=.036,nu=192)
pattern('05_Fluted_petticoat',[(465,0,140,858,1108),(480,0,147,856,1116),(496,0,153,851,1127),
 (507,0,157,850,1132),(516,0,149,855,1124)],'skirt',folds=.045,nu=192)
for sg,lr in [(1,'R'),(-1,'L')]:
    pattern('06_Stocking_'+lr,[(481,43,38,916,1023),(515,45,42,919,1017),(548,43,39,929,1013),
     (582,41,32,940,1010),(614,39,27,944,1006),(638,39,23,945,1004),(659,43,23,951,1010),
     (696,48,28,958,1026),(731,51,27,961,1029),(775,51,21,967,1022),(817,49,16,969,1013),
     (855,47,15,968,1007),(875,47,16,962,1008),(912,47,18,949,1007),(940,47,22,934,989)],sign=sg)
    pattern('07_Mary_Jane_'+lr,[(858,47,16,964,1007),(866,47,18,963,1009),(874,47,14,966,1007),
     (893,47,15,966,1015),(908,47,17,956,1023),(926,47,21,945,1016),
     (942,47,23,933,991),(952,47,25,918,976),(967,47,25,912,975),(974,47,24,914,972)],'shoe',sign=sg)
    pattern('08_Heel_'+lr,[(902,47,12,1001,1023),(920,47,9,1006,1022),
     (971,47,7,1006,1021),(975,47,7,1006,1021)],'shoe',sign=sg)
    pattern('09_Shoulder_'+lr,[(191,66,4,968,984),(198,68,10,963,990),(211,73,12,958,997),
     (227,74,15,952,1006),(245,78,15,954,1004),(258,79,11,958,1002)],sign=sg)
    pattern('10_Gathered_sleeve_'+lr,[(228,77,13,954,1008),(240,83,20,945,1011),
     (254,83,23,946,1014),(272,83,24,949,1011),(288,84,14,956,1002),
     (311,95,17,954,1004),(336,108,18,951,1003),(359,125,21,950,1008),
     (374,132,20,951,1006),(388,135,14,958,999),(397,139,12,962,994)],sign=sg,folds=.05)
    pattern('11_Lace_cuff_'+lr,[(385,134,14,959,998),(393,138,17,956,1001),
     (407,143,14,959,999),(418,147,18,954,1004),(426,149,15,956,1005)],sign=sg,folds=.06)
    pattern('12_Palm_'+lr,[(418,151,10,965,993),(432,156,10,966,995),(448,165,12,963,997),
     (457,171,13,962,998),(469,175,11,963,998),(474,177,7,967,994)],'palm',sign=sg)
    for i,(px,dep,end) in enumerate([(163,965,481),(174,973,494),(181,981,501),(188,989,497),(192,995,489)]):
        start=447 if i==0 else 461
        pattern('13_Digit_'+lr+str(i),[(start,px-6,4,dep-3,dep+4),(start+9,px-2,4,dep-3,dep+4),
            (end-4,px+3,2.6,dep-2,dep+3),(end,px+4,1,dep-1,dep+1)],'finger',sign=sg,nu=24,nv=20)


def gridmesh(name, xyz, col):
    h,w=xyz.shape[:2]
    ids=np.arange(h*w).reshape(h,w)
    a,b,c,d=ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]
    faces=np.concatenate([np.stack([a,b,c],-1).reshape(-1,3),np.stack([a,c,d],-1).reshape(-1,3)])
    v,u=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')
    emit(name,xyz,faces,uv=np.stack([u,1-v],-1).reshape(-1,2))
    Image.fromarray(col).save(cache/(name+'.png'))


# Tail centreline is traced in side elevation. The cross section tapers continuously to the fluke.
nodes=np.array([(985,450,24,26),(1028,472,28,29),(1070,511,29,28),(1114,551,26,25),
 (1163,585,20,21),(1215,603,15,16),(1252,605,11,12),(1280,598,8,9),(1301,584,5,7),
 ])
u=np.linspace(0,1,200)
y,z,r,w=PchipInterpolator(np.linspace(0,1,len(nodes)),nodes)(u).T
dy,dz=np.gradient(y),np.gradient(z)
dl=np.hypot(dy,dz)
a=np.linspace(0,2*pi,97)[None,:]
x=w[:,None]*np.cos(a)
Y=y[:,None]-dz[:,None]/dl[:,None]*r[:,None]*np.sin(a)
Z=z[:,None]+dy[:,None]/dl[:,None]*r[:,None]*np.sin(a)
gridmesh('21_Whale_tail',np.stack([x,Y,Z],-1),sample(side,Y-780,Z).astype('uint8'))
for idx,profile in enumerate([
 [(1300,587,1),(1310,562,6),(1308,537,12),(1292,508,17),(1282,482,13),(1285,455,6),(1304,430,.6)],
 [(1300,586,2),(1323,563,10),(1346,539,17),(1371,514,22),(1383,489,24),(1393,463,19),(1400,434,9),(1393,405,.6)]]):
    t=np.linspace(0,1,130)
    yy,zz,r=PchipInterpolator(np.linspace(0,1,len(profile)),profile)(t).T
    dy,dz=np.gradient(yy),np.gradient(zz)
    dl=np.hypot(dy,dz)
    Y=yy[:,None]-dz[:,None]/dl[:,None]*r[:,None]*np.sin(a)
    Z=zz[:,None]+dy[:,None]/dl[:,None]*r[:,None]*np.sin(a)
    X=(idx*2-1)*np.sin(t[:,None]*pi/2)*75 + r[:,None]*np.sin(a)*1.15 + (1+3*np.sin(t[:,None]*pi))*np.cos(a)
    gridmesh('22_Fluke_'+str(idx),np.stack([X,Y,Z],-1),sample(side,Y-780,Z).astype('uint8'))


def hair_fields():
    # Cross the rear curl silhouette with the profile, then hollow the front of the fall.
    step=1.9
    xs=np.arange(-216,217,step)
    ys=np.arange(946,1208,step)
    zs=np.arange(57,451,step)
    xx,zz=np.meshgrid(xs,zs,indexing='ij')
    yy,zside=np.meshgrid(ys,zs,indexing='ij')
    def blue(c):
        return ((c[:,:,2]-c[:,:,0]>44)&(c[:,:,2]-c[:,:,1]>25)).astype('uint8')
    mask=blue(sample(back,769-xx,zz))
    # Rear ribbon, sleeves and skirt are excluded from the long hair fall.
    edge=np.interp(zz,[57,190,230,285,310,327,353,385,416,451],[0,0,0,0,0,24,67,107,143,194])
    mask[np.abs(xx)<edge]=0
    lim=np.interp(zz,[57,125,165,195,230,275,319,360,392,422,451],[51,57,70,99,151,189,210,215,213,210,176])
    mask[np.abs(xx)>lim]=0
    side_mask=blue(sample(sheet,yy,zside))
    near=np.interp(zside,[57,115,154,184,225,265,305,350,398,450],[981,990,985,992,1008,1015,1015,1033,1065,1090])
    side_mask[yy<near]=0
    def sdf(mask):
        m=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)).astype(bool)
        return (distance_transform_edt(m)-distance_transform_edt(~m))*step
    A=sdf(mask)[:,None,:]; B=sdf(side_mask)[None,:,:]
    u=xx/np.maximum(lim,1)
    yfar=np.interp(zz,[57,100,150,190,230,265,300,335,365,400,450],[1027,1055,1065,1098,1140,1168,1182,1188,1189,1180,1135])
    ycenter=yfar-14-72*np.abs(u)**1.6+np.sin(zz/15+xx/27)*8
    thick=18+16*(1-np.minimum(1,abs(u)))
    field=gaussian_filter(np.minimum(np.minimum(A,B+4),thick[:,None,:]-abs(ys[None,:,None]-ycenter[:,None,:])),1.1)
    field[[0,-1],:,:]=-2;field[:,[0,-1],:]=-2;field[:,:,[0,-1]]=-2
    vv,ff,norm,_=marching_cubes(field,0,spacing=(step,step,step),allow_degenerate=False)
    x,y,z=(vv+np.array([xs[0],ys[0],zs[0]])).T
    f=np.maximum(0,-norm[:,1])**2
    b=np.maximum(0,norm[:,1])**2
    s=abs(norm[:,0])**2
    col=appearance(x,y,z,f,s,b,'hair')
    emit('15_Cascading_indigo_curls',np.stack([x,y,z],-1),ff,col)


hair_fields()


def swept(name, guide, col_fn, n=140):
    t=np.linspace(0,1,n)
    points=PchipInterpolator(np.linspace(0,1,len(guide)),np.array(guide))(t)
    p=points[:,:3]; tangent=np.gradient(p,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    axis=np.cross(tangent,[0,1,0]);axis/=np.maximum(np.linalg.norm(axis,axis=1)[:,None],.0001)
    normal=np.cross(tangent,axis);a=np.linspace(0,2*pi,33)
    xyz=p[:,None,:]+axis[:,None,:]*np.cos(a)[None,:,None]*points[:,3,None,None]+normal[:,None,:]*np.sin(a)[None,:,None]*points[:,4,None,None]
    gridmesh(name,xyz,col_fn(*np.moveaxis(xyz,-1,0)).astype('uint8'))


def fromfront(x,y,z):
    return sample(front,462+x,z)


swept('16_Flyaway', [(-10,956,52,2,1),(-16,951,25,2,1.3),(-37,925,12,2.6,1.7),
 (-59,903,16,2,1.2),(-81,890,39,1.7,1),(-91,887,68,1.6,.9),(-85,893,85,1.3,.8),(-76,907,84,.4,.3)],fromfront)
for sg,lr in [(-1,'L'),(1,'R')]:
    def reflect(points):
        return [(sg*x,y,z,r,w) for x,y,z,r,w in points]
    for i in range(3):
        swept('17_Temple_lock_'+lr+str(i),reflect([(32+i*4,931+i*4,63,4,4),
         (46+i*3,947+i*5,94,6,5),(45+i*3,961+i*6,125,5.4,4.5),
         (41+i*5,955+i*6,150,5,4),(39+i*8,945+i*4,175,4,3),
         (41+i*6,937+i*3,191,3.3,2),(36+i*7,928+i*3,210+i*3,1,1),
         (29+i*7,924+i*3,218+i*3,.3,.3)]),fromfront)
    swept('18_Fin_ribbon_'+lr,reflect([(45,978,106,6,5),(55,987,115,9,7),(68,997,125,8,6),
        (82,1008,133,3,3),(94,1015,136,.4,.5)]),fromfront)

    # Tapered locks sweep around the hair volume, defining curls at oblique angles.
    for i in range(12):
        g=i/11
        t=np.linspace(0,1,13)
        phase=i*1.35
        lateral=16+8*g+(43+120*g)*np.sin(t*pi*.57)+t**1.4*(13+10*g)*np.sin(phase+t*14)
        depth=983+12*(1-g)+(145-34*g)*t+17*t*np.sin(phase+t*14)
        height=68+t*(246+87*g+13*np.sin(phase))
        radius=(3.8+3*np.sin(t*pi))*(.32+.68*(1-t**4))
        radius[-1]=.35
        guide=list(zip(sg*lateral,depth,height,radius,radius*.70))
        def lock_color(x,y,z):
            j=np.linspace(0,1,x.shape[1])[None,:]
            progress=np.linspace(0,1,x.shape[0])[:,None]
            streak=(.5+.5*np.cos(2*pi*j+.7*np.sin(progress*8+phase)))**4
            spec=streak*(.45+.55*np.sin(progress*11+phase)**2)
            fine=(.5+.5*np.cos(j*31*pi+progress*3))*.16
            spec=np.clip(spec+fine,0,1)
            return np.stack([54+62*spec+17*progress,66+76*spec+21*progress,151+74*spec+21*progress],-1)
        swept('20_Wavy_lock_'+lr+str(i),guide,lock_color,n=110)

# A corrugated lace band follows the scalp over the crown.
u,v=np.meshgrid(np.linspace(0,1,160),np.linspace(-1,1,33),indexing='ij')
a=(u-.5)*pi*.94
ridge=(2+1.7*np.cos(u*34*pi))*(1+.3*v)
x=(57+ridge)*np.sin(a)
y=974+v*10+3*np.cos(u*34*pi)
z=97-(64+ridge+3*v)*np.cos(a)
light=.5+.5*np.cos(u*34*pi-.7)
lace=np.stack([180+60*light,168+64*light,207+44*light],-1)
gridmesh('19_Ruffled_headband',np.stack([x,y,z],-1),lace.astype('uint8'))
for sg,lr in [(-1,'L'),(1,'R')]:
    for k in [-1,1]:
        guide=[(sg*51,983,104,2.4,2),(sg*56,983+k*5,101,4,3.4),
               (sg*60,983+k*10,98,5.3,4),(sg*60,983+k*12,96,4.4,3.1)]
        def bowblue(x,y,z):
            u=np.linspace(0,2*pi,x.shape[1])[None,:]
            g=np.broadcast_to((.5+.5*np.cos(u-.4))**3,x.shape)
            return np.stack([34+74*g,83+101*g,161+80*g],-1)
        swept('27_Azure_bow_'+lr+str(k),guide,bowblue,32)
# Front apron has its own shaped hem and gathered edging; the surface sits on the skirt.
v,u=np.meshgrid(np.linspace(0,1,105),np.linspace(-1,1,115),indexing='ij')
z=318+v*(136-31*np.abs(u)**3)-2*np.cos(u*37)*v**7
w=50+39*v-17*v**4
x=u*w
ring=PchipInterpolator([304,317,336,356,388,419,450,475,492],
 [[45,903,1012],[48,900,1019],[58,899,1031],[69,894,1044],[89,885,1064],
  [111,874,1081],[129,863,1100],[145,856,1115],[149,854,1120]])(z)
ang=np.arcsin(np.clip(x/ring[:,:,0],-.98,.98))
y=ring[:,:,1]+(ring[:,:,2]-ring[:,:,1])*.5*(1-np.cos(ang)) -4-1.2*np.cos(u*17)
gridmesh('24_Embroidered_apron',np.stack([x,y,z],-1),fromfront(x,y,z).astype('uint8'))
for sg,lr in [(-1,'L'),(1,'R')]:
    def bowsample(x,y,z):
        return sample(rear_img,769-x,z)
    swept('25_Back_bow_'+lr,[(sg*4,1018,322,5,6),(sg*23,1025,318,13,10),
      (sg*43,1024,314,18,10),(sg*60,1020,312,22,8),(sg*65,1016,316,5,5)],bowsample)
    swept('26_Bow_streamer_'+lr,[(sg*6,1021,329,7,4),(sg*21,1036,353,11,4),
      (sg*38,1059,379,14,4),(sg*50,1080,403,15,3),(sg*63,1090,425,14,2)],bowsample)
print('Prepared',len(list(cache.glob('*.npz'))),'parts',flush=True)
