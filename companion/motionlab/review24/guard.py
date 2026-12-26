"""Review full-frame person counts against the exact silent source file."""
import json,hashlib
from pathlib import Path
def check(c,row):
    if not c.get('solo') or c.get('bottom') or c.get('follow'):raise ValueError('Choose a screened solo take')
    if c.get('screenHash')!=row['sha']:raise ValueError('Screen the new film and verify its orientation before use')
    checked=set(c.get('verifiedSoloAt',[]))
    missing=[t for t,n in row['samples'] if n!=1 and t not in checked]
    if missing or row['single']<13:raise ValueError(('Review competing or missing performers before extraction',missing))
    if c.get('orientation') not in ('direct','corrected'):raise ValueError('Review mirror orientation')
    if c.get('orientation')=='corrected' and not c.get('unmirror'):raise ValueError('Correct mirror orientation once before extraction')
def confirm(c,src,report,key):
    row=json.loads(report.read_bytes())['24-'+str(key)]
    check(c,row)
    if hashlib.sha256(src.read_bytes()).hexdigest()!=row['sha']:raise ValueError('Changed video; screen again before extraction')
    if c.get('unmirror') and not json.loads(src.with_suffix('.json').read_bytes()).get('normalized'):raise ValueError('Missing orientation normalization')