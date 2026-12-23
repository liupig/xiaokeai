"""Sagittal reference. Coordinates are measured on the 918 x 783 study.
The illustration is offset upwards 8 px as a whole to register the central
lip split and chin with the accepted frontal view. Never rescale between takes.
"""
import numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from measure import profiles,profile,prior
# Landmarks follow the center of the illustrated contour. Hair and stray
# strands above the nasal bridge are explicitly excluded.
face_pts=np.array([(288,242),(303,232),(316,220),(329,208),(342,195),(354,182.5),(363,171),(370,161.2),(376,151),(380,147),(384.5,145.5),(391,146),(398,147.8),(406,151.2),(414,156.3),(422,162.8),(430,170.5),(437,178.7),(443,187),(449,196.7),(454,202.7),(462,207.9),(469,209.65),(475,210.05),(482,209.2),(489,206.4),(495,202.7),(500,199.65),(504,199.8),(510,202.2),(517,205.9),(523,210.7),(529,216.8),(533,222.4),(536,231),(538,233),(542,230.25),(549,226.35),(557,223.8),(564,223.14),(571,224.2),(576,226.3),(581,230.1),(586,236.0),(592,242.9),(599,247.4),(608,250.4),(616,251.61),(627,251.9),(642,251.1),(656,250.25),(664,250.35),(674,251.4),(683,253.8),(690,257.4),(696,261.8),(702,268),(707,275.8),(711,285),(713.7,296.0)],float)
base_pts=np.array([(269,702.8),(279,708.8),(290,712.9),(302,714.60),(315,714.51),(334,712.7),(360,708.6),(395,703.65),(424,699.6),(444,698.25),(455,698.62),(465,700.7),(473,704.35),(481,710.6),(488,720.8),(495,735.6),(502,759.5),(509,783.4)],float)
face_pts[:,0]-=8;base_pts[:,1]-=8
reference=CubicSpline(*face_pts.T,bc_type='natural')
bottom=CubicSpline(*base_pts.T,bc_type='natural')
def ease(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def bell(x,a,r):return np.exp(-np.square((x-a)/r))
def spline(points):
 a,b=np.asarray(points,dtype=float).T
 c=CubicSpline(a,b,bc_type='natural')
 return lambda x:c(np.clip(x,a[0],a[-1]))
def make_shift(P):
 yy=np.arange(243,706,.125)
 raw=profile(profiles(P),yy)
 # Shape the outer envelope. Smooth the displacement rather than the curve
 # itself, to retain the two lip lobes. The lip seam is treated separately.
 d=reference(yy.clip(280,705))-raw
 d=gaussian_filter1d(d,1.62*8)
 u=gaussian_filter1d(d,3.2*8)
 d=d+(u-d)*bell(yy,528,16)
 d*=ease(246,313,yy)
 bridge=spline([(228,252.6),(240,252.0),(254,249.9),(266,246.5),(278,241.25),(292,232.93),(306,221.55),(320,208.87),(330,199.04),(345,183.55)])
 d+=(bridge(yy)-raw-d)*ease(227,254,yy)*ease(336,312,yy)
 d+=(-9.15-d)*ease(687,701,yy)
 return CubicSpline(yy,d)
def coords(v):
 l,y,z=v.T
 return 717-3*z,(y-260)*3,l*3
def convert(v,dx,dy):
 q=v.copy();q[:,1]+=dy/3;q[:,2]-=dx/3
 return q
def form(v,offset):
 x,y,l=coords(v)
 # Smoothly spread profile changes through the bridge, philtrum and mental pad.
 # The span grows toward the jaw. Nothing shifts laterally in the front view.
 r=44+27*ease(416,459,y)+19*ease(541,596,y)+16*ease(630,700,y)
 depth=ease(361,253,x)
 dx=offset(np.clip(y,243,705))*np.exp(-np.power(l/r,2))*depth
 dx-=2.62*bell(y,528.5,5.25)*ease(218,241,x)*ease(282,251,x)*bell(l,0,41)
 # Hold the inner corner where the split meets the cheek; preserve the
 # outer vermilion. Avoid a notch where a tooth is seen nearly edge-on.
 dx+=2.85*bell(y,525,11)*bell(x,302,39)*bell(abs(l),94,31)

 # Carry the vermilion into the inner lip, without dragging the teeth forward.
 dx+=3.12*ease(227,234,x)*ease(244,234,x)*bell(y,527.5,3.55)*bell(l,0,23)
 dx+=.64*bell(y,520,2.25)*bell(l,0,24)*bell(x,216,15)
 # Keep the profile unchanged while fairing the 45-65 degree support planes.
 dx+=(-3.20*bell(y,588,27)*bell(abs(l),147,52)+4.50*bell(y,641,40)*bell(abs(l),62,45)*ease(0,53,abs(l)))*ease(412,357,x)
 dx+=2.82*bell(y,696.9,6.85)*bell(l,0,58)*ease(330,281,x)
 dy=0.*y
 # The underside of the chin rolls toward the throat and blends into its
 # narrower section. The slight lift of the underside leaves the tip in place.
 dx+=(1.1*bell(x,303,44))*ease(693,705,y)*bell(l,0,63)
 dy+=spline([(244,0),(262,0),(279,.4),(303,.13),(335,.08),(373,-.11),(400,.4),(421,.25),(437,.56),(448,.95),(465,1.9),(495,0)])(x)*ease(620,692,y)*bell(l,0,67)*ease(503,470,x)
 return convert(v,dx,dy)
def throat(v):
 x,y,l=coords(v)
 a=ease(635,675,y)*ease(776,741,y)*ease(620,520,x)*bell(l,0,73)
 dx=spline([(625,0),(665,4),(684,10),(693,13.2),(702,12.7),(711,4.1),(726,-3.45),(745,-5.6),(766,-5.0),(782,0)])(y)
 dy=spline([(625,0),(670,.95),(684,.65),(690,-1.25),(695,-3.1),(702,-1.50),(711,4.65),(727,5.1),(750,1.7),(778,0)])(y)
 return convert(v,a*dx,a*dy)
