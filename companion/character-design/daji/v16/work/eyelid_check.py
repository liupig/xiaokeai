"""Test exact production triangles for exposed iris and the forehead intersection."""
from occlusion import *
import json
P,B=load('look.dat')
rows=[r for r in P if r[0] in ('Face_', '03 Hair·Crown','Eye_', 'Face_Eyewhite','Face_Eyelash','02 Face·Orbit','02 Face·V6 Upper fans','02 Face·V6 Lower fans','02 Face·V5 Crease')]
report={'projection':'918x783 orthographic, positive X to viewer right, fixed eyebone','states':{}}
for name,morph,side in [('blink',{'まばたき':1},0),('joy',{'笑い':1,'にこり':.65},0),('winkL',{'ウィンク':1,'にこり':.34},1),('winkR',{'ウィンク右':1},-1)]:
 points=[(d*x,y) for d in [-1,1] if not side or side==d for x in range(123,252,9) for y in range(220,290,7)]
 surface=scan(rows,morph,points)
 seen=[(pt,h[0][1]) for pt,h in zip(points,surface) if h and h[0][1] in ('Eye_','Face_Eyewhite','02 Face·Orbit')]
 forehead=[(d*x,y) for d in [-1,1] for x in range(91,176,8) for y in range(172,212,8)]
 frontal=scan(rows,morph,forehead)
 showing=[p for p,h in zip(forehead,frontal) if h and h[0][1]=='03 Hair·Crown']
 report['states'][name]=dict(eyeSamples=len(points),uncovered=seen,foreheadSamples=len(forehead),capVisible=showing)
 print(name,len(points),len(seen),len(showing),seen[:2])
(rev/'eyelids.json').write_text(json.dumps(report,indent=2),'utf8')
