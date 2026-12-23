from PIL import Image
from pathlib import Path
import numpy as np
rev=Path(__file__).resolve().parents[1]/'review'
def data(nm):return np.asarray(Image.open(rev/(nm+'.png')).convert('RGB'),dtype='f')
def intervals(x,start=0):
 a=np.where(x)[0]+start
 return ' '.join('%i-%i'%(i.min(),i.max()) for i in np.split(a,np.where(np.diff(a)>1)[0]+1) if len(i))
def read(nm):
 c=data(nm)
 print(nm)
 for x in [75,80,85,90,95,100,110,120,135,150,165,180,195,210,225,235,245,255,265,275,280,285,290,300,310,320]:
  r,g,b=c[178:300,459+x].T
  print(x,intervals((r<148)&(g<89),178),'warm',intervals((r>173)&((r-b)>86),178))
 print('mouth')
 for x in [0,5,10,15,22,30,40,48,53,60,67,77,87,94,100,105]:
  r,g,b=c[476:577,459+x].T
  print(x,intervals(((r-g)>49),476),intervals(g<92,476),intervals(((r-g)<48)&(g>110)&(g<204),476))
if __name__=='__main__':read('front-reference')
