"""Publish the visible V10 outfit on Xiaokeai's MMD skeleton. Run once on the authoring file."""
from pathlib import Path
from collections import defaultdict
import copy,hashlib,importlib.util,json,sys,struct,zlib,zipfile
import bpy
import numpy as np
from mathutils import Matrix
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from groom_cards import ribbons, PaintedCards
from export_strands import export_strands
out=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else root/'model'
texdir=out/'textures';texdir.mkdir(parents=True,exist_ok=True)
companion=root.parents[2]
tmp=root.parent/'work/tmp'
spec=importlib.util.spec_from_file_location('release_pmx',companion/'tools/mmd_tools/core/pmx/__init__.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
archive=zipfile.ZipFile(root.parents[1]/'qingyi/小可爱.zip')
donorfile=tmp/'web-donor.pmx'
donorfile.write_bytes(archive.read(next(i for i in archive.namelist() if i.lower().endswith('.pmx'))))
release=P.load(str(donorfile))
outmodel=P.Model()
outmodel.name='深蓝鲸女仆 · 大肥鱼'
outmodel.name_e='DeepSeek Whale Maid'
edition=bpy.context.scene.get('眉眼版本','V10 · 上衣精修')
outmodel.comment='基于小可爱底模。'+edition+'，网页实时舞台。\n'+release.comment
outmodel.comment_e=release.comment_e
outmodel.bones=copy.deepcopy(release.bones)
bones={b.name:i for i,b in enumerate(outmodel.bones)}
rig=bpy.data.objects['小可爱 · 原始骨架'];clothrig=bpy.data.objects['衣装跟随骨架']
body=bpy.data.objects['小可爱 · 原始身体及表情']
for index in range(13):
    body.material_slots[index].link='OBJECT'
    body.material_slots[index].material=bpy.context.scene['原脸微调'+str(index)]
proxy={p.name:c.subtarget for p in clothrig.pose.bones for c in p.constraints if getattr(c,'subtarget','')}
dg=bpy.context.evaluated_depsgraph_get()
matrices=[]
def to_pmx(v):return np.asarray(v)[...,[0,2,1]]/.08
def to_three(v):return np.asarray(v)[...,[0,2,1]]*np.array([1,1,-1])
for b in outmodel.bones:
    pb=rig.pose.bones.get(b.name)
    matrices.append(np.asarray(rig.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()) if pb else np.eye(4))
for pb in clothrig.pose.bones:
    if not pb.name.startswith('Tail.'):continue
    b=P.Bone();b.name=b.name_e=pb.name
    b.location=to_pmx(clothrig.matrix_world@pb.head).tolist()
    b.parent=bones.get(pb.parent.name,bones['下半身'])
    b.displayConnection=[0.,0.,.5]
    bones[b.name]=len(outmodel.bones);outmodel.bones.append(b)
    matrices.append(np.eye(4))
curl_physics=None
if bpy.context.scene.get('卷发导链'):
    from curl_physics import CurlPhysics
    curl_physics=CurlPhysics(P,outmodel,release,bones,matrices)
    if bpy.context.scene.get('长发贴身碰撞'):
        from hair_contacts import fit_hair_contacts
        fit_hair_contacts(P,outmodel)
        curl_physics.profile['surfaceContact']=True
matrices=np.asarray(matrices)
# The runtime preview can restore the exact authored pose after a normal T-pose import.
B=np.array([[1,0,0],[0,0,1],[0,-1,0.]])
posed=[]
for i,b in enumerate(outmodel.bones):
    h=np.array(b.location)[[0,2,1]]*.08
    m=matrices[i]
    world=np.eye(4);world[:3,:3]=B@m[:3,:3]@B.T;world[:3,3]=B@(m[:3,:3]@h+m[:3,3])/.08
    posed.append(world)
pose={}
for i,b in enumerate(outmodel.bones):
    j=b.parent if b.parent is not None else -1
    m=(np.linalg.inv(posed[j])@posed[i]) if j>=0 else posed[i]
    rest=np.array(b.location)- (np.array(outmodel.bones[j].location) if j>=0 else 0)
    t,q,scale=Matrix(m).decompose()
    delta=np.array(t)-rest*[1,1,-1]
    quat=np.array([q.x,q.y,q.z,q.w])
    if np.linalg.norm(delta)>.0001 or abs(q.w)<.999999 or max(abs(s-1) for s in scale)>.00001:
        pose[b.name]=[delta.tolist(),quat.tolist(),list(scale)]
(out/'preview-pose.json').write_text(json.dumps(pose,ensure_ascii=False),encoding='utf8')
textures={}; slots={};triangles=defaultdict(list);recipes=[];morphs=defaultdict(list)
def texture(rel):
    rel=str(rel).replace('\\','/')
    if rel not in textures:
        tx=P.Texture();tx.path=rel;textures[rel]=len(outmodel.textures);outmodel.textures.append(tx)
    return textures[rel]
def png(path,a):
    def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    a=np.ascontiguousarray(a,dtype='uint8');h,w,c=a.shape
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2 if c==3 else 6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in a),7))+chunk(b'IEND',b''))
def srgb(x):return np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,0)**(1/2.4)-.055)
saved={}
def bitmap(im):
    if im.name in saved:return saved[im.name]
    data=bytes(im.packed_file.data) if im.packed_file else Path(bpy.path.abspath(im.filepath,library=im.library)).read_bytes()
    ext='png' if data.startswith(b'\x89PNG') else 'jpg' if data.startswith(b'\xff\xd8') else ''
    name='textures/'+hashlib.sha256(data).hexdigest()[:18]+'.'+(ext or 'png')
    if ext:(out/name).write_bytes(data)
    else:
        w,h=im.size;rgba=np.empty((h,w,4),'f');im.pixels.foreach_get(rgba.ravel())
        rgba[:,:,:3]=srgb(rgba[:,:,:3]);png(out/name,np.uint8(np.clip(rgba[::-1],0,1)*255+.5))
    saved[im.name]=name
    return name
def finish(name,rough,metal,sheen=.09):
    recipes.append(dict(materials=[name],map='',tint=[1,1,1],fill=.035,roughness=float(rough),metalness=float(metal),bump=0,anisotropy=0,sheen=sheen,sheenTint='#c6c6e8',sheenRough=.56,coat=.04,coatRough=.4,specular=.48,env=.36,film=0))
def slot(mat,body_index=None,atlas=None,hair=False):
    key=(mat.name,body_index,atlas,hair)
    if key in slots:return slots[key]
    native=body.data.materials[body_index].name if body_index is not None else mat.name
    donor_slot=next((item for item in release.materials if item.name==native),None)
    base=copy.deepcopy(donor_slot) if donor_slot is not None else P.Material()
    base.name=base.name_e=('MoonHair_Fibres' if hair else 'Moon_MagnoliaSatin' if mat.name=='浅薰衣草 · 细缎' else native if body_index is not None else mat.name)
    if hair and mat.get('strand_dye'):
        base.name=base.name_e='MoonHair_Fibres_'+mat['strand_dye']
    base.texture=base.sphere_texture=-1;base.sphere_texture_mode=0;base.is_shared_toon_texture=True;base.toon_texture=0
    base.edge_color=[0,0,0,1];base.edge_size=0;base.enabled_toon_edge=False
    if donor_slot is None:base.is_double_sided=True
    bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if mat.use_nodes else None
    im=None
    if mat.use_nodes:
        nodes=mat.node_tree.nodes
        mmd=nodes.get('mmd_base_tex')
        if mmd:im=mmd.image
        elif bs and bs.inputs['Base Color'].links:
            n=bs.inputs['Base Color'].links[0].from_node
            if n.type=='TEX_IMAGE':im=n.image
    if donor_slot is None or body_index in (38,103):
        rgb=list(bs.inputs['Base Color'].default_value[:3] if bs else mat.diffuse_color[:3])
        base.diffuse=([1,1,1] if atlas or im or hair else rgb)+[1]
        base.ambient=[.012,.012,.017];base.specular=[.08]*3;base.shininess=25.
        finish(base.name,bs.inputs['Roughness'].default_value if bs else .50,bs.inputs['Metallic'].default_value if bs else 0)
    else:
        tint={0:(.90,.83,.80),3:(.86,.91,.96),4:(.85,.93,.99)}.get(body_index,(1,1,1))
        base.diffuse=[v*t for v,t in zip(base.diffuse[:3],tint)]+[base.diffuse[3]]
        # Three maps the PMX ambient directly to emissive, which otherwise
        # fills painted black lashes, pupils and the mouth with white light.
        base.ambient=[.004,.003,.004]
        if body_index==6:base.diffuse[3]*=.27
        if native in {'Face_', 'Up_Skin', 'QingyiTorso'}:
            finish(native,.72,0,.025)
        if native in {'Face_Eyelash','Face_Eyebrow','Eye_Hi','Eye_+'}:
            base.diffuse[3]=min(base.diffuse[3],.999)
    if hair:
        recipes[-1].update(roughness=.30,anisotropy=.48,env=.58,sheen=.18,coat=.08,specular=.60)
    if mat.get('woven_detail'):
        packed=bytes(mat['woven_detail'].packed_file.data)
        name='damask-'+hashlib.sha256(packed).hexdigest()[:16]
        (texdir/('yuexiao-'+name+'-finish.png')).write_bytes(packed)
        recipes[-1].update(json.loads(mat['woven_finish']),map=name)
    if mat.get('surface_detail'):
        surface=json.loads(mat['surface_finish'])
        assert base.name in surface['materials'] and base.name in recipes[-1]['materials']
        (texdir/('yuexiao-'+surface['map']+'-finish.png')).write_bytes(bytes(mat['surface_detail'].packed_file.data))
        recipes[-1].update(surface)
    if mat.get('official_decal'):
        assert recipes[-1]['materials']==[base.name]
        recipes.pop()
        base.name=base.name_e='Facial'
        base.diffuse=[1,1,1,.999]
    rel=atlas or ('textures/indigo-fibers.png' if hair else bitmap(im) if im else None)
    if hair and not atlas and mat.get('strand_card_image'):
        rel=bitmap(mat['strand_card_image'])
    if rel:base.texture=texture(rel)
    idx=len(outmodel.materials);outmodel.materials.append(base);slots[key]=idx
    return idx

def weights(o,m):
    n=len(m.vertices)
    ids=np.zeros((n,4),int);ws=np.zeros((n,4));ws[:,0]=1
    if o.parent_type=='BONE' and o.parent_bone in bones:
        ids[:,0]=bones[o.parent_bone];return ids,ws
    gm={}
    for g in o.vertex_groups:
        name=proxy.get(g.name,g.name) if o!=body else g.name
        if name in bones:gm[g.index]=bones[name]
    for v in m.vertices:
        terms=sorted(((g.weight,gm[g.group]) for g in v.groups if g.group in gm and g.weight>1e-5),reverse=True)[:4]
        if terms:
            wt,ix=zip(*terms);l=len(terms)
            ids[v.index,:l]=ix;ws[v.index,:l]=np.asarray(wt)/sum(wt)
    return ids,ws

def emit(world,norm,uv,ids,ws,faces,material):
    base=len(outmodel.vertices)
    skin=np.einsum('nk,nkij->nij',ws,matrices[ids])
    inv=np.linalg.inv(skin[:,:3,:3]);pos=np.einsum('nij,nj->ni',inv,world-skin[:,:3,3])
    normal=np.einsum('nji,nj->ni',skin[:,:3,:3],norm)
    normal/=np.maximum(1.e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    for v,n,tc,bi,w in zip(to_pmx(pos).tolist(),normal[:,[0,2,1]].tolist(),uv.tolist(),ids.tolist(),ws.tolist()):
        pt=P.Vertex();pt.co=v;pt.normal=n;pt.uv=tc;pt.edge_scale=0
        weight=P.BoneWeight()
        if w[1]<1e-6:weight.bones=[bi[0]];weight.type=weight.BDEF1
        elif w[2]<1e-6:weight.bones=bi[:2];weight.weights=[w[0]];weight.type=weight.BDEF2
        else:weight.bones=bi;weight.weights=w;weight.type=weight.BDEF4
        pt.weight=weight;outmodel.vertices.append(pt)
    triangles[material].append(faces+base)
    return base,inv
def add_deltas(name,base,inv,delta):
    use=np.flatnonzero(np.linalg.norm(delta,axis=1)>.000013)
    for j,d in zip(use,to_pmx(np.einsum('nij,nj->ni',inv[use],delta[use])).tolist()):
        entry=P.VertexMorphOffset();entry.index=base+int(j);entry.offset=d;morphs[name].append(entry)

def array(collection,field,width,dtype='f'):
    a=np.empty((len(collection),width),dtype=dtype)
    collection.foreach_get(field,a.ravel())
    return a
def mesh(o):
    e=o.evaluated_get(dg);m=e.data;mw=np.array(e.matrix_world)
    xyz=array(m.vertices,'co',3)@mw[:3,:3].T+mw[:3,3]
    ns=array(m.vertices,'normal',3)@np.linalg.inv(mw[:3,:3])
    ids,ws=weights(o,m)
    loops=array(m.loops,'vertex_index',1,'i')[:,0]
    uv=array(m.uv_layers.active.data,'uv',2) if m.uv_layers.active else np.zeros((len(loops),2),'f')
    uv[:,1]=1-uv[:,1]
    p=m.polygons[0]
    gridw=max(p.vertices)-1 if len(p.vertices)==4 and min(p.vertices)==0 else 0
    if (o!=body and gridw>1 and len(xyz)%gridw==0 and len(m.polygons)==(len(xyz)//gridw-1)*(gridw-1)
            and len(o.material_slots)==1):
        h,w=len(xyz)//gridw,gridw
        def sample(n):
            stride=3 if n>=110 else 2 if n>=38 else 1
            return np.unique(np.r_[np.arange(0,n,stride),n-1])
        rows=sample(h)
        if o.get('经向导出步幅'):
            rows=np.unique(np.r_[np.arange(0,h,o['经向导出步幅']),h-1])
        cols=sample(w)
        if o.get('纬向导出步幅'):
            cols=np.unique(np.r_[np.arange(0,w,o['纬向导出步幅']),w-1])
        yy,xx=np.meshgrid(rows,cols,indexing='ij');pick=(yy*w+xx).ravel()
        q=np.arange(len(pick)).reshape(yy.shape)
        f=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,3)
        if list(p.vertices).index(w) not in (1,2) or list(p.vertices)[0]!=0:
            # Match the stored winding, including strips authored from the other side.
            v=xyz[pick];a,b,c=v[f[0]]
            if np.cross(b-a,c-a)@ns[pick[f[0,0]]]<0:f=f[:,::-1]
        uv_v=np.zeros((len(xyz),2));uv_v[loops]=uv
        atlas=None
        attr=m.color_attributes.get('面料明暗')
        if attr:
            color=array(attr.data,'color',4)[:,:3].reshape(h,w,3)
            atlas='textures/cloth-'+hashlib.sha1(o.name.encode()).hexdigest()[:9]+'.png'
            png(out/atlas,np.uint8(np.clip(srgb(color),0,1)*255+.5))
            uv_v=np.stack(np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h),-1).reshape(-1,2)
        fabric = o.material_slots[0].material
        sewn = o.get('固定裙头材质')
        if sewn:
            upper = xyz[pick[f], 2].mean(axis=1) > o['固定裙头高度']
            for material, faces in ((fabric, f[~upper]), (sewn, f[upper])):
                used, triangles_local = np.unique(faces, return_inverse=True)
                verts = pick[used]
                emit(xyz[verts], ns[verts], uv_v[verts], ids[verts], ws[verts],
                     triangles_local.reshape(-1, 3), slot(material, atlas=atlas))
        else:
            emit(xyz[pick],ns[pick],uv_v[pick],ids[pick],ws[pick],f,slot(fabric,atlas=atlas))
        return
    m.calc_loop_triangles()
    tc=array(m.loop_triangles,'loops',3,'i');kinds=array(m.loop_triangles,'material_index',1,'i')[:,0]
    cn=array(m.corner_normals,'vector',3)@np.linalg.inv(mw[:3,:3])
    facial=[]
    for k in np.unique(kinds):
        cells=tc[kinds==k].ravel()
        keys=np.column_stack([loops[cells],np.rint(uv[cells]*65535),np.rint(cn[cells]*700)]).astype('i')
        _,first,remap=np.unique(keys,axis=0,return_index=True,return_inverse=True)
        src=cells[first];v=loops[src]
        donor_index=int(k) if o==body else o.get('donor_material_index')
        base,inv=emit(xyz[v],cn[src],uv[src],ids[v],ws[v],remap.reshape(-1,3),slot(o.material_slots[k].material,donor_index))
        shape_name=o.get('舞台形态键')
        if shape_name:
            keys=o.data.shape_keys.key_blocks
            delta=array(keys[shape_name].data,'co',3)-array(keys[0].data,'co',3)
            add_deltas(shape_name,base,inv,delta[v]@mw[:3,:3].T)
        if (o==body and k<13) or o.get('官方表情层'):facial.append((v,base,inv))
    if facial:
        keys=o.data.shape_keys
        names=['まばたき','ウィンク','ウィンク右','笑い','にこり','怒り','困る','びっくり','あ','い','う','え','お']
        if o.get('官方表情层'):
            names=[key.name for key in list(keys.key_blocks)[1:]]
        elif bpy.context.scene.get('官方表情贴图'):
            names.append('FaceRed')
        for name in names:
            key=keys.key_blocks.get(name)
            if not key:continue
            old=key.value;key.value=1.;keys.update_tag();bpy.context.view_layer.update()
            deformed=array(o.evaluated_get(dg).data.vertices,'co',3)@mw[:3,:3].T+mw[:3,3]
            for v,base,inv in facial:add_deltas(name,base,inv,deformed[v]-xyz[v])
            key.value=old;keys.update_tag();bpy.context.view_layer.update()

curve_objects=[o for o in bpy.context.scene.objects if o.type=='CURVES' and not o.hide_render]
painted=PaintedCards(curve_objects) if any('ReferenceFiber' in o.data.attributes for o in curve_objects) else None
atlas_key='textures/painted-fibers.png' if painted is not None else None
source_atlases={}
def original_atlas(mat):
    im=mat.get('strand_card_image') or bpy.data.images.load(str(texdir/'indigo-fibers.png'),check_existing=True)
    if im.name not in source_atlases:
        w,h=im.size
        rgba=np.empty((h,w,4),'f')
        im.pixels.foreach_get(rgba.ravel())
        source_atlases[im.name]=rgba[::-1]
    return source_atlases[im.name]

for o in bpy.context.scene.objects:
    if o.hide_render or o.name.startswith('摄影棚'):continue
    if o.type=='MESH' and len(o.data.polygons)>0:mesh(o)
    elif o.type=='CURVES':
        mat=o.data.materials[0]
        v,n,uv,f,deltas=ribbons(o,painted,original_atlas(mat) if painted is not None else None)
        ids=np.zeros((len(v),4),int);ids[:,0]=bones['頭'];ws=np.zeros_like(ids,dtype=float);ws[:,0]=1
        if curl_physics:
            curl_physics.bind_cards(o,v,ids,ws)
        base,inv=emit(v,n,uv,ids,ws,f,slot(mat,atlas=atlas_key,hair=True))
        for name,delta in zip(('微风A','微风B'),deltas):add_deltas(name,base,inv,delta)
if painted is not None:
    filename='textures/fibers-'+hashlib.sha256(painted.image).hexdigest()[:16]+'.png'
    png(out/filename,painted.image)
    outmodel.textures[texture(atlas_key)].path=filename
for i,m in enumerate(outmodel.materials):
    faces=np.concatenate(triangles[i]);m.vertex_count=len(faces)*3;outmodel.faces.extend(faces.tolist())
    if bpy.context.scene.get('官方表情贴图') and m.name in ('香槟金 · 纽扣边','古金 · 珐琅扣心','孔雀蓝 · 领针'):
        parts=[outmodel.vertices[j] for j in np.unique(faces)]
        if np.ptp([v.uv for v in parts],axis=0).max()<.0001:
            for v in parts:
                nx,ny,nz=v.normal
                v.uv=[np.arctan2(nx,nz)/(2*np.pi)+.5,np.arccos(np.clip(ny,-1,1))/np.pi]
for name,entries in morphs.items():
    if not entries:continue
    m=P.VertexMorph(name,name,4 if name=='鲸尾垂落' else 3 if name in list('あいうえお') else 2)
    m.offsets=entries;outmodel.display[1].data.append((1,len(outmodel.morphs)));outmodel.morphs.append(m)
profile=dict(version=1,finishes=recipes,skinZones={})
if curl_physics:
    profile['strandPhysics']=curl_physics.profile
if bpy.context.scene.get('动态裙摆'):
    profile['skirtFit']=json.loads(bpy.context.scene['动态裙摆'])
if bpy.context.scene.get('鲸尾自主游动'):
    profile['tailMotion']=json.loads(bpy.context.scene['鲸尾自主游动'])
profile['strandGroom']=export_strands(out,profile)
(out/'xiaokeai-pbr.json').write_text(json.dumps(profile,ensure_ascii=False),encoding='utf8')
(out/'Readme.txt').write_bytes(archive.read('Readme.txt'))
P.save(str(out/'深蓝鲸女仆.pmx'),outmodel)
print('EXPORT',len(outmodel.vertices),len(outmodel.faces),len(bones),len(outmodel.morphs),len(recipes),flush=True)
