"""Alternate portrait lighting for the final rig. Neutral skin and expression
comparison frames remain in the fixed studio setup."""
from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
from mathutils import Quaternion
sc.render.resolution_x=1152;sc.render.resolution_y=1344
sc.cycles.samples=39;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
sc.render.film_transparent=False;sc.render.image_settings.file_format='PNG'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.51,.50,.81,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.30
center=Vector((0,-.031,1.621))
def set_light(name,power,color,position,size):
 o=sc.objects.get(name)
 if o is None:
  d=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,d);sc.collection.objects.link(o)
 o.location=center+Vector(position)
 o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
 o.data.energy=power;o.data.color=color;o.data.size=size;o.data.shape='DISK'
set_light('Pearl',16.8,(1,.841,.767),(-.59,-1.27,.62),1.18)
set_light('Bounce',4.3,(.54,.62,1),(.88,-.63,.25),.74)
set_light('Sun',49,(1,.498,.276),(.39,.57,.34),.27)
set_light('Silver edge',17,(.54,.67,1),(-.61,.47,.38),.33)
set_light('Chin bounce',2.6,(1,.63,.56),(.02,-.68,-.53),1.08)
# Camera-bound emissive backdrop, invisible to secondary rays.
m=bpy.data.meshes.new('Dusk')
m.from_pydata([(-.35,-.36,0),(.35,-.36,0),(.35,.36,0),(-.35,.36,0)],[],[(0,1,2,3)])
o=bpy.data.objects.new('Twilight',m);sc.collection.objects.link(o);o.parent=cam;o.location=(0,0,-6.63)
for k in ['visible_shadow','visible_glossy','visible_diffuse','visible_transmission']:setattr(o,k,False)
mat=bpy.data.materials.new('Sky');mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();o.data.materials.append(mat)
def node(k,*inputs):
 n=nt.nodes.new('ShaderNode'+k)
 for i,x in enumerate(inputs):
  if isinstance(x,bpy.types.NodeSocket):nt.links.new(x,n.inputs[i])
  elif x is not None:n.inputs[i].default_value=x
 return n
def calc(op,*args):
 n=node('Math',*args);n.operation=op;return n.outputs[0]
uv=node('TexCoord').outputs['Generated']
X,Y,Z=node('SeparateXYZ',uv).outputs
fac=calc('ADD',calc('MULTIPLY',X,.85),calc('MULTIPLY',Y,.48))
sky=node('ValToRGB',fac)
ramp=sky.color_ramp;ramp.interpolation='B_SPLINE'
ramp.elements[0].position=.38;ramp.elements[0].color=(.023,.045,.135,1)
ramp.elements[1].position=.99;ramp.elements[1].color=(1.6,.713,.36,1)
for pos,col in [(.58,(.06,.068,.177,1)),(.76,(.256,.149,.219,1)),(.871,(.549,.239,.16,1))]:
 e=ramp.elements.new(pos);e.color=col
star=node('TexVoronoi',uv);star.inputs['Scale'].default_value=14.2
value=node('SeparateColor',star.outputs['Color']).outputs[0]
dot=calc('MULTIPLY',calc('LESS_THAN',value,.36),calc('POWER',calc('MAXIMUM',0,calc('SUBTRACT',1,calc('MULTIPLY',star.outputs['Distance'],6.3))),2.96))
halo=node('MixRGB',dot,sky.outputs[0],(3.6,1.86,.775,1))
node('OutputMaterial',node('Emission',halo.outputs[0],.94).outputs[0])
for file,yaw,pitch,roll,blink,seal,smile,span in [('evening',9,-2,-8,0,.07,.13,3.44),('repose',20,6,5,1,1,0,3.44)]:
 key('まばたき',blink);key('口閉じ',seal);key('にこり',smile);bpy.context.view_layer.update()
 a=math.radians(yaw);b=math.radians(pitch)
 focus=Vector((0,-.070,1.610))
 cam.location=focus+6*Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
 cam.rotation_euler=((focus-cam.location).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(roll))).to_euler()
 cam.data.type='ORTHO';cam.data.ortho_scale=span*.08
 sc.render.filepath=str(rev/(file+'.png'));bpy.ops.render.render(write_still=True)
