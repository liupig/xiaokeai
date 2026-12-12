"""Build an editable strand groom in the existing donor head's bone space."""
from pathlib import Path
import math
import sys

import bpy
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'v6'))
from foundation import rig, scene, show

rng = np.random.default_rng(28103)
old = bpy.data.collections['靛蓝分缝长发']
groom = bpy.data.collections.new('靛蓝 · 单根发丝')
scene.collection.children.link(groom)
cap = old.objects['发根 · 整体颅顶']
head_inverse = cap.matrix_parent_inverse.copy()
center = np.array([-.004, .032, 1.688])
axes = np.array([.103, .101, .113])
pi = math.pi


def attach(ob):
    groom.objects.link(ob)
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = '頭'
    ob.matrix_parent_inverse = head_inverse
    ob['试衣可见'] = ob['着装可见'] = True


def fiber_material():
    mat = bpy.data.materials.new('靛蓝发丝 · 顺向丝光')
    mat.diffuse_color = (.079,.095,.30,1)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    strand = tree.nodes.new('ShaderNodeHairInfo')
    shader = tree.nodes.new('ShaderNodeBsdfHairPrincipled')
    shader.model = 'CHIANG'
    shader.parametrization = 'COLOR'
    shader.inputs['Roughness'].default_value = .265
    shader.inputs['Radial Roughness'].default_value = .38
    shader.inputs['Random Roughness'].default_value = .12
    shader.inputs['IOR'].default_value = 1.40
    pigment = tree.nodes.new('ShaderNodeValToRGB')
    ramp = pigment.color_ramp
    ramp.elements.remove(ramp.elements[1])
    stops = [(0,(.012,.015,.110)),(.31,(.029,.034,.196)),(.70,(.050,.071,.324)),
             (.92,(.099,.136,.428)),(1,(.145,.208,.536))]
    for i,(at,rgb) in enumerate(stops):
        stop = ramp.elements.new(at) if i else ramp.elements[0]
        stop.color = (*rgb,1)
    tree.links.new(strand.outputs['Random'],pigment.inputs[0])
    roots=tree.nodes.new('ShaderNodeValToRGB')
    for at,rgb in [(0,(.39,.38,.58)),(.29,(.78,.80,.94)),(.63,(1,1,1))]:
        el=roots.color_ramp.elements.new(at) if at else roots.color_ramp.elements[0]
        el.color=(*rgb,1)
    tree.links.new(strand.outputs['Intercept'],roots.inputs[0])
    dyed=tree.nodes.new('ShaderNodeMixRGB')
    dyed.blend_type='MULTIPLY'
    dyed.inputs[0].default_value=1
    tree.links.new(roots.outputs[0],dyed.inputs[1])
    tree.links.new(pigment.outputs[0],dyed.inputs[2])
    tree.links.new(dyed.outputs[0],shader.inputs['Color'])
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(shader.outputs[0],output.inputs['Surface'])
    return mat


silk = fiber_material()
samples = 58
t = np.linspace(0,1,samples)[None,:]
def smooth(x):
    x = np.clip(x,0,1)
    return x*x*(3-2*x)

def finish(name, batches, radius):
    q = np.concatenate(batches)
    n,steps,_ = q.shape
    geo = bpy.data.hair_curves.new(name)
    geo.add_curves([steps]*n)
    geo.position_data.foreach_set('vector',q.astype('f').ravel())
    # A follicle has a short soft root, a constant shaft and a tapered tip.
    individual = rng.uniform(.68,1.28,(n,1))
    taper = (.42+.58*smooth(t/.068))*(1-.978*smooth((t-.64)/.36))
    r = geo.attributes.new('radius','FLOAT','POINT')
    r.data.foreach_set('value',(radius*individual*taper).astype('f').ravel())
    geo.materials.append(silk)
    ob = bpy.data.objects.new(name,geo)
    attach(ob)
    return ob

def catmull(points, u):
    p = np.asarray(points)
    f = np.clip(u,0,1)*(len(p)-1)
    k = np.minimum(f.astype(int),len(p)-2)
    a = (f-k)[...,None]
    lo,s,e,hi = p[np.maximum(k-1,0)],p[k],p[k+1],p[np.minimum(k+2,len(p)-1)]
    return .5*(2*s+(-lo+e)*a+(2*lo-5*s+4*e-hi)*a*a+(-lo+3*s-3*e+hi)*a**3)

def unit(v):
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))

def noise(n, magnitude):
    # A couple of smooth waves per shaft. Avoid white noise or equal spacing.
    return magnitude*np.sin(rng.uniform(5.,13.,(n,1))*t+rng.uniform(0,2*pi,(n,1)))

def guide_volume(ob,cols,n,loose):
    vertices=np.empty(len(ob.data.vertices)*3,'f')
    ob.data.vertices.foreach_get('co',vertices)
    surface=vertices.reshape(-1,cols,3)
    ns=len(surface)
    mid=surface.mean(axis=1)
    twig=rng.integers(0,10,(n,1))
    bearing=twig*(2*pi/10)+.32
    theta=bearing+rng.uniform(-.49,.49,(n,1))
    u=t*(1-.016*(1+np.sin(bearing))-.006*rng.random((n,1)))*(ns-1)
    row=np.minimum(u.astype(int),ns-2)
    v=(theta + .28*np.sin(4*t+theta)+noise(n,.11))*(cols/(2*pi))
    col=np.floor(v).astype(int)%cols
    frac=(v-np.floor(v))[...,None]
    along=(u-row)[...,None]
    def slice_at(k):
        return surface[k,col]*(1-frac)+surface[k,(col+1)%cols]*frac
    path=(1-along)*slice_at(row)+along*slice_at(row+1)
    spine=mid[row]*(1-along)+mid[row+1]*along
    variation=rng.uniform(.60,1.11,(n,1,1)) + .10*np.sin(theta[...,None]+t[...,None]*4)
    path=spine+(path-spine)*variation
    # Let filaments fan and fork independently across the last third of a lock.
    tail=smooth((t-.47)/.53)
    path[:,:,0]+=tail*loose*(1.65*np.sin(bearing*2+.4)+rng.normal(0,.17,(n,1)))+noise(n,loose*.09)*tail
    path[:,:,1]+=tail*loose*(.68*np.cos(bearing)+rng.normal(0,.13,(n,1)))
    path[:,:,2]+=tail*loose*(2.15*np.cos(bearing*2.7)+rng.normal(0,.21,(n,1)))
    path[:,:,1]-=.0011*np.sin(t*pi)
    return path

# An inset, matte scalp supplies depth between roots. The groom supplies the visible silhouette.
base = bpy.data.objects.new('靛色发根衬底',cap.data.copy())
attach(base)
v=np.empty(len(base.data.vertices)*3,'f')
base.data.vertices.foreach_get('co',v)
v=v.reshape(-1,3)
base.data.vertices.foreach_set('co',(center+(v-center)*[.971,.966,.972]).astype('f').ravel())
mat=bpy.data.materials.new('发缝 · 靛蓝阴影')
mat.use_nodes=True
b=mat.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(.035,.040,.124,1)
b.inputs['Roughness'].default_value=.68
base.data.materials.clear()
base.data.materials.append(mat)

# Part the hair along a short sagittal line. Adjacent roots sweep over the crown
# in continuous arcs, then feed the wave behind the ear.
batches=[]
for side in (-1,1):
    n=4600
    row=rng.uniform(0,1,(n,1))
    beta=-.96+2.03*row+rng.normal(0,.028,(n,1))
    phi=side*(.55+2.57*row+.045*np.sin(22*row)+rng.normal(0,.032,(n,1)))
    end=1.62+.96*row+rng.normal(0,.067,(n,1))
    start=unit(np.stack([side*rng.uniform(.002,.095,(n,1)),np.sin(beta),np.cos(beta)],-1))
    tip=np.stack([np.sin(end)*np.sin(phi),-np.sin(end)*np.cos(phi),np.cos(end)],-1)
    omega=np.arccos(np.clip(np.sum(start*tip,axis=-1),-.999,.999))
    progress=t*(.98+rng.uniform(-.03,.02,(n,1)))
    normal=(np.sin((1-progress)*omega)[...,None]*start+np.sin(progress*omega)[...,None]*tip)/np.sin(omega)[...,None]
    lift=.0005+.0019*np.sin(pi*t)+.0007*np.sin(55*row+3*t)+noise(n,.00040)
    q=center+(axes+lift[...,None])*normal
    batches.append(q)
finish('冠发 · 中分梳流',batches,.000159)

batches=[]
for ob in old.objects:
    if ob.name.startswith('分缝刘海') and '丝梢' not in ob.name:
        batches.append(guide_volume(ob,36,690,.0048))
finish('刘海 · 五组碎发',batches,.000169)
batches=[]
for ob in old.objects:
    if ob.name.startswith(('鬓边 ·','耳前 ·')):
        batches.append(guide_volume(ob,28,330,.0058))
finish('鬓角 · 耳前垂丝',batches,.000164)

# Separated, layered S-waves: the roots follow the rear hemisphere, waves
# open beyond the shoulders and sweep back in, then loosen into tapered ends.
sections=[(1.800,.010,.012,.032),(1.789,.044,.043,.032),(1.765,.077,.075,.032),
          (1.728,.099,.098,.032),(1.674,.104,.103,.037),(1.604,.100,.100,.052),
          (1.524,.105,.097,.083),(1.449,.144,.108,.111),(1.375,.192,.107,.128),
          (1.302,.156,.093,.145),(1.236,.145,.083,.160),(1.178,.199,.080,.165),
          (1.119,.225,.073,.166),(1.076,.197,.063,.164),(1.052,.163,.055,.160)]
def wave(n, phi, width, stream, fly=False):
    clump=rng.choice(9,(n,1))
    across=(clump-4.)/4.3+rng.normal(0,.10,(n,1))
    phase=stream*1.711
    shorten=rng.uniform(-.4,.4,(n,1)) if fly else rng.normal(0,.15,(n,1))
    depth=rng.uniform(-1,1,(n,1))
    u=np.clip(t,0,1)
    z,rx,ry,y0=np.moveaxis(catmull(sections,u),-1,0)
    low=smooth((1.615-z)/.24)
    fan=np.sin(t*pi*.87)
    drift=low*(.023*np.sin(14*t+phase)+.014*np.sin(20*t+.47*phase))
    loosen=1-.81*smooth((t-.66)/.34)
    heading=phi+(.09*np.sin(4*t+phase)+.032*np.sin(9*t+.4*phase))*fan
    heading=heading+width*across*(.85+.2*np.cos(t*7+phase))*loosen
    heading=heading+low*(.21*np.sin(t*12+1.12*np.cos(phi)+.17*phase)+.07*np.sin(t*20+.31*phase))
    heading=heading+noise(n,.006)+low*.024*np.sin(clump*1.71+7*t)
    outer=low*(.026+.032*np.sin(13*t+phase))+drift+depth*(.002+.012*low)*loosen
    if fly:
        outer+=low*(.012+.012*np.sin(15*t+.34*phase))+noise(n,.0016)
    tip=smooth((t-.76)/.24)
    zz=z+low*(.018*np.sin(phi*1.45+.65*phase)*t**2 + (.088*np.sin(phase)+.023*shorten+.019*np.sin(clump))*t**3)
    x=center[0]+(rx+outer)*np.sin(heading)
    y=y0-(ry+.86*outer)*np.cos(heading)
    # Slight wind to camera-right; both banks keep a gravity-driven return.
    x+=low*(.026*t+.010*np.sin(13*t+.3*phase)) + tip*(.014*np.sin(clump)+noise(n,.0009))
    return np.stack([x,y,zz+0*x],-1)
batches=[]
for idx,phi in enumerate(np.linspace(1.12,2*pi-1.12,24)):
    batches.append(wave(455,phi,.125,idx))
finish('长发 · 分层波浪',batches,.000181)
batches=[]
for idx,phi in enumerate(np.linspace(1.05,2*pi-1.05,20)):
    batches.append(wave(46,phi,.108,idx+.43,True))
finish('外层 · 离束飘丝',batches,.000137)

# Hairdresser's finishing sections: sculpt turning arcs explicitly where a solid
# curtain would hide behind the sleeves in the front silhouette.
def styled_lock(points, n, width, thickness, twist, side):
    centerline=catmull(points,t)[0]
    centerline[:,0]*=side
    tangent=unit(np.gradient(centerline,axis=0))
    lateral=unit(np.cross(tangent,np.broadcast_to([0.,-1.,.11],tangent.shape)))
    depth=unit(np.cross(tangent,lateral))
    a=(twist+.55*np.sin(t[0]*7.4+twist)+.60*t[0])[:,None]
    width_axis=lateral*np.cos(a)+depth*np.sin(a)
    depth_axis=depth*np.cos(a)-lateral*np.sin(a)
    twig=rng.integers(0,7,(n,1))
    offset=(twig-3)/3.65+rng.normal(0,.15,(n,1))
    section=np.sqrt(np.maximum(.06,1-np.minimum(.97,offset**2)))
    deep=rng.uniform(-1,1,(n,1))*section
    fan=(.18+.82*smooth(t/.18))*(1-.977*smooth((t-.66)/.34))
    cluster=smooth((t-.51)/.49)
    spread=width*fan*(offset+.15*np.sin(t*6+twig*.55))
    spread+=width*cluster*(.30*np.sin(twig*1.59)+.045*rng.normal(size=(n,1)))
    volume=thickness*fan*(deep+.31*np.sin(6.9*t+twig*.3))
    breakoff=cluster*width*(.91*np.sin(twig*2.43)+rng.normal(0,.09,(n,1)))
    q=centerline+spread[...,None]*width_axis+volume[...,None]*depth_axis+breakoff[...,None]*tangent
    return q

def mirrored_guides(curve,side,index):
    pts=np.array(curve,dtype=float)
    v=np.linspace(0,1,len(pts))
    # One side lifts and opens sooner. Avoid mirror-image ringlets.
    pts[:,0]+=(.010*side+.009*np.cos(v*6+index)) * np.sin(pi*v*.85)
    pts[:,1]+=.010*np.sin(v*6+.8*index)*v
    pts[:,2]+=(.020*side+.011*np.sin(index))*v**1.7
    return pts

outer=[
    [(.066,.038,1.752),(.090,.032,1.686),(.107,.047,1.605),(.157,.053,1.549),
     (.224,.062,1.501),(.247,.091,1.451),(.224,.119,1.410),(.174,.138,1.405),
     (.150,.146,1.380),(.178,.137,1.356),(.210,.122,1.367)],
    [(.057,.071,1.756),(.092,.076,1.671),(.107,.096,1.591),(.150,.113,1.527),
     (.207,.125,1.468),(.218,.149,1.413),(.181,.168,1.367),(.179,.176,1.323),
     (.227,.156,1.283),(.271,.139,1.259),(.282,.131,1.284)],
    [(.036,.098,1.750),(.076,.116,1.652),(.114,.139,1.545),(.170,.158,1.474),
     (.202,.175,1.398),(.175,.185,1.336),(.213,.171,1.281),(.274,.142,1.230),
     (.282,.119,1.179),(.251,.116,1.153),(.233,.118,1.165)],
    [(.078,.049,1.719),(.102,.039,1.643),(.122,.029,1.567),(.171,.037,1.518),
     (.211,.060,1.483),(.217,.089,1.449),(.189,.102,1.429),(.168,.100,1.436)],
    [(.075,.071,1.700),(.099,.086,1.625),(.119,.108,1.556),(.167,.133,1.481),
     (.176,.164,1.404),(.153,.174,1.334),(.199,.153,1.269),(.254,.132,1.227),
     (.261,.119,1.189),(.233,.117,1.171),(.217,.123,1.183)]]
cheek=[
    [(.024,.011,1.786),(.053,-.011,1.763),(.077,-.029,1.716),(.086,-.026,1.669),
     (.091,-.023,1.635),(.082,-.024,1.607),(.064,-.032,1.594),(.054,-.039,1.599)],
    [(.059,.019,1.755),(.083,-.008,1.704),(.089,-.012,1.643),(.079,-.010,1.588),
     (.074,-.024,1.539),(.091,-.047,1.495),(.089,-.068,1.454),(.070,-.078,1.429)],
    [(.072,.031,1.744),(.092,.010,1.691),(.097,.009,1.630),(.091,.012,1.573),
     (.109,-.004,1.530),(.132,-.021,1.502),(.149,-.039,1.497),(.155,-.048,1.507)]]
batches=[]
for side in (-1,1):
    for idx,pts in enumerate(outer):
        group=mirrored_guides(pts,side,idx)
        batches.append(styled_lock(group,430 if idx<3 else 175,.0118 if idx<3 else .0056,.0042,.66*idx,side))
        # Air gaps between the main wave and a few loose, longer filaments.
        extra=group.copy()
        u=np.linspace(0,1,len(extra))
        extra[:,0]+=.013*np.sin(u*pi)+.009*np.sin(3*pi*u)*u
        extra[:,2]+=.012*np.sin(4.1*u)*u
        batches.append(styled_lock(extra,29,.0028,.0011,.66*idx+.27,side))
    for idx,pts in enumerate(cheek):
        batches.append(styled_lock(pts,220 if idx<2 else 125,.0069 if idx<2 else .0048,.0024,.4*idx,side))
finish('鬓边与外卷 · 风中回梢',batches,.000158)
# A small whale-like crest remains legible through its individual tapered fibers.
pts=[(.005,.027,1.789),(-.012,.024,1.812),(-.046,.017,1.830),
     (-.091,.004,1.815),(-.125,-.002,1.779),(-.139,-.012,1.735),
     (-.133,-.018,1.703),(-.117,-.025,1.695)]
n=100
u=t*(1-rng.uniform(0,.047,(n,1)))
q=catmull(pts,u)
envelope=(.2+.8*np.sin(pi*t)**.6)
for k in range(3):
    q[:,:,k]+=envelope*(rng.normal(0,.0011,(n,1))+noise(n,.0005))+t**3*rng.normal(0,.0022,(n,1))
finish('鲸须翘发 · 细梢', [q], .000148)

for ob in list(old.objects)+[bpy.data.objects['16_Flyaway']]:
    ob['试衣可见']=ob['着装可见']=False

sys.path.insert(0,str(root))
from breeze import add_breeze
add_breeze(groom)
scene.frame_set(1)
show('dressed')
scene.render.hair_type='STRAND'
scene['发丝总数']=sum(len(o.data.curves) for o in groom.objects if o.type=='CURVES')
print('GROOM',scene['发丝总数'], flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·飘逸丝发.blend'),compress=True)
