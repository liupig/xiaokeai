"""Pair the existing 07 renders with the new 08 takes. Keep the previous library read-only."""
import hashlib
import sys
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review07'))
import encode
from encode import read, quadrants
from build import render

WD = HERE.parent / 'out/v8'
LIBRARY = HERE.parents[1] / 'artifacts/手势与盘腿复审-08'
BASE = HERE.parents[1] / 'artifacts/标记动作复修-07'
FILES = LIBRARY / '审片素材'
MEDIA = LIBRARY / '逐段对照'


def sources(new, old):
    key = new['key']
    views = []
    for version, row, prefix in [(7, old, 'b-'), (8, new, 'b-'), (7, old, 'cb-'), (8, new, 'cb-')]:
        folder = WD.parent / f'v{version}' / 'renders' / (prefix+key)
        facts = folder / 'facts.json'
        if not facts.exists():
            return
        info = read(facts)
        if info['hash'] != row['hash']:
            return
        assert new['frames'] == old['frames'] == info['job']['stop']
        assert (folder/f"frame{new['frames']-1}.jpg").is_file()
        views.append(folder)
    return views


def make():
    MEDIA.mkdir(parents=True,exist_ok=True)
    FILES.mkdir(exist_ok=True)
    encode.MEDIA = MEDIA
    old = {r['key']:r for r in read(BASE/'审片素材/片单.json')}
    todo = set(sys.argv[1:]) or set(old)
    deadline = time.monotonic()+480
    while todo:
        for item in read(WD/'build/index.json'):
            key = item['key']
            if key not in todo:
                continue
            files = sources(item,old[key])
            if files:
                assert hashlib.sha256((WD/'build'/item['file']).read_bytes()).hexdigest() == item['hash']
                quadrants(files,item)
                todo.remove(key)
        if time.monotonic()>deadline:
            raise RuntimeError(todo)
        if todo:
            time.sleep(2)


if __name__ == '__main__':
    make()
