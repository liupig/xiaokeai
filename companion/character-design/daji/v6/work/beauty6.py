"""Local procedural makeup, eye and tooth surface bakes for the V6 PMX and Blender materials."""
from face6 import *
from beauty5 import draw
from scipy.interpolate import LinearNDInterpolator
from PIL import Image
def save(col,name):
 Image.fromarray(np.clip(col,0,255).astype('uint8')).save(out/('textures/'+name+'.png'))
def eyeliner(C,x,y):
 a=abs(x);left=x<0
 def tint(col,w):
  nonlocal C
  C=draw(C,col,w)
 def bell(u,v,s,t):return G(a-u,s)*G(y-v,t)
 # Follow the actual asymmetric geometry on each side. Do not bake any part of an iris into skin.
 y=y-left*smooth(a,[(60,2.4),(90,3.26),(129,4.63),(181,5.3),(227,6.4),(265,8.58),(300,10.35),(330,12.09)])
 upper=smooth(a,[(56,285),(76,270),(97,247),(121,230),(148,219.8),(175,216),(198,213),(227,213),(242,214),(260,215),(276,216),(293,216),(310,214),(328,207)])
 lower=smooth(a,[(75,270),(104,266.9),(130,264.1),(168,266.1),(193,269.2),(214,270.5),(229,268),(242,263),(256,254),(268,242.5),(278,231.6),(300,218)])
 fold=smooth(a,[(67,257),(89,232),(117,214),(145,198),(169,191),(206,189),(228,192),(260,198),(286,202),(312,208)])
 falloff=sm(39,90,a)*sm(345,282,a)
 tint([251,205,197],.685*falloff*G(y-upper,37))
 tint([238,133,116],.213*falloff*G(y-upper+3,32))
 tint([186,102,87],.32*G(y-fold+1.6,6)*falloff)
 tint([255,224,195],.45*falloff*G(y-upper+10,7.77))
 tint([153,77,52],.35*falloff*G(y-upper,5.52))
 tint([191,105,65],.41*falloff*G(y-upper+6.7,3.42))
 tint([255,230,163],.96*G(y-upper+8.8,2.8)*G(a-167,49))
 tint([255,252,229],.95*G(y-upper+9,2.5)*G(a-164,18))
 tint([255,227,200],.63*G(y-upper+5,2.25)*G(a-185,75))
 tint([255,222,214],.3*G(y-upper+18,13)*G(a-160,90))
 tint([139,57,54],.28*bell(262,230,43,33))
 tint([229,154,136],.29*bell(207,276,93,21))
 tint([234,198,181],.56*falloff*G(y-lower-11,11))
 tint([131,55,40],.72*falloff*G(y-lower,7.7))
 tint([141,64,54],.48*falloff*G(y-lower+1.1,3.03))
 tint([161,78,57],.48*G(a-251,44)*G(y-lower-7.1,13.6))
 tint([255,212,181],.39*G(a-159,48)*G(y-lower-12.1,6.92))
 tint([173,88,79],.39*G(a-181,64)*G(y-lower-23,2.65))
 tint([214,131,115],.27*G(a-185,76)*G(y-lower-23,7.28))
 tint([168,66,54],.28*bell(90,264,10,5))
 tint([255,238,220],.81*bell(101,269,15,2.75))
 rng=np.random.default_rng(4632)
 for _ in range(29):
  u=rng.uniform(116,244)
  tint([255,255,225],rng.uniform(.55,.99)*G(a-u,rng.uniform(.68,2.6))*G(y-upper+rng.uniform(4.6,12.6),rng.uniform(.62,2.51)))
 tint([255,245,216],.82*G(y-upper+7.52,1.34)*G(a-179,45))
 tint([255,240,210],.72*G(y-upper+13.14,2.92)*G(a-168,21))
 tint([146,59,43],.34*G(y-lower-4.51,7.8)*G(a-231,57))
 tint([197,104,82],.27*G(y-lower-12,7.2)*G(a-193,71))
 tint([255,221,215],.32*G(a-87,19)*G(y-253,16))
 return C
def lips(C,x,y):
 # The seam of the lips is swept slightly towards screen right in the pose study.
 u=x-3.86;a=abs(u);y=y+.016*u
 def tint(c,w):
  nonlocal C
  C=draw(C,c,w)
 def spot(xx,yy,w,h):return G(u-xx,w)*G(y-yy,h)
 apex=smooth(a,[(0,491.3),(17,485.7),(23,485.6),(36,489.97),(51,497.22),(68,506.51),(81,512.94),(93,513.5),(102,512),(110,514.3)])
 high=smooth(a,[(0,517.98),(20,514.55),(30,514.26),(41,517.26),(49,519.74),(67,521.2),(79,521.56),(95,517.64),(102,514.65),(109,513.15)])
 low=smooth(a,[(0,524.49),(15,523.9),(29,522.45),(47,521.74),(67,522.1),(83,521.8),(100,516.2),(107,514.76)])
 bottom=smooth(a,[(0,567.61),(18,566.74),(37,562.14),(55,554.7),(72,544.18),(87,531.22),(102,516.48),(110,514)])
 span=sm(104,94,a)
 tint([255,210,203],.93*F(a,96)*F(y-528,55))
 tint([196,109,89],.37*spot(0,572.3,46,13.06))
 tint([145,69,49],.52*spot(0,573.55,36.12,7.12))
 tint([235,125,119],.38*spot(0,532,92,39))
 tint([224,120,120],.32*G(y-low-8,25)*F(a,91))
 tint([247,101,100],.92*sm(apex-5.75,apex+7,y)*sm(bottom+9.25,bottom-5.8,y)*span)
 tint([212,105,106],.93*sm(apex-3.8,apex+17.3,y)*sm(high+5,high-4,y)*span)
 tint([240,145,137],.69*G(y-apex-6.65,9.2)*F(a,56))
 tint([187,64,61],.64*G(y-high+4,8.4)*F(a,87))
 tint([160,57,54],.61*G(y-high,5.47)*span)
 tint([164,55,46],.61*G(y-low+.5,6.8)*span)
 tint([225,83,80],.68*G(y-low-7.21,8.2)*F(a,69))
 tint([243,83,90],.56*G(y-low-26.6,11.1)*F(a,48))
 tint([208,96,92],.36*G(y-bottom+1.2,5.25)*F(a,55))
 tint([115,39,24],.68*G(a-99,5.39)*G(y-515.9,3.3))
 tint([255,250,233],.92*G(y-apex+3,1.94)*G(a,14.7))
 tint([255,241,215],.77*G(y-apex+2,4.1)*G(a,11.21))
 # Faint folds follow the rounded lower lip. Highlights are broken into individual glints.
 noise=(np.sin(u*1.27+.07*y)+.51*np.sin(u*2.6-.3*y)+.6*np.sin(u*.53+.058*y))
 C+=noise[:,None]*np.array([2.91,3.93,3.74])*spot(0,544,50,14)[:,None]
 tint([255,174,172],.37*G(y-543+.012*a*a,3.72)*G(a,23.38))
 for px,py,w,h in [(-18,543,1.8,2.3),(-11.6,543.4,4.8,4.2),(-4,543.88,2.47,3.2),(8.5,543.47,3.15,3.53),(14,542.78,4.7,3.4),(20,540.58,2.94,2.35),(27,538.61,2.21,2.14)]:
  tint([255,251,243],.995*spot(px,py,w*.91,h*.92))
 # Diffuse the pigment at the corners. Strengthen the contact shadows around the lip aperture.
 tint([254,207,203],.39*G(a-73,30)*G(y-529,36))
 tint([255,228,223],.24*G(a-55,37)*G(y-489,14))
 tint([128,32,26],.55*G(y-high,2.91)*G(a-71,26))
 tint([102,31,20],.71*G(a-100,4.7)*G(y-515,3.4))
 tint([198,76,69],.28*G(a-27,28)*G(y-529,8.2))
 tint([255,197,194],.27*G(a,40)*G(y-564,5.1))
 tint([219,101,100],.48*G(a,43)*G(y-501,9.3))
 tint([230,114,124],.33*G(a,51)*G(y-552.67,9.1))
 tint([180,98,88],.45*G(a,33)*G(y-573,3.72))
 tint([255,239,216],.71*G(a,12)*G(y-apex+2.31,1.32))
 tint([244,199,193],.29*G(a-57,23)*G(y-542,15))
 return C
def face():
 size=2048
 image=np.asarray(Image.open(v5/'runtime/textures/Face.png').convert('RGB'),dtype='f').copy()
 _,_,p,f,w,uv,n,K=next(r for r in load('look.dat')[0] if r[0]=='Face_')
 x,y,z=plane(p);keep=(z<-.52)&(y>70)&(y<669)&(np.abs(x)<385)
 field=LinearNDInterpolator(uv[keep],np.c_[x[keep],y[keep]],fill_value=1e3)
 for j in range(376,1236,116):
  v,u=np.mgrid[j:j+116,318:1731]
  x,y=field((u+.5)/size,(v+.5)/size).transpose(2,0,1)
  for fn,mask in [(eyeliner,sm(38,80,abs(x))*sm(359,297,abs(x))*sm(146,187,y)*sm(330,284,y)),(lips,sm(151,94,abs(x))*sm(458,488,y)*sm(608,575,y))]:
   valid=mask>0;i,k=v[valid],u[valid]
   C=image[i,k];image[i,k]=mix(C,fn(C,x[valid],y[valid]),mask[valid,None])
 save(image,'Face')
def iris():
 y,x=np.mgrid[-1:1:768j,-1:1:768j];x*=1.325
 r=np.hypot(x,y);a=np.arctan2(y,x)
 g=[(-1,(30,10,9)),(-.38,(41,14,8)),(-.21,(75,28,6)),(-.08,(139,61,12)),(.034,(200,98,17)),(.255,(255,179,16)),(.49,(255,193,32)),(.62,(255,182,39)),(.84,(125,58,25)),(1,(63,32,27))]
 C=np.stack([smooth(y,[(v,w[i]) for v,w in g]) for i in range(3)],-1)
 lit=sm(-.1,.37,y)
 fuzz=np.sin(a*85+np.cos(a*19)+r*7)*9+np.sin(169*a+r*3.8)*8+np.sin(a*39-r*3.5)*10+np.sin(a*27+9*r)*13
 C+=fuzz[...,None]*sm(.29,.75,r)[...,None]
 C=draw(C,[255,197,8],.88*G(r-.47,.236)*lit)
 C=draw(C,[255,208,99],.48*G(r-.5,.062)*lit)
 C=draw(C,[161,89,44],.54*sm(.40,.81,r)*sm(-.15,.35,y))
 C=draw(C,[88,46,33],.78*sm(.695,.995,r))
 C=draw(C,[150,89,54],.44*G(y-.609,.094)*sm(.15,.51,r))
 C=draw(C,[255,193,16],.76*G(x,.36)*G(y-.364,.132))
 C=draw(C,[94,46,29],.39*G(y+.072,.145)*sm(.19,.48,abs(x)))
 C=draw(C,[51,22,20],sm(.876,.997,r))
 pupil=np.hypot((x+.023)*1.45,y+.101)+.35*abs(x+.023)
 C=draw(C,[37,11,8],sm(.402,.221,pupil))
 C=draw(C,[24,6,5],sm(.279,.19,pupil))
 C=draw(C,[63,23,12],.24*G(y+.13,.166))
 C=draw(C,[255,252,234],.995*sm(.108,.051,np.hypot((x-.146)*.87,y+.199)))
 C=draw(C,[255,238,202],.92*sm(.05,.022,np.hypot((x+.094),y+.196)))
 C=draw(C,[255,243,126],.6*sm(.062,.022,np.hypot(x-.271,y-.34)))
 for i in range(11):
  u=-.42+i*.086;v=.393+.16*np.sin(i*.321)
  C=draw(C,[255,240,131],.6*sm(.05,.014,np.hypot(x-u,y-v)))
 C=draw(C,[247,222,200],.69*G(abs(x)-.914,.128)*G(y-.032,.074))
 C=draw(C,[255,234,164],.53*G(abs(x)-.735,.10)*G(y-.278,.054))
 save(C,'Iris')
def whites():
 y,x=np.mgrid[312:376:384j,12:112:600j];a=abs(x)
 top=smooth(a,[(20,352),(32,347),(45,341.7),(58,337.2),(73,337.5),(83,338.47),(94,338.3),(106,336)])
 bot=smooth(a,[(20,352),(32,350.75),(47,350.65),(59,350.93),(71,350.07),(80,348.54),(88,345.3),(95,337.2)])
 C=np.zeros((*a.shape,3))+[242,228,234]
 C=draw(C,[190,130,119],.43*G(a-32,9)+.54*G(a-87,12))
 C=draw(C,[97,45,51],.56*sm(7.2,-1,y-top))
 C=draw(C,[166,90,82],.56*sm(2.7,-1,bot-y))
 C=draw(C,[183,91,76],.44*sm(41,30,a))
 C=draw(C,[255,255,251],.79*G(a-40,2.62)*G(y-347.7,1.09))
 C=draw(C,[255,238,219],.77*G(a-35.6,1.18)*G(y-348.36,.872))
 save(C,'White')
 y,x=np.mgrid[486:552:256j,-111:111:512j]
 C=np.zeros((*x.shape,3))+[248,223,212]
 C=draw(C,[222,175,184],G(y-518.4,7.21)*.91)
 C=draw(C,[147,69,74],.67*sm(29,56,abs(x))*G(y-519,7.12))
 C=draw(C,[183,123,122],.37*G(x,2.34)*G(y-521,6.1))
 save(C,'Teeth')
if __name__=='__main__':face();iris();whites()

def liner():
 y,x=np.mgrid[167:312:384j,52:352:768j]
 C=np.zeros((*x.shape,3))+[60,33,27]
 C=draw(C,[128,49,38],sm(139,65,x)*.8)
 C=draw(C,[40,19,12],sm(183,274,x)*.78)
 C=draw(C,[101,48,37],sm(246,258,y)*.87)
 C=draw(C,[179,89,70],sm(178,120,x)*sm(248,263,y)*.81)
 C=draw(C,[137,70,47],G(y-271,5.56)*G(x-171,55)*.42)
 C=draw(C,[84,28,17],G(y-260,7.16)*G(x-242,46)*.77)
 C=draw(C,[211,119,74],.68*G(y-254+.61*(x-266),1.26)*G(x-268,15.71))
 C=draw(C,[167,92,63],.81*G(y-267.5+.265*(x-239),1.05)*G(x-236,18))
 C=draw(C,[76,24,20],.43*G(x-112,23)*G(y-247,16))
 save(C,'Liner')
if __name__=='__main__':liner()
