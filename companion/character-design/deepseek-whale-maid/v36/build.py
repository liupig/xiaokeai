"""Blend the posterior scalp rim into the hanging hair of the V35 model."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
from scipy.interpolate import PchipInterpolator
from nape_shape import ease, inset, backing
from PIL import Image
from nape_pigment import paint

here = Path(__file__).resolve().parent
root = here.parent
header = struct.Struct('<4sIII7f')
rim_material = '发缝 · 靛蓝阴影'
layer_name = '冠后过渡 · 枕骨至颈后'
insert_at = 9200


def nape_fibers():
    rng = np.random.default_rng(36029)
    n, rows = 3400, 58
    t = np.linspace(0, 1, rows)
    a = (np.arange(n)[:,None]+rng.random((n,1)))/n*2-1
    angle = a*1.49
    lock = 8.6*angle + .55*np.sin(3.2*angle)
    loosen = rng.uniform(-1,1,(n,1))
    root_y = 21.96+.17*np.cos(angle)+rng.uniform(-.18,.18,(n,1))
    tip_y = 18.88+.19*np.abs(a)+.25*np.cos(lock)+.11*np.sin(lock*2.05)+rng.uniform(-.27,.25,(n,1))
    y = root_y*(1-t)+tip_y*t
    # The upper contour follows the measured back of the V35 cap. Below
    # the occiput the shafts fall under gravity instead of curling up under it.
    levels = [18.15,18.55,19.,19.45,19.90,20.30,20.60,20.90,21.20,21.47,21.75,22.,22.35]
    width = PchipInterpolator(levels,[.95,1.01,1.01,1.,.97,.94,.95, .99,1.045,1.055,1.01,.93,.76])(y)
    depth = PchipInterpolator(levels,[1.19,1.18,1.15,1.12,1.07,1.04,1.045,1.09,1.155,1.17,1.125,1.04,.84])(y)
    release = ease((21.28-y)/1.32)
    arch = angle + .042*np.sin(lock-.65*t)*release + .022*np.sin(angle*4.2+4*t)
    texture = .012*np.sin(lock*2+.8*t) + .013*loosen
    texture += .040*release*np.cos(lock+2.8*t)
    x = .015+(width+texture)*np.sin(arch)+.065*release*np.sin(lock*.54+5*t)
    z = -.40-(depth+texture)*np.cos(arch)-.032*release*np.sin(lock-4*t)
    # Tuck staggered roots under the upper coat and thin the outside wings.
    z += (.08*(1-ease(t/.28))+.02*np.abs(a)**4)*np.cos(arch)
    x -= .05*(1-ease(t/.28))*np.sin(arch)
    xyz = np.stack((x,y,z),axis=-1)
    radius = rng.uniform(.00135,.00182,(n,1))*(1-.58*ease((abs(a)-.78)/.22))
    radius = radius*(.035+.965*ease(t/.15))*(1-.986*ease((t-.51)/.49))
    return xyz, radius


def write_groom(package, profile, target, xyz, radii):
    payload = package.read(profile['strandGroom'])
    magic, count, rows, crown, *limits = header.unpack_from(payload)
    assert magic == b'XHS1' and crown == insert_at and rows == xyz.shape[1]
    split = header.size+insert_at*rows*8
    normalized = np.concatenate(((xyz-limits[:3])/limits[3:6], radii[:,:,None]/limits[6]),axis=2)
    assert normalized.min()>=0 and normalized.max()<=1
    new = (header.pack(magic,count+len(xyz),rows,crown,*limits) + payload[header.size:split]
           + np.rint(normalized*65535).astype('<u2').tobytes() + payload[split:])
    guide_ids = base64.b64decode(profile['strandPhysics']['assignment'])
    assert len(guide_ids)==count
    profile['strandPhysics']['assignment'] = base64.b64encode(
        guide_ids[:insert_at]+bytes(len(xyz))+guide_ids[insert_at:]).decode('ascii')
    for tint in profile.get('strandTints',[]):
        if tint['start']>=insert_at:
            tint['start']+=len(xyz)
        else:
            assert tint['start']+tint['count']<=insert_at
    name='hair-'+hashlib.sha256(new).hexdigest()[:16]+'.bin'
    (target/name).write_bytes(new)
    profile['strandGroom']=name


def undercoat_texture(target):
    u=np.linspace(0,1,2048)[None,:]
    t=np.linspace(0,1,512)[:,None]
    # Coverage breaks into single wisps well before the bottom of the sheet.
    flow=u+.0028*np.sin(30*u+4*t)+.0014*np.sin(60*u-3*t)
    rng=np.random.default_rng(36073)
    fine=np.interp(flow.ravel(),np.linspace(-.02,1.02,1300),rng.random(1300)).reshape(flow.shape)
    locks=.5+.5*np.sin(76*flow+1.5*np.sin(23*flow)+2*t)
    tip=.71+.10*locks+.18*fine
    coverage=ease(t/.22)*ease((tip-t)/.27)*ease(np.minimum(u,1-u)/.09)
    alpha=coverage*(.87+.13*fine)
    shade=.74+.22*fine+.10*locks
    rgb=shade[:,:,None]*np.array([48,54,109])
    image=np.concatenate((rgb,alpha[:,:,None]*255),axis=-1)
    Image.fromarray(np.uint8(np.clip(image,0,255)+.49)).save(target/'textures/nape-undercoat.png')


def update_pmx(path, xyz):
    spec=importlib.util.spec_from_file_location('pmx',root.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
    pmx=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pmx)
    m=pmx.load(str(path))
    scalp=paint(m,path.parent)
    image=pmx.Texture();image.path='textures/nape-hairline.png'
    scalp.texture=len(m.textures);m.textures.append(image)
    scalp.diffuse=[1,1,1,1]
    offset=0
    head=next(i for i,b in enumerate(m.bones) if b.name=='頭')
    for mat in m.materials:
        end=offset+mat.vertex_count//3
        if mat.name==rim_material:
            ids=np.unique(m.faces[offset:end])
            coords=np.array([m.vertices[i].co for i in ids])*[1,1,-1]
            shift=inset(coords)*[1,1,-1]
            for i,delta in zip(ids,shift):
                if np.any(delta):
                    v=m.vertices[i]
                    v.co=(np.asarray(v.co)+delta).tolist()
            # Transform smooth normals by the local deformation Jacobian.
            jac=np.stack([(inset(coords+axis*.001)-inset(coords-axis*.001))/.002 for axis in np.eye(3)],axis=-1)
            normals=np.array([m.vertices[i].normal for i in ids])*[1,1,-1]
            normals=np.linalg.solve((jac+np.eye(3)).transpose(0,2,1),normals[...,None])[...,0]
            normals/=np.maximum(1e-12,np.linalg.norm(normals,axis=1)[:,None])
            for i,no in zip(ids,normals*[1,1,-1]):
                m.vertices[i].normal=no.tolist()
        if mat.name=='MoonHair_Fibres':
            slot,splicepoint=mat,end
        offset=end
    # Render the same graduated locks in standard PMX using the original atlas.
    faces=[]
    for k,cluster in enumerate(np.array_split(xyz,96)):
        rows=np.unique(np.rint(np.linspace(0,57,33)).astype(int))
        p=cluster[:,rows].mean(0)

        tangent=np.gradient(p,axis=0)
        across=np.stack((np.cos(-1.49+2.98*(k+.5)/96)*np.ones(len(p)), np.zeros(len(p)), np.sin(-1.49+2.98*(k+.5)/96)*np.ones(len(p))),axis=1)
        # Width comes from the distribution at equal fractional length, projected across the flow.
        span=np.ptp(np.sum((cluster[:,rows]-p)*across,axis=-1),axis=0)*.55
        t=rows/57.
        span=(span+.003)*(.12+.88*ease(t/.14))*(1-.97*ease((t-.66)/.34))
        normal=np.cross(across,tangent);normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1)[:,None])
        start=len(m.vertices)
        for j in range(len(p)):
            for side in (-1,0,1):
                vert=pmx.Vertex()
                vert.co=((p[j]+across[j]*side*span[j]+normal[j]*(1-abs(side))*.0015)*[1,1,-1]).tolist()
                vert.normal=(normal[j]*[1,1,-1]).tolist()
                vert.uv=[(k%8+.02+.48*(side+1))/8,float(t[j])]
                vert.edge_scale=0
                weight=pmx.BoneWeight();weight.type=0;weight.bones=[head];weight.weights=[]
                vert.weight=weight;m.vertices.append(vert)
        for j in range(len(p)-1):
            for side in (0,1):
                h=start+j*3+side
                faces.extend([[h,h+3,h+1],[h+1,h+3,h+4]])
    m.faces[splicepoint:splicepoint]=faces
    slot.vertex_count+=len(faces)*3
    vertices,normals,uv,triangles=backing(xyz)
    start=len(m.vertices)
    for point,no,tc in zip(vertices,normals,uv):
        v=pmx.Vertex()
        v.co=(point*[1,1,-1]).tolist();v.normal=(no*[1,1,-1]).tolist();v.uv=tc.tolist()
        bw=pmx.BoneWeight();bw.type=0;bw.bones=[head];bw.weights=[]
        v.weight=bw;v.edge_scale=0;m.vertices.append(v)
    # PMX uses a left-handed bind space. The ordinary loader reverses face order.
    m.faces.extend((triangles[:,::-1]+start).tolist())
    mat=pmx.Material();mat.name=mat.name_e='后发 · 羽化底绒'
    texture=pmx.Texture();texture.path='textures/nape-undercoat.png'
    mat.texture=len(m.textures);m.textures.append(texture)
    mat.diffuse=[1,1,1,.998];mat.ambient=[.018,.019,.048];mat.specular=[.012]*3
    mat.edge_color=[0,0,0,1];mat.edge_size=0;mat.shininess=12;mat.is_double_sided=True;mat.enabled_toon_edge=False
    mat.sphere_texture=-1;mat.sphere_texture_mode=0;mat.is_shared_toon_texture=True;mat.toon_texture=0
    mat.vertex_count=3*len(triangles);m.materials.append(mat)
    pmx.save(str(path),m)


def build():
    target=here/'runtime'
    target.mkdir(exist_ok=True)
    xyz,radii=nape_fibers()
    manifest='xiaokeai-pbr.json'
    with zipfile.ZipFile(next((root/'v35').glob('*.zip'))) as old:
        profile=json.loads(old.read(manifest))
        members=[n for n in old.namelist() if n not in (manifest,profile['strandGroom'])]
        old.extractall(target,members)
        write_groom(old,profile,target,xyz,radii)
    undercoat_texture(target)
    members.extend(['textures/nape-undercoat.png','textures/nape-hairline.png'])
    profile['finishes'].append(dict(materials=['后发 · 羽化底绒'],map='',tint=[1,1,1],fill=.12,
                                   roughness=.73,metalness=0,bump=0,anisotropy=0,sheen=.05,
                                   sheenTint='#606899',sheenRough=.65,coat=0,coatRough=.6,specular=.20,env=.18,film=0))
    (target/manifest).write_text(json.dumps(profile,ensure_ascii=False),encoding='utf8')
    update_pmx(next(target.glob('*.pmx')),xyz)
    with zipfile.ZipFile(here/'深蓝鲸女仆·后发渐层-PMX.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(members+[manifest,profile['strandGroom']]):
            z.write(target/name,name)
    print(profile['strandGroom'],len(xyz),flush=True)


if __name__=='__main__':
    build()
