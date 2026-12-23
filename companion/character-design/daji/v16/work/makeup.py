"""Bake the new lip design in face rest coordinates, so the gloss and
vermilion travel with lashes, the lip seal and all five PMX vowels."""
from pathlib import Path
exec((Path(__file__).resolve().parent/'bake_base.py').read_text('utf8'))
def mul(*args):
 a=args[0]
 for v in args[1:]:a=math('MULTIPLY',a,v)
 return a
def add(*args):
 a=args[0]
 for v in args[1:]:a=math('ADD',a,v)
 return a
def sub(x,y):return math('SUBTRACT',x,y)
def bell(x,c,w):
 d=mul(sub(x,c),1/w)
 return math('EXPONENT',mul(-1,d,d))
def smooth(l,h,x):
 a=node('MapRange');a.data_type='FLOAT';a.interpolation_type='SMOOTHERSTEP'
 nt.links.new(x,a.inputs[0]);a.inputs[1].default_value=l;a.inputs[2].default_value=h
 return a.outputs[0]
def linear(c):return (*[((t/255.+.055)/1.055)**2.4 for t in c],1.)
def mix(c,f):
 global color
 color=combine(f,color,linear(c))
p=node('NewGeometry').outputs['Position']
px,py,pz=node('SeparateXYZ',p).outputs[:3]
x=sub(mul(px,390),2.45);u=math('ABSOLUTE',x);y=add(8231.4,mul(-390,py),mul(.016,x))
depth=add(717,mul(390,pz))
front=smooth(396,314,depth)
base=combine(1,orig.outputs[0],field('gain'),'MULTIPLY')
# Cupid's bow, the rounded lower lip and the small commissure are independent curves.
s=smooth(16,102,u)
top=add(485.2,mul(5.45,bell(u,0,11.5)),mul(30.2,s),mul(-2.75,bell(u,96,11)))
low=add(566.4,mul(-.00519,u,u),mul(-5.3,s))
line=add(520.7,mul(-1.8,bell(u,22,17)),mul(1.31,bell(u,61,18)),mul(-9.3,smooth(71,105,u)))
v=sub(y,line)
dist=sub(y,top);bottom=sub(low,y)
mask=mul(front,smooth(121,96,u),smooth(460,485,y),smooth(603,575,y))
# The original gives the tissue outside the lip its skin color.
color=base
mix((252,193,188),mul(.65,smooth(4,-7,bottom),smooth(590,565,y),bell(u,0,98)))
mix((252,199,196),mul(.38,smooth(0,-10,dist),bell(u,0,106)))
upper=mul(smooth(-5,6,dist),smooth(6,-1.4,v),smooth(95,64,u))
lower=mul(smooth(-1,8,v),smooth(-14,12,bottom),smooth(97,64,u))
mix((210,107,104),mul(.78,upper))
mix((248,144,135),mul(.68,upper,bell(dist,6,9),bell(u,18,35)))
mix((157,53,49),mul(.66,upper,bell(v,-5,9.1)))
mix((175,65,67),mul(.34,bell(v,-9,10),bell(u,0,48)))
mix((236,106,108),mul(.84,lower))
mix((218,71,77),mul(.57,lower,bell(v,9,11)))
mix((247,132,131),mul(.47,lower,bell(v,25,10)))
mix((206,95,90),mul(.59,bell(bottom,3,8),bell(u,0,48)))
mix((143,63,53),mul(.48,bell(y,572,6.65),bell(u,0,35)))
mix((98,25,24),mul(.61,bell(v,0,2.18),smooth(98,75,u)))
mix((90,28,22),mul(.54,bell(u,96,4.3),bell(y,514.1,2.12)))
# Fine lines converge toward the opening of the lips. Uneven, specular
# flecks are placed on the outward turn, not across the entire lower lip.
fiber=add(mul(1.045,x),mul(.0056,x,v),mul(1.65,math('SINE',mul(.23,x))))
crease=math('POWER',math('ABSOLUTE',math('SINE',mul(.47,fiber))),6)
grain=mul(crease,bell(u,0,59),add(mul(.085,upper),mul(.18,lower)))
mix((161,60,55),grain)
glint=add(545.3,mul(-.0049,u,u),mul(.42,math('SINE',mul(.39,x))))
mix((255,197,187),mul(.44,bell(y,glint,3.85),bell(u,0,26)))
for at,w,h,i,off in [(-35,1.8,2.6,.42,-.5),(-24,1.1,2.6,.64,-.6),(-16,3.1,2.95,.83,.5),(-9,3.8,2.4,.96,.67),(-3,1.14,3,.73,.4),(6,1.6,2.31,.92,.85),(11,3.7,2.93,1,-.13),(17.4,2,2.7,.91,-.3),(25.2,1.46,1.6,.76,-1.68),(36,1.4,1.66,.63,0)]:
 mix((255,250,238),mul(i,bell(x,at,w),bell(y,add(glint,off),h)))
mix((255,244,226),mul(.9,bell(dist,-1.7,1.75),bell(u,0,18.25)))
mix((255,222,211),mul(.42,bell(dist,-2.2,4.6),bell(u,0,24)))
# Narrow the lateral fade and taper each corner to a fine point.
fade=mul(smooth(66,103,u),smooth(105,100,u))
mix((250,194,185),mul(.71,fade,smooth(1.61,7,math('ABSOLUTE',v))))
mix((246,199,191),mul(.39,smooth(87,101,u),bell(v,0,7)))
mix((104,30,22),mul(.6,bell(v,0,1.81),bell(u,93,9)))
color=combine(mask,base,color)
bake('Face',color,(4096,4096),(.98,.801,.795))
detail=node("TexImage",ref.outputs[0])
detail.image=bpy.data.images.load(str(root.parent/"v15/runtime/textures/yuexiao-daji-face-finish.png"))
detail.image.colorspace_settings.name="Non-Color"
finish=combine(1,detail.outputs[0],field('glow'),'ADD')
finish=combine(mul(mask,lower,.77),finish,(.615,.39,.69,1))
finish=combine(mul(mask,upper,.51),finish,(.49,.62,.365,1))
bake('yuexiao-daji-face-finish',finish,(1024,1024),(.43,.911,.055),True)
