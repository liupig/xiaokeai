"""Bake a 3D cosmetic material on the actual mesh for both PMX and Cycles."""
from pathlib import Path
import bpy,pickle,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
prev=root.parent/'v10'
parts=pickle.load(open(root/'work/look.dat','rb'))[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.use_denoising=False
sc.render.bake.margin=5;sc.render.bake.use_clear=False;sc.render.bake.margin_type='EXTEND'
def node(kind,*inputs):
 n=nt.nodes.new('ShaderNode'+kind)
 for i,v in enumerate(inputs):link(v,n.inputs[i])
 return n
def link(v,to):
 if isinstance(v,bpy.types.NodeSocket):nt.links.new(v,to)
 else:to.default_value=v
def math(op,a,b=0):
 n=node('Math',a,b);n.operation=op;return n.outputs[0]
def mul(a,b):return math('MULTIPLY',a,b)
def plus(a,b):return math('ADD',a,b)
def sub(a,b):return math('SUBTRACT',a,b)
def absval(a):return math('ABSOLUTE',a)
def sq(a):return mul(a,a)
def bell(u,mid,r):return math('EXPONENT',mul(-1,sq(mul(sub(u,mid),1/r))))
def spot(x,y,a,b,c,d):return mul(bell(x,a,c),bell(y,b,d))
def tint(col,w,t,mode='MIX'):
 global color
 n=node('MixRGB',mul(w,t),color,(*[(q/255.)**2.2 for q in col],1))
 n.blend_type=mode;color=n.outputs[0]
def setup(nm,k):
 global nt,mesh,obj,source,color,bake,target,tex
 bpy.ops.object.select_all(action='DESELECT')
 _,_,p,f,_,uv,_,_=next(r for r in parts if r[0]==nm)
 coords=np.c_[p[:,0]*130,344.+(20.46-p[:,1])*130,-p[:,2]*130]
 if k in ('Iris','Crest'):
  coords=np.array([[-1.325,1,1],[1.325,1,1],[1.325,-1,1],[-1.325,-1,1]])
  f=np.array([[0,1,2],[2,3,0]]);uv=np.array([[0,1],[1,1],[1,0],[0,0]],dtype=float)
 mesh=bpy.data.meshes.new(nm);mesh.from_pydata(coords.tolist(),[],f.tolist());mesh.update()
 obj=bpy.data.objects.new(nm,mesh);sc.collection.objects.link(obj)
 obj.select_set(True);bpy.context.view_layer.objects.active=obj
 layer=mesh.uv_layers.new();us=uv[f].copy();us[:,:,1]=1-us[:,:,1]
 layer.data.foreach_set('uv',np.ascontiguousarray(us,'f').ravel())
 mat=bpy.data.materials.new(k+' • beauty');mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();mesh.materials.append(mat)
 source=bpy.data.images.load(str(prev/'runtime/textures'/(k+'.png')),check_existing=False) if k!='Crest' else bpy.data.images.new('Sea',512,192)
 tex=node('TexImage');tex.image=source;color=tex.outputs[0]
 target=source.copy();target.name=k+' • baked';target.filepath_raw=str(root/'runtime/textures'/(k+'.png'))
 bake=node('TexImage');bake.image=target
 return node('SeparateXYZ',node('NewGeometry').outputs['Position']).outputs[:3]
def finish():
 out=node('OutputMaterial',node('Emission',color).outputs[0])
 nt.nodes.active=bake;bake.select=True
 bpy.ops.object.bake(type='EMIT',use_clear=False,margin=4)
 target.file_format='PNG';target.save()
 print('material rendered:',target.filepath_raw)
x,y,z=setup('Face_','Face');a=absval(x)
def warm(col,w,u,v,rx,ry):tint(col,w,spot(a,y,u,v,rx,ry))
def glow(col,w,u,v,rx,ry):tint(col,w,spot(x,y,u,v,rx,ry),'ADD')
# Warm cheek planes, cool socket, progressively deeper occlusion rolling
# under the cheeks and chin. Base skin is shared with the rest of the body.
warm((255,198,191),.20,46,392,65,42)
warm((245,122,117),.226,65,375,30,16)
warm((192,82,71),.156,87,393,19,32)
warm((172,103,104),.135,72,442,26,31)
warm((182,95,97),.123,57,466,27,21)
warm((252,169,161),.09,5,470,30,19)
warm((154,83,87),.34,0,501,64,9.6)
warm((114,66,57),.19,0,494,62,6.2)
glow((255,224,217),.126,0,478,16,12.4)
glow((255,238,235),.048,-2,472,10,6)
# Coral and umber in the crease. Pin lights at the lash line follow the
# eyelids because this material is baked in UV space on the neutral mesh.
warm((124,52,45),.29,66,327,28,5.8)
warm((136,55,44),.14,79,341,13,17)
warm((176,70,55),.155,62,356,24,6)
warm((239,142,121),.091,52,361,17,3.5)
warm((255,217,176),.12,55,328,19,2.1)
for j in range(13):
 u=43+2.57*j;v=329.9+.5*np.sin(j*1.4)+(u-64)**2*.007
 for side in (-1,1):glow((255,216,128),.45+.35*np.cos(j*1.7)**2,u*side,v+(2.3 if side<0 else 0),.38+.36*np.sin(j)**2,.40)
# Nasal cartilage, alar furrow, warm underside, satin reflection at tip.
warm((224,122,106),.112,11,399,10,7.2)
warm((149,64,51),.188,0,405,11,4.7)
warm((194,101,93),.145,16,399,2.8,6.6)
warm((255,179,167),.13,1,388,8.7,7.1)
glow((255,232,222),.17,-.65,374.2,2.1,10)
glow((255,242,225),.32,-.69,378.5,1,6.0)
glow((255,236,229),.22,-.71,386.6,3.4,3.4)
glow((255,254,246),.95,-.48,388.8,2.62,2.29)
glow((255,252,234),.63,-.26,389.25,.86,3.16)
for side in (-1,1):glow((255,225,212),.15,side*12,396,2.9,1.37)
glow((255,216,214),.14,1,416,2.5,6.5)
glow((255,225,211),.42,1,422.3,4,.57)
# Vermilion gradient and a broken crescent along the lower lip.
warm((148,30,42),.22,11,431.3,16,4.2)
warm((228,69,80),.21,6,445.0,19.4,5.2)
warm((160,63,56),.103,27,435,5.5,3.6)
warm((154,73,52),.16,1,455.9,13,2.4)
for i in range(-10,11):
 u=i*1.12;v=445.4-.012*u*u+.36*np.cos(1.84*i)
 glow((255,214,205),.034+.15*(.5+.5*np.sin(5.372*i)),u+.9,v,.32,.74+.82*np.cos(4.78*i)**2)
for u,v,h in [(-3,445,.52),(-1,445.2,.65),(4.1,445,.62),(7,444.4,.37),(9.5,444,.22)]:
 glow((255,244,241),h,u+1,v,.88,.43)
finish()
x,y,z=setup('Eye_','Iris')
r=math('SQRT',plus(sq(x),sq(y)));ang=math('ARCTAN2',y,x)
fib=plus(.48,mul(.23,math('SINE',plus(mul(98,ang),mul(13,r)))))
fib=plus(fib,mul(.24,math('SINE',plus(mul(147,ang),mul(19,r)))))
tint((89,38,14),.62,mul(bell(r,.69,.28),fib))
tint((255,226,112),.32,mul(mul(bell(r,.46,.24),bell(y,.37,.25)),sub(1,fib)),'ADD')
tint((71,27,25),.44,bell(r,.91,.115))
glow((255,250,224),.72,.13,-.20,.083,.060)
glow((255,227,155),.59,-.30,.30,.045,.058)
glow((255,206,105),.47,.39,.23,.10,.022)
finish()
x,y,z=setup('02 Face·Tide 0','Crest')
tint((1,139,220),1,1)
tint((0,195,254),.82,bell(y,-.24,.86))
tint((37,104,200),.41,bell(y,.84,.32))
tint((143,244,255),.19,bell(y,-.67,.12),'ADD')
tint((210,255,255),.22,spot(x,y,-.59,.015,.26,.15),'ADD')
finish()
