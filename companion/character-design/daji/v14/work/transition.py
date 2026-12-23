"""Bridge the split normals at the actual V14 head and throat intersections."""
from scipy.spatial import cKDTree
import numpy as np
def bridge_contact(P,s,ease,unit,lerp):
 F,M,T=[next(r for r in P if r[0]==k) for k in ('Face_','02 Face·Mandible','Torso')]
 neck=s(T[2]);neck=neck[(neck[:,1]>355)&(neck[:,1]<530)]
 head=np.vstack([s(F[2]),s(M[2])])
 for row,near in ((F,neck),(M,neck),(T,head)):
  p=s(row[2]);n=row[6];x,y,z=p.T
  valid=(y>359)&(y<536)&(z>-55)&(z<143)
  dist=cKDTree(near).query(p[valid])[0]
  a,b,c=p[valid].T
  # Evaluate one common directional field at the new positions, with a
  # smooth blend across both sets of triangles. Leave lip and chin tip alone.
  fade=ease(34.,7.5,dist)*ease(-33,4,c)*ease(365,410,b)*ease(136,107,c)
  common=unit(np.c_[a*.01962,-.72+.34*(-c/130.+.66),np.clip((-c/130.-.015)*1.14,-.81,.25)])
  n[valid]=unit(lerp(n[valid],common,fade))
 d,j=cKDTree(F[2]).query(M[2][:29]);assert d.max()<1.e-6
 M[6][:29]=F[6][j]
