# Parametric cosmetics and real irises in the skinned mesh UV domains.
from shape import *
def makeup(rgb,x,y):
 def bell(t):return np.exp(-t*t)
 def tint(col,w):
  nonlocal rgb
  rgb=mix(rgb,np.array(col),np.clip(w,0,1)[...,None])
 q=np.abs(x-.5);u=(x-.5)/.052;v=y-.507+.0048*u*u
 tint([249,213,202],.78*bell((y-.5)/.048)*bell(u*.75))
 # the seam of the mouth runs through V=.507, with an upper lip at V=.485
 span=np.maximum(.045,1-np.abs(u)**1.66)
 bow=.014+.008*bell((np.abs(u)-.297)/.251)
 mask=sm(1.14,.97,np.abs(u))
 tint([175,65,63],.883*mask*sm(-bow*span-.003,-bow*span+.003,v)*sm(.009,-.002,v))
 tint([230,117,117],.938*mask*sm(.018*span+.004,.017*span-.003,v)*sm(-.002,.006,v))
 tint([137,53,63],.79*mask*bell(v/.003))
 tint([255,215,192],.75*mask*bell((v+.009)/.002)*bell((np.abs(u)-.31)/.17))
 tint([255,239,226],.95*mask*bell((v-.008)/.002)*bell((u+.075)/.253))
 tint([255,250,236],.84*mask*bell((v-.009)/.0019)*bell((u-.29)/.059))
 tint([187,96,84],.135*bell((q-.024)/.01)*bell((y-.411)/.011))
 tint([136,68,67],.287*bell((q-.022)/.007)*bell((y-.421)/.0049))
 tint([255,245,228],.817*bell(q/.009)*bell((y-.403)/.004))
 tint([181,115,107],.36*bell((y-.55)/.01)*bell(q/.031))
 tint([162,72,69],.316*bell((q-.149)/.077)*bell((y-.302)/.02))
 tint([222,136,114],.23*bell((q-.123)/.071)*bell((y-.281)/.019))
 tint([255,216,154],.546*bell((q-.134)/.038)*bell((y-.293)/.005))
 tint([244,148,138],.2*bell((q-.168)/.061)*bell((y-.38)/.031))
 tint([253,243,231],.257*bell((q-.16)/.028)*bell((y-.362)/.012))
 rgb+=np.random.default_rng(890).normal(0,.94,x.shape)[...,None]
 return rgb
def amber(x,y):
 a=np.arctan2(y,1.325*x);r=np.hypot(x*1.325,y)
 from design import color
 C=color(y,[(-1,(42,16,20)),(-.235,(103,46,18)),(.02,(191,95,14)),(.386,(254,174,41)),(.762,(255,216,128)),(1,(133,64,28))])
 rings=np.sin(a*89+np.cos(a*18)+r*8)*14+np.sin(171*a+r*3.8)*16+np.sin(a*46-r*4)*12+np.sin(a*26+8*r)*18
 C+=rings[...,None]*sm(.19,.451,r)[...,None]
 C=mix(C,[255,232,146],(.499*np.exp(-((r-.436)/.094)**2)*sm(-.41,.397,y))[...,None])
 C=mix(C,[57,23,21],sm(.714,.978,r)[...,None])
 C=mix(C,[51,18,20],sm(.337,.238,np.hypot(x*1.826,y+.033))[...,None])
 C=mix(C,[255,254,248],(.952*sm(.112,.071,np.hypot((x+.177)*1.46,y+.124))+.951*sm(.057,.042,np.hypot((x-.29)*1.46,y-.23)))[...,None])
 for i in range(11):
  u=-.322+i*.058;v=.293+.18*np.sin(i*.31)
  C=mix(C,[255,249,215],(.67*sm(.028,.014,np.hypot((x-u)*1.46,y-v)))[...,None])
 return C
