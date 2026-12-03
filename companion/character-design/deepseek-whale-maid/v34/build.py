"""Upgrade the released whale PMX with the official expression cards and registered surface maps."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gc
import hashlib
import importlib.util
import json
import zipfile

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

here = Path(__file__).resolve().parent
root = here.parent
runtime = here / 'runtime'
spec = importlib.util.spec_from_file_location('pmx', root.parents[1] / 'tools/mmd_tools/core/pmx/__init__.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def faces_for(model, name):
    start = 0
    for mat in model.materials:
        stop = start + mat.vertex_count // 3
        if mat.name == name:
            return model.faces[start:stop]
        start = stop
    raise KeyError(name)


def signature(v):
    return [*v.uv, *v.co, *v.normal]


def read_overlays(source, scratch):
    donor = scratch / 'official.pmx'
    donor.write_bytes(source.read(next(n for n in source.namelist() if n.endswith('.pmx'))))
    model = P.load(str(donor))
    faces = faces_for(model, 'Facial')
    ids = sorted({i for triangle in faces for i in triangle})
    cheeks = sorted({i for tri in faces_for(model, 'Face+') for i in tri})
    atlas = next(m for m in model.materials if m.name == 'Facial')
    symbols = set(ids)
    morphs = [m for m in model.morphs if m.name == 'FaceRed' or
              (m.type_index() == 1 and m.offsets and all(o.index in symbols for o in m.offsets))]
    assert len(morphs) == 17
    return (faces, {i:model.vertices[i] for i in ids}, atlas, morphs,
            {i:signature(model.vertices[i]) for i in cheeks}, [b.name for b in model.bones],
            [Path(t.path).relative_to(scratch).as_posix() for t in model.textures])


def add_overlays(model, donor, source):
    faces, cards, atlas, morphs, cheeks, bone_names, donor_textures = donor
    target = sorted({i for tri in faces_for(model, 'Face+') for i in tri})
    assert len(target) == len(cheeks)
    distances = cdist(list(cheeks.values()), [signature(model.vertices[i]) for i in target])
    # Flat copies at UV seams can have different recomputed normals after Blender export.
    uv_pos = cdist(np.array(list(cheeks.values()))[:,:5], np.array([signature(model.vertices[i]) for i in target])[:,:5])
    rows, cols = linear_sum_assignment(uv_pos + .0000001 * distances)
    assert uv_pos[rows,cols].max() < .0001, uv_pos[rows,cols].max()
    remap = {list(cheeks)[r]:target[c] for r,c in zip(rows,cols)}
    bones = {b.name:i for i,b in enumerate(model.bones)}
    for i,v in cards.items():
        remap[i] = len(model.vertices)
        # These are vertex morphs over UV0. Extra UVs from the donor's other shaders are unused.
        assert atlas.sphere_texture_mode != 3
        v.additional_uvs = []
        v.weight.bones = [bones[bone_names[j]] if j >= 0 else j for j in v.weight.bones]
        model.vertices.append(v)
    tex = P.Texture()
    tex.path = 'textures/yuexiao-magnolia-emotes.png'
    (runtime / tex.path).write_bytes(source.read(tex.path))
    cheek_mat = next(m for m in model.materials if m.name == 'Face+')
    assert Path(model.textures[cheek_mat.texture].path).read_bytes() == source.read('textures/yuexiao-magnolia-cheeks.png')
    atlas.texture = len(model.textures)
    model.textures.append(tex)
    def auxiliary(index):
        if index < 0:
            return index
        path = donor_textures[index]
        data = source.read(path)
        for j, existing in enumerate(model.textures):
            if (runtime / existing.path).read_bytes() == data:
                return j
        extra = P.Texture()
        extra.path = 'textures/' + Path(path).name
        (runtime / extra.path).write_bytes(data)
        model.textures.append(extra)
        return len(model.textures)-1
    atlas.sphere_texture = auxiliary(atlas.sphere_texture)
    if not atlas.is_shared_toon_texture:
        atlas.toon_texture = auxiliary(atlas.toon_texture)
    model.faces.extend([[remap[i] for i in tri] for tri in faces])
    model.materials.append(atlas)
    display = next(d for d in model.display if d.name_e == 'Facial' or d.name == '表情')
    for morph in morphs:
        assert all(m.name != morph.name for m in model.morphs)
        for offset in morph.offsets:
            offset.index = remap[offset.index]
            delta = np.array(offset.offset)
            if morph.name in ('星目','星目2','はぁと','はぁと2'):
                # The whale's eyelid opening is shorter than the donor's, and its
                # corneal highlight sits slightly forward of the original card.
                eye_y = model.vertices[offset.index].co[1] + delta[1]
                delta[1] += (20.734 - eye_y) * .13
                delta[2] -= .032
            elif morph.name == '汗':
                # Inside the temple lock, alongside the cheekbone.
                point = model.vertices[offset.index].co + delta
                delta += (np.array([.79,20.761,-.65]) - point) * .32 + [-.16,-.17,-.16]
            offset.offset = delta.tolist()
        display.data.append((1, len(model.morphs)))
        model.morphs.append(morph)


def map_name(label, pixels):
    array = np.rint(np.clip(pixels, 0, 1) * 255).astype('uint8')
    key = label + '-' + hashlib.sha256(array.tobytes()).hexdigest()[:12]
    Image.fromarray(array).save(runtime / 'textures' / ('yuexiao-' + key + '-finish.png'))
    return key


def finish_surfaces(model, profile, source):
    recipes = {name:r for r in profile['finishes'] for name in r['materials']}
    skin = {'Face_':'skin-zones', 'Up_Skin':'upper-skin', 'QingyiTorso':'torso-skin'}
    for name, zone in skin.items():
        with source.open('textures/yuexiao-' + zone + '-finish.png') as f:
            channels = np.asarray(Image.open(f).convert('RGB'), dtype='float32') / 255
        channels[:,:,1] = .83 + .17 * channels[:,:,1]
        recipes[name].update(map=map_name(zone,channels), skinScatter=True)

    y,x = np.mgrid[:256,:256] * (2*np.pi/256)
    grain = .5 + .5 * np.sin(81*y+2*np.sin(3*x)+np.sin(9*y)) * np.cos(5*x+2*y)
    brushed = map_name('brushed-gold', np.stack([.43+.14*grain,.65+.28*grain,.89+.08*grain],axis=-1))
    depth = .5+.5*np.cos(x)*np.cos(y)
    crystal = map_name('sapphire', np.stack([.58+.37*depth,.64+.30*(1-depth),0*depth],axis=-1))
    gold = ['舞鞋 · 香槟金扣','香槟金 · 纽扣边','古金 · 珐琅扣心']
    gems = ['孔雀蓝 · 领针','舞鞋 · 宝蓝扣心']
    for name in gold + gems:
        ids = sorted({i for face in faces_for(model,name) for i in face})
        mat = next(m for m in model.materials if m.name == name)
        if np.ptp([model.vertices[i].uv for i in ids],axis=0).max() < .0001:
            # The original untextured domes used one UV. Project their normals into
            # a continuous periodic parameterization for the new finish only.
            assert mat.texture < 0
            for i in ids:
                nx,ny,nz = model.vertices[i].normal
                model.vertices[i].uv = [np.arctan2(nx,nz)/(2*np.pi)+.5,np.arccos(np.clip(ny,-1,1))/np.pi]
        if name in gold:
            recipes[name].update(map=brushed,metalness=.88 if '珐琅' not in name else .62,bump=.00018)
        else:
            recipes[name].update(map=crystal,metalness=0,transmission=.38,volumeCrystal=True,thickness=.025,coat=.78)


def build():
    with zipfile.ZipFile(next((root / 'v33').glob('*.zip'))) as old:
        old.extractall(runtime)
        files = set(old.namelist())
    with zipfile.ZipFile(root.parent / 'qingyi/小可爱.zip') as source, TemporaryDirectory(dir=here) as tmp:
        donor = read_overlays(source, Path(tmp))
        gc.collect()
        pmx, = runtime.glob('*.pmx')
        model = P.load(str(pmx))
        add_overlays(model, donor, source)
        manifest = runtime / 'xiaokeai-pbr.json'
        profile = json.loads(manifest.read_text('utf8'))
        finish_surfaces(model, profile, source)
        manifest.write_text(json.dumps(profile,ensure_ascii=False),encoding='utf8')
        for t in model.textures:
            t.path = 'textures/' + Path(t.path).name
            files.add(t.path)
        pending = pmx.with_suffix('.pending')
        P.save(str(pending),model)
        pending.replace(pmx)
        files.add('textures/yuexiao-magnolia-emotes.png')
        files.update('textures/yuexiao-'+r['map']+'-finish.png' for r in profile['finishes'] if r['map'])
    package = here / '深蓝鲸女仆·材质与表情-PMX.zip'
    with zipfile.ZipFile(package,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(files):
            z.write(runtime / name,name)
    print(package, len(model.morphs), len(model.vertices), flush=True)


if __name__ == '__main__':
    build()
