"""Cut garment-space swatches from the supplied close-up and derive separate
pigment and weave maps. Each swatch is attached to a real sewn surface."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

here=Path(__file__).resolve().parent
tmp=here.parent/'work/tmp'
camera_response=np.load(here/'舞台色彩响应.npz')
ref=np.asarray(Image.open(here/'面料设定.png').convert('RGB'),dtype=np.float32)
tau=2*np.pi
def grid(w,h):
    return np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def sample(x,y):
    x,y=np.broadcast_arrays(x,y)
    return cv2.remap(ref,x.astype('f'),y.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def line(x,coordinates):
    x0,y0=np.array(coordinates).T
    return np.interp(x,x0,y0)
def save(path,rgb):
    Image.fromarray(np.uint8(np.clip(rgb+.5,0,255))).save(path)
def swatch(name,color,u,v,rough,metal=0):
    color=np.clip(color,0,255)
    save(tmp/('satin-target-'+name+'.png'),color)
    luma=color@[.27,.57,.16]/255
    warp=.55*np.cos(tau*(u*418+v*78))+.45*np.cos(tau*(u*107-v*257))
    pigment=np.maximum(0,235*(color/255)**1.075-3)
    if name+'_illum' in camera_response:
        d={k:camera_response[name+'_'+k] for k in ('display','paint','illum')}
        local=cv2.resize(d['illum'],(color.shape[1],color.shape[0]),interpolation=cv2.INTER_LINEAR)
        corrected=color/np.clip(local[:,:,None],.81,1.18)
        ceiling=d['display'][-1]-.5
        corrected*=np.minimum(1,(ceiling/np.maximum(1,corrected)).min(axis=-1))[:,:,None]
        for k in range(3):pigment[:,:,k]=np.interp(corrected[:,:,k],d['display'][:,k],d['paint'])
    save(here/(name+'.png'),pigment+warp[:,:,None]*.65)
    detail=np.stack([.48+.032*warp+.12*(luma-cv2.GaussianBlur(luma,(0,0),2)),
                     rough+.033*warp-.055*(luma-.55),np.broadcast_to(metal,u.shape)+.012],-1)
    save(here/(name+'-织纹.png'),detail*255)

def apron_coords(u,t):
    s=2*u-1
    x=189.15+(42.8+19.55*np.sin(t*np.pi/2)**1.1)*s+.48*np.sin(t*np.pi)
    y=36.7+2.8*(1-s*s)+t*(64+46.6*np.sqrt(np.maximum(0,1-s*s)))
    return x,y

u,v=grid(896,896)
x,y=apron_coords(u,v)
swatch('鲸纹围裙',sample(x,y),u,v,.62)

# Travel around the U-shaped apron seam from the left side of the waistband.
u,v=grid(208,1536)
q=np.linspace(0,1,550)
x1,y1=apron_coords(q*0,q)
x2,y2=apron_coords(q,q*0+1)
x3,y3=apron_coords(q*0+1,1-q)
edge=np.column_stack((np.r_[x1,x2[1:],x3[1:]],np.r_[y1,y2[1:],y3[1:]]))
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))]
curve=np.column_stack([np.interp(v[:,0]*arc[-1],arc,edge[:,k]) for k in range(2)])
tan=np.gradient(curve,axis=0);tan/=np.linalg.norm(tan,axis=1)[:,None]
out=np.stack([-tan[:,1],tan[:,0]],axis=1)
# The gathered border widens below the panel and narrows into each waist tie.
reach=(14.4+1.9*np.sin(np.pi*v))*(.22+.78*smooth(np.minimum(v,1-v)/.10))
border=curve[:,None,:]+out[:,None,:]*(1.+u*reach)[:,:,None]
raw=sample(border[:,:,0],border[:,:,1])
# The last sliver can contain the dark dress where the reference ruffle curls.
bad=(raw[:,:,0]<117)|(raw[:,:,2]-raw[:,:,0]>61)
raw=cv2.inpaint(np.uint8(np.clip(raw,0,255)),bad.astype('uint8'),3,cv2.INPAINT_TELEA).astype(float)
swatch('围裙荷叶',raw,u,v,.71)

u,v=grid(3072,768)
a=(u-.5)*tau
ph=14*a+.55*np.sin(3*a+.7)+.37*np.sin(5*a-1.1)+.63*(1-v)*np.sin(2*a+.6)+.24*v
panel=(ph/tau+.5)%1
# A complete piece of the actual embroidered border, rectified along its gold
# cord. Adjacent pleats use the two embroidered panels to either side.
panel_id=np.floor(ph/tau+.5).astype(int)
panel=np.where((panel_id%4)>=2,1-panel,panel)
xa=151.5+60.5*panel
xb=218+69.6*panel
gold_a=line(xa,[(151,198),(159,195.7),(169,196),(179,197.7),(188,199.7),(199,203),(208,205.3),(213,205)])
gold_b=line(xb,[(218,201.4),(225,198.2),(240,194.6),(255,191.5),(269,188.9),(278,187.9),(288,188.9)])
use_a=np.isin(panel_id%4,[0,3])
x=np.where(use_a,xa,xb)
gold=np.where(use_a,gold_a,gold_b)
y=gold+(v-.927)*np.where(v<.915,181,159)
border=sample(x,y)
# Rectify the inner and outer crossings of each repeat onto a common valley.
blend=smooth(np.where(use_a,1-panel,panel)/.074)
join=.5*(sample(212.,205+(v-.927)*169)+sample(218.,201.4+(v-.927)*169))
border=border*blend[:,:,None]+join*(1-blend[:,:,None])
ink=smooth((border[:,:,0]/np.maximum(1,border[:,:,2])-.56)/.43)
background=np.minimum(border,np.array([62.,61.,124.]))
border=background+(border-background)*(.70+.30*ink[:,:,None])
detail=border-cv2.GaussianBlur(border,(0,0),1.7)
border+=.68*detail
# Restrict source sampling to blue fabric below the apron and above the lining.
fabric_y=np.maximum(172,gold-22)
field=sample(x,fabric_y)
field=np.minimum(field,np.array([91,95,163]))
blue=np.array([49,45,111])*(1+.20*np.cos(ph-.52)-.18*np.cos(2*ph+.62))[:,:,None]
blue+=np.array([13,12,25])*np.exp(-(np.sin((ph+.85)/2)/.40)**2)[:,:,None]
field=blue*.74+field*.26
mix=smooth((v-.751)/.077)
dark=.62+.38*smooth(np.minimum(panel,1-panel)/.092)
field*=((1-smooth((v-.04)/.8))*.96+smooth((v-.04)/.8)*dark)[:,:,None]
color=field*(1-mix[:,:,None])+border*mix[:,:,None]
thread=smooth((border[:,:,0]-border[:,:,2]+19)/36)*mix
# Follow the actual embroidery around the visible front. The outer returns of
# each pleat use the repeat above where the supplied photograph is occluded.
front_x=line(u,[(.298,47),(.306,57),(.369,75),(.376,87),(.384,99),
    (.424,115),(.435,130),(.447,143),(.459,157),(.482,171),(.494,186),
    (.506,199),(.529,214),(.541,226),(.553,241),(.561,255),(.604,268),
    (.616,282),(.624,294),(.631,308),(.676,324),(.714,338)])
cord=line(front_x,[(47,180),(55,182),(65,184),(75,190),(84,194),(89,190),
    (94,187),(103,187),(118,190),(130,196),(144,203),(148,199),(156,196),
    (168,196),(184,199),(199,203),(209,205),(214,204),(220,199),(232,196),
    (247,193),(264,189),(278,188),(287,189),(292,193),(296,198),(307,194),
    (319,188),(327,184),(331,185),(338,182)])
src_y=cord+np.minimum(6.2,(v-.927)*216.)
trim=sample(front_x,src_y)
trim+=.36*(trim-cv2.GaussianBlur(trim,(0,0),1.8))
# Leave the inside edge of the turned facing in the darker blue of the fabric.
lip=smooth((v-.957)/.041)
trim=trim*(1-.48*lip[:,:,None])+np.array([31,29,63])*(.48*lip[:,:,None])
front=smooth((u-.301)/.055)*smooth((.71-u)/.055)*smooth((v-.77)/.060)
color+=front[:,:,None]*(trim-color)
front_thread=smooth((trim[:,:,0]-trim[:,:,2]+15)/32)
thread+=front*(front_thread-thread)
swatch('靛蓝绣缎',color,u,v,.60,.64*thread)

# Real hem samples retain the small occlusion shadows under the blue facing.
u,v=grid(2560,256)
a=(u-.5)*tau
ph=14*a+.55*np.sin(3*a+.7)+.37*np.sin(5*a-1.1)+.24
p=(ph/tau+.5)%1
p=np.where(np.floor(ph/tau+.5).astype(int)%2==0,p,1-p)
x=152+61*p
top=line(x,[(152,210.1),(163,208.7),(174,209.7),(185,212.4),(199,215.5),(209,216.5),(214,216.0)])
bottom=line(x,[(152,233.2),(158,236.2),(164,235.8),(167,233.7),(174,233.8),(184,235.6),(187,237.2),(190,238.8),(196,239.4),(201,237.7),(209,238.7),(214,239.2)])
alpha=smooth((v-.19)/.81)
white=sample(x,top+3.2+(bottom-top-6.8)*alpha)
clean=smooth((white[:,:,0]-98)/54)*smooth((62-white[:,:,2]+white[:,:,0])/28)
white=white*clean[:,:,None]+np.array([152,132,165])*(1-clean[:,:,None])
white=.75*white+.25*cv2.GaussianBlur(white,(0,0),3)
minor=32*a+.38*np.sin(ph-.35)+.43*np.cos(3*a)+.46*v
white*= (1+.060*np.cos(minor-.2)*v)[:,:,None]
swatch('月白外衬',white,u,v,.72)
swatch('淡紫内衬',white*.88+np.array([3.,0.,4.]),u,v,.77)

# The smooth waist band has a quite different horizontal bias from the apron.
u,v=grid(1024,128)
x=149+79*(.5+.5*np.sin(tau*(u-.25)))
y=21+13*v+2.3*np.sin(np.pi*(x-149)/79)
swatch('珍珠腰缎',sample(x,y),u,v,.59)

# A pinched loop viewed head-on exposes the folds on both returns.
u,v=grid(512,384)
x=146-16*v
y=31+(2.0+11.4*v)*np.sin(tau*u)+2.0*v*np.cos(tau*u)
swatch('腰侧缎结',sample(x,y),u,v,.64)

u,v=grid(1024,768)
# Cylindrical bishop sleeves run from the puff at v=0 to the wrist at v=1.
y=np.clip((v-.29)/.71,0,1)*91+3
left=line(y,[(0,85),(16,77),(37,69),(56,60),(76,48),(89,45),(96,47)])
right=line(y,[(0,122),(16,119),(36,116),(58,110),(77,97),(89,86),(96,78)])
along=.5+.47*np.sin((u-.5)*tau+.21*np.cos(v*3))
sleeve=sample(left+(right-left)*along,y)
sleeve=cv2.GaussianBlur(sleeve,(0,0),1.6)
plain=np.array([50,43,107])*(.91+.28*np.cos(6*tau*u+v*3)+.065*np.cos(11*tau*u-v*4))[:,:,None]
mix=.69*smooth((v-.26)/.20)*(1-.49*smooth((np.abs(u-.5)-.21)/.26))
swatch('靛青袖缎',sleeve*mix[:,:,None]+plain*(1-mix[:,:,None]),u,v,.65)

# A doubled strip of blue satin with gold woven down its two margins.
u,v=grid(256,384)
for name,loop in [('金缎袢',True),('金缎垂带',False)]:
    w=np.abs(np.sin(tau*(u-.13))) if loop else np.abs(2*u-1)
    wire=np.exp(-((w-(.82 if loop else .76))/.113)**4)
    silk=np.array([42,38,88])*(.86+.36*(1-w)+.11*np.cos(v*6.2+.4))[:,:,None]
    gilt=np.array([207,163,111])*(.90+.1*np.cos(tau*(u*2-v*.4)))[:,:,None]
    swatch(name,silk*(1-wire[:,:,None])+gilt*wire[:,:,None],u,v,.58,wire*.72)
