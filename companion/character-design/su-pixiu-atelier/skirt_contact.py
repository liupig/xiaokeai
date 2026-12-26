"""Fit PMX contact shapes to the existing body and describe the stage's garment layers."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import gaussian_filter
from armhole_fit import Mannequin, RadialSurface
from model import pmx, bdef
from restore_body import faces_by_material
from skirt_grain import bind_rigid, hinge
from skirt_tailoring import frame, grid, mix, fade


def capsule(rigid,a,b,radius):
    a,b=np.asarray(a),np.asarray(b)
    d=b-a
    if d[1]<0:d=-d
    rigid.type=2
    rigid.location=((a+b)*.5).tolist()
    rigid.size=[float(radius),float(np.linalg.norm(d)),0.]
    rigid.rotation=[float(np.arctan2(d[2],d[1])),0.,float(-np.arctan2(d[0],np.hypot(d[1],d[2])))]


def fit_lining(figure):
    """Cut a single circumference outside both thighs in the standing pose."""
    f=figure
    skin=np.concatenate([f.groups[i] for i in (13,15,17)])
    arms=np.array([any(s in f.m.bones[j].name for s in ('腕','ひじ','手首','手捩','指')) for j in f.palette])
    skin=skin[f.w[skin][:,:,arms].sum(2).mean(1)<.12]
    mid=f.p[skin].mean(1)
    skin=skin[np.abs(mid[:,0]-267)<np.interp(mid[:,1],[293,334,376,420],[41,55,63,64])]
    heights=np.arange(292.,422.,.9)
    sections=RadialSurface(f,skin,heights,frame,72.,far=True)
    angles=np.arange(sections.cols)*2*np.pi/sections.cols
    axes=np.array([np.sin(angles),np.cos(angles)]).T
    hull_radii=np.empty_like(sections.raw)
    for i,radii in enumerate(sections.raw):
        planes=ConvexHull(axes*radii[:,None]).equations
        projection=planes[:,:2]@axes.T
        hull_radii[i]=np.min(-planes[:,2,None]/np.where(projection>1e-7,projection,np.inf)
                             +np.where(projection>1e-7,0,np.inf),axis=0)
    radius=np.maximum(hull_radii,gaussian_filter(hull_radii,(1.2,1.5),mode=('nearest','wrap')))
    for k,cols in [(83,89),(84,87)]:
        ids=f.ids[k].reshape(-1,cols);old=f.p[ids].copy()
        _,u=grid(ids.shape)
        a=(u-.5)*2*np.pi if k==83 else .45+u*(2*np.pi-.9)
        h=old[...,1]
        o,n,r,w=sections.sample(h,a,radius)
        new=o+n*(r+(.35 if k==83 else .65))[...,None]
        # Keep the original stitched edge under the sash. The convex cut is
        # needed lower down, where a single skirt must bridge the two thighs.
        amount=fade((h-342)/28)
        if k==84:amount*=1-fade((h-368)/49)
        mask=amount>.00001
        # The lower petticoat keeps the skinning it uses below the hip.
        source=ids[mask];weights=[]
        extra=np.setdiff1d(np.unique(f.bi[source][f.bw[source]>1e-8]),f.palette)
        palette=f.palette;f.palette=np.r_[palette,extra]
        for bone in f.palette:weights.append(np.sum(np.where(f.bi[source]==bone,f.bw[source],0),axis=-1))
        target=np.pad(w[mask],((0,0),(0,len(extra))))
        f.set(source,mix(old[mask],new[mask],amount[mask]),mix(np.stack(weights,-1),target,amount[mask]))
        f.palette=palette
    f.normals([83,84])

def refine_contact_panels(m):
    """Split long cloth triangles before skinning so contact can follow a curved shin."""
    groups=faces_by_material(m)
    for slot in (83,84,88):
        faces=groups[slot]
        edges=np.stack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]),axis=1)
        edges,inv=np.unique(np.sort(edges.reshape(-1,2),axis=1),axis=0,return_inverse=True)
        start=len(m.vertices)
        for l,r in edges:
            a,b=m.vertices[l],m.vertices[r]
            v=pmx.Vertex()
            v.co=((np.asarray(a.co)+b.co)*.5).tolist()
            normal=np.asarray(a.normal)+b.normal
            v.normal=(normal/max(np.linalg.norm(normal),1e-8)).tolist()
            v.uv=((np.asarray(a.uv)+b.uv)*.5).tolist()
            v.additional_uvs=((np.asarray(a.additional_uvs)+b.additional_uvs)*.5).tolist()
            v.edge_scale=(a.edge_scale+b.edge_scale)*.5
            mass={}
            for source in (a,b):
                w=source.weight
                weights=[1.] if w.type==0 else [w.weights[0],1-w.weights[0]] if len(w.bones)==2 else w.weights
                for bone,weight in zip(w.bones,weights):
                    if weight>0:mass[bone]=mass.get(bone,0.)+weight
            bones=sorted(mass,key=mass.get,reverse=True)[:4]
            weights=np.array([mass[j] for j in bones]);v.weight=bdef(bones,(weights/weights.sum()).tolist())
            m.vertices.append(v)
        for morph in m.morphs:
            if not isinstance(morph,pmx.VertexMorph):continue
            offsets={o.index:np.array(o.offset) for o in morph.offsets}
            if not offsets or not any(i in offsets for i in np.unique(faces)):continue
            for j,(l,r) in enumerate(edges):
                if l not in offsets and r not in offsets:continue
                added=pmx.VertexMorphOffset()
                added.index=start+j;added.offset=((offsets.get(l,0.)+offsets.get(r,0.))*.5).tolist()
                morph.offsets.append(added)
        a,b,c=faces.T;ab,bc,ca=(start+inv.reshape(-1,3)).T
        split=np.stack((a,ab,ca,ab,b,bc,ca,bc,c,ab,bc,ca),axis=1).reshape(-1,3)
        groups[slot]=split;m.materials[slot].vertex_count=split.size
    m.faces=np.concatenate(groups).tolist()


def build(source,runtime):
    if source==runtime:raise ValueError('A separate edition is required')
    shutil.copytree(source,runtime,dirs_exist_ok=True)
    path=next(runtime.glob('*.pmx'))
    f=Mannequin(runtime)
    fit_lining(f)
    m=f.m
    slots=faces_by_material(m)
    coordinates=np.array([v.co for v in m.vertices])
    skin=coordinates[np.unique(np.concatenate([slots[i] for i in (13,15,17)]))]
    bones={b.name:i for i,b in enumerate(m.bones)}
    rigids={r.name:r for r in m.rigids}
    chains={}
    def place(name):return np.array(m.bones[bones[name]].location)
    def fixed(name,bone):
        index=bind_rigid(m,name,bones[bone],place(bone),.32,0,12,1<<11)
        return m.rigids[index]
    for side in '左右':
        thigh=side+'足D';calf=side+'ひざD';foot=side+'足首D'
        hip=place(thigh);knee=place(calf);ankle=place(foot)
        sign=np.sign(hip[0])
        leg=skin[(skin[:,0]*sign>=0)&(skin[:,0]*sign<2.2)]
        def section(y,guess):
            pts=leg[abs(leg[:,1]-y)<.28]
            if len(pts)<8:return guess
            return np.array([.5*(pts[:,0].min()+pts[:,0].max()),y,.5*(pts[:,2].min()+pts[:,2].max())])
        for n,(f0,f1,radius) in enumerate(((.08,.34,.78),(.34,.67,.68),(.67,.96,.50))):
            a=hip+(knee-hip)*f0;b=hip+(knee-hip)*f1
            capsule(rigids[side+'腿·裙布接触'+str(n+1)],section(a[1],a),section(b[1],b),radius)
        for n,(f0,f1,radius) in enumerate(((.01,.32,.48),(.30,.64,.47),(.62,.98,.30))):
            a=knee+(ankle-knee)*f0;b=knee+(ankle-knee)*f1
            capsule(fixed(side+'胫·裙布接触'+str(n+1),calf),section(a[1],a),section(b[1],b),radius)
        tip=place(side+'つま先')
        capsule(fixed(side+'脚·裙布接触',foot),ankle+[0,-.65,-.10],tip+[0,.22,.20],.30)
        pelvis=fixed(side+'胯·裙布接触','下半身')
        capsule(pelvis,hip+[0,-.10,-.02],hip*.0+[sign*.74,14.48,.38],.73)
        prev=bind_rigid(m,side+'侧裙·承重点',bones['裾'+side+'0'],place('裾'+side+'1'),.13,0,11,0)
        names=[m.rigids[prev].name]
        for i in range(1,4):
            key='裾'+side+str(i);a=place(key)
            b=place('裾'+side+str(i+1)) if i<3 else a+[sign*.13,-1.65,.57]
            label=side+'侧裙·布褶'+str(i)
            idx=bind_rigid(m,label,bones[key],(a+b)/2,.28,1,11,1<<12)
            # Extend down the panel, leaving clearance at both hinges.
            capsule(m.rigids[idx],a+(b-a)*.25,a+(b-a)*.75,.22)
            hinge(m,label,prev,idx,a,.13)
            prev=idx;names.append(label)
        chains[side+'侧裙']=names
    for prefix,k in [('前裙',88),('后裙',87)]:
        pts=coordinates[np.unique(slots[k])]
        names=[prefix+'·承重点']
        for n in range(1,5):
            name=prefix+'·布褶'+str(n)
            r=rigids[name];p=np.array(r.location);row=pts[abs(pts[:,1]-p[1])<.28]
            span=np.ptp(row[:,0]) if len(row)>4 else .9
            half=max(.17,min(1.42,span*.43))
            capsule(r,p+[-half,0,0],p+[half,0,0],.17)
            names.append(name)
        chains[prefix]=names
    def entry(ids,direction,layer,gap):
        return dict(materials=[m.materials[i].name for i in ids],direction=direction,layer=layer,gap=gap)
    profile_path=runtime/'xiaokeai-pbr.json'
    cfg=json.loads(profile_path.read_text('utf8'))
    cfg['garmentContact']=dict(hip='下半身',ankle='左足首D',skin=[m.materials[i].name for i in (13,15,17)],
        groups=[entry([83],'ring',1,.105),entry([85,86,111,112],'around',1,.09),entry([84],'petticoat',1,.10),
                entry([88],'front',2,.13),entry([68,178],'front',2,.136),
                entry([87],'back',2,.14),entry([195],'back',2,.125),
                entry([89,90,77,78],'around',2,.135),entry([180,181,196,197],'around',2,.115),
                entry([91,93,158,159,160,161,21,22,60,61,62,63],'front',3,.18),
                entry([114,116,23,24],'back',3,.18),entry([92,94,162,163],'around',1,.075)],
        nativeChains=chains)
    profile_path.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    note=runtime/'角色说明.txt'
    note.write_text('苏貔貅 · 裙装碰撞版\n髋、腿和脚部设有 PMX 碰撞体。小可爱舞台同时使用随当帧人体变形的裙片接触面。\n'+'\n'.join(note.read_text('utf8').splitlines()[2:]),'utf8')
    refine_contact_panels(m)
    pmx.save(str(path),m)
    print('Skirt physics bodies',sum(r.collision_group_number==11 for r in m.rigids),
          'body colliders',sum(r.collision_group_number==12 for r in m.rigids),'joints',len(m.joints),flush=True)

if __name__=='__main__':build(*(Path(x).resolve() for x in sys.argv[1:3]))
