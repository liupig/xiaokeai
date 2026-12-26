"""Seat the clasp and check the moving fitted cloth against the intact legs in native PMX space."""
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, minimum_filter, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from model import pmx
from fitting import DressedPose
from restore_body import faces_by_material
from wardrobe_patterns import normalize
from tailor_volume import smooth


class Depth:
    """A triangle-sampled depth envelope in the actual posing coordinate system."""
    def __init__(self,xyz,faces):
        self.scale=64
        self.x0=-6;self.y0=2.5
        depth=np.full((1030,770),np.inf,dtype='f')
        tri=xyz[faces]
        for j in range(0,len(tri),900):
            batch=tri[j:j+900]
            k=np.arange(18)/17
            a,b=np.meshgrid(k,k);inside=a+b<=1.000001;a=a[inside];b=b[inside]
            q=batch[:,0:1]+(batch[:,1:2]-batch[:,0:1])*a[None,:,None]+(batch[:,2:3]-batch[:,0:1])*b[None,:,None]
            q=q.reshape(-1,3);x=np.rint((q[:,0]-self.x0)*self.scale).astype(int);y=np.rint((q[:,1]-self.y0)*self.scale).astype(int)
            keep=(x>=0)&(y>=0)&(x<depth.shape[1])&(y<depth.shape[0])
            np.minimum.at(depth,(y[keep],x[keep]),q[keep,2])
        missing=~np.isfinite(depth)
        dist,idx=distance_transform_edt(missing,return_indices=True)
        raw=depth[tuple(idx)]
        self.z=gaussian_filter(minimum_filter(raw,size=7),3.6)
        self.dist=dist/self.scale
    def read(self,q):
        ij=[(q[:,1]-self.y0)*self.scale,(q[:,0]-self.x0)*self.scale]
        z=map_coordinates(self.z,ij,order=1,mode='nearest')
        dist=map_coordinates(self.dist,ij,order=1,mode='nearest')
        return z,dist


def finish(runtime,output):
    fn=next(runtime.glob('*.pmx'));m=pmx.load(str(fn));groups=faces_by_material(m)
    idx=[np.unique(f) for f in groups];verts=m.vertices
    xyz=np.array([v.co for v in verts]);initial=xyz.copy()
    normals=np.array([v.normal for v in verts]);names={b.name:i for i,b in enumerate(m.bones)}
    matids={b.name:i for i,b in enumerate(m.materials)}
    pose_table=json.loads((runtime/'preview-pose.json').read_text('utf8'))
    rig_type=type('Rig',(),{'model':m})
    def bone_matrices(pose):
        rig=DressedPose(rig_type());rig.pose=pose
        return np.array([rig.skin(i) for i in range(len(m.bones))])
    allbones=np.zeros((len(verts),4),int);weights=np.zeros((len(verts),4))
    for i,v in enumerate(verts):
        w=v.weight;n=len(w.bones);allbones[i,:n]=w.bones
        weights[i,:n]=[1.] if w.type==0 else ([w.weights[0],1-w.weights[0]] if n==2 else w.weights)
    def skin(bones,ids):
        return np.einsum('nw,nwij->nij',weights[ids],bones[allbones[ids],:3,:])
    def posed(x,mat):
        return np.einsum('nij,nj->ni',mat[:,:,:3],x)+mat[:,:,3]
    def transfer(slots,base,old):
        source=idx[base];lookup=cKDTree(old[source]);delta=xyz[source]-old[source]
        for slot in slots:
            d,ix=lookup.query(old[idx[slot]],k=6);ws=1/(d*d+.00003)**1.55;ws/=ws.sum(1,keepdims=True)
            xyz[idx[slot]]=old[idx[slot]]+np.sum(delta[ix]*ws[:,:,None],axis=1)
    # The staggered central skirt is one cut length. Shape the two facings as
    # folded lips of that same cut, avoiding independent spear-like overlays.
    grid=idx[88].reshape(70,39);front=xyz[grid];source=cKDTree(initial[idx[88]])
    for s,edge in [(180,0),(181,-1)]:
        ids=idx[s];v=xyz[ids];line=front[:,edge]
        hh=line[:,1]
        centre=np.column_stack([np.interp(v[:,1],hh[::-1],line[::-1,k]) for k in (0,1,2)])
        width=np.clip(abs(v[:,0]-centre[:,0]),0,.10)
        xyz[ids,0]=centre[:,0]+(-1 if edge==0 else 1)*width
        xyz[ids,2]=centre[:,2]+.02+.85*width
    # Seat the support, engraving and pendant on the tangent plane of the
    # left-front sash instead of facing the viewer at a fixed depth.
    hardware=np.concatenate([idx[49],idx[194]])
    target_rows=idx[81].reshape(42,85);target=xyz[target_rows[33,20]]
    n=normalize(np.array([target[0],0,target[2]-.28]))
    tangent=np.array([-n[2],0,n[0]])
    local=xyz[hardware]-np.array([-1.03,14.37,-1.80])
    target=target+.095*n
    xyz[hardware]=target+local[:,0,None]*tangent+[0,1,0]*local[:,1,None]-local[:,2,None]*n
    # Move the whole assembly with its actual seat, including the lowered leaf.
    for i in hardware:verts[i].weight=verts[target_rows[33,20]].weight
    # Dirty remaining weight map entries after reanchoring the clasp.
    for i in hardware:
        w=verts[i].weight;nw=len(w.bones);allbones[i]=0;weights[i]=0;allbones[i,:nw]=w.bones
        weights[i,:nw]=[1.] if nw==1 else ([w.weights[0],1-w.weights[0]] if nw==2 else w.weights)
    # Make the front veil and ivory crossing leave the sash on the real fabric
    # surface; distribute departure over several rows to clear the waistband.
    surfaces=xyz[np.concatenate([idx[81],idx[175],idx[176],idx[88],idx[89],idx[90]])]
    depth=Depth(xyz,np.concatenate([groups[i] for i in (81,175,176,88,89,90)]))
    for j in [91,93,158,160,179]:
        ids=idx[j];q=xyz[ids];z,dist=depth.read(q);w=smooth((q[:,1]-11)/2)*smooth(1-dist/.45)
        q[:,2]+=w*(np.minimum(q[:,2],z-.046)-q[:,2]);xyz[ids]=q
    before_drape=xyz.copy()
    # Fit the central front to the body through actual standing deformation,
    # a lifted right thigh, and the neutral pelvis. Preserve the two intended
    # openings along its silhouette. UV, human geometry and bones stay fixed.
    bodyids=np.unique(groups[15]);remap=np.searchsorted(bodyids,groups[15])
    rects={83:(36,89),84:(65,87),87:(64,41),88:(70,39),89:(65,41),90:(65,41)}
    clearances={83:.105,84:.12,87:.14,88:.23,89:.17,90:.17}
    required={j:np.zeros(sh) for j,sh in rects.items()}
    poses=[{},pose_table]
    for side,amount in [('右',.27),('左',.24)]:
        extra=dict(pose_table)
        key=side+'足D';d,q,sc=extra.get(key,([0,0,0],[0,0,0,1],[1,1,1]))
        extra[key]=(d,(Rotation.from_quat(q)*Rotation.from_rotvec([amount,0,0])).as_quat().tolist(),sc)
        poses.append(extra)
    for pose in poses:
        bones=bone_matrices(pose);body=posed(xyz[bodyids],skin(bones,bodyids));shape=Depth(body,remap)
        for j,sh in rects.items():
            ids=idx[j];q=xyz[ids];mat=skin(bones,ids);p=posed(q,mat);z,dist=shape.read(p)
            if j==87:continue
            radial=(q[:,2]-.28)/np.maximum(.2,np.hypot(q[:,0],q[:,2]-.28))
            frontweight=np.ones(len(ids)) if j==88 else smooth((-radial+.15)/.63)
            # Smooth beyond the body contour to keep a draped cross-section.
            penetration=np.maximum(0,p[:,2]-z+clearances[j])
            active=frontweight*smooth(1-dist/.65)*smooth((16.-q[:,1])/.8)
            delta=active*penetration/np.maximum(.65,mat[:,2,2])
            required[j]=np.maximum(required[j],delta.reshape(sh))
    for j,sh in rects.items():
        ids=idx[j].reshape(sh);v=required[j];pad=gaussian_filter(v,(3.6,2.7),mode='nearest')
        d=np.maximum(v,pad*.97)
        if j==88:
            # A woven panel bridges the valley between both knees. Ease the
            # full width into the same smooth arch instead of two tight bulges.
            peak=np.percentile(d,90,axis=1)
            d=np.maximum(d,.90*gaussian_filter(peak,2.7)[:,None])*smooth((15.42-xyz[ids,1])/.55)
        xyz[ids,2]-=d
        print('posed clearance applied',j,round(float(d.max()),3),flush=True)
    transfer([68,178,180,181],88,before_drape)
    for k,base in [(77,89),(78,90)]:
        transfer([k],base,initial)
    # Reduce broad bands to the two fine, low decorations on the actual flared
    # side fabric. The tall plain area retains a directional wine-satin weave.
    side=Image.open(runtime/'textures/195-side-brocade.jpg').convert('RGB')
    a=np.asarray(side).astype(float);hh,ww=a.shape[:2]
    yy,xx=np.mgrid[:hh,:ww];v=yy/(hh-1);u=xx/(ww-1)
    light=4.1*np.sin(10*u+2.7*v)+1.25*np.sin(18*u-v)+.75*np.sin(2.1*xx+.09*yy)
    base=np.array([109,37,46])+light[:,:,None]*[1.4,.80,1.]
    from scipy.ndimage import map_coordinates as sample
    coords=[(np.clip((v-.60)/.40,0,1))*(hh-1),u*(ww-1)]
    silk=np.stack([sample(c,coords,order=1) for c in a.transpose(2,0,1)],2)
    lum=silk@np.array([.30,.59,.11])
    gold=np.clip((silk[:,:,1]-silk[:,:,2]-1)/28,0,1)*np.clip((lum-56)/67,0,1)
    w=(smooth((v-.66)/.10)*(.31+.50*gold))[:,:,None]
    Image.fromarray(np.uint8(np.clip(base*(1-w)+silk*w,0,255))).save(runtime/'textures/195-side-brocade.jpg',quality=96)
    # The two long back veils broaden from the crossing into pointed leaves.
    for j in (114,116):
        ids=idx[j].reshape(39,21);p=xyz[ids];t=np.linspace(0,1,39)[:,None,None]
        mid=p.mean(1,keepdims=True);p=mid+(p-mid)*(.72+.74*np.sin(np.pi*t))*(1-.97*smooth((t-.66)/.34))
        p[:,:,1]+=.16*np.sin(np.linspace(0,np.pi,21))[None,:]*np.sin(np.pi*t[:,:,0]);xyz[ids]=p
    transfer([23],114,initial);transfer([24],116,initial)
    # Recompute smooth normals for each revised piece from its PMX winding,
    # and keep double-sided relief intact where the clasp has a real reverse.
    for j in [23,24,49,68,77,78,83,84,87,88,89,90,91,93,114,116,158,160,178,179,180,181,194]:
        ids=idx[j];f=groups[j];tri=xyz[f];n=-np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        smooth_normal=np.zeros((len(ids),3))
        for col in np.searchsorted(ids,f).T:np.add.at(smooth_normal,col,n)
        n=normalize(smooth_normal);good=np.linalg.norm(n,axis=1)>.1;normals[ids[good]]=n[good]
    changed=np.max(abs(xyz-initial),axis=1)>1e-7
    assert not changed[np.unique(np.concatenate(groups[:19]))].any()
    for i in np.flatnonzero(changed):verts[i].co=xyz[i].tolist();verts[i].normal=normals[i].tolist()
    pmx.save(str(fn),m)
    with ZipFile(output/'苏貔貅-立体裁衣-PMX.zip','w',ZIP_DEFLATED,compresslevel=3) as archive:
        for f in sorted(runtime.rglob('*')):
            if f.is_file():archive.write(f,f.relative_to(runtime))
    print('Skirt and clasp seated; moved',int(changed.sum()),'vertices.',flush=True)

if __name__=='__main__':
    import sys
    finish(*(Path(v).resolve() for v in sys.argv[1:3]))
