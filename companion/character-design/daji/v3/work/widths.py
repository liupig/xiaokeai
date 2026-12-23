import numpy as np
from PIL import Image
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def spans(q,y):
 a=np.where(q[y,:,3]>127)[0]
 return [(int(g.min()-275),int(g.max()-274),int(g.max()-g.min()+1)) for g in np.split(a,np.where(np.diff(a)>1)[0]+1) if len(g)>1]
if __name__=='__main__':
 for file in (root.parent/'v2',root):
  q=np.asarray(Image.open(file/'review/clay-front.png'))
  for y in (127,147,164,207,229,258,291,309,327,345,367,388,404,438,475,506,536,567,596,628,675,742,830,913,972):
   print(y,spans(q,y))
