"""Cut concentric, independently skinned skirt pieces in PMX bind space."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

from model import pmx
from restore_body import faces_by_material


class Pattern:
    cols, rows = 360, 360
    step = .05

    def __init__(self, center):
        self.center = center
        self.surface = np.zeros((self.rows, self.cols))

    def polar(self, points):
        xz = points[:, [0, 2]] - self.center
        radius = np.linalg.norm(xz, axis=1)
        angle = np.mod(np.arctan2(xz[:, 0], xz[:, 1]), 2*np.pi)
        return xz / np.maximum(radius[:, None], 1e-5), radius, np.array([
            np.clip(points[:, 1] / self.step, 0, self.rows-1), angle * self.cols / (2*np.pi)])

    def sample(self, field, points):
        ij = self.polar(points)[2]
        return map_coordinates(np.pad(field, ((0, 0), (1, 1)), mode='wrap'),
                               ij + np.array([[0], [1]]), order=1, mode='nearest')

    def raster(self, vertices, faces):
        field = np.zeros_like(self.surface)
        tris = vertices[faces]
        # Rasterize the actual sheet, including the interiors of long triangles.
        for t in np.array_split(tris, max(1, len(tris)//3500)):
            steps = max(4, min(24, int(np.ceil(np.linalg.norm(t-t[:, [1, 2, 0]], axis=2).max()/.06))))
            for i in range(steps+1):
                for j in range(steps+1-i):
                    q = t[:, 0] + ((t[:, 1]-t[:, 0])*i + (t[:, 2]-t[:, 0])*j)/steps
                    _, radius, ij = self.polar(q)
                    y, a = np.rint(ij).astype(int)
                    np.maximum.at(field, (y, a % self.cols), radius)
        return field

    def cover(self, vertices, faces):
        field = maximum_filter(self.raster(vertices, faces), size=(3, 3), mode=('nearest','wrap'))
        # Continue the clearance smoothly across the edge of a slit, without
        # carrying the radius of an ankle-length train up to the waistband.
        for _ in range(15):
            field = np.maximum.reduce([field, np.roll(field, 1, 1)-.055, np.roll(field, -1, 1)-.055,
                np.r_[field[:1],field[:-1]]-.095, np.r_[field[1:],field[-1:]]-.095])
        self.surface = np.maximum(self.surface, np.maximum(field,gaussian_filter(field,(2.,2.),mode=('nearest','wrap'))))

    def fit(self, src, result, ids, gap):
        axis, radius, _ = self.polar(src[ids])
        floor = self.sample(self.surface, src[ids])+gap
        # Smooth positive part; the authored folds remain free above the limit.
        delta=floor-radius
        travel=.5*(delta+np.sqrt(delta*delta+.014**2))
        result[np.ix_(ids,[0,2])]=self.center+axis*(radius+travel)[:,None]

    def tuck(self, src, result, ids, tier):
        # Taper the finished pattern as one operation, so no upper panel can
        # be pulled back through a lower one halfway down the fitted hip.
        axis, radius, _=self.polar(result[ids])
        seam=np.clip((src[ids,1]-10.0)/4.7,0.,1.)
        seam=seam*seam*(3.-2.*seam)
        neck=self.sample(self.waist,src[ids]) + .040 + .030*tier
        result[np.ix_(ids,[0,2])]=self.center+axis*((1.-seam)*radius+seam*neck)[:,None]


def build(source, runtime):
    if source == runtime:
        raise ValueError('Use a separate output directory')
    shutil.copytree(source, runtime, dirs_exist_ok=True)
    path = next(runtime.glob('*.pmx'))
    m = pmx.load(str(path))
    faces = faces_by_material(m)
    src = np.array([v.co for v in m.vertices])*[1,1,-1]
    points = src.copy()
    hip = next(b for b in m.bones if b.name=='下半身')
    pattern = Pattern(np.array([hip.location[0],-hip.location[2]]))
    # In the bind pose, the lower-body material includes both feet and the hips.
    skin = faces[15]
    skin = skin[src[skin,1].min(1) < 16.1]
    pattern.cover(src,skin)
    # Use one smooth body section for the stitched upper edge of all panels.
    # Fill narrow angular cracks left by the authored triangle boundaries.
    pattern.waist=gaussian_filter(maximum_filter(pattern.surface,size=(3,3),mode=('nearest','wrap')),(3.0,4.0),mode=('nearest','wrap'))
    layers = [
        ([83], .05), ([84], .09), ([195,196,197], .12), ([87,88,89,90], .19),
        ([162,163], .15), ([92,94], .25), ([85,86], .16), ([111,112], .22),
        ([91,93,114,116], .12)]
    trim = {88:[68,178],89:[77,180],90:[78,181],91:[21,60,61,158,159],93:[22,62,63,160,161],
            114:[23],116:[24]}
    ranks = {}
    changed = set()
    for tier, (slots, gap) in enumerate(layers):
        for k in slots:
            ids = np.unique(faces[k])
            pattern.fit(src,points,ids,gap)
            changed.add(k)
            ranks[k]=tier
            for child in trim.get(k,[]):
                ids = np.unique(faces[child])
                pattern.fit(src,points,ids,gap+.016)
                changed.add(child)
                ranks[child]=tier+.35
        pattern.cover(points,np.concatenate([faces[k] for k in slots]))
    for slot, tier in ranks.items():
        pattern.tuck(src,points,np.unique(faces[slot]),tier)
    cfg_file=runtime/'xiaokeai-pbr.json'
    cfg=json.loads(cfg_file.read_text('utf8'))
    wardrobe=cfg['wardrobeParts']
    anchors=[k for k,mat in enumerate(m.materials) if k not in changed and (
        wardrobe.get(mat.name,{}).get('collection') in ('胭脂红腰封','后腰交襟与披纱')
        or '腰侧花扣' in mat.name or '腰扣錾金' in mat.name)]
    # Grade the sash, relief embroidery and clasp together. Their original
    # thickness and relief are offsets from the same supporting textile.
    fitted=Pattern(pattern.center)
    for k in changed:
        f=faces[k]; f=f[points[f,1].max(1)>11.]
        if len(f):fitted.surface=np.maximum(fitted.surface,fitted.raster(points,f))
    envelope=gaussian_filter(maximum_filter(fitted.surface,size=(9,9),mode=('nearest','wrap')),(3.,4.),mode=('nearest','wrap'))
    for k in anchors:
        ids=np.unique(faces[k])
        at=src[ids].copy()
        at[:,1]=np.clip(at[:,1],12.,15.03)
        axis,_,_=pattern.polar(at)
        extra=np.clip(pattern.sample(envelope,at)-pattern.sample(pattern.waist,at)+.055,.03,.82)
        release=np.clip((16.75-src[ids,1])/1.45,0.,1.)
        points[np.ix_(ids,[0,2])]+=axis*(extra*release*release*(3.-2.*release))[:,None]
    all_faces=np.concatenate([faces[k] for k in changed|set(anchors)])
    ids=np.unique(all_faces)
    # Each material retains its own vertices, UVs, skeleton weights and colour.
    p=points*[1,1,-1]
    normal=np.zeros_like(points)
    tri=p[all_faces]
    n=-np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    for col in all_faces.T:np.add.at(normal,col,n)
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-9)
    for i in ids:
        m.vertices[i].co=p[i].tolist()
        if np.linalg.norm(normal[i])>.5:m.vertices[i].normal=normal[i].tolist()
    skin_slots=[m.materials[k].name for k in [13,15,17]]
    cfg['garmentContact']['separateSkirt']={
        'skin':skin_slots,'legs':m.materials[15].name,
        'panels':[m.materials[i].name for i in sorted(changed)],
        'referenceHeight':15.38,
        'anchors':[m.materials[k].name for k in anchors],
        'ranks':{m.materials[k].name:t for k,t in ranks.items()},
    }
    for r in m.rigids:
        if r.collision_group_number==11:r.collision_group_mask &= ~(1<<11)
    cfg_file.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    pmx.save(str(path),m)
    print('Separate cut:',len(ids),'vertices;',len(changed),'materials',flush=True)


if __name__=='__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:3]))
