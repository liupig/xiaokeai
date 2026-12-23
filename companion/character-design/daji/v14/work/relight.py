"""Fixed-pose light checks under an opposed key and angled portrait compositions."""
from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
take('beauty',-16,4.25,838,1044,20.365,-.52,3,16)
take('low',55,2.8,730,750,19.82,-.63,-16,14)
take('portrait3q',48,4.31,727,890,20.44,-.37,count=11)
take('portrait3r',-48,4.31,727,890,20.44,-.37,count=11)
take('neck',90,3.18,768,816,19.77,-.42,count=10)
for o in sc.objects:
 if o.type=='LIGHT':
  o.location.x*=-1;o.rotation_euler=(Vector((0,0,1.45))-o.location).to_track_quat('-Z','Y').to_euler()
take('opposite',-55,2.8,730,750,19.82,-.63,-16,14)
take('rim',85,2.8,730,750,19.82,-.63,-16,14)
key('あ',.58);key('まばたき',.48)
take('talk',-38,2.8,730,750,19.82,-.63,-16,14)
