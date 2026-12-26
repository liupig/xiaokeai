"""Compile original daily library 06 into a staging area, never over the live 05 pack."""
import argparse
import hashlib
import importlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import build
import rig
from repertoire import SCORES
from author import directions
from support import solve
from dataclasses import replace

def encode_one(i):
    d=directions[i]
    s=d.score
    if d.balance and not s.posture:s=replace(s,posture='balance')
    f,q=rig.pose_tracks(s)
    peak=(0,'')
    def lower(score,frames):
        if d.balance:return solve(score,frames,(i,d.balance))
        return rig.lower_body(score,frames)
    if s.posture:
        legs,positions=lower(s,f)
        q.update(legs)
        assert np.max(np.abs(positions['センター'][[0,-1]]))<1e-6
    for name,track in q.items():
        r=Rotation.from_quat(track)
        assert (r[0].inv()*r[-1]).magnitude()<1e-6,(i,name)
        peak=max(peak,(float(np.degrees((r[1:]*r[:-1].inv()).magnitude()).max()),name))
    return rig.encode(s,leg_solver=lower),peak

def compile_pack(out,reference,sections,stop=264):
    if out.resolve()==build.TARGET.resolve() or (reference and out.resolve()==reference.resolve()):raise ValueError('Use an isolated output folder')
    for n in sections:importlib.import_module(n)
    if reference is None:
        from final_pack import reference05
        manifest=reference05()
    else:
        manifest=json.loads((reference/'manifest.json').read_text(encoding='utf8'))
    assert manifest['version']==5 and len(manifest['motions'])==264
    out.mkdir(parents=True,exist_ok=True)
    report=[];bad=[]
    for i in range(1,stop+1):
        row=manifest['motions'][i-1];direction=directions[i]
        assert row['id']==i and row['title']==SCORES[i-1].title and direction.score.end==row['lastFrame']
        raw,peak=encode_one(i)
        old=row['sha256'];new=hashlib.sha256(raw).hexdigest()
        if peak[0]>=30 or (new==old)!=(direction.action=='保留'):
            bad.append((i,peak,direction.action,old==new))
        assert build.hand_contact(direction.score)==row['contact'] or i in (52,),(i,build.hand_contact(direction.score),row['contact'])
        row.update(sha256=new,contact=build.hand_contact(direction.score),
                   eyeKeys=6*len(direction.score.eyes))
        dest=out/row['file']
        if not dest.exists() or dest.read_bytes()!=raw:
            temp=dest.with_suffix('.partial')
            temp.write_bytes(raw)
            temp.replace(dest)
        report.append(dict(id=i,title=row['title'],usage=row['usage'],action=direction.action,note=direction.note,original=old,sha256=new,maxDegrees2f=round(peak[0],4),bone=peak[1]))
    if bad:raise AssertionError(bad)
    print(len(report),'reviewed,',sum(v['original']!=v['sha256'] for v in report),'changed')
    if stop!=264:return
    assert set(directions)==set(range(1,265))
    assert len({r['sha256'] for r in report})==264
    manifest.update(version=6,source='motionlab/originals/revision06/build06.py',method='按角色表演逐段重编和筛选，程序求解关节与脚底支撑。无外部舞蹈、游戏动画或动捕输入。')
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (out.parent/'decisions06.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--reference',type=Path,help='V05 folder. Defaults to the archived V05 manifest.')
    cli.add_argument('--out',type=Path,default=HERE.parents[1]/'out/v6/pack')
    cli.add_argument('--archive',type=Path)
    cli.add_argument('--through',type=int,choices=(80,160,208,264),default=264)
    args=cli.parse_args()
    sections=['conversation','daily','special','companionship']
    compile_pack(args.out,args.reference,sections[:(80,160,208,264).index(args.through)+1],args.through)
    if args.archive:
        if args.through!=264:raise ValueError('Archive only complete builds.')
        build.export_pack(args.out,args.archive,json.loads((args.out/'manifest.json').read_text(encoding='utf8'))['motions'])
