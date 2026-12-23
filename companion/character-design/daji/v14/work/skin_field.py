"""Derive a continuous tint from the sculpt, including both sides of the jaw UV seams."""
from sections import *
from sculpt import bell,ease,Surface,samples
rows,_=load('look.dat')
F,M=[next(r for r in rows if r[0]==name) for name in ('Face_','02 Face·Mandible')]
v=np.concatenate([F[2],M[2]]);uv=np.concatenate([F[5],M[5]])
faces=np.concatenate([F[3],M[3]+len(F[2])])
a=s(v);x,y,z=a.T;l=abs(x)
n,h=Surface(samples([(r[0],r[1],s(r[2]),r[3]) for r in (F,M)]),7.5).lookup(a)
# Reflect a little warm light at the turn of the jaw and leave the underside soft.
turn=ease(390,448,y)*ease(53,100,z)*bell(n[:,2],.17,.37)
rim=turn*ease(-.31,.14,n[:,1])
malar=bell(l,67,36)*bell(y,387,24)*ease(58,119,z)
mental=bell(l,0,21)*bell(y,474,15)*ease(129,152,z)
crease=bell(l,0,13)*bell(y,455,4.3)*ease(136,154,z)
lip=bell(l,0,23)*bell(y,435,12)*ease(144,162,z)
nostril=bell(l,8.1,5.6)*bell(y,400,3.3)*ease(158,171,z)
fold=bell(l,0,14)*bell(y,423,2.37)*ease(155,166,z)
contact=ease(117,67,z)*ease(414,481,y)*ease(-40,23,z)
under=ease(459,493,y)*ease(144,95,z)
shadow=np.maximum(.42*contact,1.63*under)
gain=np.ones((len(v),3))
for mask,rgb in [(malar,(.105,-.025,.007)),(mental,(.155,.074,.092)),(rim,(.20,.162,.152)),(shadow,(-.055,-.102,-.100)),(crease,(-.10,-.178,-.17)),(lip,(.02,-.148,-.102)),(fold,(.04,.049,.04)),(nostril,(-.053,-.19,-.16))]:
 gain+=mask[:,None]*rgb
# Match the actual soft throat field across the overlapping skin meshes.
# Sample the existing atlas for a linear shader multiplier. The only writer
# of the final material maps is Blender's Cycles emitter bake.
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from PIL import Image
T=next(r for r in rows if r[0]=='Torso')
p=s(T[2]);neck=(p[:,1]>359)&(p[:,1]<538)
d,j=cKDTree(p[neck]).query(a,k=7)
w=np.exp(-((d-d[:,:1])/6.3)**2)
u,vv=np.einsum('ij,ijk->ik',w/w.sum(axis=1,keepdims=True),T[5][neck][j]).T
def linear(x):return ((x/255.+.055)/1.055)**2.4
slide=np.clip((vv-.079)/(.134-.079),0,1)
slide=slide**3*(slide*(slide*6-15)+10)
target=linear(np.array([249,205,202]))*(1-slide[:,None])+linear(np.array([247,205,195]))*slide[:,None]
strength=bell(vv,.088,.021)*bell(u,.5,.253)
target*=1-strength[:,None]*np.array([.329,.496,.495])
ref=np.asarray(Image.open(root.parent/'v13/runtime/textures/Face.png'),dtype='f')[:,:,:3]
coords=uv[:,::-1].T*np.array(ref.shape[:2])[:,None]-.5
base=linear(np.stack([map_coordinates(b,coords,order=1) for b in ref.transpose(2,0,1)],axis=1))
blend=.94*ease(32,7,d[:,0])*ease(-24,4,z)*ease(379,415,y)*ease(131,109,z)
gain+=(np.clip(target/np.maximum(.12,base),.74,1.32)-gain)*blend[:,None]
assert np.isfinite(gain).all()
glow=np.clip(.48*turn+.20*mental+.13*malar,0,.53)
np.savez(work/'temp/surface.npz',verts=v,faces=faces,uv=uv,source=uv,gain=gain,glow=np.c_[glow,-glow*.085,glow*.29])
