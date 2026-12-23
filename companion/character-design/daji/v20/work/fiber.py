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
# A new cylindrical strand swatch baked in Blender. The lateral frequencies
# are periodic. UV arcs follow the strand centre, allowing directional light.
x,y=grid(2048,1024);s=np.sin;c=np.cos;pi=np.pi
p=2*pi*x
phi=p+.009*s(3*p+6*y)+.005*s(10*p-7*y)+.002*s(25*p+3*y)
h=y+.027*s(6*p+3*y)+.014*s(17*p)+.007*c(84*phi+2*y)
color=tone(h,[(0,(110,97,142)),(.12,(152,137,176)),(.236,(193,184,216)),(.365,(244,235,250)),(.434,(226,218,236)),(.552,(173,163,201)),(.724,(205,198,224)),(.866,(235,230,246)),(1,(164,169,211))])
f=5*s(86*phi+2*y)+5.4*c(214*phi-.75*y)+3.7*s(361*phi+3.1*y)+3.1*c(582*phi-2*y)
f+=9*s(23*phi-1.1*y)+4*c(58*phi+1.1*y)-23*np.maximum(0,c(68*phi+3*y))**10
f+=16*np.maximum(0,c(39*phi-1.42*y))**8-17*np.maximum(0,s(18*phi+1.71*y))**6
f+=15*np.exp(-((h-.332)/.018)**2)*(1+.78*c(79*phi))
bake('MoonSilk',color+f[...,None]*[1.31,1.26,1.10])
