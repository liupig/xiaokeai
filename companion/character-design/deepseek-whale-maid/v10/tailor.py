"""Recut the sleeveless yoke, pleated bib and bishop sleeves on the V9 fitted donor."""
from pathlib import Path
import sys
import bpy
import numpy as np
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/'v6')]
from sewing import *
from foundation import show

oldset=bpy.data.collections['靛蓝女仆 · 衣装裁片']
for ob in oldset.objects:
    if ob.name.startswith(('01_','06_','07_','08_','09_','10_','11_','13_','14_','15_','缝扣','领结镶石','袖扣')):
        ob['上版上衣']=True
        ob['着装可见']=False
show('dressed')
navy=fabric('靛青 · 哑光斜纹',(.033,.031,.163),.52,.055)
lapis=fabric('海蓝 · 真丝泡袖',(.044,.034,.188),.40,.105)
velvet=fabric('深靛 · 罗纹腰片',(.026,.028,.127),.53,.045)
binding=fabric('靛蓝 · 细包条',(.048,.052,.155),.47,.12)
white=fabric('珍珠白 · 密褶细棉',(.535,.445,.555),.64,.08)
lace=fabric('藕白 · 细棉荷叶',(.65,.531,.621),.56,.11)
silk=fabric('浅薰衣草 · 细缎',(.555,.448,.557),.46,.13)
seam=fabric('淡紫灰 · 压线',(.41,.339,.458),.58,.08)
bow=fabric('深靛 · 领结缎带',(.031,.035,.145),.36,.095)
gold=fabric('香槟金 · 纽扣边',(.48,.264,.098),.32,.03,.63)
gold_in=fabric('古金 · 珐琅扣心',(.286,.157,.062),.40,.02,.43)
gem=fabric('孔雀蓝 · 领针',(.012,.12,.34),.20,.01,.38)
torso,armR,armL=skin_bvh()
zs=np.linspace(1.239,1.565,151)
angles=np.linspace(0,tau,180,endpoint=False)
zk=[1.239,1.270,1.303,1.333,1.354,1.386,1.420,1.452,1.482,1.509,1.527,1.536,1.548,1.557,1.565]
width=[.083,.082,.079,.082,.094,.109,.113,.111,.108,.106,.102,.096,.066,.039,.035]
front=[-.062,-.063,-.064,-.069,-.081,-.1035,-.107,-.096,-.067,-.029,-.001,.012,.017,.017,.016]
rear=[.073,.072,.076,.082,.086,.092,.103,.112,.118,.116,.111,.108,.102,.090,.083]
def profile(z):
    fr=interp(z,zk,front);bk=interp(z,zk,rear)
    return interp(z,zk,width),(fr+bk)/2,(bk-fr)/2
rx,cy,ry=profile(zs)
raw=section_table(torso,zs,angles,zs*0,cy,.173)
# Ease the cloth over the paired bust points and protect the armhole from high-frequency skin triangles.
reach=raw.copy()
for _ in range(5):
    e=np.pad(reach,((1,1),(0,0)),mode='edge')
    avg=(e[:-2]+e[2:]+np.roll(reach,1,1)+np.roll(reach,-1,1))*.25
    reach=np.maximum(raw,.40*reach+.60*avg)
def shell(a,z,gap=0):
    rx,cy,ry=profile(z)
    dx=rx*np.sin(a);dy=-ry*np.cos(a)
    theta=np.arctan2(dx,-dy);rad=np.hypot(dx,dy)
    allowance=.0065+.065*smooth((z-1.319)/.033)*smooth((1.552-z)/.022)
    need=np.minimum(periodic_sample(reach,z,theta,zs)+.0034,rad+allowance)
    rr=(rad+need+np.sqrt((rad-need)**2+.0018**2))*.5+gap
    return xyz(rr*np.sin(theta),cy-rr*np.cos(theta),z)
def front_y(x,z,gap=0):
    x,z=np.broadcast_arrays(x,z)
    low=np.zeros_like(x);high=low+np.pi/2
    for _ in range(16):
        a=(low+high)*.5
        too=shell(a,z)[...,0]>abs(x)
        high=np.where(too,a,high);low=np.where(too,low,a)
    return shell((low+high)*.5,z,gap)[...,1]
def top(a):return 1.518+.031*np.sin(a)**2+.008*np.maximum(-np.cos(a),0)
arm_span=.51
def rim(phi):
    # Closed armscye: front edge, shoulder ridge and back edge share a sewn boundary.
    return np.pi/2+arm_span*np.sin(phi),1.460+.067*np.cos(phi)

for side in (-1,1):
    for i,(a0,a1) in enumerate([(0,np.pi/2-arm_span),(np.pi/2+arm_span,np.pi)]):
        t,u=grid(114,50);a=(a0+(a1-a0)*u)*side
        patch(f'侧身与肩桥 {side} {i}',shell(a,1.253+t*(top(a)-1.253)),navy,'bodice',side>0)
    for upper in (False,True):
        t,u=grid(66,104)
        a=(np.pi/2-arm_span*np.cos(np.pi*u))*side
        extent=.067*np.sin(np.pi*u)
        bottom=1.460+extent if upper else 1.253
        high=top(a) if upper else 1.460-extent
        patch(f'袖窿侧片 {side} {upper}',shell(a,bottom+t*(high-bottom)),navy,'bodice',side>0)
    phi=np.linspace(0,tau,241)
    a,z=rim(phi)
    tube(f'袖窿滚条 {side}',shell(a*side,z,.0011),.0018,binding,'bodice')
    # A cotton facing turns under the outside frill and covers the side of
    # the bust up to the actual deltoid. Its cut edge also reads in profile.
    phase,w=grid(202,24);phase=phase*tau
    a,z=rim(phase)
    a-=w*.34*np.sin(phase)
    z-=w*.018*np.cos(phase)
    facing=shell(side*a,z,.002+.0013*w*np.cos(18*phase+.4*w))
    patch(f'袖窿 · 斜裁内贴 {side}',facing,silk,'bodice')
    tube(f'袖窿内牙边 {side}',facing[:,-1],.00076,lace,'bodice')
    # Gather a cotton frill onto the top two thirds of the armscye, widening it at the shoulder.
    t,w=grid(200,25);phi=-2.90+5.80*t
    a,z=rim(phi);a*=side
    edge=shell(a,z,.0009)
    extent=np.maximum(0,np.sin(t*np.pi))**.65
    r=(.034*extent+.003)*(1-.53*np.exp(-(phi/.60)**2))
    folds=np.cos(2*np.pi*(10.5*t+.16*np.sin(2*np.pi*t))+.39*w)
    turn=np.cos(phi)
    edge[:,:,0]+=side*w*r*(.96+.04*turn+.07*folds)
    edge[:,:,1]+=w*r*(.58*np.sin(phi)+(.17+.12*abs(np.sin(phi)))*folds)
    edge[:,:,2]+=w*r*(.11+.10*turn+.14*folds)+.0016*np.sin(2*np.pi*w)*extent
    frill=patch(f'肩顶 · 扇褶 {side}',edge,lace,'bodice')
    cloth_value(frill,.94+.13*w*folds)
    tube(f'肩荷叶细卷边 {side}',edge[:,-1],.00055,silk,'bodice')

def bib(t,u):
    f=2*u-1
    bottom=1.343-.0065*f*f
    high=1.517-.002*f*f
    z=bottom+(high-bottom)*t
    w=interp(z,[1.337,1.355,1.393,1.423,1.46,1.494,1.52,1.537],
              [.060,.075,.090,.091,.078,.059,.034,.028])
    x=f*w
    edge=np.sin(np.pi*u)**.43
    # Seven stitched pin tucks on each side of the central button stand.
    phase=np.pi*(6.0*f+.17*np.sin(np.pi*t)*f)
    fold=(.5+.5*np.cos(2*phase))**3
    depth=.0025+edge*(.0031*np.sin(t*np.pi)+.00135*fold)
    y=front_y(x,z)-depth
    return xyz(x,y,z)
t,u=grid(108,215)
panel=bib(t,u)
patch('白胸襟 · 纵向细褶',panel,white,'bodice',True)
for i in (0,-1):
    tube('胸襟侧嵌条 '+str(i),panel[:,i],.00145,binding,'bodice')
tube('胸襟下方嵌条',panel[0],.00125,binding,'bodice')
t,u=grid(76,16);z=1.342+.172*t
x=(2*u-1)*.0085
placket=xyz(x,front_y(x,z)-.0083-.0012*np.sin(np.pi*u),z)
patch('胸襟 · 白色门襟',placket,lace,'bodice',True)
for i in (1,-2):
    tube('门襟双针 '+str(i),placket[:,i],.00045,seam,'bodice')
# Short gathered ruffles beside the button stand are sewn to the bib itself.
for side in (-1,1):
    t,u=grid(150,18)
    z=1.344+.140*t
    x=side*(.0084+.0065*u)
    wave=np.cos(tau*(13.6*t+.09*np.sin(t*tau)))
    q=xyz(x,front_y(x,z)-.0069-u*(.001+.0015*wave),z+u*.00125*wave)
    patch(f'门襟 · 碎褶花边 {side}',q,white,'bodice',True)
# The contoured waist cincher wraps below the white bib.
t,u=grid(48,170);a=(u-.5)*tau
z=1.268+t*(.075-.009*np.sin(a)**2)
ripple=.0027*np.cos(2.8*np.pi*t+2.0*np.sin(3*a))*(.48+.52*np.cos(2*a)**4)*np.sin(np.pi*t)
basque=shell(a,z,.0022+.0014*np.cos(6*a)**4+ripple)
patch('深靛 · 四扣腰片',basque,velvet,'bodice',True)
tube('腰片上滚边',basque[-1],.0015,binding,'bodice')
for aa in (-.89,.89,-1.70,1.70):
    z=np.linspace(1.268,1.340,52)
    tube('腰片拼缝 '+str(aa),shell(z*0+aa,z,.003),.00095,binding,'bodice')
# Joined pearl collar with shaped forward-facing leaves.
t,u=grid(24,128);a=(u-.5)*tau
z=1.508+t*(.038-.017*np.maximum(0,np.cos(a))**4)
q=shell(a,z,.0031)
# Pull the collar onto the neck, above the shoulder yoke, using true neck sections.
def collar(a,z,extra=0):
    c=.056
    rr=.047+.018*smooth((1.546-z)/.033)
    ry=.041+.031*smooth((1.546-z)/.033)
    x=(rr+extra)*np.sin(a);y=c-(ry+extra)*np.cos(a)
    overlap=smooth((1.531-z)/.010)*smooth((np.cos(a)-.22)/.54)
    y+=overlap*np.minimum(0,front_y(x,z)-.0025-extra-y)
    return xyz(x,y,z)
patch('象牙白 · 立领',collar(a,z),white,'Chest',True)
for side in (-1,1):
    t,u=grid(32,57);a=side*(.16+.11*t+1.80*u)
    high=1.548-.015*np.maximum(0,np.cos(a))**3
    bottom=1.511-.007*np.exp(-((u-.21)/.20)**2)+.007*u
    z=high*(1-t)+bottom*t
    leaf=collar(a,z,.0015+.004*t)
    leaf[:,:,1]-=.0028*t**1.6*np.maximum(np.cos(a),0)
    patch(f'翻领尖 {side}',leaf,lace,'Chest')
    tube(f'翻领压边 {side}',leaf[-1],.00065,silk,'Chest')

# Ribbon loops fold forward at the outer edges and open into two sharply cut tails.
bpy.context.view_layer.update()
collar_parts=[o for o in pieces.objects if o.name.startswith(('翻领','象牙白','门襟','胸襟 · 白色门襟'))]
collar_trees=[BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get()) for o in collar_parts]
def seat_loop(points):
    clearance=np.zeros(len(points))
    for i,row in enumerate(points):
        for x,y,z in row:
            for tree in collar_trees:
                hit=tree.ray_cast((x,-.30,z),(0,1,0))[0]
                if hit is not None:clearance[i]=max(clearance[i],y-hit.y+.0018)
    # Shape the whole cross section together to keep the opening in each ribbon.
    padding=clearance.copy()
    for _ in range(4):
        padded=np.pad(padding,1,mode='edge')
        padding=np.maximum(clearance,.4*padding+.3*(padded[2:]+padded[:-2]))
    points[:,:,1]-=padding[:,None]
    return padding[0]
pin_offset=0
for side in (-1,1):
    t,u=grid(50,47)
    phi=u*tau
    x=side*(.003+.048*t-.003*t**4*(1-np.cos(phi)))
    half=.004+.0105*np.sin(.56*np.pi*t)
    z=1.497+.004*t+half*np.sin(phi)+.0018*np.sin(2*phi+.4)*t
    fan=.0043*(np.sin(np.pi*t)**.66)*np.cos(2.15*np.pi*np.sin(phi)+.47*t)
    y=front_y(x,z)-.017-.008*np.cos(phi)-fan
    loop=xyz(x,y,z)
    pin_offset=max(pin_offset,seat_loop(loop))
    patch(f'领结 · 双耳 {side}',loop,bow,'Chest')
    t,u=grid(60,25)
    f=2*u-1
    x=side*(.004+.039*t+f*(.0035+.0065*t))
    z=1.499-.044*t+.004*f*t**4+.003*np.maximum(0,1-abs(f)*2)*t**5
    y=front_y(x,z)-.0118-.0035*np.cos(f*2.2)*np.sin(np.pi*t)
    tails=xyz(x,y,z)
    patch(f'领结 · 斜裁燕尾 {side}',tails,bow,'Chest')
    for fraction in (.86,.93):
        tube(f'燕尾金线 {side} {fraction}',tails[int((len(tails)-1)*fraction)],.00058,gold,'Chest')

def disc(name,x,y,z,r,depth,material,bind):
    t,u=grid(19,43)
    theta=.0002+(np.pi-.0004)*t
    return patch(name,xyz(x+r*np.sin(theta)*np.cos(tau*u),y-depth*np.cos(theta),z+r*np.sin(theta)*np.sin(tau*u)),material,bind)
def button(name,x,y,z,r,bind='bodice'):
    disc(name+' 扣身',x,y,z,r,r*.38,gold_in,bind)
    theta=np.linspace(0,tau,65);curve=xyz(x+r*.82*np.cos(theta),theta*0+y-r*.29,z+r*.82*np.sin(theta))
    tube(name+' 锻金边',curve,.00048 if r<.005 else .00078,gold,bind)
    disc(name+' 扣芯',x,y-r*.32,z,r*.35,r*.13,gold,bind)
for i,z in enumerate((1.471,1.442,1.409,1.359)):
    button('襟扣 '+str(i),0,float(front_y(0.,z))-.0108,z,.0036)
for x in (-.032,.032):
    for z in (1.320,1.286):
        button(f'腰扣 {x} {z}',x,float(front_y(x,z))-.0045,z,.0069)
pin=float(front_y(0.,1.497))-.023-pin_offset
disc('领结 · 金托',0,pin,1.497,.0083,.0048,gold,'Chest')
disc('领结 · 蓝宝石',0,pin-.0042,1.497,.0057,.0038,gem,'Chest')

# Use the existing fitted sash as the physical support for a clean folded ribbon.
old=bpy.data.objects['06_腰封']
ev=old.evaluated_get(bpy.context.evaluated_depsgraph_get())
t,u=grid(30,132)
a=(u-.5)*tau
z=1.239+.036*t+.0015*np.sin(a)**2-.0009*np.cos(2*a)*np.sin(np.pi*t)
rise=.0016*np.cos(t*tau*1.48+1.9*np.cos(a*2)+.8*np.sin(a*3)*t)
sash=shell(a,z,.0092+rise)
patch('珍珠缎 · 褶腰带',sash,silk,'Spine')
for row in (0,-1):tube('缎带卷边 '+str(row),sash[row],.00068,lace,'Spine')

# Each side bow is pinched at the sash and opens rearwards. The outer return
# curves back into the same seam so the profile also has a finished bow.
for side in (-1,1):
    t,u=grid(60,63);phi=u*tau
    xx=side*(.076+.043*np.sin(.52*np.pi*t)+.004*t*np.cos(phi))
    yy=.013+.071*t+.014*np.cos(phi)*t+.010*np.cos(2.65*np.pi*np.sin(phi)+.5*t)*np.sin(t*np.pi*.9)
    zz=1.258+.004*t+(.004+.027*t**.82)*np.sin(phi)+.002*t*np.sin(2*phi)
    patch('腰侧 · 折缎结 '+str(side),xyz(xx,yy,zz),silk,'Spine')
from sleeves import make_sleeves
make_sleeves(armR,armL,lapis,lace,silk,binding,gold,button)
show('dressed')
scene['上衣裁片数']=len(pieces.objects)
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·上衣精修.blend'),compress=True)
