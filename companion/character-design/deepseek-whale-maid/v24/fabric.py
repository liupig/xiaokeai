"""Rework the satin diffuse and recover the reference whale silhouette in its original UVs."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

project = Path(__file__).resolve().parents[1]
out = project/'work/tmp'
source = np.array(Image.open(project/'work/v5-patterns/04_绣鲸围裙-graded.png').convert('RGB'), dtype=float)
h, w = 1024, 1120
v, u = np.mgrid[0:h, 0:w] / np.array([h-1, w-1])[:, None, None]
across = 2*u-1
drop = v * (.12 + .10*np.sqrt(np.maximum(0,1-across**2)))
sag = .005 + .035*(1-across**2)
def ridge(d, width):
    return np.exp(-(d/width)**2)

# The broad folds hang between the two attachment corners. Their soft colour
# variation supports the geometry while allowing the stage light to move.
fold = 3.8*ridge(drop-sag,.008) - 6.8*ridge(drop-sag-.010,.008)
fold += 2.6*ridge(drop-1.76*sag-.009,.012) - 2.3*ridge(drop-1.76*sag-.023,.014)
fold *= (1 - .75*across**4)
weave = .62*np.sin(2*np.pi*(u*340+v*150)) + .37*np.cos(2*np.pi*(u*89-v*270))
tone = fold + weave - 4.8*across**4 + 1.7*np.cos(across*2.4+v)

# The two sides and curved hem share a narrow turned edge with two rows of
# stitching. Distance along each edge controls stitch spacing at the corners.
side = .19*np.minimum(u,1-u)
bottom = .19*(1-v)*(.55+.45*(1-across**2))
edge = np.minimum(side,bottom)
along = np.where(side<bottom,drop,u*.19)
tone -= 7*ridge(edge-.0028,.0008)
tone += 4.8*ridge(edge-.0045,.00085)
stitch = ridge(edge-.0044,.00058)*np.maximum(0,np.cos(along*2*np.pi/.0027))
cloth = np.array([202,190,212])+(tone+5.8*stitch)[:,:,None]

rows, cols = np.indices(source.shape[:2]) / np.array(source.shape[:2])[:, None, None]
blue = source[:,:,2]-source[:,:,0]
ink = ((blue>44)&(rows>.52)&(rows<.92)&(cols>.26)&(cols<.78)).astype('uint8')
n, labels, stats, _ = cv2.connectedComponentsWithStats(ink)
ink = np.isin(labels,[i for i in range(1,n) if stats[i,4]>75]).astype('float32')
ink = cv2.resize(cv2.GaussianBlur(ink,(0,0),1.45),(w,h),interpolation=cv2.INTER_CUBIC)
alpha = np.clip((ink-.28)/.43,0,1)[:,:,None]
silk = np.stack((76+13*(1-v),88+10*(1-v),158+17*(1-v)),axis=-1)
silk += (2.3*np.sin(2*np.pi*(u*225-v*160))+3.8*np.cos(across*10+v*8))[:,:,None]
reference=cv2.resize(source,(w,h),interpolation=cv2.INTER_CUBIC)
reference+=.45*(reference-cv2.GaussianBlur(reference,(0,0),2.2))
base=.67*reference+.33*cloth
# Preserve the eye and the tonal embroidery inside the whale.
whale=.84*reference+.16*silk
color = base*(1-alpha)+whale*alpha
Image.fromarray(np.uint8(np.clip(color,0,255))).save(out/'drape-satin.png')

# One UV axis runs along the ruffle seam and the other across the strip.
v,u = np.mgrid[:1536,:176]/np.array([1535,175])[:,None,None]
thread = .75*np.sin(2*np.pi*(v*525+u*25))
phase=2*np.pi*(24*v+.14*np.sin(4*np.pi*v)+.06*u)
shade=thread-12*(1-u)**3-7*ridge(u-.90,.035)+4*ridge(u-.94,.022)
shade+=(-31*((1-np.cos(phase))*.5)**2+7*np.cos(phase))*(.55+.45*u)
ruffle = np.array([195,178,207])+shade[:,:,None]
Image.fromarray(np.uint8(np.clip(ruffle,0,255))).save(out/'drape-gather.png')
