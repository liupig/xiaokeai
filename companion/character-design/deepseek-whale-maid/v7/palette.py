"""Isolate the indigo dye and upper-fringe highlight from the approved design."""
from pathlib import Path
import sys,cv2,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
root=Path(__file__).resolve().parent
im=np.asarray(Image.open(sys.argv[1]).convert('RGB'),dtype=float)[40:163,396:526]
y,x=np.indices(im.shape[:2]);x+=396;y+=40
edge=[(404,100),(414,74),(426,60),(440,52),(458,48),(475,49),(493,61),(505,77),(517,101),(511,129),(491,144),(481,142),(489,126),(493,114),(485,104),(479,98),(467,96),(464,114),(457,122),(450,119),(444,107),(443,91),(438,107),(424,117),(426,127),(437,141),(426,142),(411,131)]
mask=np.zeros(im.shape[:2],'uint8');cv2.fillPoly(mask,[np.array(edge)-[396,40]],1)
r,g,b=im.transpose(2,0,1);mask=(mask>0)&(b>r+30)&(b>g+34)&(g-r<20)&(r-g<24)&(r<159)&(y>52)&(x>411)&(x<505)
idx=distance_transform_edt(~mask,return_indices=True,return_distances=False)
dye=gaussian_filter(im[tuple(idx)],(.87,.87,0))/255
np.save(root.parent/'work/tmp/v7-indigo.npy',dye.astype('f'))
