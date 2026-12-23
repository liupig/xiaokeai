import bpy,numpy as np
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'runtime/textures'
def tone(a,stops):
 t,c=zip(*stops)
 return np.stack([np.interp(a,t,x) for x in zip(*c)],-1)
def bake(name,rgb):
 h,w=rgb.shape[:2]
 img=bpy.data.images.new(name+'_loom',width=w,height=h,alpha=False,float_buffer=False)
 img.colorspace_settings.name='sRGB'
 pixels=np.concatenate([np.clip(rgb[::-1]/255,0,1),np.ones((h,w,1))],axis=-1)
 img.pixels.foreach_set(np.ascontiguousarray(pixels,'f').ravel())
 img.file_format='PNG';img.filepath_raw=str(path/(name+'.png'));img.save()
def grid(w,h):
 y,x=np.mgrid[0:1:complex(0,h),0:1:complex(0,w)]
 return x,y
# New strand atlases for Daji. Warp the edge of the indigo tips along the hair grain.
x,v=grid(1024,1024)
S=np.sin;C=np.cos;E=np.exp;pi=np.pi
def smooth(z):
 a=np.clip(z,0,1);return a*a*(3-2*a)
p=2*pi*x
f=p+.131*S(2*p-4*v)+.028*S(8*p+6*v)+.009*S(23*p-5*v)+.003*C(61*p+7*v)
grain=6.7*S(19*f+v*2)+4.4*C(51*f-v*3)+4.8*C(122*f+5*v)+4.6*S(249*f-2*v)-10*np.maximum(0,C(67*f+2*v))**6
h=v+.021*C(7*f+v)+.009*S(51*f-3*v)+.031*S(3*p+6*v)+.006*C(131*f+3*v)
outer=tone(h,[(0,(13,19,60)),(.124,(31,43,98)),(.225,(65,83,151)),(.314,(133,147,198)),(.45,(195,194,224)),(.606,(229,222,239)),(.784,(217,214,235)),(1,(145,132,178))])
bake('FrostMantle',outer+grain[...,None]*(.41+.62*smooth(h/.42))[...,None]+np.maximum(0,C(11*f))[:,:,None]**6*[4,4,7])
u=abs(x-.492)*2
wall=tone(h,[(0,(16,24,65)),(.182,(36,48,105)),(.36,(79,78,131)),(.485,(134,113,156)),(.633,(185,151,181)),(.784,(204,167,186)),(1,(151,126,162))])
g=smooth((u-.548+.071*C(7*f+3*v)+.019*S(33*f))/.286)
inner=wall+(outer-wall)*g[...,None]
inner+=(-17*E(-((u-.52)/.174)**2)+13*E(-((u-.851)/.063)**2)+grain*.91)[...,None]*smooth(v/.36)[...,None]
bake('IrisDown',inner)
base=tone(h,[(0,(241,244,255)),(.175,(251,242,249)),(.357,(235,226,239)),(.51,(214,207,232)),(.733,(175,159,195)),(1,(121,106,156))])
bake('OpalFleece',base+grain[...,None]*[1.1,1,.88])
