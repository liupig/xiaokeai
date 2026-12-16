"""Loft horizontal elliptical sections from the two camera silhouettes."""
import numpy as np
from scipy.ndimage import gaussian_filter1d

# Front-plate height and the two limits of projected depth in the side plate.
SECTIONS=[
 [(143,225,231),(157,193,246),(177,163,232),(201,146,219),(232,142,228),(270,139,236),(310,128,222),(352,100,202),(391,70,165),(430,35,111),(454,21,60)],
 [(142,105,109),(168,99,121),(191,88,117),(219,83,124),(250,82,149),(296,94,167),(349,72,150),(397,51,111),(455,26,68)],
 [(218,318,331),(232,276,355),(261,246,340),(290,228,305),(322,214,305),(356,195,299),(393,143,279),(422,75,207),(455,31,100)],
 [(219,217,229),(242,175,247),(274,154,241),(307,146,225),(345,133,230),(386,90,209),(427,52,145),(455,23,90)],
 [(354,411,415),(369,343,428),(390,274,426),(417,212,408),(445,24,388),(475,51,386),(505,100,367),(535,139,311),(553,175,257),(572,186,209)],
 [(345,294,297),(363,256,315),(392,226,304),(424,163,315),(450,21,283),(480,73,273),(508,119,253),(538,161,199)],
 [(447,29,44),(471,31,125),(498,64,249),(521,114,335),(545,124,387),(568,124,398),(597,141,382),(624,142,353),(649,163,336),(674,196,309),(687,230,246)],
 [(446,22,44),(481,44,145),(515,76,234),(546,93,279),(572,106,309),(601,113,293),(625,139,257),(657,168,200)],
 [(450,24,42),(491,39,110),(543,70,189),(601,99,238),(657,127,286),(699,141,305),(737,177,294),(769,194,279),(803,195,225)],
 [(450,30,46),(504,45,113),(552,72,163),(619,107,223),(679,124,258),(728,140,268),(765,154,271),(799,164,242),(838,143,174)]]

def loft(coords,knots,index,mask,x0,y0,f):
    half=len(coords)//2
    rr=np.arange(mask.shape[0])+y0
    valid=mask.any(axis=1)
    lo=mask.argmax(axis=1)+x0-340
    hi=mask.shape[1]-1-mask[:,::-1].argmax(axis=1)+x0-340
    sign=(-1,1)[index%2]
    near=np.minimum(sign*lo,sign*hi)
    far=np.maximum(sign*lo,sign*hi)
    near,far=[gaussian_filter1d(np.interp(rr,rr[valid],bb[valid]),3.2) for bb in (near,far)]
    yr,left,right=np.array(SECTIONS[index]).T
    view=np.deg2rad(56)
    def sample(p,sg):
        X=p[:,0];Y=p[:,1];x=abs(X)
        a=np.interp(Y,rr,near);b=np.interp(Y,rr,far)
        # Account for the existing transverse sweep at the common attachment.
        raw=x-30*np.clip(1-x/100,0,1)**2
        u=np.clip(2*(raw-a)/np.maximum(b-a,5)-1,-1,1)
        d1=np.interp(Y,yr,left);d2=np.interp(Y,yr,right)
        mid=(d1+d2)*.5; r=(d2-d1)*.5
        rho=np.clip(.40+.49*np.exp(-((Y-450)/78)**2),.4,.89)
        D=mid+r*(rho*u+sg*np.sqrt(1-rho*rho)*np.sqrt(np.maximum(0,1-u*u)))
        z=(D+X*np.cos(view))/np.sin(view)
        # Draw the ten attachments up under the belt in a short S bend.
        root=np.clip((x-29)/87,0,1);root=root*root*(3-2*root)
        return (39+np.maximum(0,x-28)*.23)*(1-root)+root*z
    for s,p in ((-1,coords[:half]),(1,coords[half:])):p[:,2]=sample(p,s)
    rim=np.minimum(np.abs(coords[:half,2]-coords[half:,2]),300)
    # The closed forked perimeter has the same depth on both skin surfaces.
    import cv2
    dt=cv2.distanceTransform(mask.astype('uint8'),cv2.DIST_L2,5)
    X=coords[:half,0];Y=coords[:half,1];raw=X-sign*32*np.clip(1-abs(X)/95,0,1)**1.8
    px=np.clip(np.rint(raw+340-x0).astype(int),0,mask.shape[1]-1)
    py=np.clip(np.rint(Y-y0).astype(int),0,mask.shape[0]-1)
    taper=np.minimum(1,(dt[py,px]/7.)**.72)
    mid=.5*(coords[:half,2]+coords[half:,2])
    coords[:half,2]=mid-.5*rim*taper
    coords[half:,2]=mid+.5*rim*taper
    knots[:,2]=sample(knots,0)
