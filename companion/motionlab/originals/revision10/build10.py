"""Compose only the retouched portions of the independent review takes."""
import json, hashlib, struct, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
from scipy.ndimage import gaussian_filter1d
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/('revision%02d'%v)) for v in (9,8,7,6)]
from build09 import directions, rig
from poses10 import behind, poses, PALMS, clearance, ease
from hands07 import mix
from seated import CUES
from edition import baseline
WORK=HERE.parents[1]/'out'
DEST=WORK/'v10/build'
CAT=baseline()
HEART=(80,82,85,148,197,198,209,211,214,217)
IDS={k for k,c in CAT.items() if c['id'] in HEART+PALMS or any(behind(directions[c['id']].score))}
IDS.add('S195')


def soften(track, center):
    # Remove the abrupt change of direction where an optional reply hands
    # control back to the seated track. Smooth only this short interval.
    f=np.arange(center-12,center+13,2)
    curve=Slerp([time(r)for r in track],R.from_quat([rot(r)for r in track]))
    original=curve(f)
    ref=original[len(f)//2]
    local=(ref.inv()*original).as_rotvec()
    target=ref*R.from_rotvec(gaussian_filter1d(local,1.48,axis=0,mode='nearest'))
    blend=ease(f,center-5,center+5,7,7)
    result=mix(original.as_quat(),target,blend)
    keys={time(rec):rec for rec in track}
    for i,t in enumerate(f):
        keys[int(t)]=struct.pack('<15sI3f4f',track[0][:15],int(t),0,0,0,
                                 *(result[i]*[-1,-1,1,1]))+rig.INTERP
    return [keys[t] for t in sorted(keys)]


def read_tracks(data):
    count=struct.unpack_from('<I',data,50)[0]
    tracks={}
    for i in range(count):
        rec=data[54+111*i:165+111*i]
        name=rec[:15].rstrip(b'\0').decode('shift_jis')
        tracks.setdefault(name,[]).append(rec)
    return tracks,data[54+111*count:]


def time(rec):
    return struct.unpack_from('<I',rec,15)[0]


def rot(rec):
    return np.array(struct.unpack_from('<4f',rec,31))*[-1,-1,1,1]


def compile_one(key):
    clip=CAT[key]
    n=clip['id']
    src=(WORK/clip['path']).read_bytes()
    assert hashlib.sha256(src).hexdigest()==clip['hash']
    original,tail=read_tracks(src)
    f,q,windows=poses(n,directions[n].score)
    if key.startswith('S'):
        # These variants go on to wave. Keep the wave and the dismount intact.
        dt=f-CUES[n][2]
        fade=np.clip((dt-2)/14,0,1)
        for w in windows.values():
            w*=1-fade*fade*(3-2*fade)
    records=[]
    peak=(0,'')
    for name,track in original.items():
        if key=='S195':
            records+=soften(track,218) if name.startswith('左') and name in q and '足' not in name and 'ひざ' not in name else track
            continue
        if name not in q or name[:1] not in windows or not windows[name[0]].any():
            records+=track
            continue
        w=windows[name[0]]
        times=np.array([time(r) for r in track])
        base=R.from_quat([rot(r)for r in track])
        before=Slerp(times,base)(np.clip(f,times[0],times[-1])).as_quat()
        result=mix(before,R.from_quat(q[name]),w)
        result=clearance(n,name,f,w,result,directions[n].score)
        result[result[:,3]<0]*=-1
        data={time(r):r for r in track}
        # Also pin the boundaries of any long, sparse hold to their original
        # rotations so the preceding and following motion cannot drift.
        for j in np.flatnonzero(np.convolve((w>0).astype(int),[1,1,1],mode='same')):
            frame=int(f[j])
            if not w[j] and frame in data:
                continue
            data[frame]=struct.pack('<15sI3f4f',track[0][:15],frame,0,0,0,
                                    *(result[j]*[-1,-1,1,1]))+rig.INTERP
        updated=[data[t] for t in sorted(data)]
        if key=='S197' and name.startswith('右'):
            updated=soften(updated,210)
        if key=='167' and name.startswith('右'):
            updated=soften(updated,54)
        r=R.from_quat([rot(b)for b in updated])
        speeds=np.degrees((r[:-1].inv()*r[1:]).magnitude())*2/np.diff([time(b)for b in updated])
        peak=max(peak,(float(speeds.max()),name))
        records+=updated
    payload=src[:50]+struct.pack('<I',len(records))+b''.join(records)+tail
    out=DEST/('seated' if key.startswith('S') else 'pack')/Path(clip['path']).name
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_bytes(payload)
    return dict(key=key,file=out.relative_to(DEST).as_posix(),hash=hashlib.sha256(payload).hexdigest(),
                title=clip['title'],frames=clip['frames'],peak=round(peak[0],3),joint=peak[1])


if __name__=='__main__':
    subset=sys.argv[1:] or sorted(IDS)
    assert set(subset)<=IDS
    rows=[compile_one(k)for k in subset]
    if not sys.argv[1:]:
        assert len({r['hash'] for r in rows})==len(rows)
        (DEST/'index.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print(len(rows),'updated',sorted([(r['peak'],r['key'],r['joint']) for r in rows],reverse=True)[:8])
