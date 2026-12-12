"""Export every V10 curve and its tapered radii in the same bind space as the PMX."""
import hashlib
import json
import struct
from pathlib import Path

import bpy
import numpy as np


def export_strands(directory, profile=None):
    scene = bpy.context.scene
    group = bpy.data.collections['靛蓝 · 单根发丝']
    rig = bpy.data.objects['小可爱 · 原始骨架']
    head = rig.pose.bones['頭']
    to_bind = np.linalg.inv(np.array(rig.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()))
    curves = sorted((o for o in group.objects if o.type == 'CURVES' and not o.hide_render),
                    key=lambda o: (not o.name.startswith('冠发'), o.name))
    paths, widths, dyes = [], [], []
    painted = any('ReferenceFiber' in obj.data.attributes for obj in curves)
    crown_count = 0
    tints = []
    start = 0
    for obj in curves:
        data = obj.data
        strands = len(data.curves)
        gain = data.materials[0].get('strand_tint')
        if gain is not None:
            tints.append(dict(start=start, count=strands, gain=list(gain)))
        start += strands
        assert obj.parent_bone == head.name
        assert len(data.points) == strands * 58
        matrix = to_bind @ np.array(obj.matrix_world)
        xyz = np.empty((strands, 58, 3), dtype='f')
        data.position_data.foreach_get('vector', xyz.ravel())
        xyz = xyz @ matrix[:3, :3].T + matrix[:3, 3]
        paths.append(xyz[:, :, [0, 2, 1]] * [12.5, 12.5, -12.5])
        radius = np.empty((strands, 58), dtype='f')
        data.attributes['radius'].data.foreach_get('value', radius.ravel())
        widths.append(radius * (abs(np.linalg.det(matrix[:3, :3])) ** (1/3) * 12.5))
        if painted:
            rgba = np.zeros((strands,58,4),dtype='f')
            attribute = data.attributes.get('ReferenceFiber')
            if attribute is not None:
                attribute.data.foreach_get('color',rgba.ravel())
                rgb = rgba[:,:,:3]
                rgba[:,:,:3] = np.where(rgb <= .0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
            dyes.append(np.uint8(np.clip(rgba,0,1)*255+.5))
        if obj.name.startswith('冠发'):
            crown_count += strands
    coords, radii = np.concatenate(paths), np.concatenate(widths)
    count, rows = radii.shape
    assert 0 < count == scene['发丝总数'] and np.all(radii > 0)
    low = coords.min(axis=(0, 1))
    span = coords.max(axis=(0, 1)) - low
    rmax = radii.max()
    packed = np.empty((count, rows, 4), dtype='<u2')
    packed[:, :, :3] = np.rint((coords-low) / span * 65535)
    packed[:, :, 3] = np.rint(radii / rmax * 65535)
    error = np.max(np.abs((packed[:, :, :3]/65535 * span + low) - coords)) * .08
    assert error < .00001 and packed[:, :, 3].min() > 0
    header = struct.pack('<4sIII7f', b'XHS2' if painted else b'XHS1', count, rows, crown_count, *low, *span, rmax)
    payload = header + packed.tobytes()
    if painted:
        payload += np.concatenate(dyes).tobytes()
    name = 'hair-' + hashlib.sha256(payload).hexdigest()[:16] + '.bin'
    (directory / name).write_bytes(payload)
    if profile is not None:
        profile.pop('strandTints',None)
        if tints:profile['strandTints']=tints
    print(f'{count} strands x {rows} samples, max coordinate error {error*1e6:.2f} um, {name}', flush=True)
    return name


if __name__ == '__main__':
    directory = Path(__file__).resolve().parent / 'model'
    profile = directory / 'xiaokeai-pbr.json'
    data = json.loads(profile.read_text(encoding='utf8'))
    data['strandGroom'] = export_strands(directory, data)
    temporary = profile.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
    temporary.replace(profile)
