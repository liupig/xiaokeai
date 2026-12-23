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
 view('pinna',20,.86,20.21,-.1,.96,586,512,-4)
 view('lower',58,.92,20.23,-.1,1.21,684,518,-15)
 view('bridge',151,.92,20.23,-.04,1.16,672,520,-9)
else:
 view('front',0,0,21.48,0,4.67,730,810)
 view('profile',90,.91,21.86,.01,2.25,686,560,5)
 view('frontlow',-51,-1.01,21.79,-.12,2.08,620,564,-21)
 view('rear',137,1.04,21.95,.04,2.49,632,610,-7)
 view('side',74,.91,20.17,-.11,1.58,576,570,-10)
 view('other',-72,-.91,20.17,-.11,1.58,576,570,-10)
 view('top',-23,0,22.00,-.04,3.02,870,625,39)
