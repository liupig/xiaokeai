"""Generate only the four *new* swim cloth swatches in Blender. Coordinates
match the warp and weft in swim.py. Existing artwork is left intact."""
from pathlib import Path
exec((Path(__file__).parent/'silks.py').read_text('utf-8-sig').split("bake('Satin'")[0])
S=np.sin;C=np.cos;E=np.exp
def bell(z,w):return E(-(z/w)**2)
def cloth(c,m):
 return c+m[...,None]*np.array([.985,.953,.851])
# Silvery-white gathered cup; value ridges and their reflected lilac shadows
# follow the three true pleats cut in the pattern, broadening into the shell.
v=grain*.93+2.6*S(12*x+4*y)+7*shine
for rate,w in [(.155,.063),(.418,.079),(.816,.094)]:
 arc=rate*(1-E(-3.23*x))+.086*x
 q=(y-arc)/(w*(.39+.95*x))
 v+=(11*bell(q,.86)-14*bell(q+.99,.69)+4*bell(q-.92,1.21))*(1-x)**1.26
v+=11*S(x*38-y*4)*y**2.33-16*E(-x*17)-17*E(-y*8)
v+=(8*bell(x-.21-.135*y,.072)-7*bell(x-.31-.135*y,.06))*S(y*pi)
bake('Porcelain',cloth(tone(y,[(0,(205,204,231)),(.17,(222,220,242)),(.57,(243,240,251)),(.93,(237,234,246)),(1,(214,210,231))]),v))
# Side panels. Small silk damask within the broader diagonal folds.
q=x*7.5-y*11
v=grain*.92+6*C(q-2)+4*S(q*2.1+.62)+13*bell(y-.215-.5*x,.062)-9*bell(y-.16-.425*x,.043)
v+=2.1*S(61*x-43*y)*S(48*x+54*y)
bake('Plisse',cloth(tone(y,[(0,(196,195,224)),(.15,(227,224,241)),(.48,(245,242,250)),(.84,(226,225,240)),(1,(248,241,249))]),v))
# The indigo facing tapers at both ends. The violet edge is slightly lifted.
v=grain*.66+3*S(14*y+7*x)+11*bell(x-.53+.2*S(4*y),.16)-9*E(-edge*41)
bake('Lapis',tone(y,[(0,(19,29,68)),(.21,(26,42,92)),(.57,(39,62,132)),(.73,(45,71,146)),(1,(18,30,82))])+v[...,None]*[.76,1,1.38])
# Tonal wave motif on the deep blue front and back. Keep the middle quiet.
r=abs(x-.5)*2
arc=y+.188*r*r
jacquard=(np.cos(62*arc-19*r)+.48*np.cos(60*arc+35*r)+.75*np.cos(139*arc-41*r))
v=grain*.792+2.6*jacquard*r**1.76+15*bell(r-.845+.26*(y-.64),.106)*bell(y-.41,.39)-8*E(-edge*22)
v+=9*S(22*arc+5*r)*y**2*bell(r-.8,.33)+2*S(6*x+2*y)
# Self-coloured small fan repeat. The rib spacing is tighter at the fitted hem.
# These dye changes are subdued under direct front light.
a=x*14;b=(y+.115*(r**1.34))*11
dist=np.minimum(np.hypot((a+.5)%1-.5,b%1),np.hypot(a%1-.5,(b+.5)%1))
repeat=(bell(dist-.389,.023)+.65*bell(dist-.289,.021)+.35*bell(dist-.19,.018))
v+=repeat*(4.6+2.8*r)+3.2*bell(y-.36,.25)
bake('Pelagic',tone(y,[(0,(25,36,75)),(.27,(32,47,106)),(.58,(35,55,124)),(.82,(35,54,118)),(1,(23,34,76))])+v[...,None]*[.81,.98,1.34])
