"""Frame-specific direction for the sixth pass. No external animation input."""
import re
from dataclasses import replace
from typing import NamedTuple
from gestures import angles, clavicle, POSES
from repertoire import SCORES
from pilot import hips, new, PILOT_POSES

# Separate from the original gesture dictionary. Inward-turned palms describe
# size, the open hand offers the turn, and soft elbows leave room to breathe.
poses = {**PILOT_POSES, **POSES,
 'release': PILOT_POSES['ease'],
 'showPalm': (43,18,23,72,74,-4,-6,.11),
 'otherPalm':(34,20,17,69,65,-7,-4,.17),
 'downPalm':(37,29,15,63,-72,7,11,.14),
 'restPalm':(34,23,11,65,-58,3,11,.23),
 'edge':(34,35,30,100,-42,5,-19,.12),
 'softStop':(35,42,25,85,-51,6,-29,.09),
 'wait':(32,24,16,79,-38,8,-16,.21),
 'defer':(32,19,25,95,-56,6,-22,.15),
 'fore':(37,59,16,52,-7,-15,3,.94),
 'curl':(30,30,25,90,76,-6,1,.67),
 'drawIn':(30,28,25,79,80,-8,-7,.12),
 'looseHip':(46,-6,-41,71,55,-7,-7,.36),
 'nest':(21,14,-29,79,21,-2,11,.32),
 'restOn':(19,16,-43,85,40,2,17,.25),
 'elbow':(16,31,-51,106,49,2,15,.30),
 'crossHigh':(18,41,-44,122,42,-2,8,.17),
 'shrug':(39,19,20,82,77,1,-2,.14),
 'reachOut':(50,33,28,45,31,2,-3,.12),
 'hugIn':(36,48,9,58,37,-4,2,.19),
 'shine':(61,16,56,90,1,2,-10,.09),
 'tall':(117,18,53,65,6,1,-10,.1),
 'smallFist':(20,13,8,96,10,4,2,.77),
 'flutter':(48,9,66,111,-9,-8,-1,.11),
 'lastWave':(44,9,65,119,-6,4,1,.14),
 'hairOut':(39,25,47,112,14,-3,2,.29),
 'relaxBack':(19,-24,-27,43,21,0,6,.36),
 'touchLip':(28,29,-10,125,59,10,29,.20),
 'beat':(31,17,16,89,24,-1,1,.36),
 'offerAway':(33,29,18,65,71,-6,-9,.1),
 'gather':(22,20,-18,99,36,3,15,.23),
 'arcHome':(38,25,14,61,14,3,-5,.24),
 'softV':(41,12,62,126,-9,5,-3,.56),
 'air':(54,15,32,57,29,-4,-6,.12),
 'part':(15,20,-5,104,-1,28,-6,.17),
 'anchor':(11,17,-7,104,-1,25,-6,.17),
 'palmUp':(30,18,15,88,82,-5,-4,.12),
 'close':(24,10,1,66,14,3,3,.33),
 'settle':(22,0,-10,30,-5,1,3,.33),
 'little':(44,28,47,111,-29,8,-15,.95),
 'frameEdge':(24,27,17,118,-63,12,-32,.94),
 'highGuess':(21,38,6,76,85,-6,-16,.99),
 'atCheek':(28,19,1,145,46,13,28,.92),
 'rock':(22,45,13,73,9,-5,-5,.99),
}
class Direction(NamedTuple):
    score: object
    note: str
    balance: tuple
    action: str

directions = {}

def arm(seq):
    return tuple((int(a),poses[b]) for a,b in (re.fullmatch(r'(\d+)([A-Za-z]+)',x).groups() for x in seq.split()))

def put(i,score,note,weight,action):
    assert i not in directions and score.title==SCORES[i-1].title, i
    for seq in (weight,score.right,score.left,score.torso,score.head,score.r_shoulder,score.l_shoulder):
        stamps=[0]+[k for k,_ in seq]+[score.end]
        assert all(a<b for a,b in zip(stamps,stamps[1:])),(i,stamps)
    directions[i]=Direction(score,note,weight,action)

def keep(i,why):
    put(i,SCORES[i-1],why,(),'保留')

def edit(i,note,w='',*,r=None,l=None,h=None,t=None,eyes=None,rs=None,ls=None,shape=None):
    """Center keys specify frame, side, down and forward in hundredths of a rig unit.
    Unspecified tracks, gesture timings, gaze and prop windows stay with that performance.
    """
    old=SCORES[i-1]
    opts={}
    for side,sequence,shoulder,sk in [('right',r,rs,'r_shoulder'),('left',l,ls,'l_shoulder')]:
        if sequence is not None:
            opts[side]=arm(sequence)
            opts[sk]=clavicle(opts[side])
        if shoulder is not None:opts[sk]=angles(shoulder)
    if h is not None: opts['head']=angles(h)
    if t is not None: opts['torso']=angles(t)
    if eyes is not None:opts['eyes']=eyes
    if shape is not None:opts['shapes']=shape
    weight=tuple((f,tuple(x/100 for x in v)) for f,v in angles(w))
    assert not (weight and old.posture),i
    score=replace(old,**opts)
    assert score!=old or weight,i
    put(i,score,note,weight,'重编' if (r is not None or l is not None) else '精修')

for number,description in {
    33:'点头后稍停，摇头时改成低位轻摊手。',42:'用不同高度的弧线拉开双掌，放松双肘。',
    60:'先按腹再掩口，第二次笑的起伏减小。',75:'抬掌留一拍，击掌后回弹。',77:'把轻拍移到同一侧，另一只手自然下垂。',
    89:'留出单侧伸展和解除支撑的时间。',112:'先屈膝再弹起，两次高度不同。',115:'先慢慢犯困，醒来后再抬手揉眼。',
    117:'换重心后再抬脚，缩小鞋底滑移。',124:'降低重心再收腿，起身前依次松腿。',
    135:'手掌横放，一高一低，视线跟随。',141:'加入收拳蓄力和短促回弹。',256:'提到胸前，指尖移到袖口之外。',
    264:'先松腿再起身，保留仰头看云的停顿。'
}.items():
    # The trial used the technical posture label balance for lower-body encoding.
    # Keep that detail out of the app's semantic posture and camera metadata.
    shot=replace(new[number],posture=SCORES[number-1].posture)
    put(number,shot,description,hips[shot.title][1],'支撑试验' if number in (117,124,264) else '沿用试改')
