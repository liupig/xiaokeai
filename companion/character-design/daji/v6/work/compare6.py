"""Photometric check of fixed front crops, without moving or rescaling the two renders."""
from analysis6 import data,rev
import numpy as np,json
ref=data('front-reference')
crops={'eye_left':[141,184,378,302],'eye_right':[525,178,777,296],'upper_lash_left':[144,187,368,248],'upper_lash_right':[540,179,778,240],'mouth':[346,475,579,581]}
def check(version):
 img=data(version+'-face');assert ref.shape==img.shape
 measures={}
 for label,(a,b,c,d) in crops.items():
  gt=ref[b:d,a:c];pr=img[b:d,a:c]
  measures[label]=round(float(abs(gt-pr).mean()),3)
 return measures
report={'camera':'identical 918x783 ortho front, 0 yaw, 0 pitch','metric':'mean absolute difference, sRGB code values (0-255), lower is closer. Includes light, hair and neighbouring skin. Not an identity or aesthetic score.','regions_xyxy':crops,'V5':check('v5'),'V6':check('v6')}
(rev/'front-check.json').write_text(json.dumps(report,indent=2),'utf8');print(report['V5'],report['V6'])
