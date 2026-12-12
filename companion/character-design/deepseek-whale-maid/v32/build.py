"""Build the stage model from the reviewed V31 archive, preserving vertex/morph indices."""
import json
import runpy
import struct
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'v31'
MASK_HEIGHT = 1.426
TAIL = [f'Tail.{i}' for i in range(5)]
Reader = runpy.run_path(str(Path.home() / '.agents/skills/xiaokeai-character-studio/scripts/audit_pmx_zip.py'))['Reader']


def mask_bodice(data):
    r = Reader(data)
    assert r.take(4) == b'PMX '
    r.take(4)
    charset, extra, vi, ti, _, bi, _, _ = r.take(r.byte())[:8]
    r.encoding = ('utf-16-le', 'utf8')[charset]
    for _ in range(4):
        r.string()
    heights = np.empty(r.count(), dtype=np.float32)
    sizes = [bi, 2*bi+4, 4*bi+16, 2*bi+40, 4*bi+16]
    for i in range(len(heights)):
        heights[i], = struct.unpack_from('<f', data, r.pos+4)
        r.take(32+extra*16)
        r.take(sizes[r.byte()]+4)
    face_header = r.pos
    faces = np.frombuffer(r.take(r.count()*vi), dtype=f'<u{vi}').reshape(-1,3)
    face_end = r.pos
    for _ in range(r.count()):
        r.string()
    first = 0
    selection = None
    for _ in range(r.count()):
        name = r.string()
        r.string()
        r.take(66+ti*2)
        r.take(1 if r.byte() else ti)
        r.string()
        count_offset = r.pos
        count = r.count()//3
        if name == 'QingyiTorso':
            assert selection is None
            selected = faces[first:first+count]
            keep = heights[selected].mean(axis=1) >= MASK_HEIGHT / .08
            selection = first, count, count_offset, selected[keep]
        first += count
    assert first == len(faces) and selection is not None
    first, count, offset, kept = selection
    removed = count-len(kept)
    assert 0 < removed < count
    print(f'Concealed bodice triangles removed: {removed} of {count}', flush=True)
    return b''.join([data[:face_header], struct.pack('<i',3*(len(faces)-removed)),
                    faces[:first].tobytes(), kept.tobytes(), faces[first+count:].tobytes(),
                    data[face_end:offset], struct.pack('<i',3*len(kept)), data[offset+4:]])


if __name__ == '__main__':
    out = HERE / 'runtime'
    with zipfile.ZipFile(next(SOURCE.glob('*.zip'))) as archive:
        archive.extractall(out)
    model, = out.glob('*.pmx')
    model.write_bytes(mask_bodice(model.read_bytes()))
    profile = out / 'xiaokeai-pbr.json'
    config = json.loads(profile.read_text('utf8'))
    config['tailMotion'] = {'bones': TAIL}
    config['skirtFit']['frontDrape'] = True
    profile.write_text(json.dumps(config, ensure_ascii=False), encoding='utf8')
