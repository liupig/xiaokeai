from survey import *
from PIL import Image
I=np.array(Image.open(rev/'front-reference.png'))[:,:,:3].astype(float)
T=front(P)
for y in range(440,711,10):
 a=section(T,260+y/3+.00001)
 if not len(a):continue
 x=a[:,0].max()*3
 # Locate the edge by sampling the two bright rim lights against the hair.
 b=I[y].mean(1)
 j=int(459-x);k=int(459+x)
 left=b[j-25:j+26];right=b[k-25:k+26]
 print(y,int(x),round(x+25-left.argmax(),1),round(x-25+right.argmax(),1),int(left.max()),int(right.max()))
r=next(r for r in P if r[0]=='Face_Mouthline');x=pix(r[2])
for i in [0,6,12,17,22,28,33,41,48,54,59,65,70,77,82,85,91,98,104,109,120,126,136,145,151,153,155,159,163,166,169,172,176,181,184]:
 print(i,*x[i].round(2))
