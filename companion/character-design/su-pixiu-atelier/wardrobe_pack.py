"""Ship each wearable with its own fitted geometry, rig, UVs, materials and dependencies."""
from pathlib import Path
from copy import deepcopy
from collections import defaultdict
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import argparse,json
import numpy as np
from PIL import Image
from model import pmx,bdef
from restore_body import faces_by_material

def pack_one(part,folder,name,files,config,readme):
    path=folder/(name+'.wardrobe.pmx');pmx.save(str(path),part)
    archive=folder/(name+'.zip')
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=3) as z:
        z.write(path,path.name)
        z.writestr('xiaokeai-pbr.json',json.dumps(config,ensure_ascii=False).encode('utf8'))
        z.writestr('单件说明.txt',readme.encode('utf-8-sig'))
        for n,file in files.items():z.write(file,n)
    return archive

def kit(runtime,samples,folder,output):
    folder.mkdir(exist_ok=True,parents=True)
    full=pmx.load(str(next(runtime.glob('*.pmx'))));group=faces_by_material(full)
    profile=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'));record=profile['wardrobeParts']
    parts=defaultdict(list)
    for i,mat in enumerate(full.materials):
        if mat.name in record:
            e=record[mat.name];parts[(e['collection'],e['piece'])].append(i)
    library=[];recovered=0
    for (cat,name),slots in parts.items():
        target=pmx.Model();target.name=name;target.name_e=name;target.bones=full.bones
        faces=np.concatenate([group[i] for i in slots]);ids,inv=np.unique(faces,return_inverse=True)
        target.faces=inv.reshape(-1,3).tolist();target.vertices=[full.vertices[i] for i in ids]
        target.materials=[deepcopy(full.materials[i]) for i in slots]
        used=set()
        for mat in target.materials:
            for field in ('texture','sphere_texture','toon_texture'):
                if field=='toon_texture' and mat.is_shared_toon_texture:continue
                ix=getattr(mat,field)
                if ix>=0:used.add(ix)
        files={'底模原说明.txt':runtime/'底模原说明.txt'};lut={}
        for ix in sorted(used):
            src=Path(full.textures[ix].path);rel='textures/'+src.name;files[rel]=src
            tex=pmx.Texture();tex.path=rel;lut[ix]=len(target.textures);target.textures.append(tex)
        for mat in target.materials:
            for field in ('texture','sphere_texture','toon_texture'):
                if field=='toon_texture' and mat.is_shared_toon_texture:continue
                ix=getattr(mat,field)
                if ix>=0:setattr(mat,field,lut[ix])
        lookup={int(i):j for j,i in enumerate(ids)}
        for morph in full.morphs:
            if not isinstance(morph,pmx.VertexMorph):continue
            owned=[o for o in morph.offsets if o.index in lookup]
            if owned:
                key=pmx.VertexMorph(morph.name,morph.name_e,morph.category)
                for o in owned:
                    off=pmx.VertexMorphOffset();off.index=lookup[o.index];off.offset=o.offset;key.offsets.append(off)
                target.morphs.append(key)
        target.display[0].data=[(0,0)];target.display[1].data=[(1,i) for i in range(len(target.morphs))]
        chain=set()
        if cat=='阔袖与袖纱' and profile.get('fittingParts'):
            chain={name[0]+s for s in ('阔袖固定点','垂袖折点','垂袖自由端')}
        if name in ('前裙绣片','后裙绣片'):
            prefix=name[:2]+'·'
            chain.update(r.name for r in full.rigids
                         if r.name.startswith(prefix) or '腿·裙布接触' in r.name)
        cloth_chains=profile.get('garmentContact',{}).get('nativeChains',{})
        if cloth_chains:
            weighted={b for v in target.vertices for b in v.weight.bones}
            for linked in cloth_chains.values():
                if any(r.mode and r.bone in weighted and r.name in linked for r in full.rigids):
                    chain.update(linked)
                    chain.update(r.name for r in full.rigids if r.collision_group_number==12)
        if chain:
            selected=[i for i,r in enumerate(full.rigids) if r.name in chain]
            rigid_ids={source:index for index,source in enumerate(selected)}
            target.rigids=[deepcopy(full.rigids[i]) for i in rigid_ids]
            for joint in full.joints:
                if joint.src_rigid in rigid_ids and joint.dest_rigid in rigid_ids:
                    copy=deepcopy(joint)
                    copy.src_rigid=rigid_ids[joint.src_rigid];copy.dest_rigid=rigid_ids[joint.dest_rigid]
                    target.joints.append(copy)
        names={s.name for s in target.materials}
        cfg=dict(version=1,skinZones={},finishes=[])
        for r in profile['finishes']:
            mats=[n for n in r['materials'] if n in names]
            if mats:
                cfg['finishes'].append(dict(r,materials=mats))
                if r.get('map'):
                    name_map='textures/yuexiao-'+r['map']+'-finish.png';files[name_map]=runtime/name_map
        target.comment='苏貔貅 / '+cat+' / '+name+'。共用 V37 原位骨架。'
        archive=pack_one(target,folder,name,files,cfg,target.comment+'\n独立导入后保持在原佩戴坐标；装配工程里同名对象对应这一件。')
        library.append((cat,archive));recovered+=len(faces)
        assert np.array_equal(ids[np.asarray(target.faces)],faces)
    assert recovered==sum(len(group[i]) for ids in parts.values() for i in ids)
    for ent in json.loads((samples/'samples.json').read_text('utf8')):
        data=np.load(samples/(ent['file']+'.npz'));p,f,uv,mi=[data[k] for k in ('p','f','uv','mat')]
        name=ent['name'];target=pmx.Model();target.name=target.name_e=name;target.bones=full.bones[:1]
        pts=(p+[0,0,.28])[:,[0,2,1]]/.08
        normal=np.zeros_like(p);v=p[f];face=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        for j in range(3):np.add.at(normal,f[:,j],face)
        normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1,keepdims=True))
        for co,no,tex in zip(pts.tolist(),normal[:,[0,2,1]].tolist(),uv.tolist()):
            v=pmx.Vertex();v.co=co;v.normal=no;v.uv=tex;v.weight=bdef([0],[1]);v.edge_scale=0;target.vertices.append(v)
        filename=ent['file']+'.png';tx=pmx.Texture();tx.path='textures/'+filename;target.textures=[tx];finishes=[]
        for k,metal in [(0,.7),(1,.04)]:
            fs=f[mi==k]
            if not len(fs):continue
            mat=pmx.Material();mat.name=mat.name_e=name+('·金工' if k==0 else '·面料');mat.texture=0
            mat.diffuse=[1,1,1,1];mat.ambient=[.03]*3;mat.specular=[.12]*3;mat.shininess=40;mat.edge_color=[0,0,0,0]
            mat.vertex_count=len(fs)*3;target.materials.append(mat);target.faces.extend(fs.tolist())
            finishes.append(dict(materials=[mat.name],map='',tint=[1,1,1],roughness=.36 if k==0 else .46,metalness=metal,bump=0,fill=.12))
        target.display[0].data=[(0,0)]
        archive=pack_one(target,folder,name,{'textures/'+filename:samples/filename},dict(version=1,skinZones={},finishes=finishes),
                         f"图 {ent['plate']}：{name}。独立设定样件；尺寸、厚度和背面按正面资料估计。")
        library.append(('设定样饰',archive))
    with ZipFile(output/'苏貔貅-全部衣饰单件.zip','w',ZIP_STORED) as z:
        for cat,archive in library:z.write(archive,cat+'/'+archive.name)
        z.writestr('使用说明.txt',('每个内层 ZIP 都是一份可独立导入的 PMX。\n穿戴件保留与整模相同的坐标、骨架及权重。六个设定样件单独陈列。\n\n'+'\n'.join(c+' / '+a.stem for c,a in library)).encode('utf-8-sig'))
    print('independent wearable files',len(parts),'additional reference samples',len(library)-len(parts),'verified original garment faces',recovered,flush=True)
if __name__=='__main__':
    import sys
    kit(*(Path(v).resolve() for v in sys.argv[1:]))
