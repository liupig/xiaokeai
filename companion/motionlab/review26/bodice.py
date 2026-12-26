"""Collision against horizontal hulls of the actual PMX bodice, in chest-local metres."""
from studio import *
from common import *
from finish import channel_merge,separate
from audit import audit
from scipy.ndimage import distance_transform_edt,map_coordinates,gaussian_filter,maximum_filter1d
from scipy.spatial import ConvexHull
from scipy.interpolate import PchipInterpolator
from functools import lru_cache
import shutil

step=.0035
origin=np.array([-.24,-.245,-.249])
def prepare():
    data=json.loads((DIR26/'rig.json').read_bytes())['skins']
    xyz=np.vstack([np.array(data['near:'+k]) for k in ['上半身2','上半身']])[:,:3]*scale
    # Geometry is stored in the rest coordinate system. Keep both sides of
    # the bow, front panel and back. Exclude loose hair and moving sleeves.
    q={k:R.identity(1) for k in ['全ての親','センター']}
    ref=fk(q,np.zeros((1,3)),['上半身2'])[0]['上半身2'][0]
    xyz-=ref
    A,B,C=[origin[k]+np.arange(n)*step for k,n in enumerate([139,143,143])]
    X,Z=np.meshgrid(A,C,indexing='ij')
    mask=np.zeros((len(A),len(B),len(C)),bool)
    for k,y in enumerate(B):
        if y<-.176 or y>.209:continue
        section=xyz[abs(xyz[:,1]-y)<.009][:,[0,2]]
        if len(section)<6:continue
        hull=ConvexHull(section)
        region=np.ones_like(X,dtype=bool)
        for nx,nz,d in hull.equations:region&=nx*X+nz*Z+d<=0
        mask[:,k]=region
    # Round voxel stair steps to keep the gradient continuous in motion.
    phi=gaussian_filter((distance_transform_edt(~mask)-distance_transform_edt(mask))*step,1.12)
    fields=np.asarray([phi,*np.gradient(phi,step)],dtype=np.float32)
    np.save(DIR26/'bodice.npy',fields)
    print('bodice',ref.round(4),len(xyz),'vertices',mask.sum(),flush=True)

@lru_cache(None)
def field():return np.load(DIR26.parent/'v25/bodice.npy')
def points(z,w,s):
    # Probe the wrist and cuff, across the heel of the hand and along
    # every phalanx. The first six samples are on the forearm and sleeve.
    wrist=z[s+'手首'];elbow=z[s+'ひじ']
    buf=[];rad=[]
    def add(x,r):buf.append(x);rad.append(r)
    for a,r in zip([0,.22,.44,.65,.82,.92,1],[.036,.037,.036,.038,.043,.043,.031]):
        add(elbow+(wrist-elbow)*a,r)
    for name in ('人指１','中指１','小指１'):
        add((wrist+z[s+name])*.5,.023)
    for d in digits:
        chain=[s+d+'指'+k for k in ('０１２先' if d=='親' else '１２３先')]
        for j,key in enumerate(chain):
            add(z[key],[.016,.011,.009,.008][j])
            if j:add(.5*(z[key]+z[chain[j-1]]),[0,.012,.010,.009][j])
    local=(np.stack(buf,1)-z['上半身2'][:,None])@w['上半身2'].as_matrix()
    return local,np.array(rad)
def sample(cloud,radii):
    # Avoid extrapolating the signed distance outside the sampled box.
    mask=(np.abs(cloud[:,:,[0,2]])<.220).all(2)&(cloud[:,:,1]>-.234)&(cloud[:,:,1]<.246)
    value=np.full(mask.shape,.25)
    if mask.any():value[mask]=map_coordinates(field()[0],((cloud[mask]-origin)/step).T,order=1,mode='nearest')
    return value-radii
def nearest(cloud,radii):
    d=sample(cloud,radii)
    j=d.argmin(1);row=np.arange(len(d))
    return d[row,j],cloud[row,j],j
def grad(p):
    xyz=((p-origin)/step).T
    return unit(np.stack([map_coordinates(a,xyz,order=1,mode='nearest') for a in field()[1:]],axis=-1))

def measure(q,p):
    z,w=frames(q,p)
    data=[]
    for s in sides:
        a,r=points(z,w,s)
        d=sample(a,r)
        data.append(np.column_stack([d.min(1),d[:,6:].min(1),d[:,10:].min(1)]))
    return np.stack(data,axis=1)
def stats(arr):
    return dict(contactFrames=int((arr[:,:,0].min(1)<0).sum()),handFrames=int((arr[:,:,1].min(1)<0).sum()),
       fingerFrames=int((arr[:,:,2].min(1)<0).sum()),deepFrames=int((arr[:,:,1].min(1)<-.01).sum()),minimumMm=round(arr[:,:,0].min()*1000,2),handMinMm=round(arr[:,:,1].min()*1000,2))
