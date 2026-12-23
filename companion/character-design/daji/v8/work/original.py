"""Read the source V37 face before any Daji-specific warping. Coordinates are isotropically scaled."""
from sections import *
from shape import calc_normal
def source():
 m=pickle.load(open(root.parent/'work/core.pkl','rb'))
 allp=np.array([v.co for v in m.vertices]);ff=np.array(m.faces);a=0
 mesh=[]
 for i,mat in enumerate(m.materials[:13]):
  b=a+mat.vertex_count//3;f=ff[a:b,::-1];a=b
  if not len(f):continue
  ids,g=np.unique(f,return_inverse=True);g=g.reshape(-1,3)
  p=allp[ids].copy()
  n=np.array([m.vertices[j].normal for j in ids])
  k=['Face','Nose','Mouth','Brow','Liner','White','Line','Mouth','Lip','Teeth','Iris','Iris2','Glint'][i]
  mesh.append((mat.name,k,p,g,[[(23,1.)]]*len(p),np.array([m.vertices[j].uv for j in ids]),n,{}))
 return mesh
if __name__=='__main__':
 M=source();P,B=prior()
 for m in M:
  p=m[2];print(m[0],len(p),p.min(0).round(3),p.max(0).round(3))
 print('new and old connectivity')
 for r in P[:10]:
  if r[0] in [m[0] for m in M]:
   v=next(m for m in M if m[0]==r[0]);print(r[0],len(r[2]),len(v[2]),np.array_equal(r[3],v[3]))
 print('v37 depth')
 for m in M:m[2][:]=(m[2]-[0,20.73,.435])*1.13+[0,20.46,-.283]
 T=front(M)
 for y in [299,320,334,343,353,362,370,379,385,390,395,400,405,410,415,420,425,430,435,440,445,450,455,460,470,480,490,500,510]:
  print(y,sample(T,y,(0,10,30,60,80)).round(1))
