"""Encode matching wide and detail views on a single timeline, with no frame drift."""
from pathlib import Path
import subprocess as sp
import hashlib
import sys
import time
import json

HERE = Path(__file__).resolve().parent
WD = HERE.parent / 'out/v7'
LIBRARY = HERE.parents[1] / 'artifacts/标记动作复修-07'
BASE = HERE.parents[1] / 'artifacts/原创日常动作库-06'
FILES = LIBRARY / '审片素材'
MEDIA = LIBRARY / '逐段对照'


def read(file):
    return json.loads(file.read_bytes())


def sources(new, old):
    key = new['key']
    for tag, take in [('a-', old), ('b-', new), ('ca-', old), ('cb-', new)]:
        folder = WD / 'renders' / (tag + key)
        facts = folder / 'facts.json'
        if not facts.exists():
            return
        info = read(facts)
        if info['hash'] != take['hash']:
            return
        assert new['frames'] == old['frames'] == info['job']['stop']
        assert (folder/f"frame{new['frames']-1}.jpg").is_file()
    return [WD / 'renders' / (v+key) for v in ('a-', 'b-', 'ca-', 'cb-')]


def quadrants(files, row):
    dest = MEDIA / (row['key'] + '.mp4')
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'image2pipe',
           '-framerate', '120', '-vcodec', 'mjpeg', '-i', 'pipe:0',
           '-vf', 'tile=2x2,format=yuv420p', '-an', '-c:v', 'libx264', '-threads', '7',
           '-g', '20', '-preset', 'veryfast', '-crf', '16', '-movflags', '+faststart', str(dest)]
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for f in range(row['frames']):
            for folder in files:
                proc.stdin.write((folder/f'frame{f}.jpg').read_bytes())
        proc.stdin.close()
        assert not proc.wait()
    check = sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                             'stream=nb_frames,r_frame_rate,width,height','-of','json',str(dest)])
    meta = json.loads(check)['streams'][0]
    assert (meta['width'],meta['height'],meta['r_frame_rate'],int(meta['nb_frames'])) == (1280,1280,'30/1',row['frames'])
    print(row['key'], 'ok', dest.stat().st_size, flush=True)


def main():
    MEDIA.mkdir(parents=True, exist_ok=True)
    FILES.mkdir(exist_ok=True)
    old = {r['key']:r for r in read(BASE / '审片素材/片单.json')}
    todo = [r for r in read(WD / 'build/index.json') if not sys.argv[1:] or r['key'] in sys.argv[1:]]
    deadline = time.monotonic()+600
    while todo:
        for item in list(todo):
            key = item['key']
            assert hashlib.sha256((WD/'build'/item['file']).read_bytes()).hexdigest() == item['hash']
            files = sources(item, old[key])
            if files:
                quadrants(files, item)
                todo.remove(item)
        if time.monotonic() > deadline:
            raise RuntimeError([x['key'] for x in todo])
        if todo:
            time.sleep(3)


if __name__ == '__main__':
    main()
