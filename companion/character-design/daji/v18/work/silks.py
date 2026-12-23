"""Bake original jacquard and gem colours in Blender's linear working space.
The material coordinates are the pattern pieces' local warp and weft.
No reference pixels or rendered sheets are copied onto the mesh.
"""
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
x,y=grid(768,1024)
wave=np.sin;pi=np.pi
rng=np.random.default_rng(734)
grain=1.85*wave(2*pi*(129*x+239*y))+1.4*wave(2*pi*(246*x-121*y))+rng.normal(size=x.shape)*1.65
edge=np.minimum(1-x,x)
shine=np.exp(-((x-.52-.19*wave(y*5.8))/.154)**2)
f=wave(18*x+2*wave(y*4)+.9*y)
bake('Satin',np.array([235,234,250])+(grain+.75*f+8.7*shine-9.2*np.exp(-edge*31)-5.2*np.cos(2*pi*y))[...,None])
bake('Indigo',np.array([31.,51.,119.])+(grain*.78+shine*8+f*2.8-13*np.exp(-edge*44)+6*wave(pi*y))[...,None]*[.7,1,1.74])
ripple=.023*np.sin(y*7)+.019*np.cos(17*y)
base=tone(y,[(0,(115,162,219)),(.24,(149,190,239)),(.64,(136,179,229)),(.95,(188,206,251)),(1,(220,224,255))])
edgeglow=np.exp(-edge*10)
bands=np.sin(23*(x+ripple)+y*6.9)
reflec=22*np.exp(-((x+ripple-.36+.119*wave(6*y))/.046)**2)+16*np.exp(-((x+ripple-.79+.083*wave(8*y))/.041)**2)
bake('Chiffon',base+(grain*1.2+9*bands+reflec+37*edgeglow)[...,None]*[1.25,.89,.48])
x,y=grid(256,256)
base=tone(y,[(0,(86,202,246)),(.16,(17,159,206)),(.51,(12,121,206)),(.72,(20,190,230)),(.91,(105,238,255)),(1,(251,252,255))])
bake('Topaz',base+(15*wave(38*x+5*y)+9*wave(62*x-2*y)+14*np.cos(13*x+7*y))[...,None])
bake('Pearl',tone(y,[(0,(196,192,226)),(.24,(214,210,239)),(.57,(250,241,245)),(.76,(255,252,248)),(1,(231,222,243))])+(4*np.cos(x*pi*4.))[...,None])
bake('Gold',np.array([245,187,99])+(np.sin(x*4*pi)*12+np.cos(x*2*pi+1.2)*9+wave(y*7.43)*6+np.cos(x*pi*8)*5)[...,None]*[.47,1.,1.18])
