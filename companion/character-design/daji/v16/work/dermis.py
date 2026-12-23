"""Pigment and gloss coefficients on the 3D face surface for the two Cycles passes."""
from features import *
P,_=load('look.dat')
F,M=[next(r for r in P if r[0]==n) for n in ['Face_','02 Face·Mandible']]
V=np.vstack([F[2],M[2]]);uv=np.vstack([F[5],M[5]]);faces=np.vstack([F[3],M[3]+len(F[2])])
x,y,z=pix(V).T
u=abs(x);front=sm(574,398,z)
eye=G(u-197,103)*G(y-227,59)*sm(70,116,u)
rouge=G(u-207,102)*G(y-355,68)
bridge=G(u-34,16.3)*G(y-388,46)
nose=G(u-23,11)*G(y-421,7)
under=G(x-2,39)*G(y-574,8.3)
cheek=G(u-193,94)*G(y-428,83)
chin=G(u,66)*G(y-658,35)
glow=(.164*chin+.065*cheek+.29*eye)*front
gain=np.ones_like(V)
for fac,col in [(eye,(-.097,-.159,-.164)),(bridge,(-.046,-.100,-.107)),(nose,(-.255,-.316,-.316)),(under,(-.19,-.275,-.283)),(rouge,(.043,-.047,-.043)),(cheek,(.014,.006,.022)),(chin,(.035,.029,.026))]:
 gain+=(fac*front)[:,None]*np.array(col)
np.savez(work/'temp/surface.npz',verts=V,faces=faces,uv=uv,source=uv,gain=gain,glow=np.c_[.35*glow,-glow*.12,glow*.29])
