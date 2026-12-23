"""Bake the parametric face material in the neutral face mesh's UVs."""
from face5 import *
from PIL import Image
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
def draw(c,co,t):return mix(c,np.array(co),sat(t)[...,None])
def tonal(c,x,y):
 a=np.abs(x)
 def tint(col,w):
  nonlocal c
  c=draw(c,col,w)
 def spot(u,v,s,t):return G(a-u,s)*G(y-v,t)
 # Warm skin at the centre of the face. Hues continue to the ear and jaw at the sides.
 tint([255,211,202],.55*G(a,103)*F(y-384,99))
 tint([253,209,203],F(a,43)*F(y-417,52))
 tint([245,158,156],.24*spot(68,375,34,19))
 tint([252,148,133],.157*spot(79,361,31,12))
 tint([255,241,226],.43*spot(48,384,19,9))
 tint([245,141,131],.18*spot(87,343,18,29))
 tint([255,241,228],.35*spot(1,472,19,10))
 # Rosewood orbital and a fine gold line on the mobile lid.
 lash=smooth(a,[(20,349),(33,342),(45,336.2),(56,332.2),(66,331.1),(78,331.2),(88,332.8),(97,333.4),(111,328.7)])
 fold=smooth(a,[(20,349),(34,335.6),(47,327.9),(57,324.6),(71,324.4),(84,325.6),(99,331),(111,330)])
 lower=smooth(a,[(20,352.5),(32,350.1),(48,350.6),(60,351.6),(73,350.3),(83,347.2),(94,340.4),(106,336.8)])
 mask=sm(15,36,a)*sm(115,91,a)
 tint([189,96,77],.38*mask*G(y-lash,15))
 tint([146,58,49],.17*mask*G(y-fold+1,3.39))
 tint([253,197,139],.55*mask*G(y-lash+3.5,2.49))
 tint([151,59,49],.49*mask*G(y-lash+.12,2.42))
 tint([167,61,60],.49*mask*G(y-lower,4.26))
 tint([170,82,73],.29*mask*G(y-lower-6.76,1.15)*G(a-62,27))
 tint([255,226,197],.59*mask*G(y-lower-3.6,2.45)*G(a-55,16))
 tint([255,251,207],.58*G(y-lash+3.3,.74)*G(a-60,14))
 tint([151,78,81],.15*spot(25,338,9,16))
 tint([249,162,160],.27*spot(25,352,9,5))
 rng=np.random.default_rng(471)
 for _ in range(23):
  u=rng.uniform(42,85)
  tint([255,255,237],rng.uniform(.47,.96)*G(a-u,rng.uniform(.22,.83))*G(y-lash+rng.uniform(1.82,4.4),rng.uniform(.33,.95)))
 # Small sculpted alae and bright bridge with a broken highlight.
 tint([204,105,88],.17*spot(11,371,6,26))
 tint([255,238,216],.52*spot(0,372,4.15,21))
 tint([255,254,249],.83*spot(0,371,1.56,9.7))
 tint([228,134,110],.19*spot(0,393,16,9))
 tint([205,92,76],.32*spot(0,400.7,16.6,4.08))
 tint([225,135,111],.32*spot(0,403.2,5.6,5.2))
 tint([243,166,137],.43*spot(13,395.3,5.3,6.7))
 tint([167,79,67],.33*G(a-(17.12-.057*(y-396.1)**2),.95)*G(y-398,5.17))
 tint([248,216,202],.63*spot(13.1,394.1,2.79,3.29))
 nost=399.77+.104*(a-8.31)**2
 tint([161,78,58],.48*G(y-nost,1.58)*F(a-8.3,4.18))
 tint([105,43,31],.71*G(y-nost+.27,.776)*F(a-8.3,3.41))
 tint([254,198,182],.50*spot(0,399.5,3.13,3.43))
 tint([255,241,227],.87*spot(0,386.68,4.48,4.04))
 tint([255,254,247],.99*spot(0,386.22,2.67,2.66))
 tint([255,255,252],.87*spot(0,385.65,.97,6.03))
 tint([196,98,83],.158*spot(0,412.29,4.5,6.76))
 tint([255,242,224],.36*spot(4.26,416.,1.3,4.3))
 # Vermilion, Cupid's bow and lower lip all follow the neutral opening.
 low=smooth(a,[(0,434.9),(11,435.03),(17,434.6),(24,433.32),(28,432.18),(32,429.59),(36,429.32)])
 high=smooth(a,[(0,431.73),(6,431.16),(11,431.6),(18,433.04),(24,432.75),(28,431.7),(32,429.45),(36,429.35)])
 apex=smooth(a,[(0,423.6),(6.24,421.63),(10,422.85),(17,427.24),(23,430.1),(28,430.53),(32,429.34),(34,429.3)])
 bottom=smooth(a,[(0,448.53),(9,447.89),(16,445.5),(23,440.84),(28,435.17),(32,430.31),(36,429.7)])
 span=sm(33,28,a)
 y=y-1.28*sm(20,32,a)
 tint([154,78,58],.46*spot(0,451.2,12.48,2.96))
 tint([199,83,69],.29*spot(0,448.64,17.96,4.93))
 tint([235,123,110],.27*spot(0,435.1,27.3,13.41))
 tint([226,113,114],.77*sm(apex-1.29,apex+2.97,y)*sm(bottom+2.36,bottom-2.1,y)*span)
 tint([184,60,52],.72*sm(apex-1.35,apex+5.1,y)*sm(high+2.3,high-.5,y)*span)
 tint([244,124,127],.45*G(y-low-5.3,4.08)*F(a,18.43))
 tint([253,168,156],.53*G(y-apex-.72,2.25)*G(a,13))
 tint([161,55,48],.48*G(y-low+.84,2.42)*span)
 tint([144,56,44],.54*G(y-high,1.43)*span)
 tint([129,42,32],.39*spot(31.74,429.78,1.38,.92))
 tint([255,247,228],.81*G(y-apex+1,.68)*G(a,6.34))
 tint([255,206,187],.54*G(y-441+.014*a*a,1.28)*G(a,10.5))
 for u,v,w,h in [(-6.71,440.59,.62,.53),(-3.34,440.79,1.43,1.25),(-1.27,441.05,.68,.99),(2.61,441,1.13,1.08),(5.66,440.33,1.88,1.07),(8.21,439.12,.74,.83)]:
  tint([255,251,237],.99*G(x-u,w)*G(y-v,h))
 return c
def bake():
 size=2048
 col=np.array(Image.open(v4/'runtime/textures/Face.png').resize((size,size),Image.LANCZOS),dtype='f')
 _,_,p,f,w,uv,n,K=next(r for r in load('look.dat')[0] if r[0]=='Face_')
 q=screen(p);x,y,z=q.T
 keep=(z<-.59)&(y>240)&(y<502)&(np.abs(x)<129)
 field=LinearNDInterpolator(uv[keep],q[keep,:2],fill_value=1e3)
 for j in range(268,1370,160):
  v,u=np.mgrid[j:j+160,353:1695]
  x,y=field((u+.5)/size,(v+.5)/size).transpose(2,0,1)
  valid=(x<135)&(y>272)&(y<490)
  i,k=v[valid],u[valid];x=x[valid];y=y[valid]
  C=col[i,k];t=sm(118,100,abs(x))*sm(274,303,y)*sm(489,469,y)
  col[i,k]=mix(C,tonal(C,x,y),t[:,None])
 Image.fromarray(np.clip(col,0,255).astype('uint8')).save(out/'textures/Face.png')
def iris():
 y,x=np.mgrid[-1:1:768j,-1:1:768j];x*=1.325
 r=np.hypot(x,y);a=np.arctan2(y,x)
 g=[(-1,(33,12,14)),(-.39,(53,20,11)),(-.14,(106,44,7)),(.16,(225,129,8)),(.49,(255,181,14)),(.66,(255,208,63)),(.95,(150,71,22))]
 C=np.stack([smooth(y,[(v,w[i]) for v,w in g]) for i in range(3)],-1)
 lit=sm(-.37,.52,y)
 rings=np.sin(a*89+np.cos(a*18)+r*8)*8+np.sin(171*a+r*3.8)*12+np.sin(a*46-r*4)*9+np.sin(a*26+8*r)*16
 C+=rings[...,None]*sm(.14,.468,r)[...,None]
 C=draw(C,[255,231,85],.73*G(r-.50,.24)*lit)
 C=draw(C,[255,229,168],.7*G(r-.427,.031)*lit)
 C=draw(C,[55,17,15],sm(.764,.979,r))
 C=draw(C,[33,9,13],sm(.85,1,r))
 pupil=np.hypot(x*1.39,y+.097)+.14*abs(x)
 C=draw(C,[42,10,8],sm(.365,.238,pupil))
 C=draw(C,[34,9,12],sm(.33,.09,pupil))
 C=draw(C,[53,21,17],.29*G(y+.27,.23))
 C=draw(C,[255,254,241],.99*sm(.102,.057,np.hypot((x-.102)*.89,y+.157)))
 C=draw(C,[255,245,221],.97*sm(.072,.036,np.hypot((x+.12)*1.34,y+.137)))
 C=draw(C,[255,245,214],.86*sm(.077,.037,np.hypot(x-.49,y-.31)))
 for i in range(15):
  u=-.47+i*.067;v=.443+.13*np.sin(i*.23)
  C=draw(C,[255,253,190],.83*sm(.034,.012,np.hypot(x-u,y-v)))
 Image.fromarray(np.clip(C,0,255).astype('uint8')).save(out/'textures/Iris.png')
def sclera():
 y,x=np.mgrid[312:376:384j,12:112:600j]
 a=abs(x)
 top=smooth(a,[(20,352),(32,347),(45,341.7),(58,337.2),(73,337.5),(83,338.47),(94,338.3),(106,336)])
 bot=smooth(a,[(20,352),(32,350.75),(47,350.65),(59,350.93),(71,350.07),(80,348.54),(88,345.3),(95,337.2)])
 C=np.zeros((*a.shape,3))+[251,232,231]
 C=draw(C,[193,141,138],.36*G(a-32,10)+.44*G(a-87,10))
 C=draw(C,[90,50,61],.62*sm(8.1,-1,y-top))
 C=draw(C,[166,90,82],.55*sm(3.6,-1,bot-y))
 C=draw(C,[160,73,62],.55*sm(40,32,a))
 C=draw(C,[255,255,247],.48*G(a-43,2.2)*G(y-347.7,1.04))
 Image.fromarray(np.clip(C,0,255).astype('uint8')).save(out/'textures/White.png')
if __name__=='__main__':bake();iris();sclera()
