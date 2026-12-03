"""Paint silk grain, shadow between pleats, couched vine embroidery and its cord."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

here=Path(__file__).resolve().parent
w,h=4096,1024
u=(np.arange(w)[None,:]+.5)/w
t=(np.arange(h)[:,None]+.5)/h
a=(u-.5)*2*np.pi
phi=14*a+.55*np.sin(3*a+.7)+.37*np.sin(5*a-1.1)+.63*(1-t)*np.sin(2*a+.6)+.24*t
exposure=np.clip((t-.035)/.68,0,1)**.78
valley=(.5-.5*np.cos(phi-.36))**2
gloss=np.exp(-((np.sin((phi+.77)/2))/.40)**2)
shade=1+exposure*(.21*gloss-.35*valley+.052*np.cos(phi-.7))
weave=.45*np.cos(2*np.pi*(u*811+t*67))+.55*np.cos(2*np.pi*(u*337-t*251))
figured=(.5+.5*np.cos(18*a+2.4*np.sin(4*np.pi*t)))**9*(.5+.5*np.cos(t*23-2*a))**6
cloth=np.array([48.5,51,115])*(shade+.022*weave+.036*figured)[:,:,None]
cloth*=1-.15*np.clip((t-.949)/.016,0,1)[:,:,None]
emb=Image.new('L',(w,h)); d=ImageDraw.Draw(emb)
repeats=24
unit=w/repeats
for i in range(-1,repeats+1):
    def curve(points,thick=2,ink=196):
        q=np.array(points,dtype=float);s=np.linspace(0,1,36)[:,None]
        xy=q[0]*(1-s)**3+3*q[1]*s*(1-s)**2+3*q[2]*s*s*(1-s)+q[3]*s**3
        xy[:,0]=(i+xy[:,0])*unit
        xy[:,1]=(.887-xy[:,1]*.090)*h
        d.line([tuple(p) for p in xy],width=thick,fill=ink,joint='curve')
    def dot(x,y,size):
        x=(i+x)*unit;y=(.887-y*.09)*h
        d.ellipse((x-size,y-size,x+size,y+size),fill=195)
    # A stem with two curled leaves, joined to the next by a low festoon.
    curve([(0,.12),(.14,-.04),(.23,.13),(.36,.30)])
    curve([(.36,.30),(.48,.49),(.52,.30),(.46,.25)],2,164)
    curve([(.36,.30),(.55,.20),(.66,-.02),(1,.12)])
    for sign in [-1,1]:
        def side(points):return [(.50+sign*x,y) for x,y in points]
        curve(side([(0,.16),(.06,.34),(.25,.38),(.22,.54)]))
        curve(side([(.22,.54),(.15,.55),(.13,.39),(.09,.33)]),1,170)
        curve(side([(0,.30),(.025,.44),(.12,.56),(.09,.69)]))
        curve(side([(.09,.69),(.025,.64),(.02,.52),(0,.43)]),1)
        dot(.5+sign*.28,.59,1.55)
    curve([(.5,.10),(.49,.37),(.51,.69),(.50,.82)])
    curve([(.5,.82),(.43,.83),(.48,.91),(.50,.96)],2)
    curve([(.50,.96),(.52,.91),(.57,.84),(.50,.82)],2)
    dot(.50,1.05,2.2);dot(.5,.0,1.6)
    dot(.02,.19,1.5)
thread=np.asarray(emb,dtype='f')/255
cord=.93*np.exp(-((t-.944)/.0055)**4)
wire=np.maximum(thread,cord)
gold=np.array([203,160,112])*(.88+.10*np.cos(2*np.pi*(u*706+t*32)))[:,:,None]*(.79+.21*shade[:,:,None])
cloth=cloth*(1-wire[:,:,None])+gold*wire[:,:,None]
grain=np.stack([.46+.044*weave+.22*wire,.78+.044*weave-.26*wire,.035+.78*wire+weave*0],axis=-1)
Image.fromarray(np.uint8(np.clip(cloth,0,255))).save(here/'靛蓝裙褶.png')
Image.fromarray(np.uint8(np.clip(grain*255,0,255))).save(here/'锦面织纹.png')
