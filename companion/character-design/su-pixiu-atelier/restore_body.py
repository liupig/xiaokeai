"""Recover the V37 fitting body and refit only the independent costume meshes."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import argparse, gc, json, shutil
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
from model import pmx, BASE, HERE

BODY = 19
SKIP = {19, 20, 76, 80}   # Previous replacement legs, eye sockets and nape.
def faces_by_material(m):
    faces=np.array(m.faces, np.int32)
    return np.split(faces, np.cumsum([s.vertex_count//3 for s in m.materials])[:-1])

def reduced_source(folder):
    m=pmx.load(str(next(folder.glob('*.pmx'))))
    groups=faces_by_material(m)[:BODY]
    ids=np.unique(np.concatenate(groups))
    r=SimpleNamespace(vertices={int(i):m.vertices[i] for i in ids}, groups=groups,
                      bones=m.bones, materials=m.materials[:BODY], morphs=m.morphs[:13])
    del m
    gc.collect()
    return r

def triangle_key(verts, face):
    return tuple(sorted(tuple(verts[i].co) for i in face))

def vertex_key(v):
    return tuple(v.co),tuple(v.normal),tuple(v.uv),tuple(v.weight.bones),tuple(v.weight.weights)

def layer(name):
    if name.startswith(('Face','Eye','Up_','Down_','Qingyi')):return '人体'
    if name.startswith(('霜绒','狐火','玄尖')):return '狐耳狐尾'
    if name.startswith('月银'):return '头发'
    if any(s in name for s in ('鎏线','耳坠','凤羽月簪','月白 · 珠面')):return '首饰'
    return '衣装'

def body_from_sources():
    base=reduced_source(BASE)
    complete=reduced_source(BASE.parents[1]/'v20/runtime')
    cut=next(i for i,b in enumerate(base.bones) if b.name=='Tail.0')
    assert [b.name for b in base.bones[:cut]]==[b.name for b in complete.bones[:cut]]
    vertices=[]; ids={}; groups=[]; added=[]; prefix_indices=[]
    for mat,faces in enumerate(base.groups):
        for i in np.unique(faces):
            if i not in ids:
                ids[i]=len(vertices);vertices.append(base.vertices[i])
        groups.append([[ids[i] for i in tri] for tri in faces])
        prefix_indices.append(np.unique(groups[-1]))
    # Old atelier generated the front portrait UV overlay in precisely this order.
    native_count=len(vertices)
    for j,(original,template) in enumerate(zip(base.groups,complete.groups)):
        old={triangle_key(base.vertices,t) for t in original}
        all_keys={triangle_key(complete.vertices,t) for t in template}
        assert old <= all_keys,base.materials[j].name
        cut_faces=[t for t in template if triangle_key(complete.vertices,t) not in old]
        added.append(len(cut_faces))
        if not cut_faces:continue
        lookup={vertex_key(vertices[i]):i for i in prefix_indices[j]}
        for tri in cut_faces:
            dst=[]
            for source in tri:
                v=complete.vertices[source];key=vertex_key(v)
                if key not in lookup:
                    lookup[key]=len(vertices);vertices.append(v)
                dst.append(lookup[key])
            groups[j].append(dst)
    assert sum(added)==23312
    for v in vertices:
        assert max(v.weight.bones)<cut
    morphs=deepcopy(base.morphs)
    for morph in morphs:
        morph.offsets=[o for o in morph.offsets if o.index in ids]
        for o in morph.offsets:o.index=ids[o.index]
    return vertices,groups,morphs,base.bones[:cut],native_count,prefix_indices,added

def section_radius(vertices,groups):
    """Outermost torso intersection at every height and polar angle."""
    coords=np.array([v.co for v in vertices])
    tris=coords[np.asarray(groups[13]+groups[15]+groups[17])]
    tris=tris[np.max(abs(tris[:,:,0]),1)<2.22]
    levels=np.linspace(14.15,18.94,241)
    angles=np.linspace(-np.pi,np.pi,241)
    ux=np.sin(angles);uz=-np.cos(angles)
    radius=np.zeros((len(levels),len(angles)))
    for row,h in enumerate(levels):
        cut=tris[(tris[:,:,1].min(1)<=h)&(tris[:,:,1].max(1)>h)]
        for t in cut:
            pts=[]
            for a,b in zip(t,np.roll(t,-1,axis=0)):
                if (a[1]>h)!=(b[1]>h):
                    pt=a+(b-a)*((h-a[1])/(b[1]-a[1]))
                    pts.append(pt[[0,2]]-[0,.28])
            if len(pts)!=2:continue
            (x,z),(dx,dz)=pts[0],pts[1]-pts[0]
            det=ux*dz-uz*dx
            det=np.where(abs(det)<1.e-9,np.nan,det)
            r=(x*dz-z*dx)/det
            s=(x*uz-z*ux)/det
            np.maximum(radius[row],np.where((s>=0)&(s<=1)&(r>0),r,0),out=radius[row])
    ix=distance_transform_edt(radius==0,return_distances=False,return_indices=True)
    radius=radius[tuple(ix)]
    return levels,angles,radius

def shoulder_fit(p,shell,clearance):
    from scipy.interpolate import RegularGridInterpolator
    levels,angles,radius=shell
    h=p[:,1];a=np.arctan2(p[:,0],.28-p[:,2])
    r=np.hypot(p[:,0],p[:,2]-.28)
    target=RegularGridInterpolator((levels,angles),radius,bounds_error=False,fill_value=0)(np.column_stack((h,a)))
    # Fade outside the torso's clothing zone. Increasing the garment radius
    # never drags nearby skin, fingers, or the opposite side of the garment.
    taper=np.clip((h-levels[0])/.22,0,1)*np.clip((levels[-1]-h)/.27,0,1)
    push=np.maximum(0,target+clearance-r)*taper*(r>.15)
    p[:,0]+=push*np.sin(a);p[:,2]-=push*np.cos(a)
    return push

def skin_atlases(vertices,groups,mats,textures,folder):
    from PIL import Image
    from hull import raster
    pos=np.asarray([v.co for v in vertices])
    normal=np.asarray([v.normal for v in vertices])
    uv=np.asarray([v.uv for v in vertices])
    x,y,z=pos.T
    # Very soft colour zones belong to the skin. The renderer supplies lighting.
    colour=np.tile([218.,177.,164.],(len(pos),1))
    warm=(.6*np.exp(-((y-6.4)/.72)**2)+.45*np.exp(-((y-.68)/.55)**2)+
          .65*np.exp(-((abs(x)-4.62)/.38)**2-((y-16.5)/1.15)**2)+
          .60*np.exp(-((abs(x)-7.05)/.72)**2))
    colour+=warm[:,None]*[4,-5,-4]
    colour+=(np.maximum(0,-normal[:,1])**2)[:,None]*[-6,-6,-4]
    colour+=np.exp(-((y-19.65)/.28)**2)[:,None]*[-3,-4,-3]
    values=np.column_stack((colour,np.ones(len(pos)))).astype('f')
    folder.mkdir(parents=True,exist_ok=True)
    for j in (13,15,17,18):
        buf=np.zeros((768,768,4),'f')
        raster(buf,uv,np.asarray(groups[j],np.int32),values)
        blank=buf[:,:,3]<.5
        if blank.all():rgb=np.broadcast_to([218,177,164],buf.shape[:2]+(3,))
        else:
            nearest=distance_transform_edt(blank,return_distances=False,return_indices=True)
            rgb=buf[tuple(nearest)][:,:,:3]
        path=folder/(mats[j].name+'-bare.png')
        Image.fromarray(np.rint(rgb).clip(0,255).astype('uint8')).save(path)
        tex=pmx.Texture();tex.path=str(path)
        mats[j].texture=len(textures);textures.append(tex);mats[j].diffuse=[1.,1.,1.,1.]

def face_pigment(source,destination):
    # The old portrait projection included hair above the brows. Limit the
    # painted layer to the face and central vermilion marking on the bare head.
    from PIL import Image
    rgb=np.array(Image.open(source).convert('RGB'),dtype=float)
    h,w=rgb.shape[:2];y,x=np.mgrid[:h,:w];y=y*430./h;x=x*430./w
    width=np.interp(y,[159,167,181,192,199,208,218,251,273,289,310,329,341],
                      [0,4,16,19,22,52,65,69,63,53,42,20,0])
    fade=np.clip((width-abs(x-214))/8.,0,1)*np.clip((y-159)/8,0,1)*np.clip((341-y)/10,0,1)
    fade=fade*fade*(3.-2.*fade)
    base=np.array([218,177,164])
    rgb=base+(rgb-base)*fade[:,:,None]
    Image.fromarray(np.rint(rgb).clip(0,255).astype('uint8')).save(destination)

def remap_textures(m,runtime):
    used=set()
    for mat in m.materials:
        for attr in ('texture','sphere_texture','toon_texture'):
            if attr=='toon_texture' and mat.is_shared_toon_texture:continue
            if getattr(mat,attr)>=0:used.add(getattr(mat,attr))
    lookup={i:k for k,i in enumerate(sorted(used))}
    entries=[]
    for i in sorted(used):
        src=Path(m.textures[i].path)
        file=runtime/'textures'/src.name
        if file.resolve()!=src.resolve():shutil.copy2(src,file)
        e=pmx.Texture();e.path=str(file.resolve());entries.append(e)
    for mat in m.materials:
        for attr in ('texture','sphere_texture','toon_texture'):
            if attr=='toon_texture' and mat.is_shared_toon_texture:continue
            i=getattr(mat,attr)
            if i>=0:setattr(mat,attr,lookup[i])
    m.textures=entries

def export(m,runtime,oldroot,body_only,archive):
    runtime.mkdir(exist_ok=True,parents=True);(runtime/'textures').mkdir(exist_ok=True)
    remap_textures(m,runtime)
    name='苏貔貅-人体' if body_only else '苏貔貅'
    m.name=name;m.name_e='Su Pixiu Body' if body_only else 'Su Pixiu'
    m.comment='苏貔貅。V37 人体与原始骨架；衣下原面取自同源 V20。大肥鱼及原作者说明见随包文件。'
    pmx.save(str(runtime/(name+'.pmx')),m)
    cfg=json.loads((oldroot/'xiaokeai-pbr.json').read_text('utf8'))
    cfg['meshLayers']={mat.name:layer(mat.name) for mat in m.materials}
    known={s.name for s in m.materials}
    for recipe in cfg['finishes']:
        recipe['materials']=[n for n in recipe['materials'] if n in known]
        if set(recipe['materials']) & {'Up_Skin','Down_Skin','QingyiTorso','QingyiScalp'}:
            recipe.update(map='',tint=[.84,.80,.80],bump=0,metalness=0,roughness=.61)
    cfg['finishes']=[r for r in cfg['finishes'] if r['materials']]
    for r in cfg['finishes']:
        if r.get('map'):
            fn='yuexiao-'+r['map']+'-finish.png'
            shutil.copy2(oldroot/'textures'/fn,runtime/'textures'/fn)
    (runtime/'xiaokeai-pbr.json').write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    shutil.copy2(oldroot/'底模原说明.txt',runtime/'底模原说明.txt')
    (runtime/'角色说明.txt').write_text('苏貔貅 · 人体分层修正版\n人体保留大肥鱼 V37 现存网格与绑定，遮挡处用同源 V20 原面补齐。\n人体、衣装、头发、首饰和狐耳狐尾可以在 Blender 工程中各自隐藏。\n造型参考 yuhu 181–200；原底模说明随包。','utf-8-sig')
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=3) as z:
        for file in sorted(runtime.rglob('*')):
            if file.is_file():z.write(file,file.relative_to(runtime))

def run(oldroot,work,output):
    output.mkdir(exist_ok=True,parents=True)
    vertices,groups,morphs,bones,native_count,slots,added=body_from_sources()
    total_body=len(vertices)
    shell=section_radius(vertices,groups)
    old=pmx.load(str(next(oldroot.glob('*.pmx'))))
    oldgroups=faces_by_material(old)
    assert [b.name for b in bones]==[b.name for b in old.bones[:len(bones)]]
    for j in range(13):
        assert np.array_equal(np.array(groups[j]),oldgroups[j])
        for i in slots[j]:vertices[i].uv=old.vertices[i].uv
    # Use a clean, unpainted skin surface on areas that had stocking or cloth
    # pigment in V37. Facial makeup stays on the original expression topology.
    mats=deepcopy(old.materials[:BODY])
    for j in (13,15,17,18):
        mat=mats[j];mat.texture=-1;mat.sphere_texture=-1
        mat.diffuse=[.86,.64,.58,1];mat.specular=[.045]*3;mat.ambient=[.045,.033,.030]
    skin_atlases(vertices,groups,mats,old.textures,work/'albedo')
    tex=old.textures[mats[0].texture];clean_face=work/'albedo/face.png'
    face_pigment(Path(tex.path),clean_face);tex.path=str(clean_face)
    for j,grp in enumerate(groups):mats[j].vertex_count=len(grp)*3
    root=pmx.Model();root.bones=bones;root.vertices=vertices;root.materials=deepcopy(mats)
    root.faces=[t for g in groups for t in g];root.morphs=deepcopy(morphs)
    root.display[0].data=[(0,0)];root.display[1].data=[(1,i) for i in range(len(morphs))]
    root.textures=deepcopy(old.textures)
    export(root,work/'body',oldroot,True,output/'苏貔貅-仅人体-PMX.zip')
    native_p=np.array([v.co for v in vertices[:native_count]])
    old_p=np.array([v.co for v in old.vertices])
    sample=np.unique(np.concatenate([slots[j] for j in [0,13,14,15,16,17,18]]))
    tree=cKDTree(old_p[sample]);dx=native_p[sample]-old_p[sample]
    def field(p):
        out=np.empty_like(p)
        for k in range(0,len(p),14000):
            q=p[k:k+14000]
            d,idx=tree.query(q,k=32)
            wt=1/(.026+d*d)**1.5
            out[k:k+len(q)]=(dx[idx]*wt[:,:,None]).sum(1)/wt.sum(1)[:,None]*np.exp(-(d[:,0]/1.75)**2)[:,None]
        return out
    group_list=[i for i in range(BODY,len(old.materials)) if i not in SKIP]
    source_ids=np.unique(np.concatenate([oldgroups[i].ravel() for i in group_list]))
    mapping=np.full(len(old.vertices),-1,np.int32);mapping[source_ids]=np.arange(len(source_ids))+len(vertices)
    new_p=old_p[source_ids].copy()+field(old_p[source_ids])
    support=np.ones(len(source_ids),bool)
    for i in group_list:
        ids=np.unique(mapping[oldgroups[i]])-total_body;kind=layer(old.materials[i].name)
        if kind in ('衣装','首饰'):
            q=new_p[ids].copy()
            shoulder_fit(q,shell,.075 if kind=='首饰' else .050)
            new_p[ids]=q
        if kind in ('衣装','首饰'):
            p=new_p[ids]
            support[ids]=~((p[:,1]>13.7)&(p[:,1]<19.9)&(np.hypot(p[:,0],p[:,2]-.28)<2.7))
    extra=[old.vertices[i] for i in source_ids]
    for v,p in zip(extra,new_p.tolist()):v.co=p
    # Rotate detail normals with the actual refitted surface, preserving authored
    # strand shading as the starting normal.
    from scipy.spatial.transform import Rotation
    old_ns=np.zeros_like(new_p);new_ns=np.zeros_like(new_p)
    for i in group_list:
        f=mapping[oldgroups[i]]-total_body
        for coords,acc in [(old_p[source_ids],old_ns),(new_p,new_ns)]:
            p=coords[f];normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            for j in range(3):np.add.at(acc,f[:,j],normal)
    unit=lambda p:p/np.maximum(1e-12,np.linalg.norm(p,axis=1,keepdims=True))
    n0,n1=unit(old_ns),unit(new_ns)
    axis=np.cross(n0,n1);angle=np.arctan2(np.linalg.norm(axis,axis=1),(n0*n1).sum(1))
    rot=Rotation.from_rotvec(unit(axis)*angle[:,None]);final=rot.apply(np.array([v.normal for v in extra]))
    for v,n in zip(extra,final.tolist()):v.normal=n
    for i in group_list:
        groups.append(mapping[oldgroups[i]].tolist());mats.append(old.materials[i])
    for h in old.morphs[13:]:
        if h.name=='EyeStudy':
            replacement=deepcopy(morphs[7]);replacement.name=replacement.name_e='EyeStudy'
            for o in replacement.offsets:o.offset=[.35*k for k in o.offset]
            morphs.append(replacement);continue
        offsets=[]
        for o in h.offsets:
            dst=mapping[o.index]
            if dst>=total_body and support[dst-total_body]:
                o.index=int(dst);offsets.append(o)
        if offsets:
            h.offsets=offsets;morphs.append(h)
    old.bones[:len(bones)]=bones
    for b in old.bones[len(bones):]:
        p=np.array([b.location]);b.location=(p+field(p))[0].tolist()
    for item in [*old.rigids,*old.joints]:
        p=np.array([item.location]);item.location=(p+field(p))[0].tolist()
    old.vertices=vertices+extra;old.faces=[tri for g in groups for tri in g];old.materials=mats;old.morphs=morphs
    old.display[1].data=[(1,i) for i in range(len(morphs))]
    print('body vertices / faces',total_body,sum(len(g) for g in groups[:BODY]),'bones',len(bones),'rigids',len(old.rigids),'added',added,flush=True)
    export(old,work/'full',oldroot,False,output/'苏貔貅-PMX.zip')
    (work/'layers.json').write_text(json.dumps({m.name:layer(m.name) for m in mats},ensure_ascii=False),'utf8')
    np.savez(work/'body_final.npz',p=np.array([v.co for v in vertices]),n=np.array([v.normal for v in vertices]),f=np.concatenate(groups[:BODY]),g=np.repeat(np.arange(BODY),[len(g) for g in groups[:BODY]]))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for n in ('source','work','output'):ap.add_argument(n,type=Path)
    args=ap.parse_args();run(args.source.resolve(),args.work.resolve(),args.output.resolve())
