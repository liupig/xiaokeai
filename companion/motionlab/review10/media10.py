"""Assemble two synchronized 30 fps views of each changed take."""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'review07'),str(HERE.parent/'originals/revision10')]
import encode
from encode import read, quadrants
from build import render
from edition import WORK, baseline

WD=WORK/'v10'
LIBRARY=HERE.parents[1]/'artifacts/全库动作复查-10'
MEDIA=LIBRARY/'逐段对照'
FILES=LIBRARY/'审片素材'
BASE=baseline()


def sources(row):
    dirs=[]
    k=row['key']
    for name in ('a-','b-','ca-','cb-'):
        folder=WD/'renders'/(name+k)
        info=folder/'facts.json'
        if not info.is_file():
            return None
        try:
            d=read(info)
        except json.JSONDecodeError:
            return None
        expected=BASE[k]['hash'] if name.endswith('a-') else row['hash']
        if d['hash']!=expected:
            return None
        assert d['job']['stop']==row['frames']==BASE[k]['frames']
        assert (folder/f"frame{row['frames']-1}.jpg").is_file()
        dirs.append(folder)
    return dirs


def main():
    MEDIA.mkdir(parents=True,exist_ok=True)
    FILES.mkdir(exist_ok=True)
    encode.MEDIA=MEDIA
    items=read(WD/'build/index.json')
    todo={r['key']:r for r in items if not sys.argv[1:] or r['key'] in sys.argv[1:]}
    end=time.monotonic()+1400
    while todo:
        for k,r in list(todo.items()):
            dirs=sources(r)
            if dirs:
                assert hashlib.sha256((WD/'build'/r['file']).read_bytes()).hexdigest()==r['hash']
                quadrants(dirs,r)
                del todo[k]
        if todo:
            if time.monotonic()>end:
                raise RuntimeError(list(todo))
            time.sleep(1.5)


if __name__=='__main__':
    main()
