"""Use the profile plate to fit a second, independent projection of each brush."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d, maximum_filter1d

# (height on the frontal fitting last, forward profile boundary, rear boundary).
# The paired brushes occlude each other in profile. Stagger the unseen partner
# according to the visible roots and terminal wisps on plate 186.
PROFILES=[
 [(145,235,243),(168,205,250),(191,172,224),(224,139,213),(260,127,223),(302,118,236),(345,96,226),(389,65,180),(430,37,99),(461,25,57)],
 [(140,118,125),(170,105,127),(200,84,115),(229,82,132),(262,94,162),(305,105,167),(359,77,145),(415,42,94),(458,25,56)],
 [(217,329,338),(242,278,352),(273,241,344),(303,218,308),(342,192,303),(381,165,287),(408,110,243),(439,40,145),(464,25,68)],
 [(216,240,244),(247,185,248),(279,154,246),(309,140,221),(347,129,228),(383,95,192),(421,61,139),(460,24,63)],
 [(352,419,432),(374,370,431),(400,325,416),(429,235,395),(452,38,373),(474,65,373),(505,118,337),(536,166,294),(567,198,226)],
 [(345,269,286),(373,242,302),(402,203,304),(429,149,294),(452,36,275),(478,67,274),(506,129,245),(533,160,200)],
 [(449,33,43),(468,40,125),(494,85,249),(522,132,332),(549,160,375),(575,163,377),(603,175,363),(634,183,340),(663,197,312),(688,200,248)],
 [(449,34,48),(468,44,123),(492,73,186),(518,99,226),(545,121,250),(571,125,279),(600,141,269),(629,169,245),(652,174,208)],
 [(450,34,43),(480,42,111),(535,75,180),(595,99,227),(657,137,271),(697,168,303),(737,185,290),(773,199,275),(803,195,238)],
 [(451,33,43),(490,47,108),(551,76,169),(611,106,216),(670,120,241),(724,145,242),(761,161,253),(792,170,239),(831,154,188)]
]

def fit_profile(coords,knots,index):
    heights=np.rint(coords[:,1]).astype(int);lo=heights.min();hi=heights.max()
    mins=np.full(hi-lo+1,np.inf);maxs=-mins.copy()
    np.minimum.at(mins,heights-lo,coords[:,2]);np.maximum.at(maxs,heights-lo,coords[:,2])
    rows=np.arange(lo,hi+1);ok=np.isfinite(mins)
    mins=gaussian_filter1d(minimum_filter1d(np.interp(rows,rows[ok],mins[ok]),size=11),5)
    maxs=gaussian_filter1d(maximum_filter1d(np.interp(rows,rows[ok],maxs[ok]),size=11),5)
    y,a,b=np.array(PROFILES[index]).T
    def apply(p):
        z=p[:,2];lower=np.interp(p[:,1],rows,mins);upper=np.interp(p[:,1],rows,maxs)
        t=np.clip((z-lower)/np.maximum(upper-lower,1),0,1)
        new_z=np.interp(p[:,1],y,a)*(1-t)+np.interp(p[:,1],y,b)*t
        blend=.70*np.minimum(1,abs(p[:,0])/86)**.86
        p[:,2]=z+(new_z-z)*blend
    apply(coords);apply(knots)
