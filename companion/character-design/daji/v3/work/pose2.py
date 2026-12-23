from mathutils import Matrix
def rot(a=0,b=0,c=0):
 return Matrix.Rotation(-c,4,'Y')@Matrix.Rotation(b,4,'Z')@Matrix.Rotation(a,4,'X')
def pivot(A,B,R):
 return Matrix.Translation(xyz(B))@R@Matrix.Translation(-xyz(A))
def bone(i):return rig.pose.bones[bones[i][0]]
def world(i,M):
 o=bone(i);o.matrix=M@o.bone.matrix_local;bpy.context.view_layer.update()
def fromPixel(x,y,z):return ((x-384)/63,(1458-y)/63,z)
def endpoint(i):
 p=bone(i).matrix.translation/.08
 return [round(384+63*p.x,1),round(1458-63*p.z,1),round(p.y,3)]
def segment(i,j,u,v,Z,tw=0,maxscale=1.13):
 a=xyz(bones[i][2]);b=xyz(bones[j][2]);o=bone(i);p=o.matrix.translation
 d=xyz(fromPixel(u,v,Z))-p;S=min(maxscale,max(.91,d.length/(b-a).length))
 R=Quaternion(d.normalized(),tw)@(b-a).rotation_difference(d)
 M=Matrix.Translation(p)@R.to_matrix().to_4x4()@Matrix.Scale(S,4,(b-a).normalized())@Matrix.Translation(-a)
 world(i,M)
def handpose():
 def place(i,side):
  j=i-88
  def basis(u,v):
   u.normalize();z=u.cross(v).normalized()
   return Matrix([u,z.cross(u),z]).transposed()
  P=lambda a:xyz(bones[a+j][2])
  ref=basis(P(99)-P(88),P(107)-P(95))
  if side:
   target=basis(xyz((-.083,.949,-.338)),xyz((.593,.11,.163)))
  else:target=basis(xyz((-.359,-.799,-.29)),xyz((-.441,.162,-.35)))
  start=bone(i).matrix.translation.copy()
  M=Matrix.Translation(start)@(target@ref.transposed()).to_4x4()@Matrix.Translation(-P(88));world(i,M)
  for row,k in enumerate([95,99,103,107]):
   x,y,z=endpoint(k+j)
   if side:dirs=[(-.185,.224-row*.043,-.309),(-.194,-.024,-.26),(-.116,-.141,-.185)]
   else:dirs=[(-.081,-.354,-.219),(.127,-.236,.169),(.144,-.123,.224)]
   for f,d in enumerate(dirs):
    idx=k+j+f;a=xyz(bones[idx][2]);b=xyz(bones[idx+1][2]);p=bone(idx).matrix.translation.copy()
    base=bone(idx).matrix@bone(idx).bone.matrix_local.inverted()
    U=(base.to_3x3()@(b-a)).rotation_difference(xyz(d))
    world(idx,Matrix.Translation(p)@U.to_matrix().to_4x4()@Matrix.Translation(-p)@base)
  pose(92+j,(0,1,0),.319 if side else -.307)
 place(88,True);place(52,False)
def modelpose():
 hip=pivot((0,12.83,0),fromPixel(431,635,0),rot(.024,.463,.133))
 world(17,hip)
 world(19,pivot((0,13.68,0),fromPixel(459,592,0),rot(.026,.515,.151)))
 world(20,pivot((0,14.91,0),fromPixel(464,517,0),rot(.021,.503,.032)))
 world(21,pivot((0,16.41,0),fromPixel(442,421,0),rot(.026,.461,-.147)))
 world(22,pivot((0,19.1,0),fromPixel(423,274,0),rot(.038,.226,.093)))
 world(23,pivot((0,20.46,-1.15),fromPixel(395,168,-1.152),rot(-.108,-.117,.218)))
 segment(42,47,299,526,-1.274,.07)
 segment(47,52,207,745,-1.753,-.071,1.471)
 segment(52,66,190,837,-2.063,-.102,.87)
 segment(78,83,614,354,-1.62,-.209)
 segment(83,88,516,237,-.532,.191,.994)
 segment(88,102,482,164,-1.023,-1.93,.881)
 for i in [96,100,104,108]:pose(i,(0,1,0),-.68)
 handpose()
 segment(207,208,433,1049,-1.43,.19,1.206)
 segment(211,212,408,1049,1.17,-.058,1.18)
 segment(208,209,468,1380,-1.186)
 segment(212,213,301,1376,2.28)
 world(237,pivot((0,13.09,.86),fromPixel(412,602,.875),rot(-.025,-.006,-.134)))
 morph('まばたき',.018);morph('あ',.139)
 bpy.context.view_layer.update()
 for i in [17,21,23,42,47,52,66,78,83,88,98,102,207,208,211,212]:print('ALIGN',i,endpoint(i))
def lighting():
 bg.inputs[0].default_value=(.38,.42,.72,1);bg.inputs[1].default_value=.34
 key.data.energy=15.5;key.data.color=(1,.825,.848);key.data.size=1.85;key.location=xyz((-11,27,-13));aim(key,(0,17,0))
 rim.data.energy=68;rim.data.color=(1,.655,.401);rim.data.size=.69;rim.location=xyz((10,19.84,9));aim(rim,(0,16,0))
 fill.data.energy=7.2;fill.data.color=(.651,.731,1)
 light('Water bounce',(-9,12.4,9),28,.78,(.425,.525,1.))
 light('Crown',(0,26,6),41,1.38,(1,.833,.738))
 light('Pearl edge',(-8,19.8,5.43),10,.481,(1,.612,.405),(0,15,0))
 light('Eyesoft',(1,20.5,-8.15),0.425,.68,(1,.841,.755),(0,20,0))
 sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.look='None'
def plate():
 nt=sc.world.node_tree;new=nt.nodes.new;connect=nt.links.new
 t=new('ShaderNodeTexCoord');i=new('ShaderNodeTexImage');i.image=bpy.data.images.load(str(root/'lagoon.png'));i.interpolation='Linear'
 connect(t.outputs['Window'],i.inputs['Vector']);b=new('ShaderNodeBackground');sat=new('ShaderNodeHueSaturation');sat.inputs['Saturation'].default_value=.832;sat.location=(-476,-540);connect(i.outputs[0],sat.inputs['Color']);connect(sat.outputs[0],b.inputs[0]);b.inputs[1].default_value=.916
 m=new('ShaderNodeMixShader');l=new('ShaderNodeLightPath');connect(l.outputs[0],m.inputs[0]);connect(bg.outputs[0],m.inputs[1]);connect(b.outputs[0],m.inputs[2]);connect(m.outputs[0],nt.nodes.get('World Output').inputs[0])
 for j,p in [(t,(-950,-320)),(i,(-705,-315)),(b,(-312,-262)),(m,(0,0)),(l,(-361,433)),(nt.nodes.get('World Output'),(319,130))]:j.location=p
 sc.render.film_transparent=False
def frame(w):
 camera(0,1152/63,(0,(1458-576)/63,0),w,int(1.5*w))
