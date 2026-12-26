"""Checks on the authored decisions and trial variant boundaries."""
from pathlib import Path
import hashlib
import importlib
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build06 import build, directions, encode_one, SCORES
from seated import CUES, SITTING, compose


def load_all():
    for name in ('conversation','daily','special','companionship'):
        importlib.import_module(name)


def test_decisions():
    load_all()
    assert sorted(directions)==list(range(1,265))
    assert len({d.note for d in directions.values()})==264
    assert {i for i,d in directions.items() if d.score.posture in SITTING}==set(CUES)
    for i,d in directions.items():
        before=SCORES[i-1]
        assert d.score.end==before.end and d.score.peak==before.peak
        assert d.score.title==before.title and d.score.posture==before.posture
        assert bool(d.balance or d.score!=before)==(d.action!='保留')
        if i!=52:
            assert build.hand_contact(d.score)==build.hand_contact(before)
    assert build.hand_contact(directions[52].score)==dict(start=32,stop=56,ratio=.23)


def test_old_and_new_share_no_mutable_controls():
    load_all()
    from gestures import POSES
    from author import poses
    from pilot import PILOT_POSES
    assert poses is not POSES and PILOT_POSES is not POSES
    assert poses['support']==POSES['support']!=PILOT_POSES['support']
    from final_pack import reference05
    ref=reference05()['motions']
    for i in (1,33,52,85,97,117,124,146,159,197,209,215,226,264):
        data,peak=encode_one(i)
        assert peak[0]<30
        assert (hashlib.sha256(data).hexdigest()==ref[i-1]['sha256'])==(directions[i].action=='保留')


def test_reply_variants():
    load_all()
    seen=set()
    for i,(_,_,cue) in CUES.items():
        raw,end=compose(i)
        assert end>cue+88 and end%2==0
        assert b'Xiaokeai LowerFK' in raw[:50]
        seen.add(hashlib.sha256(raw).hexdigest())
    assert len(seen)==19
