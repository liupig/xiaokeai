from pathlib import Path
import hashlib, importlib.util, json, zipfile
import numpy as np
from PIL import Image
from pumps import build

here=Path(__file__).resolve().parent
root=here.parent
runtime=here/'runtime'
runtime.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(next((root/'v30').glob('*.zip'))) as source:source.extractall(runtime)
spec=importlib.util.spec_from_file_location('pmx',root.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
file=next(runtime.glob('*.pmx'));m=P.load(str(file))
for tex in m.textures:tex.path='textures/'+Path(tex.path).name
faces=np.asarray(m.faces);groups={};offset=0
for i,mat in enumerate(m.materials):
    end=offset+mat.vertex_count//3;groups[i]=faces[offset:end];offset=end
bones=[b.name for b in m.bones]
original={22:'08_Heel_R',23:'08_Heel_L',24:'海蓝漆皮',25:'淡金扣',26:'深色鞋底',27:'墨蓝缎面',30:'鞋台压边',31:'鞋头 · 海军蓝漆皮'}
assert all(m.materials[i].name==name for i,name in original.items())
skin_ids,skin_faces=np.unique(groups[15],return_inverse=True)
skin_faces=skin_faces.reshape(-1,3)
skin=[m.vertices[j] for j in skin_ids]
skin_pos=np.array([v.co for v in skin])
skin_bones=sorted({i for v in skin for i in v.weight.bones if i>=0})
sw=np.zeros((len(skin),len(skin_bones)))
for row,v in enumerate(skin):
    bw=v.weight
    values=[1.] if bw.type==0 else ([bw.weights[0],1-bw.weights[0]] if bw.type==1 else bw.weights)
    for i,value in zip(bw.bones,values):
        if i>=0:sw[row,skin_bones.index(i)]+=value
names=[bones[i] for i in skin_bones]
pieces=build(skin_pos,skin_faces,sw,names)

# Reuse the previous shoes' private indices. Hair physics and facial morphs
# contain absolute vertex indices, so the rest of the mesh must not be renumbered.
pool=np.unique(np.concatenate([groups[k].ravel() for k in original]))
other=np.unique(np.concatenate([v.ravel() for k,v in groups.items() if k not in original]))
assert not np.intersect1d(pool,other).size
nused=0;parts={};newfaces={k:[] for k in original};objects=[]
for side in [1,-1]:
    bone_ids=np.array([bones.index(n if side==1 else n.replace('左','@').replace('右','左').replace('@','右')) for n in names])
    for n,mi,xyz,normal,uv,f,w in pieces:
        xyz=xyz*[side,1,1];normal=normal*[side,1,1]
        normal[np.linalg.norm(normal,axis=1)<.1]=[0,1,0]
        f=f if side==1 else f[:,::-1]
        idx=pool[nused:nused+len(xyz)];assert len(idx)==len(xyz);nused+=len(xyz)
        order=np.argsort(-w,axis=1)[:,:4];weights=np.take_along_axis(w,order,axis=1)
        weights[weights<.00001]=0;weights/=weights.sum(1)[:,None]
        ids=bone_ids[order]
        for j,co,no,tc,bi,wt in zip(idx,xyz,normal,uv,ids,weights):
            v=P.Vertex();v.co=co.tolist();v.normal=no.tolist();v.uv=tc.tolist();v.edge_scale=0
            bw=P.BoneWeight();count=np.count_nonzero(wt)
            bw.type=0 if count==1 else 1 if count==2 else 2
            bw.bones=bi[:1 if count==1 else 2 if count==2 else 4].tolist()
            bw.weights=[] if count==1 else [float(wt[0])] if count==2 else wt.tolist()
            v.weight=bw;m.vertices[j]=v
        newfaces[mi].append(idx[f[:,::-1]])
        objects.append(dict(name=n+(' · 左' if side==1 else ' · 右'),slot=mi,start=int(idx[0]),count=len(idx)))
        key=str(len(objects))
        parts[key+'p']=xyz.astype('f');parts[key+'n']=normal.astype('f')
        parts[key+'uv']=uv.astype('f');parts[key+'f']=f.astype('i')
        parts[key+'ids']=ids.astype('i');parts[key+'w']=weights.astype('f')
        parts[key+'pmx']=idx.astype('i')

def image_texture(label,rgb):
    file=here/(label+'.png');Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(file)
    data=file.read_bytes();rel='textures/'+hashlib.sha256(data).hexdigest()[:18]+'.png';(runtime/rel).write_bytes(data)
    tex=P.Texture();tex.path=rel;m.textures.append(tex);return len(m.textures)-1

u,v=np.meshgrid((np.arange(512)+.5)/512,(np.arange(512)+.5)/512)
grain=np.random.default_rng(312).normal(0,.55,u.shape)
glaze=.5+.5*np.cos(2*np.pi*v)
leather=image_texture('蓝紫漆皮',np.stack([43+11*u+4*glaze,38+11*u+5*glaze,83+20*u+12*glaze],-1)+grain[:,:,None])
weave=(.5+.5*np.cos(2*np.pi*(u*111+v*1.2)))*3+.8*np.cos(2*np.pi*v*148)
ribbon=image_texture('罗缎织纹',np.stack([43+15*u,40+14*u,79+24*u],-1)+weave[:,:,None])
# slot, pigment (linear when untextured), roughness, metalness, clearcoat, anisotropy
materials={
 22:('蓝紫漆皮', [1,1,1],.245,.10,.68,.14,leather),
 23:('靛青细滚条',[.043,.035,.109],.30,.11,.48,.12,-1),
 24:('漆皮踝带',[.038,.033,.112],.255,.13,.62,.13,-1),
 25:('香槟金扣',[.78,.47,.205],.225,.70,.20,.12,-1),
 26:('墨色底革',[.018,.015,.035],.57,.045,.04,.02,-1),
 27:('金边罗缎',[1,1,1],.41,.045,.09,.62,ribbon),
 30:('靛蓝鞋台',[.039,.029,.105],.28,.15,.55,.09,-1),
 31:('宝蓝扣心',[.016,.110,.31],.18,.24,.78,.035,-1)}
profile=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))
for i,(label,col,rough,metal,coat,aniso,tex) in materials.items():
    mat=m.materials[i];recipe=next(r for r in profile['finishes'] if mat.name in r['materials'])
    mat.name=mat.name_e='舞鞋 · '+label;mat.diffuse=[*col,1];mat.texture=tex
    mat.specular=[.32]*3;mat.shininess=58.;mat.ambient=[.007,.006,.013];mat.is_double_sided=True
    recipe.update(materials=[mat.name],roughness=rough,metalness=metal,coat=coat,coatRough=max(.16,rough-.05),
                  specular=.52,env=.55 if i!=25 else .78,fill=.055 if i not in (25,31) else .10,
                  anisotropy=aniso,sheen=.30 if i==27 else .025,sheenTint='#ada0da',sheenRough=.43)
    groups[i]=np.concatenate(newfaces[i]);mat.vertex_count=groups[i].size
m.faces=np.concatenate(list(groups.values())).tolist()
# The authored rest pose is already the heeled pose; all material and bone
# references outside the original footwear stay at their original indices.
P.save(str(file),m)
(runtime/'xiaokeai-pbr.json').write_text(json.dumps(profile,ensure_ascii=False),'utf8')
np.savez_compressed(here/'鞋楦与绑定.npz',**parts,objects=json.dumps(objects,ensure_ascii=False),bones=np.array(bones),
                    materials=json.dumps(materials,ensure_ascii=False))
print('Footwear',len(objects),'parts',nused,'vertices',sum(a.vertex_count//3 for i,a in enumerate(m.materials) if i in original),'triangles')
