"""Hand-plotted Daji fringe, braided chignon, swept mantle and articulated back layers."""
from design import *
import design
v3=root.parent/'v3'
from collections import Counter
parts,bones=load('restored.dat')
# Keep the sculpted skull and ear tufts. Rebuild visible hair from continuous sweeps.
keeper=('Crown','Underlayer','Nape','Ear fluff','Ear down','Tuft')
parts=[p for p in parts if not p[0].startswith('03 Hair·') or p[0].split('·')[-1].split(' •')[0] in keeper]
design.parts=parts
rng=np.random.default_rng(17813)
def finish_tex():
 y,x=np.mgrid[0:1:1024j,0:1:1024j]
 # strand direction runs along V, highlights sweep across differently for each lock
 phi=2*np.pi*(x+.0025*np.sin(y*11+x*16)+.001*np.sin(y*22+x*12))
 fine=.041*np.sin(123*phi+1.7*y)+.018*np.cos(239*phi-y*2.3)+.038*np.cos(53*phi+.4*y)+.012*np.sin(312*phi)+rng.normal(0,.009,x.shape)
 clump=.054*np.sin(phi*8+.39*np.sin(5*y))-.112*np.maximum(0,np.cos(14*phi+2*y))**6
 streak=.077*np.maximum(0,np.sin(3*phi+y*2))**4-.013
 for key,stops in [('Silver',[(0,(111,95,129)),(.13,(174,158,194)),(.28,(224,212,234)),(.39,(246,236,246)),(.56,(202,192,219)),(.74,(208,197,222)),(.89,(229,225,240)),(1,(170,166,209))]),('Hair',[(0,(126,116,158)),(.22,(209,201,231)),(.39,(239,231,245)),(.52,(185,177,212)),(.65,(211,210,237)),(.76,(164,193,231)),(.88,(79,150,217)),(1,(39,101,186))])]:
  flow=y+.021*np.sin(phi*2.0+1)+.009*np.sin(phi*29)+.009*np.cos(phi*3.0-y*5)
  c=color(flow,stops);c*=1+(fine+clump+streak)[:,:,None]
  tex(key,c)
 # Native UV mouth, with a small soft gloss on the lower lip.
 y,x=np.mgrid[0:1:1024j,0:1:1024j]
 base=np.asarray(Image.open(v3/'runtime/textures/Face.png').convert('RGB')).astype(float)
 u=(x-.5)/.055;v=y-.5072+.003*u*u;phi=abs(u)
 def tint(c,t):
  nonlocal base
  base=mix(base,np.array(c),sat(t)[:,:,None])
 tint([246,207,199],.90*sm(1.65,.97,phi)*sm(.058,.024,abs(v)))
 taper=sat(1-phi**1.95)**.84
 peak=.0123+.0087*np.exp(-((phi-.314)/.235)**2)
 mask=sm(1.088,.964,phi)
 tint([177,74,78],.84*mask*sm(-peak*taper-.004,-peak*taper+.003,v)*sm(.007,-.003,v))
 tint([230,123,123],.87*mask*sm(.017*taper+.005,.014*taper-.002,v)*sm(-.003,.004,v))
 tint([142,58,63],.65*mask*np.exp(-(v/.00245)**2))
 tint([255,230,222],.86*np.exp(-((v-.008)/.0021)**2-((u+.08)/.222)**4))
 tint([255,241,233],.72*np.exp(-((v-.009)/.0018)**2-((u-.247)/.055)**2))
 tex('Face',base)
finish_tex()
# A lock has a cambered front, a shallow underside, tapered tips, split ridges and flyaway filaments.
def ribbon(label,controls,width,depth,normal=(0,0,-1),roll=.07,material='Silver',fib=3,num=40,texrange=(.04,.955),mobile=0,phase=None):
 name='03 Hair·'+label
 t=np.linspace(0,1,num);P=spline(controls,num);T=unit(np.gradient(P,axis=0))
 if callable(normal):N=unit(normal(P,t))
 else:N=np.repeat(np.array(normal,dtype=float)[None],num,axis=0)
 X=unit(np.cross(T,N));Y=unit(np.cross(X,T))
 for j in range(1,len(t)):
  if X[j]@X[j-1]<0:X[j]*=-1;Y[j]*=-1
 a=(sample(roll,t) if not np.isscalar(roll) else roll*np.sin(pi*(t-.29)))[:,None]
 U=X*np.cos(a)+Y*np.sin(a);V=Y*np.cos(a)-X*np.sin(a)
 R=sample(width,t);D=sample(depth,t);phase=rng.uniform(0,6.28) if phase is None else phase
 def offset(theta):
  theta=np.array(theta)
  w=np.cos(theta);h=np.sin(theta)
  ridge=1+.058*np.sin(6.5*w+phase+t[:,None]*1.7)+.041*np.cos(w*12+phase-.92*t[:,None])
  return (w*R[:,None])[...,None]*U[:,None]+(h*D[:,None]*ridge)[...,None]*V[:,None]
 phi=np.linspace(0,2*pi,21)[None,:]
 off=offset(phi)
 uv=np.stack(np.meshgrid(np.linspace(0,1,21),mix(*texrange,t)),2);uv[:,:,0]+=(phase/6.28)*.41
 uv[:,:,1]+=min(.034,texrange[0])*.92*sin(phase)*np.sin(pi*t[:,None])
 def skin(P):
  if not mobile:return 23
  ids=[23]+list(range(250 if mobile==1 else 245,255 if mobile==1 else 250))
  return [bind((20.39-v[1])/4.85,ids) for v in P]
 surface(name,material,P[:,None]+off,skin(P),uv,off,loop=True)
 # Fine strands are attached along the same moving centreline as the parent ribbon.
 for j in range(fib):
  az=(.095 if j==0 else pi-.078 if j==1 else rng.uniform(.35,2.82))
  theta=az+.12*np.sin(t*4.37+j*1.59+phase)
  q=P+offset(theta[:,None])[:,0]*(rng.uniform(1.018,1.094)+(.13 if j<2 else .019)*np.sin(pi*t)[:,None])
  q+=t[:,None]**5*(np.sin(phase+2*j)*.031*U+.021*np.cos(j*2)*V)
  d=rng.uniform(.0028,.0063)
  tube(name+' • silk','Silk' if j%4==0 and material=='Silver' else material,q,[.0008,d,d*.72,.00012],skin(q),S=4,texture=texrange)
def strand(n,P,r=.007,mat='Silk',s=0):
 Q=spline(P,36)
 ids=[23]+list(range(250 if s==1 else 245,255 if s==1 else 250))
 w=23 if not s else [bind((20.39-v[1])/4.85,ids) for v in Q]
 tube('03 Hair·'+n,mat,Q,[.0006,r,r*.68,.0001],w,S=5,texture=(.084,.97))
def art(P):
 return np.array([((x-276)/130,20.46+(344-y)/130,z) for x,y,z in P])
def front(n,P,r,d,roll,**kw):ribbon(n,art(P),r,d,roll=roll,**kw)
# Pearl-set comb holds the bun just above the two lifted roots.
gem('03 Hair·Knot','Silver',(0,22.365,.291),(.676,.507,.616),23,S=36,H=25)
for j in range(14):
 a=2*pi*j/14;T=np.linspace(0,1,25);b=a+.91*T**1.4+.061*np.sin(6.28*T+a)
 R=.695*np.sin(pi*T)**.49
 q=np.stack([R*np.cos(b)+.039*np.sin(pi*T),21.89+1.099*T+.042*sin(a*2.0)*np.sin(pi*T),.266+R*.91*np.sin(b)],1)
 ribbon('Chignon fan',q,[.034,.146,.202,.166,.027],[.027,.069,.102,.077,.021],normal=lambda p,t:p-[.01,22.4,.26],roll=.13,fib=3,num=36)
 if j%2==0:
  q[:,0]*=1.148;q[:,2]=.266+(q[:,2]-.266)*1.145;q[:,1]+=.087*np.sin(2.41*T+j*.12)
  strand('Chignon wisp',q,.005)
for s in (-1,1):
 for j in range(5):
  u=j/4
  q=[(s*(.01+.052*u),21.748,-1.42+.031*u),(s*(.216+.136*u),21.981-.091*u,-1.25+.121*u),(s*(.326+.256*u),22.131-.105*u,-.867+.076*u),(s*(.196+.428*u),22.172-.128*u,-.51),(s*(.168+.361*u),22.153-.184*u,-.209)]
  ribbon('Lifted roots',q,[.091,.111,.14,.129,.046],[.053,.091,.095,.078,.026],roll=.12*s,fib=2,num=29)
for j in range(3):
 q=oval((0,22.154+j*.037,.082),(.578,.77),'xz',65)
 q[:,1]+=.081*np.cos(np.arange(65)/64*4*pi+pi)
 tube('03 Hair·Chignon ribbon','Azure',q,.038,23,S=9)
for j in range(17):
 a=pi*(j+.02)/16.04
 gem('03 Hair·Tie stones','Azure' if j%2 else 'Pearl',(.629*cos(a),22.163+.133*sin(a)**2,.028-.886*sin(a)),(.071,.049,.063),23,rot=.18*sin(a*3),S=12,H=7)
# Art-space hairline and visibly asymmetric fringe. Ends follow the eye/cheek contour.
for s in (-1,1):
 def rel(points):return [(276+s*x,y,z) for x,y,z in points]
 for j in range(4):
  u=j/3
  q=rel([(3,175+19*u,-1.454),(24+11*u,149+27*u,-1.458),(66+9*u,154+32*u,-1.347),(101+9*u,193+29*u,-1.171),(127+11*u,242+21*u,-.936),(158+16*u,274+12*u,-.61),(180+9*u,266+19*u,-.306)])
  front('Swept part',q,[.024,.114,.154,.126,.081,.004],[.021,.065,.082,.061,.031,.001],s*(.24+.17*u),fib=3,texrange=(.02,.89))
 for j in range(3):
  u=j/2
  q=rel([(5,188+19*u,-1.48),(31+15*u,179+24*u,-1.483),(67+12*u,212+23*u,-1.392),(93+8*u,259+29*u,-1.221),(112+8*u,303+19*u,-1.112),(148+16*u,329+10*u,-.931),(179+14*u,316-12*u,-.722)])
  if s<0:q[-3:]=[(149-3*j,318+15*j,-1.011),(122-8*j,357+13*j,-.769),(105-13*j,332+23*j,-.613)]
  front('Temple fan',q,[.032,.106,.119,.088,.043,.001],[.029,.08,.068,.047,.002],s*.34,fib=4)
 for j in range(3):
  u=j/2
  q=[(s*.64,21.513,-.87),(s*.942,21.18,-.625),(s*1.133,20.596,-.297+.214*u),(s*(1.178+.06*u),20.043,-.042+.291*u),(s*(1.159+.165*u),19.446,-.036+.139*u),(s*(.894+.245*u),18.904,-.604+.284*u),(s*(.88+.257*u),18.501,-1.029+.203*u),(s*(1.223+.128*u),18.067,-1.523+.329*u),(s*(1.205+.226*u),17.671-.25*u,-2.06+.369*u),(s*(.831+.789*u),17.31-.36*u,-2.323+.261*u)]
  ribbon('Temple curl',q,[.039,.125,.112,.099,.072,.051,.001],[.034,.083,.076,.066,.037,.001],roll=s*.41,material='Hair',fib=4,num=51,texrange=(.09,.751))
# Blade crossing the brow, the return curl, an inner split and two tapered cheek wisps.
fringe=[
 ([(276,183,-1.441),(242,186,-1.488),(202,215,-1.356),(173,269,-1.248),(160,328,-1.149),(170,381,-1.1),(213,416,-.969),(230,411,-.876)],[.022,.111,.156,.107,.066,.018,.001],.36),
 ([(278,181,-1.467),(248,192,-1.497),(222,224,-1.484),(199,269,-1.373),(187,316,-1.292),(192,359,-1.233),(216,388,-1.19),(230,387,-1.172)],[.024,.097,.128,.115,.077,.027,.001],.05),
 ([(285,185,-1.462),(265,201,-1.515),(247,239,-1.557),(243,273,-1.566),(250,312,-1.567),(268,344,-1.511),(294,364,-1.43),(317,371,-1.344)],[.012,.105,.169,.169,.12,.053,.001],-.184),
 ([(275,189,-1.492),(289,205,-1.536),(297,242,-1.537),(296,275,-1.565),(286,311,-1.547),(277,332,-1.474)],[.011,.073,.094,.061,.001],.205),
 ([(271,187,-1.501),(273,225,-1.585),(276,267,-1.615),(268,308,-1.586),(257,345,-1.506),(238,363,-1.455)],[.003,.044,.048,.022,.001],-.18),
 ([(287,190,-1.464),(314,206,-1.467),(338,238,-1.393),(357,286,-1.294),(373,320,-1.199),(403,350,-1.016),(436,355,-.888)],[.009,.067,.084,.055,.034,.001],.144)]
for q,r,tw in fringe:front('Fringe',q,r,[.018,max(r)*.58,max(r)*.51,max(r)*.29,.001],tw,fib=6,num=45)
# The hair at the back sweeps inward into a raised wrapped half ponytail.
for s in [-1,1]:
 for j in range(7):
  t=j/6
  q=[(s*.031,21.879,-.837),(s*(.615+.147*t),21.996-.489*t,-.573),(s*(.953+.181*t),21.744-.751*t,.024),(s*(.934+.222*t),21.449-.996*t,.717),(s*(.619+.129*t),21.375-1.006*t,1.186),(s*.281,21.166-.249*t,1.539),(s*.094,21.043+.112*t,1.514)]
  ribbon('Folded side',q,[.037,.214,.19,.179,.125,.074],[.041,.143,.112,.117,.094,.068],normal=lambda p,t:p-[0,20.961,-.065],roll=s*.37,fib=3)
 for j in range(5):
  t=j/4
  q=[(s*(.081+.092*t),22.108,.144),(s*(.205+.369*t),22.11-.201*t,.613),(s*(.352+.263*t),21.996-.235*t,1.121),(s*(.342+.153*t),21.721-.225*t,1.433),(s*.183,21.224,1.651),(s*.039,21.007,1.616)]
  ribbon('Crown fold',q,[.051,.156,.208,.139,.041],[.067,.177,.189,.132,.078],normal=(0,.29,1),roll=s*.39,fib=3,num=34)
for j in range(7):
 h=20.782+j*.052;q=np.roll(oval((0,h,1.528),(.302+.019*sin(j*.6),.278),'xz',49)[:-1],24,axis=0);q=np.vstack([q,q[0]])
 q[:,1]+=.044*np.sin(np.linspace(0,pi*2,len(q))+.64)
 tube('03 Hair·Wrap','Silver',q,.049,23,S=11,texture=(.145,.769))
# Asymmetric, tapered S curves. The outer layer breaks into wind-swept loops.
for j in range(25):
 a=(j-12)/12;s=1 if a>=0 else -1;u=abs(a);phase=j*2.39;h=13.554+1.472*u+.591*cos(phase)
 b=.358*sin(j*1.814);d=.237*cos(j*1.14)
 q=[(.221*a,20.862,1.523+.095*cos(phase)),(.389*a,20.439,1.62+.205*sin(phase)),(.765*a+.076*sin(phase),19.693,1.511+b),(1.341*a+.135*sin(phase),18.77,1.453+d),(1.699*a-.262*sin(phase),17.734,1.595+b),(2.037*a-.249*cos(phase),16.808,1.713+d),(2.082*a+.361*sin(phase),15.785,1.6+b),(1.809*a+.39*cos(phase),h+.452,1.579+d),(1.626*a+.665*cos(phase+.71),h,1.352+b*.532)]
 if j%4==0:q[-2:]=[(a*2.447,14.998+.209*cos(j),1.676+d),(a*1.717+.186*sin(j),14.538+.218*cos(j),1.467+b)]
 ribbon('Cascade',q,[.076,.213,.259,.241,.203,.126,.044,.001],[.064,.159,.161,.169,.094,.073,.003],normal=(0,0,1),roll=[.09,s*.379,s*-.368,.15,s*.789],material='Hair',fib=3,num=53,texrange=(.081,1),mobile=s)
for s in (-1,1):
 for j in range(12):
  u=j/11;a=j*2.28;w=s*(.28*sin(a));z=.255*cos(a);bottom=13.78+cos(a)*.739-.27*u
  q=[(s*.742,21.265,.346),(s*(.899+.157*u),20.34,.341+.237*u),(s*(1.072+.356*u),19.415,.425+.488*u),(s*(1.284+.469*u)+.12*w,18.781,.794+z),(s*(1.513+.532*u)+.41*w,18.188,1.164+z),(s*(2.134+.485*u)+w,17.36,.979+.329*u),(s*(2.271+.701*u)+w,16.317+.268*sin(a),1.118+z),(s*(2.024+.521*u)-.366*w,15.326+.251*cos(a),1.619+.31*u),(s*(1.776+.57*u)+w,bottom+.462,1.663+z),(s*(1.186+.682*u)+w,bottom,1.523+.425*sin(a))]
  if j in [2,8,11]:
   q[-4:]=[(s*(2.736+.576*u),16.25+.24*sin(a),.87+z),(s*(2.319+.552*u),15.054,1.215+z),(s*1.59,14.936+.587*cos(a),1.627),(s*(1.431+.264*u),15.479+.41*cos(a),1.823)]
  ribbon('Wind wave',q,[.083,.182,.174,.157,.155,.081,.039,.001],[.052,.112,.137,.095,.066,.001],normal=(.46*s,0,-1),roll=[0,.77*s,-.31*s,.71*s,-.426*s],material='Hair',fib=3,num=48,texrange=(.084,1),mobile=s)
exec((work/'finish4.py').read_text('utf8'))
dump((parts,bones),'look.dat')
print(len(parts),sum(len(row[2]) for row in parts))
