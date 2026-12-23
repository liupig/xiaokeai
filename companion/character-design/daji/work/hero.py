def aimBone(i,target,child,twist=0):
 bpy.context.view_layer.update();pb=rig.pose.bones[bones[i][0]];end=rig.pose.bones[bones[child][0]]
 m=pb.matrix.copy();d=xyz(target)-m.translation
 delta=(end.matrix.translation-m.translation).rotation_difference(d)
 q=Quaternion(d.normalized(),twist)@delta@m.to_quaternion();loc=m.translation
 m=q.to_matrix().to_4x4();m.translation=loc;pb.matrix=m
 bpy.context.view_layer.update()
def modelpose():
 # upper arm and forearm solve for fingertips to brush temple
 aimBone(78,(4.337,17.709,-1.298),83,.04)
 aimBone(83,(2.512,19.81,-1.429),88,.03)
 aimBone(88,(1.386,20.58,-1.068),102,-.59)
 for i in [96,100,104,108]:pose(i,(0,1,0),.244)
 aimBone(42,(-2.437,15.246,.167),47)
 aimBone(47,(-2.754,12.29,-.583),52)
 pose(23,(0,1,0),.117);pose(22,(0,0,1),-.098)
 pose(211,(0,1,0),.098);pose(207,(0,1,0),.063)
 bpy.context.view_layer.update()
def inspect_hero():
 for o in objects.values():
  if o.name not in ['Torso','Up_Skin']:continue
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=np.array([v.co for v in ev.data.vertices])/.08;f=np.array([v.vertices for v in ev.data.polygons]);d=np.linalg.norm(p[f[:,0]]-p[f[:,1]],axis=1)
  orig=np.array([v.co for v in o.data.vertices])/.08;ix=f[d>.41].ravel()
  if len(ix):print('BAD',o.name,d.max(),orig[ix].min(0),orig[ix].max(0),orig[f[d.argmax()]],p[f[d.argmax()]])
def sunset():
 bg.inputs[0].default_value=(.272,.347,.722,1);bg.inputs[1].default_value=.25
 key.data.energy=22;key.data.color=(1,.74,.678);key.data.size=1.46
 key.location=xyz((-13,22,-16));aim(key,(0,16,0))
 fill.data.energy=6;fill.data.color=(.52,.64,1)
 rim.data.energy=129;rim.data.color=(1,.51,.232);rim.data.size=.67;rim.location=xyz((9,21,8));aim(rim,(0,15,0))
 light('Seafoam',(-9,13,6),34,1.2,(.312,.561,1.))
 sc.view_settings.look='AgX - High Contrast'
def portrait():
 modelpose();inspect_hero();sunset();camera(13,16.109,(-.568,15.383,0),870,1230,.134)
 render('sunset-test')
