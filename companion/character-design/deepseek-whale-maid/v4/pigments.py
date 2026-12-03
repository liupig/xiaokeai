"""Tailor the approved front and profile paintings to rest-space surface coordinates."""
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates,distance_transform_edt,gaussian_filter1d
import cv2
from PIL import Image
here=Path(__file__).resolve().parent
src=np.asarray(Image.open(sys.argv[1]).convert('RGB'),float)
def sample(x,y,image=src):
    x,y=np.broadcast_arrays(x,y)
    return np.stack([map_coordinates(image[:,:,k],[y,x],order=1,mode='nearest') for k in range(3)],-1)
def save(name,col):
    Image.fromarray(np.uint8(np.clip(col,0,255))).save(here/(name+'.png'))
# Face palette from visible flesh. Extend across areas covered by the fringe or eyes.
yy,xx=np.indices(src.shape[:2]);r,g,b=src.transpose(2,0,1)
flesh=(xx>415)&(xx<502)&(yy>88)&(yy<163)&(r>b+7)&(r>147)&(g>92)&(r-g<98)
for cx,cy,rx,ry in [(438,121,16,8),(480,116,16,8),(461,146,13,7)]:
    flesh&=((xx-cx)/rx)**2+((yy-cy)/ry)**2>1
nearest=distance_transform_edt(~flesh,return_distances=False,return_indices=True)
skin=src[tuple(nearest)]
skin=cv2.GaussianBlur(skin,(0,0),1.25)
v,u=np.meshgrid(np.linspace(1,0,800),np.linspace(0,1,800),indexing='ij')
x=(u-.5)*.16;z=1.565+.185*v
sy=np.interp(z,[1.565,1.5843,1.602,1.613,1.624,1.630,1.647,1.658,1.665,1.672,1.68,1.71,1.75],
    [171,162,153,145.6,138,133.4,126,118.7,115,111,106,88,62])-x*57
sx=460.7+np.sign(x)*np.interp(abs(x),[0,.012,.032,.052,.067,.08],[0,8.0,20.3,32.2,39,49])
tone=sample(sx,sy,skin)
tone= tone*.92+np.array([247,206,203])*.08
lip=np.exp(-(x/.022)**4-((z-1.613)/.0055)**2)
tone=tone*(1-.32*lip[...,None])+np.array([211,113,120])*.32*lip[...,None]
save('face-porcelain',tone)
# The actual eye aperture and liner remain on separate geometric surfaces.
# In the colour atlas the sclera gets a neutral pink-white; the iris is a
# hand-painted, elliptical disc matched to the reference's measured bounds.
sign=np.where(x<0,-1,1);ax=abs(x)
ex=(ax-.0326)/.0103
ez=(z-(1.6579+.058*(ax-.0326)))/.0094
rad=np.sqrt(ex**2+ez**2);phi=np.arctan2(ez,ex*sign)
white=np.stack([.85+.025*np.cos(phi),.77+.035*np.cos(phi),.81+.035*np.cos(phi)],-1)*255
shade=np.clip((ez+1)/2,0,1)
fiber=(np.cos(52*phi+4*rad)+.6*np.cos(91*phi-rad*5))*np.clip(rad,0,1)
iris=(1-shade[...,None])*np.array([116,159,209])+shade[...,None]*np.array([47,57,101])
iris+=fiber[...,None]*4
iris+=np.exp(-((ez+.55)/.32)**2)[...,None]*np.array([5,23,41])
limb=np.clip((rad-.75)/.25,0,1)
iris=iris*(1-.67*limb[...,None])+np.array([33,38,64])*.67*limb[...,None]
pupil=1-np.clip((np.hypot(ex/.48,ez/.66)-.82)/.25,0,1)
iris=iris*(1-.94*pupil[...,None])+np.array([28,35,62])*.94*pupil[...,None]
edge=np.clip((1.015-rad)/.035,0,1)
eye=white*(1-edge[...,None])+iris*edge[...,None]
for hx,hz,s,opacity in [(-.29,.38,.14,.91),(.34,-.36,.08,.62)]:
    hi=opacity*np.exp(-((ex*sign-hx)**2+(ez-hz)**2)/(s*s))
    eye=eye*(1-hi[...,None])+np.array([245,246,249])*hi[...,None]
# Preserve the two different blue iris palettes in the approved drawing.
# The lower lid and lashes belong to their own meshes.
iris_x= np.where(x<0,437.8,479.3)
iris_y= np.where(x<0,121.0,116.9)
paint=sample(iris_x+ex*sign*6.0,iris_y-ez*5.0)
inside=np.clip((.97-rad)*9,0,1)*.24
eye=eye*(1-inside[...,None])+paint*inside[...,None]
for hx,hz,rx,rz,alpha in [(-.27,.36,.18,.15,.97),(.29,-.45,.12,.07,.80)]:
    light=np.clip((1-np.hypot((ex*sign-hx)/rx,(ez-hz)/rz))*3,0,1)*alpha
    eye=eye*(1-light[...,None])+np.array([242,245,253])*light[...,None]
save('eyes-sclera-iris',eye)
# Neckline and cuffs use continuous, seam-free colour textures. The small
# pleats are physical geometry, while these swatches supply the fibre colour.
v,u=np.meshgrid(np.linspace(0,1,800),np.linspace(0,1,1024),indexing='ij')
a=(u-.5)*2*np.pi;y=176+167*v
width=np.interp(y,[176,190,208,232,250,270,284,307,335,343],[18,36,50,61,62,51,47,45,57,60])
fx=463+width*np.sin(a)
from scipy.interpolate import PchipInterpolator
panel_width=PchipInterpolator([176,191,205,224,243,258,269,280,343],[19,26,30,44,49,46,40,38,38])(y)
hem=264.0+6.4*np.sin(a)**2
panel=np.clip((panel_width*.86-np.abs(fx-463)+.8)/1.6,0,1)*np.clip(np.cos(a)*6,0,1)*np.clip((hem-y+.38)/.76,0,1)
linen=sample(433+u*12,224+v*28)
linen=linen*.48+np.array([218,207,228])*.52
thread=1-.052*(.5+.5*np.cos((fx-462)*1.22+.16*np.sin(v*9)))**6
linen*=thread[...,None]
blue=sample(421+u*9,284+v*12)*.44+np.array([53,53,112])*.56
seam=np.exp(-((fx-463)/2.5)**2)*panel
col=linen*panel[...,None]+blue*(1-panel[...,None]);col*=1-.058*seam[...,None]
save('fitted-bib',col)
# Directional indigo with natural highlights sampled on discrete curl interiors.
y=49+v*56;sx=454+np.sin(v*2.8)*4+(u-.5)*(12+6*np.sin(np.pi*v))
color=sample(sx,y)
streak=np.sin(130*u+np.sin(v*10))*.018+np.cos(280*u-2*v)*.009
crest=(.5+.5*np.cos((u-.16*np.sin(v*4))*2*np.pi))**4
col=color*(.78+.23*crest+.08*np.cos(v*14)+streak)[...,None]+np.array([7,12,18])*crest[...,None]
save('waterfall-silk',col)
# Fill the reference background across the hair outline before attaching the
# sampled colour field to the real strands. Silhouette always comes from mesh.
src32=src.astype('float32')
hairmask=np.zeros(src.shape[:2],'uint8')
poly=[(394,62),(426,43),(484,42),(521,81),(527,139),(568,177),(594,192),(650,226),(661,409),(642,426),(601,408),(549,351),(523,254),(522,192),(506,219),(496,209),(489,163),(425,164),(422,211),(402,222),(406,175),(388,195),(369,285),(328,376),(297,420),(236,425),(232,310),(268,247),(317,209),(358,192),(389,150)]
cv2.fillPoly(hairmask,[np.array(poly,np.int32)],1)
safe=(hairmask>0)&(b-r>24)&(b-g>20)&(r<192)&(b>77)
near=distance_transform_edt(~safe,return_distances=False,return_indices=True)
painted=src32[tuple(near)]
save('curl-palette',painted[24:438,224:678])
profile_mask=np.zeros_like(hairmask)
cv2.fillPoly(profile_mask,[np.array([(994,85),(1040,75),(1060,135),(1110,168),(1151,204),(1190,264),(1203,345),(1188,404),(1150,420),(1090,408),(1050,361),(1019,308),(1006,271),(999,246),(1013,211),(1000,183),(984,171)],np.int32)],1)
valid=(profile_mask>0)&(b-r>33)&(b-g>21)&(r<178)
idx=distance_transform_edt(~valid,return_distances=False,return_indices=True)
save('profile-curls',src[tuple(idx)][65:430,972:1215])
# A clean embroidered hem tile, disjoint from the printed apron above it.
v,u=np.meshgrid(np.linspace(0,1,700),np.linspace(0,1,1400),indexing='ij')
y=304+188*v
plain=sample(349+3*np.sin(16*u),450+7*v)*.25+np.array([57,53,118])*.75
orn=sample(342+57*(.5-.5*np.cos(2*np.pi*12*u)),np.interp(v,[0,.81,1],[300,448,489]))
k=np.clip((v-.81)/.065,0,1)
color=plain*(1-k[...,None])+orn*k[...,None]
save('embroidered-hem',color)
