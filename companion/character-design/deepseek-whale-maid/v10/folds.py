"""Take the contrast of fabric folds from the interior of the reference sleeve."""
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image
p=Path(__file__).resolve().parent
im=np.asarray(Image.open(sys.argv[1]).convert('RGB'),dtype=float)/255
# Both ends of every scan line stay inside the navy sleeve.
cuts=np.array([(257,526,544),(261,522,553),(266,520,563),(274,519,560),(281,525,555),
               (287,531,551),(300,533,560),(314,539,569),(325,543,577),
               (340,550,582),(355,555,596),(373,568,604),(382,573,602),(390,582,594)])
ys=np.linspace(390,257,170)
left=np.interp(ys,cuts[:,0],cuts[:,1]);right=np.interp(ys,cuts[:,0],cuts[:,2])
x=left[:,None]+(right-left)[:,None]*np.linspace(0,1,140)
y=np.broadcast_to(ys[:,None],x.shape)
value=np.log(np.maximum(.025,im@[.25,.55,.20]))
light=map_coordinates(value,[y,x],order=1,mode='nearest')
local=gaussian_filter(light,.60)-gaussian_filter(light,(9,17))
np.save(p.parent/'work/tmp/v10-folds.npy',np.clip(np.exp(1.12*local),.53,1.49).astype('f'))
