"""Cut the verified V37 costume into wearable pieces and assemble a PMX with its original rig."""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import argparse, json, shutil
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from model import pmx
from restore_body import faces_by_material
from wardrobe_patterns import sew_details, make_samples

CHEST='胸衣前里'; BACK='胸衣后身'; SASH='腰封前底'; SASH_BACK='腰封后身'
def shoulder(s,index):
    return s+('前肩纱' if index<4 else '后肩纱')+'一二三四'[index%4]
def piece(i,k):
    side=lambda n:'右' if n==0 else '左'
    if i in (23,24,25,26,28,29):return {23:CHEST,24:BACK,25:SASH,26:SASH_BACK,28:'后裙绣片',29:'前裙绣片'}[i]
    if i in (21,30,33,34,36,64,65,66,67,68,69,70,71,72,73,75):
        return {21:side(k)+'朱砂耳坠',30:side(k)+'开衩侧裙',33:'右曳地外裾',34:'左曳地外裾',
                36:side(k)+'象牙白阔袖',64:'右垂袖后襟',65:'右腕后飘纱',66:'左垂袖后襟',67:'左腕后飘纱',
                68:'右腰侧长纱',69:'右回折纱尖',70:'左腰侧长纱',71:'左回折纱尖',
                72:'左曳地里纱',73:'右曳地里纱',75:side(k//9)+'凤羽月簪'}[i]
    if i==22:return [SASH,SASH_BACK,'右开衩侧裙','左开衩侧裙'][k]
    if i==27:return ['腰下内衬','长裙内层','右曳地内裾','左曳地内裾'][k]
    if i==35:return ['右背腰结耳','右背腰垂带','左背腰结耳','左背腰垂带','背腰结心'][k]
    if i==37:return shoulder(side(k//4),[0,2,4,6][k%4])
    if i==32:return side(k//2)+['象牙白阔袖','袖口桃绡'][k%2]
    if i==31:
        if k<4:return side(k//2)+['腰侧旋纱','曳地面纱'][k%2]
        s=side((k-4)//6);a=(k-4)%6
        return shoulder(s,[1,3,5,7][a]) if a<4 else s+['袖口薄纱','双铃腕链'][a-4]
    if i==20:
        return [CHEST,BACK,'右吊带','左吊带','前裙绣片','前裙绣片','右象牙白阔袖','左象牙白阔袖','右踝链','左踝链'][k]
    if i==19:
        if k<6:return ['右吊带','左吊带','右腰侧旋纱','左腰侧旋纱','右背腰垂带','左背腰垂带'][k]
        if k<40:
            s=side((k-6)//17);a=(k-6)%17
            if a==0:return s+'象牙白阔袖'
            if a<=8:return shoulder(s,a-1)
            if a<=10:return s+['袖口桃绡','袖口薄纱'][a-9]
            return s+'双铃腕链'
        if k<48:return '腰侧花扣与垂珠'
        if k<56:return side((k-48)//4)+'踝链'
        if k<58:return side(k-56)+'凤羽月簪'
        if k<62:return side((k-58)//2)+'朱砂耳坠'
        if k<68:return side((k-62)//3)+('垂袖后襟' if (k-62)%3<2 else '腕后飘纱')
        return side((k-68)//2)+('腰侧长纱' if k%2==0 else '回折纱尖')
    raise ValueError((i,k))

def collection(part):
    if '肩纱' in part or '吊带' in part:return '肩纱与吊带'
    if any(k in part for k in ('腕链','踝链','月簪','耳坠','花扣')):return '佩饰'
    if '胸' in part or '瓣' in part:return '象牙白胸衣'
    if '腰封' in part or '锦带' in part or '斜绦' in part:return '胭脂红腰封'
    if '袖' in part or '腕后' in part:return '阔袖与袖纱'
    if '背腰' in part:return '背腰结'
    if '裙' in part or '内衬' in part or '外裾' in part or '内裾' in part:return '裙片与拖裾'
    return '腰纱与飘带'

def components(f):
    ids,inv=np.unique(f,return_inverse=True);ff=inv.reshape(-1,3)
    edges=np.vstack((ff[:,[0,1]],ff[:,[1,2]]))
    _,lab=connected_components(coo_matrix((np.ones(len(edges)),edges.T),shape=(len(ids),len(ids))),directed=False)
    return lab[ff[:,0]]

def orient_cloth(model, materials, surfaces, pieces):
    # PMX uses clockwise triangles. A mirrored or recut pattern can inherit the
    # opposite winding while retaining its intended exterior shading normals.
    xyz=np.array([v.co for v in model.vertices]);norm=np.array([v.normal for v in model.vertices])
    sums=np.zeros_like(norm);reversed_faces=0
    for material,tri in zip(materials,surfaces):
        if material.name not in pieces:continue
        p=xyz[tri];geometric=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        length=np.linalg.norm(geometric,axis=1)
        score=np.einsum('ij,ij->i',geometric,norm[tri].mean(axis=1))/np.maximum(length,1e-12)
        island=components(tri)
        reverse=np.bincount(island,weights=np.clip(score,-1,1))[island]>0
        tri[reverse]=tri[reverse,::-1];geometric[~reverse]*=-1
        reversed_faces+=int(reverse.sum())
        for column in tri.T:np.add.at(sums,column,geometric)
    magnitude=np.linalg.norm(sums,axis=1);smooth=sums/np.maximum(magnitude[:,None],1e-12)
    correct=(magnitude>1e-9)&(np.einsum('ij,ij->i',norm,smooth)<.25)
    for i in np.flatnonzero(correct):model.vertices[i].normal=smooth[i].tolist()
    print('Oriented garment faces',reversed_faces,'corrected folded normals',int(correct.sum()),flush=True)

def build(references,archive,work,output):
    runtime=work/'runtime';runtime.mkdir(parents=True,exist_ok=True);output.mkdir(parents=True,exist_ok=True)
    with ZipFile(archive) as z:z.extractall(runtime)
    src=next(runtime.glob('*.pmx'));m=pmx.load(str(src));groups=faces_by_material(m)
    cfg=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'));layers=cfg['meshLayers']
    recipe={n:r for r in cfg['finishes'] for n in r['materials']}
    mats=[];faces=[];parts={};new_layers={};new_recipes=defaultdict(list)
    from wardrobe_fit import fit
    fit(m,groups,references,runtime,components)
    from wardrobe_register import register_front,dress_silhouette
    register_front(m,groups,components,references,runtime)
    from wardrobe_drape import finish_sleeves
    finish_sleeves(m,groups,runtime,components)
    from wardrobe_trim import tuck,millwork
    fitted_textures=dress_silhouette(m,groups,components,references,runtime)
    from wardrobe_finish import tuck_front_lining
    from sleeve_fabric import make_fabrics, assign_fabric
    sleeve_swatches=make_fabrics(references,runtime,m)
    fitted_textures[27,0]=tuck_front_lining(m,groups,components,references,runtime)
    tuck(m,groups,components)
    baseline=len(m.vertices);base_slots=list(m.materials)
    def register(mat,fs,part,original,r):
        mats.append(mat);faces.append(np.asarray(fs,np.int32));mat.vertex_count=3*len(fs)
        label=mat.name
        if part:
            parts[label]=dict(piece=part,collection=collection(part))
            new_layers[label]='首饰' if collection(part)=='佩饰' else '衣装'
        else:new_layers[label]=layers[original]
        if r:
            key=json.dumps({k:v for k,v in r.items() if k!='materials'},ensure_ascii=False,sort_keys=True)
            new_recipes[key].append(label)
    for i,(mat,f) in enumerate(zip(base_slots,groups)):
        name=mat.name
        if layers[name] not in ('衣装','首饰'):
            register(deepcopy(mat),f,None,name,recipe.get(name));continue
        tags=components(f);names=[piece(i,k) for k in range(int(tags.max())+1)]
        for code in dict.fromkeys(names):
            idx=[j for j,n in enumerate(names) if n==code]
            chosen=f[np.isin(tags,idx)];new=deepcopy(mat)
            new.texture=fitted_textures.get((i,idx[0]),new.texture)
            if i!=23:
                finish={19:'金线',20:'珠光边',21:'朱砂',22:'折边',31:'薄绡',32:'桃绡',75:'簪丝'}.get(i,'面料')
                new.name=new.name_e=code+'·'+finish
            finish_recipe=recipe.get(name)
            finish_recipe=assign_fabric(i,code,new,finish_recipe,sleeve_swatches)
            if i==19 and code.endswith('双铃腕链'):
                new.diffuse=[.36,.22,.12,1]
                finish_recipe=dict(map='',tint=[.99,.92,.82],roughness=.43,metalness=.65,sheen=.01,specular=.30,anisotropy=.12,coat=.05,env=.31,fill=.035,bump=0)
            if i in (30,33,34):
                finish_recipe=dict(finish_recipe or {},map='',tint=[.98,.92,.94],roughness=.53,metalness=.035,sheen=.27,sheenTint='#d49ca7',anisotropy=.42,coat=.025,specular=.28,env=.22,fill=.10,bump=0)
            if i==29:
                finish_recipe=dict(map='',tint=[.99,.95,.96],roughness=.45,metalness=.045,sheen=.34,specular=.33,anisotropy=.42,env=.28,fill=.14,bump=0,coat=.035)
            if i in (23,25):
                finish_recipe=dict(map='',tint=[.98,.96,.95],roughness=.46 if i==23 else .44,metalness=.035,sheen=.36,specular=.30,anisotropy=.35,env=.24,fill=.15,bump=0,coat=.035)
            if i==31 and idx[0] in (0,2):
                new.diffuse=[1,1,1,.75];finish_recipe=dict(map='',tint=[.99,.97,.97],roughness=.40,metalness=.045,sheen=.35,specular=.37,anisotropy=.39,env=.27,fill=.16,bump=0)
            if i in (68,70):
                new.diffuse=[1,1,1,.61]
                finish_recipe=dict(finish_recipe or {},map='',tint=[.98,.94,.97],roughness=.46,metalness=.025,sheen=.37,specular=.34,anisotropy=.55,fill=.11,bump=0,layeredGauze=True)
            if i==20 and code.endswith('吊带'):
                new.diffuse=[1,.94,.91,1];new.texture=-1
                finish_recipe=dict(finish_recipe or {},map='',tint=[1,.97,.94],roughness=.32,metalness=.07,sheen=.47,fill=.18,bump=0)
            if i==20 and code=='右踝链':
                new.diffuse=[.60,.35,.13,1];new.texture=-1;finish_recipe=recipe.get(base_slots[19].name)
            register(new,chosen,code,name,finish_recipe)
    assert len({mat.name for mat in mats})==len(mats)
    all_source_faces=sum(map(len,faces));assert all_source_faces==len(m.faces)
    sew_details(m,groups,base_slots,references,runtime,register)
    millwork(m,groups,components,register)
    from wardrobe_clasp import clasp
    clasp(m,groups,components,references,runtime,register)
    orient_cloth(m,mats,faces,parts)
    # The native material morphs use multiplicative coverage; the neutral value
    # restores the original alpha, including translucent sleeves and ribbon.
    part_names=list(dict.fromkeys(entry['piece'] for entry in parts.values()))
    frame=pmx.Display();frame.name='穿脱衣饰';frame.name_e='Wardrobe'
    for name in part_names:
        morph=pmx.MaterialMorph('脱·'+name,'Hide '+name,4)
        for j,mat in enumerate(mats):
            if parts.get(mat.name,{}).get('piece')!=name:continue
            o=pmx.MaterialMorphOffset();o.index=j;o.offset_type=0
            o.diffuse_offset=[1,1,1,0];o.specular_offset=o.ambient_offset=[1,1,1];o.shininess_offset=o.edge_size_offset=1
            o.edge_color_offset=[1,1,1,0];o.texture_factor=o.sphere_texture_factor=o.toon_texture_factor=[1,1,1,1]
            morph.offsets.append(o)
        frame.data.append((1,len(m.morphs)));m.morphs.append(morph)
    m.display.append(frame);m.materials=mats;m.faces=np.concatenate(faces).tolist()
    cfg['finishes']=[dict(json.loads(k),materials=names) for k,names in new_recipes.items()]
    cfg['meshLayers']=new_layers;cfg['wardrobeParts']=parts
    (runtime/'xiaokeai-pbr.json').write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    (runtime/'角色说明.txt').write_text('苏貔貅 · 衣饰逐件装配版\nBlender 工程默认穿戴完整。穿戴总成内每一件可以单独选择与隐藏；切换到仅看衣饰或仅看人体视图层可检查装配。\n图 188 的绣样与图 194 的五个单品放在独立设定单品场景。图 196 的实戴簪与图 194 的样饰分别保留。\nPMX 含逐件材质显隐表情，支持材质表情的播放器可用。大肥鱼 V37 来源见原说明。','utf-8-sig')
    from pose200 import save_pose
    save_pose(m,runtime)
    assert all([len(a.diffuse),len(a.specular),len(a.ambient),len(a.edge_color)]==[4,3,3,4] for a in m.materials)
    pmx.save(str(src),m)
    write_assembled_zip(output,runtime,m,cfg,archive)
    make_samples(references,work/'samples')
    print('pieces',len(part_names),'slots',len(mats),'new vertices',len(m.vertices)-baseline,'new triangles',len(m.faces)-all_source_faces,flush=True)
def write_assembled_zip(output,runtime,m,cfg,archive):
    with ZipFile(archive) as original:files=set(original.namelist())
    files.update(f.name for f in runtime.iterdir() if f.is_file())
    files.update('textures/'+Path(t.path).name for t in m.textures)
    files.update('textures/yuexiao-'+r['map']+'-finish.png' for r in cfg['finishes'] if r.get('map'))
    with ZipFile(output/'苏貔貅-逐件装配-PMX.zip','w',ZIP_DEFLATED,compresslevel=3) as exported:
        for f in sorted(files):
            if (runtime/f).is_file():exported.write(runtime/f,f)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for n in ('references','archive','work','output'):cli.add_argument(n,type=Path)
    a=cli.parse_args();build(*(getattr(a,n).resolve() for n in ('references','archive','work','output')))
