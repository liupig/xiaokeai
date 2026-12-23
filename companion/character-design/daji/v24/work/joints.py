def rot(b,Q,t=Vector()):
 R=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=R.inverted()@Q@R;b.location=R.inverted()@t
def pose(key,i=0):
 for b in bb:b.rotation_quaternion=Quaternion();b.location=Vector()
 if key in clips['clips']:
  for j,(x,y,z,w,tx,ty,tz) in clips['clips'][key]['frames'][i].items():
   if int(j)>=265:continue
   rot(bb[int(j)],Quaternion((w,x,-z,y)),Vector((tx,-tz,ty))*.08)
 else:
  for k,s in [(0,-1),(36,1)]:
   if key=='bend':
    rot(bb[47+k],Quaternion((.93,-.3*s,.23*s),math.radians(-i)))
    rot(bb[52+k],Quaternion((.75,.60*s,-.13*s),math.radians(i)))
    for d in [59,63,67,71]:
     for a in range(3):rot(bb[k+d+a],Quaternion((-.636,-s*.758,.09*s),math.radians(i*(1 if a==1 else .65))))
   if key=='feet':rot(bb[209 if s<0 else 213],Quaternion((1,0,0),math.radians(i)))
 bpy.context.view_layer.update()
