"""Actual rig test, with the active blend shapes and no image manipulation."""
from pathlib import Path
exec((Path(__file__).parent/'orbit.py').read_text('utf8').split('for i in range(98):')[0])
out=root/'work/temp/performance';out.mkdir(parents=True,exist_ok=True)
s.render.resolution_x=816;s.render.resolution_y=824;s.cycles.samples=14
cam.data.ortho_scale=2.59*.08
focus=Vector((0,-.52*.08,20.19*.08))
animated=[o.data.shape_keys.key_blocks for o in s.objects if o.type=='MESH' and o.data.shape_keys]
def sstep(a,b,i):
 t=min(1.,max(0.,(i-a)/(b-a)));return t*t*(3.-2.*t)
def pulse(a,b,c,d,i):return sstep(a,b,i)-sstep(c,d,i)
for i in range(128):
 pose={'まばたき':pulse(8,21,31,43,i),'口閉じ':pulse(4,21,33,43,i),
       'にこり':.91*pulse(42,58,76,92,i),'笑い':pulse(51,64,70,81,i),
       'ウィンク':pulse(96,103,108,115,i),'あ':.34*pulse(75,81,84,90,i),
       'い':.21*pulse(84,91,93,100,i)}
 for blocks in animated:
  for name,v in pose.items():
   if name in blocks:blocks[name].value=v
 bpy.context.view_layer.update()
 angle=math.radians(-6+7*sstep(0,32,i)+35*sstep(31,66,i)-53*sstep(68,108,i)+17*sstep(108,127,i))
 cam.location=focus+6*Vector((math.sin(angle),-math.cos(angle),.018))
 cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(out/('f%03d.png'%i));bpy.ops.render.render(write_still=True)
