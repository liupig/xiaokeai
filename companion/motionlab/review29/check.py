from sit import *
from shoe_check import contact
def inspect(k):
 q,p,_=readmotion(k);z,w=positions(q,p)
 diff=z['左ひざ']-z['右ひざ']
 sep=norm(diff)
 print(k,'knees range',sep.min().round(3),sep.max().round(3),'closest',sep.argmin(),'min shoe to shin',*[round(contact(z,w,s).min()*1000,1) for s in sides])
 for f in (24,37,47,55,64,74,100):
  print(f,*(np.rint(z[x][f]*100).astype(int).tolist() for x in ['右ひざ','左ひざ','右足首','左足首']),*(np.rint(w[s+'足首'][f].as_euler('YXZ',degrees=True)).astype(int).tolist() for s in sides))
 for nm in legs:
  a=q[nm];v=np.degrees((a[1:]*a[:-1].inv()).magnitude())
  print(nm,round(np.degrees(a.magnitude()).max()),round(v.max(),1),v.argmax(),end=' | ')
 print()
if __name__=='__main__':
 for k in keys[:2]:plan(k);inspect(k)