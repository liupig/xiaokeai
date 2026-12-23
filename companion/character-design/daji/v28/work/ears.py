from pathlib import Path
exec((Path(__file__).parent/'views.py').read_text('utf8'))
def view(key,ang,x,y,z,h,w=640,a=520,pitch=0):
 global X
 X=x;take(key,ang,h,w,a,y,z,pitch,6)
if gray:
 for o in sc.objects:
  if o.type=='MESH' and not o.name.startswith(('Face_', 'QingyiScalp','02 Face','04 Ears','Torso')):o.hide_render=True
 view('base',0,0,21.58,-.06,3.37,740,620)
 view('root',112,.88,21.61,.04,1.93,656,544,-21)
 view('pinna',46,.855,20.248,-.14,.859,580,563,0)
 view('pinna2',-23,-.855,20.248,-.14,1.12,565,563,0)
 view('lower',58,.92,20.23,-.1,1.21,684,518,-15)
 view('bridge',151,.92,20.23,-.04,1.16,672,520,-9)
else:
 view('front',0,0,21.48,0,4.67,730,810)
 view('profile',90,.91,22.14,.01,2.88,686,560,5)
 view('peak',18,1.143,22.48,-.21,1.88,576,667,0)
 view('frontlow',-51,-1.01,21.79,-.12,2.08,620,564,-21)
 view('rear',137,1.04,21.95,.04,2.49,632,610,-7)
 view('side',74,.91,20.17,-.11,1.58,576,570,-10)
 view('other',-72,-.91,20.17,-.11,1.58,576,570,-10)
 view('top',-23,0,22.00,-.04,3.02,870,625,39)

 for o in sc.objects:
  if o.type=='MESH' and (o.name.startswith(('03 Hair','08 Tail')) or o.name.startswith('06 Jewels') and min(v.co.z for v in o.data.vertices)>20.28*.08):o.hide_render=True
 view('gem',44,.845,20.075,-.19,1.344,611,738,0)
 view('oblique',-61,-.845,20.066,-.19,1.344,611,738,0)
