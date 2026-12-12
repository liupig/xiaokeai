"""Retouch V29 jaw shading in PMX rest space. Keep the original skinning and face outlines."""
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
BASE = here.parent/'v29'

def smooth(a, b, v):
    u = np.clip((v-a)/(b-a), 0, 1)
    return u*u*(3-2*u)

def jaw_weight(pos, face):
    x,y,z = pos.T
    if face:
        edge = 19.81 + .93*np.abs(x)**1.32
        return ((1-smooth(.025,.345,y-edge)) * (1-smooth(.73,.85,np.abs(x)))
                * (1-smooth(.22,.42,z)))
    return smooth(19.40,19.93,y)*(1-smooth(.40,.91,z))*(1-smooth(.67,.91,np.abs(x)))

def relief_normal(pos, normal):
    # Continue the cheek's lighting plane around the turn under the mandible.
    # The mesh and its silhouette still follow the original chin.
    w = jaw_weight(pos,True)[:,None]
    aim = np.column_stack((.80*pos[:,0]/.70, np.full(len(pos),-.24), -np.ones(len(pos))))
    aim /= np.linalg.norm(aim,axis=1)[:,None]
    n = normal*(1-w) + aim*w
    return n/np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])

def paint_mask(uv, tri, weights, size):
    from scipy.ndimage import distance_transform_edt
    mask = np.zeros((size,size),'f')
    covered = np.zeros(mask.shape,bool)
    p = uv*size-.5
    for inds in tri:
        a,b,c = p[inds]
        lo = np.maximum(0,np.floor(np.minimum(np.minimum(a,b),c)).astype(int))
        hi = np.minimum(size-1,np.ceil(np.maximum(np.maximum(a,b),c)).astype(int))
        dx,dy=b-a
        ex,ey=c-a
        det=dx*ey-dy*ex
        if abs(det)<1e-7 or (lo>hi).any(): continue
        yy,xx=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
        u=((xx-a[0])*ey-(yy-a[1])*ex)/det
        v=((yy-a[1])*dx-(xx-a[0])*dy)/det
        take=(u>=0)&(v>=0)&(u+v<=1)
        row,col=yy[take],xx[take]
        w0,w1,w2=weights[inds]
        mask[row,col]=np.maximum(mask[row,col],w0+(w1-w0)*u[take]+(w2-w0)*v[take])
        covered[row,col]=True
    # Only bleed into the texture filter footprint around each UV island.
    dist,near=distance_transform_edt(~covered,return_indices=True)
    return mask[tuple(near)]*(1-smooth(2,8,dist))

def build():
    from io import BytesIO
    import hashlib,struct,zipfile
    import cv2
    from PIL import Image
    runtime=here/'runtime'
    runtime.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(next(BASE.glob('*.zip'))) as archive:
        archive.extractall(runtime)
    path=next(runtime.glob('*.pmx'))
    blob=bytearray(path.read_bytes())
    fp=BytesIO(blob)
    def count():return struct.unpack('<i',fp.read(4))[0]
    def string():return fp.read(count()).decode(encoding)
    fp.seek(8)
    enc,extra,vi,ti,_,bi,_,_=fp.read(fp.read(1)[0])[:8]
    encoding=['utf-16-le','utf8'][enc]
    for _ in range(4):string()
    offsets=np.empty(count(),dtype=np.int64)
    sizes=[bi,2*bi+4,4*bi+16,2*bi+40,4*bi+16]
    for i in range(len(offsets)):
        offsets[i]=fp.tell()
        fp.seek(32+16*extra,1)
        fp.seek(sizes[fp.read(1)[0]]+4,1)
    faces=np.frombuffer(fp.read(count()*vi),dtype='<u'+str(vi)).reshape(-1,3)
    textures=[string() for _ in range(count())]
    start=0
    for _ in range(count()):
        name=string();string()
        fp.seek(65,1)
        tid=int.from_bytes(fp.read(ti),'little',signed=True)
        fp.seek(ti+1,1)
        fp.seek(1 if fp.read(1)[0] else ti,1)
        string()
        ntri=count()//3
        group=faces[start:start+ntri];start+=ntri
        if name not in ('Face_','Up_Skin'):continue
        ids,idx=np.unique(group,return_inverse=True)
        ids_off=offsets[ids,None]
        data=np.frombuffer(blob,'u1')[ids_off+np.arange(32)].view('<f4')
        p,n,uv=data[:,:3],data[:,3:6],data[:,6:]
        face=name=='Face_'
        weights=jaw_weight(p,face)
        if face:
            sel=weights>1e-5
            values=relief_normal(p[sel],n[sel]).astype('<f4').view('u1')
            np.frombuffer(blob,'u1')[ids_off[sel]+np.arange(12,24)]=values
        tex=textures[tid].replace('\\','/')
        im=np.array(Image.open(runtime/tex).convert('RGBA'))
        mask=paint_mask(uv,idx.reshape(-1,3),weights,1024)
        mask=cv2.resize(mask,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_LINEAR)
        rgb=im[:,:,:3].astype('f')
        # Lift just the baked red-brown underside towards the local peach pigment.
        floor=np.array([253,185,194] if face else [249,175,184])
        im[:,:,:3]=np.uint8(np.rint(rgb+.95*mask[:,:,None]*np.maximum(0,floor-rgb)))
        out=here/(name+'.png');Image.fromarray(im).save(out)
        bits=out.read_bytes()
        hashed=hashlib.sha256(bits).hexdigest()[:18]+'.png'
        old=Path(tex).name.encode(encoding)
        assert blob.count(old)==1 and len(old)==len(hashed.encode(encoding))
        blob=blob.replace(old,hashed.encode(encoding))
        (runtime/'textures'/hashed).write_bytes(bits)
    path.write_bytes(blob)

if __name__=='__main__':build()
