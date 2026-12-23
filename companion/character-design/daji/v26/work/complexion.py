"""Pigment lookup over the existing uniform skin swatch. No new draw calls or UV seams."""
from localarms import *
from surface import ramp
def arm_coordinates(P,UV,W,B):
 uv=UV.copy()
 # Old rows 175 to 1023 have exactly the same RGB. Reserve a lower band
 # as a two-dimensional control for warmth and soft ambient occlusion.
 uv[:,1]=np.minimum(uv[:,1],.774)
 for s,k,scap in [(1,36,266),(-1,0,265)]:
  t,u,v,U,V=local(P*[s,1,1],B)
  support=np.asarray([sum(z for j,z in r if 42+k<=j<52+k or j==scap) for r in W])
  x,y,z=P.T;phi=np.arctan2(v,u);si=np.sin(phi);co=np.cos(phi)
  take=(support>.07)&(s*x>1.25)&(y>13.03)&(y<18.61)&(t<2.53)&(UV[:,1]>.174)
  strength=ramp(UV[:,1],.177,.222)*ramp(support,.22,.87)*ramp(t,-3.15,-2.4)*ramp(t,2.48,2.1)*ramp(y,13.06,13.36)
  def bell(c,h):return np.exp(-((t-c)/h)**2)
  warm=.255*bell(.01,.355)*(.75+.25*si)+.079*bell(-2.24,.49)+.085*bell(2.10,.31)
  recess=.150*np.maximum(0,-co)**2+.081*np.maximum(0.,si)**3+.092*bell(-1.97,.51)*np.maximum(0,-co)
  recess+=.056*bell(-.05,.226)*np.maximum(0.,-si)**4
  density=(warm+recess)*strength
  uv[take,0]=.05+.90*recess[take]/np.maximum(1.e-6,(warm+recess)[take])
  uv[take,1]=.825+.152*np.clip(density[take]/.54,0,1)
  assert np.all(UV[take,1]>.159)
 return uv
