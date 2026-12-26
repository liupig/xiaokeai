"""Recut the burgundy underskirt between the side vents, retaining its UVs and seams."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

from armhole_fit import Mannequin
from model import pmx
from skirt_tailoring import fade, knots, mix


def sew_facings(f, profile):
    """Use the two sides of one sewn sheet with their own UVs and finishes."""
    paired = set()
    partners = {}
    for outer, inner in ((87, 195), (89, 196), (90, 197)):
        front, back = f.ids[outer], f.ids[inner]
        assert np.array_equal(np.searchsorted(front, f.groups[outer]),
                              np.searchsorted(back, f.groups[inner])[:, ::-1])
        for o, i in zip(front, back):
            face, lining = f.m.vertices[o], f.m.vertices[i]
            lining.co, lining.weight = list(face.co), face.weight
            lining.normal = [-n for n in face.normal]
            partners[int(o)] = int(i)
        for slot in (outer, inner):
            f.m.materials[slot].is_double_sided = False
            paired.add(f.m.materials[slot].name)
    for morph in f.m.morphs:
        if not isinstance(morph, pmx.VertexMorph):
            continue
        inside = set(partners.values())
        offsets = [off for off in morph.offsets if off.index not in inside]
        for off in morph.offsets:
            if off.index in partners:
                sewn = pmx.VertexMorphOffset()
                sewn.index, sewn.offset = partners[off.index], list(off.offset)
                offsets.append(sewn)
        morph.offsets = offsets
    recipes = []
    for recipe in profile['finishes']:
        selected = [m for m in recipe['materials'] if m in paired]
        remaining = [m for m in recipe['materials'] if m not in paired]
        if remaining:
            recipes.append(dict(recipe, materials=remaining))
        if selected:
            recipes.append(dict(recipe, materials=selected, singleSided=True))
    profile['finishes'] = recipes


def recut(source, runtime):
    if source == runtime:
        raise ValueError('Build into a separate directory')
    shutil.copytree(source, runtime, dirs_exist_ok=True)
    f = Mannequin(runtime)
    slot = f.slots['长裙内层·面料']
    ids = f.ids[slot]
    uv = np.array([f.m.vertices[i].uv for i in ids])
    u, t = uv.T
    old = f.p[ids]
    # Open the side vents gradually. Each row follows one unbroken arc.
    # The former front returns doubled back along the outside of the same sheet.
    hem = 716 + 4 * np.cos(4*np.pi*u + .36) + 6 * (2*u - 1)**2
    h = 302 + t * (hem - 302)
    release = fade((h - 369) / 56)
    opening = .45 + .97 * fade((h - 365) / 108)
    angle = opening + (2*np.pi - 2*opening) * u
    breadth = knots([302, 375, 429, 530, 615, 727], [36, 49, 55, 57, 67, 95], h)
    depth = knots([302, 376, 450, 575, 727], [31, 41, 42, 45, 54], h)
    center = knots([302, 375, 455, 590, 727], [6, 3, 4, 9, 18], h)
    fold = (2.8*np.cos(9*angle + .48*t) + 1.2*np.cos(15*angle - .68*t)) * release
    new = np.column_stack((267 + (breadth + fold)*np.sin(angle), h,
                           center - (depth + fold)*np.cos(angle)))
    points = mix(old, new, release)
    # Skin the free length in the grain direction. Both edges of each vertical
    # fold inherit the same smoothly varying panel motion, including mesh midpoints.
    bones = {b.name: i for i, b in enumerate(f.m.bones)}
    f.palette = np.unique(np.r_[f.bi[ids].ravel(), bones['下半身'],
                                [bones[f'裾{s}{j}'] for s in '左右' for j in (1, 2, 3)],
                                [bones[f'后裙·布褶{j}'] for j in range(1, 5)]])
    prior = np.stack([(f.bw[ids] * (f.bi[ids] == b)).sum(1) for b in f.palette], axis=1)
    target = np.zeros_like(prior)
    def add(name, value):
        target[:, np.searchsorted(f.palette, bones[name])] += value
    back = fade((1 - np.cos(angle) - 1.05) / .85)
    left = fade((np.sin(angle) + .3) / .6)
    free = .82 * fade((h - 367) / 82)
    add('下半身', 1 - free)
    for side, side_weight in [('左', left), ('右', 1-left)]:
        for j, curve in enumerate(np.eye(3), start=1):
            add(f'裾{side}{j}', free*(1-back)*side_weight*np.interp(h, [440, 550, 683], curve))
    for j, curve in enumerate(np.eye(4), start=1):
        add(f'后裙·布褶{j}', free*back*np.interp(h, [418, 508, 598, 684], curve))
    changed = release > 0
    weights = mix(prior, target, release)
    f.set(ids[changed], points[changed], weights[changed])
    f.normals([slot])
    sidecar = runtime / 'xiaokeai-pbr.json'
    profile = json.loads(sidecar.read_text('utf8'))
    sew_facings(f, profile)
    pmx.save(str(f.path), f.m)
    group = next(g for g in profile['garmentContact']['groups']
                 if f.m.materials[slot].name in g['materials'])
    group['continuousLining'] = True
    sidecar.write_text(json.dumps(profile, ensure_ascii=False), 'utf8')


if __name__ == '__main__':
    recut(*(Path(arg).resolve() for arg in sys.argv[1:3]))
