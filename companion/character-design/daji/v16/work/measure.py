from sections import *
from PIL import Image
from scipy.interpolate import PchipInterpolator
def pix(p):
 a=s(p);return np.c_[717-3*a[:,2],3*(a[:,1]-260),3*a[:,0]]
def profiles(P):
 out=[]
 for n,k,p,f,*_ in P:
  if n not in ['Face_','02 Face·Mandible','Torso','Face_Mouthline','Face_Mouthin','Face_Mouthtooth','Face_Mouthtongue']:continue
  t=pix(p)[f]
  out.append(t[(t[:,:,1].min(1)<818)&(t[:,:,1].max(1)>180)&(t[:,:,0].min(1)<600)])
 return np.concatenate(out)
def profile(T,ys):
 # Scan convert the projected triangle edges directly. Fractional coverage
 # is retained to distinguish actual kinks from raster stair steps.
 out=np.full(len(ys),1e5)
 a=T.reshape(-1,3);b=np.roll(T,-1,axis=1).reshape(-1,3)
 m=(a[:,1]<b[:,1])&(np.minimum(a[:,0],b[:,0])<620)
 def draw(a,b):
  i=np.searchsorted(ys,a[:,1]);j=np.searchsorted(ys,b[:,1])
  for l in range(0,len(a),10000):
   k=slice(l,l+10000)
   cnt=j[k]-i[k];n=int(cnt.sum())
   ii=np.arange(n)+np.repeat(i[k]-(cnt.cumsum()-cnt),cnt)
   ai=np.repeat(a[k],cnt,axis=0);bi=np.repeat(b[k],cnt,axis=0)
   x=ai[:,0]+(ys[ii]-ai[:,1])*(bi[:,0]-ai[:,0])/(bi[:,1]-ai[:,1])
   np.minimum.at(out,ii,x)
 draw(a[m],b[m])
 m=(b[:,1]<a[:,1])&(np.minimum(a[:,0],b[:,0])<620)
 draw(b[m],a[m])
 return out
def ref():
 A=np.asarray(Image.open(rev/'side-reference.png')).astype(float)[:,:,:3]
 r,g,b=A.transpose(2,0,1)
 return A, (r-b>6)|(g<218)
if __name__=='__main__':
 A,mask=ref()
 P,B=prior('refined.dat')
 T=profiles(P)
 ys=np.arange(260,782,.25);xs=profile(T,ys)
 for y in range(313,700,4):
  px=np.flatnonzero(mask[y,122:400])+122
  x=xs[np.argmin(abs(ys-y))]
  print(f'{y}  {int(px.min()) if len(px) else 0}  {x:.1f}   {int(px.min())-x:+.1f}' if len(px) else '----')
 tx=T[(T[:,:,0].min(1)<525)&(T[:,:,1].min(1)<710)]
 for x in range(250,510,7):
  py=np.flatnonzero(mask[640:734,x])+640
  t=section(tx[:,:,[1,0,2]],x+.003);t=t[t[:,0]<750]
  if len(t):print('base',x,py.max() if len(py) else 0,round(t[:,0].max(),1))
