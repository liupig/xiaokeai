"""Isolated processing area. Inputs and review notes from the earlier releases are read-only."""
import sys,json,hashlib,shutil,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review22'))
import common as state
DIR25=HERE.parent/'out/v25'
REF=state.DEST
catalog=json.loads((REF/'审片素材/片单.json').read_bytes())
state.RUN=DIR25
state.DEST=HERE.parents[1]/'artifacts/舞蹈避让精修-25'
for name in ('clips','qa','tracks','renders','baseline','raw'):
    (DIR25/name).mkdir(parents=True,exist_ok=True)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def select(i):
    c=state.items[i];entry=catalog[i-1]
    assert entry['id']==i and entry['frames']==c['frames']
    c.update(old=REF/entry['file'],hash=entry['hash'],reverse=entry.get('reverse',False))
    return c
for i in state.items:select(i)
import visual
visual.DIR=HERE
