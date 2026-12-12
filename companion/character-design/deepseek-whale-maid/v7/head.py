"""Refit the head on the linked donor. All tresses are closed, bone-bound meshes."""
from pathlib import Path
import bpy,sys,math,numpy as np
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'v6'))
from foundation import body,rig,scene,show,coordinates,socket_group
study=bpy.data.objects['试衣底模 · 小可爱']
group=bpy.data.collections.new('靛蓝分缝长发');scene.collection.children.link(group)
parent_inverse=(rig.matrix_world@rig.pose.bones['頭'].matrix@Matrix.Translation((0,rig.data.bones['頭'].length,0))).inverted()
pi=math.pi

def material(name,rgb,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough
    return m,b

def assign(idx,m):
    for obj in (study,body):obj.material_slots[idx].link='OBJECT';obj.material_slots[idx].material=m

skin,b=material('面部 · 暖瓷肌',(.70,.49,.48),.56)
n=skin.node_tree.nodes;link=skin.node_tree.links.new
tx=n.new('ShaderNodeTexImage');tx.image=body.data.materials[0].node_tree.nodes['mmd_base_tex'].image
mix=n.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.55;mix.inputs[2].default_value=(.73,.465,.417,1)
link(tx.outputs['Color'],mix.inputs[1]);link(mix.outputs[0],b.inputs['Base Color'])
b.inputs['Subsurface Weight'].default_value=.075;b.inputs['Subsurface Scale'].default_value=.0024;b.inputs['Specular IOR Level'].default_value=.23
def oval(nodes,wire,center,radii):
    attr=nodes.new('ShaderNodeAttribute');attr.attribute_name='makeup_rest'
    sub=nodes.new('ShaderNodeVectorMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=center;wire(attr.outputs['Vector'],sub.inputs[0])
    scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=tuple(1/max(.0001,k) for k in radii);wire(sub.outputs[0],scale.inputs[0])
    length=nodes.new('ShaderNodeVectorMath');length.operation='LENGTH';wire(scale.outputs[0],length.inputs[0])
    fall=nodes.new('ShaderNodeMapRange');fall.clamp=True;fall.interpolation_type='SMOOTHERSTEP';fall.inputs[3].default_value=1;fall.inputs[4].default_value=0;wire(length.outputs['Value'],fall.inputs[0])
    return fall.outputs[0]
base=mix.outputs[0]
for center,radii,tint in [((-.037,-.024,1.635),(.028,.065,.020),(.77,.392,.393)),((.037,-.024,1.635),(.028,.065,.020),(.77,.392,.393)),
                          ((0,-.040,1.634),(.013,.026,.010),(.74,.365,.342)),((0,-.034,1.6115),(.019,.060,.0068),(.64,.20,.214))]:
    gain=n.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=.68 if radii[2]<.009 else .30 if radii[0]<.015 else .38
    link(oval(n,link,center,radii),gain.inputs[0]);op=n.new('ShaderNodeMixRGB');link(gain.outputs[0],op.inputs[0]);link(base,op.inputs[1]);op.inputs[2].default_value=(*tint,1);base=op.outputs[0]
v,u=np.mgrid[0:144,0:320];xx=(u/319-.5)*.050;zz=1.604+v/143*.020
arc=np.clip(1-(xx/.0167)**2,0,1)**.63
seam=1.6142+.0008*(abs(xx)/.017)**1.8
upper=seam+.0015*arc+.00065*np.exp(-((abs(xx)-.0054)/.0039)**2)
lower=seam-.0019*arc
lip=np.maximum(.72*np.exp(-((zz-upper)/.00135)**2),.80*np.exp(-((zz-lower)/.00155)**2))*arc
color=np.zeros((144,320,4),'f');h=np.exp(-((zz-lower)/.00077)**2-(xx/.009)**4)
color[:,:,:3]=np.array([.57,.174,.187])+h[:,:,None]*np.array([.22,.104,.087]);color[:,:,3]=lip
im=bpy.data.images.new('唇色 · 唇峰与下唇',320,144,alpha=True,float_buffer=True);im.pixels.foreach_set(color.ravel());im.pack()
attr=n.new('ShaderNodeAttribute');attr.attribute_name='makeup_rest'
sep=n.new('ShaderNodeSeparateXYZ');link(attr.outputs['Vector'],sep.inputs[0]);uv=n.new('ShaderNodeCombineXYZ')
for channel,input_index,scale,bias in [(0,0,20,.5),(2,1,50,-80.2)]:
    mathnode=n.new('ShaderNodeMath');mathnode.operation='MULTIPLY_ADD';mathnode.inputs[1].default_value=scale;mathnode.inputs[2].default_value=bias
    link(sep.outputs[channel],mathnode.inputs[0]);link(mathnode.outputs[0],uv.inputs[input_index])
tx=n.new('ShaderNodeTexImage');tx.extension='CLIP';tx.image=im;link(uv.outputs[0],tx.inputs['Vector'])
lipmix=n.new('ShaderNodeMixRGB');link(tx.outputs['Alpha'],lipmix.inputs[0]);link(base,lipmix.inputs[1]);link(tx.outputs['Color'],lipmix.inputs[2])
link(lipmix.outputs[0],b.inputs['Base Color']);assign(0,skin)

white,b=material('眼白 · 柔珠',(.77,.72,.75),.46);b.inputs['Specular IOR Level'].default_value=.12
b.inputs['Emission Color'].default_value=(.72,.67,.69,1);b.inputs['Emission Strength'].default_value=.58
assign(5,white)
iris,b=material('眼瞳 · 蓝灰放射纹',(.10,.18,.32),.43);n=iris.node_tree.nodes;link=iris.node_tree.links.new
tx=n.new('ShaderNodeTexImage');tx.image=body.data.materials[10].node_tree.nodes['mmd_base_tex'].image
ramp=n.new('ShaderNodeValToRGB');cr=ramp.color_ramp
colors=[(0,(.014,.016,.040)),(.045,(.028,.034,.075)),(.12,(.050,.075,.156)),(.26,(.081,.155,.289)),(.46,(.153,.305,.482)),(1,(.38,.61,.79))]
for i,(v,c) in enumerate(colors):
    el=cr.elements[0] if i==0 else cr.elements[-1] if v==1 else cr.elements.new(v);el.color=(*c,1)
link(tx.outputs['Color'],ramp.inputs[0]);link(ramp.outputs[0],b.inputs['Base Color']);b.inputs['Specular IOR Level'].default_value=.21
b.inputs['Emission Strength'].default_value=.17;link(ramp.outputs[0],b.inputs['Emission Color'])
assign(10,iris);assign(11,white)
glint,b=material('眼神光 · 角膜',(.90,.93,1),.22)
t=glint.node_tree.nodes.new('ShaderNodeTexImage');t.image=body.data.materials[12].node_tree.nodes['mmd_base_tex'].image
glint.node_tree.links.new(t.outputs['Alpha'],b.inputs['Alpha']);assign(12,glint)
for idx,col in [(3,(.065,.040,.064)),(4,(.040,.022,.038)),(8,(.35,.091,.103))]:
    m,b=material('眉睫唇线 '+str(idx),col,.66);t=m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image=body.data.materials[idx].node_tree.nodes['mmd_base_tex'].image;m.node_tree.links.new(t.outputs['Alpha'],b.inputs['Alpha']);assign(idx,m)
assign(2,material('口腔 · 玫瑰阴影',(.16,.025,.037),.69)[0])
assign(7,material('唇内 · 柔红',(.52,.14,.15),.55)[0])
assign(9,material('齿色 · 柔白',(.83,.71,.64),.46)[0])

keys=body.data.shape_keys.key_blocks;p=coordinates(body.data)
smile=np.zeros_like(p);sample=np.empty_like(p)
for name,w in [('あ',.48),('あ２',.08),('い',.05),('ワ',.09),('口角上げ左',.20),('口角上げ右',.16),('びっくり',.39),('たれ目',.12),('にこり',.065)]:
    keys[name].data.foreach_get('co',sample.ravel());smile+=(sample-p)*w
mask=np.zeros(len(p),bool)
for f in body.data.polygons:
    if f.material_index<13:mask[list(f.vertices)]=True
x,y,z=p.T
cheek=np.exp(-((z-1.618)/.033)**2)
jaw=np.exp(-((z-1.587)/.024)**2)
smile[:,0]-=mask*x*(.053*cheek+.06*jaw)
smile[:,2]-=.0045*mask*jaw*np.exp(-(x/.043)**2)
nose=np.exp(-(x/.014)**2-((z-1.631)/.017)**2)
mouth=np.exp(-(x/.023)**2-((z-1.612)/.012)**2)
smile[:,1]-=mask*(.0027*nose+.0022*mouth)
helper=bpy.data.objects['原表情采样'];helper.data.vertices.foreach_set('co',smile.ravel());helper.data.update()
# Eyelid crease, lash line and lower lashes have different optical weights.
# The original eyelash material contains all three as disconnected UV islands.
faces=[f.vertices[:] for f in body.data.polygons if f.material_index==4]
ids=np.unique([i for f in faces for i in f]);parents={i:i for i in ids}
def find(i):
    while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
    return i
seams={}
for i in ids:
    key=tuple(p[i].round(5));parents[find(i)]=find(seams.setdefault(key,i))
for f in faces:
    for i in f[1:]:parents[find(i)]=find(f[0])
islands={}
for i in ids:islands.setdefault(find(i),[]).append(i)
paint=np.zeros(len(p),'f')
for ix in islands.values():
    zmin,zmax=p[ix,2].min(),p[ix,2].max()
    if zmax>1.6704 and zmin>1.661:paint[ix]=.82
    elif zmax<1.656:paint[ix]=.23
attr=helper.data.attributes.new('褶线柔化','FLOAT','POINT');attr.data.foreach_set('value',paint)
g=body.modifiers['原脸随动妆面'].node_group;n=g.nodes;wire=g.links.new
out=next(k for k in n if k.type=='GROUP_OUTPUT' and k.is_active_output);prior=out.inputs[0].links[0].from_socket
info=n.new('GeometryNodeObjectInfo');info.inputs['Object'].default_value=helper
read=n.new('GeometryNodeInputNamedAttribute');read.data_type='FLOAT';read.inputs['Name'].default_value='褶线柔化'
samp=n.new('GeometryNodeSampleIndex');samp.data_type='FLOAT';samp.domain='POINT'
wire(info.outputs['Geometry'],samp.inputs['Geometry']);wire(read.outputs['Attribute'],samp.inputs['Value']);wire(n.new('GeometryNodeInputIndex').outputs[0],samp.inputs['Index'])
store=n.new('GeometryNodeStoreNamedAttribute');store.domain='POINT';store.data_type='FLOAT';store.inputs['Name'].default_value='lid_crease'
wire(prior,store.inputs['Geometry']);wire(samp.outputs[0],store.inputs['Value']);wire(store.outputs[0],out.inputs[0])
m=body.material_slots[4].material;n=m.node_tree.nodes;wire=m.node_tree.links.new
v=n.new('ShaderNodeAttribute');v.attribute_name='lid_crease'
mix=n.new('ShaderNodeMixRGB');wire(v.outputs['Fac'],mix.inputs[0]);mix.inputs[1].default_value=(.048,.022,.037,1);mix.inputs[2].default_value=(.40,.215,.228,1)
wire(mix.outputs[0],n['Principled BSDF'].inputs['Base Color'])

# Hide both obsolete hair constructions, including the strands embedded in
# the donor wardrobe. The linked face, scalp, skeleton and expression keys
# remain on the same objects used by the fitting and dressed scenes.
clip=study.modifiers['试衣盘发'].node_group
body.modifiers.new('收起原发 · 新分缝造型','NODES').node_group=clip
obsolete=('层次刘海','试衣盘','头箍下的弧形发顶','侧后垂卷','逐束海浪','深海波浪','颊侧垂落','鬓角细束')
for o in scene.objects:
    if o.name.startswith(obsolete):
        o['试衣可见']=False;o['着装可见']=False;o.hide_render=True;o.hide_set(True)

def hairpaint(name,shadow,light):
    m,b=material(name,shadow,.49)
    b.inputs['Anisotropic'].default_value=.42;b.inputs['Specular IOR Level'].default_value=.26
    n=m.node_tree.nodes;link=m.node_tree.links.new
    uv=n.new('ShaderNodeTexCoord');stretch=n.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(82,2.4,1)
    link(uv.outputs['UV'],stretch.inputs[0]);noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=2.7
    link(stretch.outputs[0],noise.inputs['Vector']);r=n.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position=.17;r.color_ramp.elements[0].color=(*shadow,1)
    r.color_ramp.elements[1].position=.85;r.color_ramp.elements[1].color=(*light,1)
    link(noise.outputs[0],r.inputs[0])
    pigment=n.new('ShaderNodeVertexColor');pigment.layer_name='Indigo'
    mult=n.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=.28
    link(pigment.outputs['Color'],mult.inputs[1]);link(noise.outputs[0],mult.inputs[2]);link(mult.outputs[0],b.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.00017
    link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],b.inputs['Normal'])
    return m
indigo=hairpaint('靛蓝 · 主发色',(.024,.029,.098),(.089,.119,.309))
silk=hairpaint('鸢蓝 · 受光发丝',(.039,.046,.135),(.124,.169,.408))
deep=hairpaint('藏蓝 · 内层',(.016,.019,.060),(.062,.074,.191))
scalp,_=material('发根 · 藏青底色',(.032,.038,.15),.56)
assign(103,scalp)
swatch=np.load(root.parent/'work/tmp/v7-indigo.npy')
def dye(q,name):
    x,y,z=np.moveaxis(q,-1,0);px=np.clip((x+.004)/.00194+461-396,0,swatch.shape[1]-1.01);py=np.clip(162-(z-1.552)/.00213-40,0,swatch.shape[0]-1.01)
    i=px.astype(int);j=py.astype(int);u=(px-i)[:,:,None];v=(py-j)[:,:,None]
    rgb=(1-v)*((1-u)*swatch[j,i]+u*swatch[j,i+1])+v*((1-u)*swatch[j+1,i]+u*swatch[j+1,i+1])
    t=np.linspace(0,1,q.shape[0])[:,None];phase=1.35*np.sin(13*x)+9*y
    tone=.15+.57*np.exp(-((z-1.728+.005*np.cos(phase))/.031)**2)+.28*np.exp(-((z-1.51-.027*np.sin(phase))/.044)**2)+.29*np.exp(-((z-1.29-.026*np.sin(phase))/.039)**2)
    lower=np.array([.205,.236,.515])+tone[:,:,None]*np.array([.225,.236,.32])
    front=np.clip((.046-y)/.062,0,1)*np.clip((z-1.565)/.056,0,1)
    if name.startswith('分缝刘海'):front=np.ones_like(x)
    front*=.56
    rgb=lower*(1-front[:,:,None])+rgb*front[:,:,None]
    seed=(sum(name.encode('utf8'))%97)/97
    across=np.cos(np.linspace(0,2*pi,q.shape[1],endpoint=False))[None,:]
    if name.startswith(('分缝','鬓边','耳前','后发','分区','后中层','颊侧')):
        streak=np.zeros_like(x)
        for at,spread in [(-.54,.11),(.15,.23),(.64,.065)]:
            stripe=np.exp(-((across-at-.11*np.sin(t*5+seed*3))/spread)**2)
            streak+=stripe*(.35+.65*np.exp(-((t-.38-.08*seed)/.20)**2))
        rgb=rgb*(.85+.09*seed+.13*streak)[:,:,None]+streak[:,:,None]*np.array([.012,.021,.038])
    return np.clip(((rgb+.055)/1.055)**2.4*1.21,.003,.94)

def gridmesh(name,q,mat,cyclic=True):
    h,w=q.shape[:2];ids=np.arange(h*w).reshape(h,w)
    left=ids[:,:w if cyclic else w-1];right=np.roll(ids,-1,axis=1)[:,:left.shape[1]]
    f=np.stack([left[:-1],right[:-1],right[1:],left[1:]],-1)
    me=bpy.data.meshes.new(name);me.from_pydata(q.reshape(-1,3).tolist(),[],f.reshape(-1,4).tolist());me.update()
    ob=bpy.data.objects.new(name,me);group.objects.link(ob);me.materials.append(mat)
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    pigment=me.color_attributes.new(name='Indigo',type='FLOAT_COLOR',domain='POINT')
    color=np.ones((h,w,4),'f');color[:,:,:3]=dye(q,name)
    pigment.data.foreach_set('color',color.ravel())
    rows,cols=np.indices(f.shape[:2]);den=f.shape[1]
    uv=np.stack([np.stack([(cols+dx)/den,(rows+dy)/(h-1)],-1) for dx,dy in [(0,0),(1,0),(1,1),(0,1)]],axis=-2)
    me.uv_layers.new().data.foreach_set('uv',uv.astype('f').ravel())
    ob.parent=rig;ob.parent_type='BONE';ob.parent_bone='頭';ob.matrix_parent_inverse=parent_inverse
    ob['试衣可见']=True;ob['着装可见']=True
    return ob

def spline(rows,t):
    p=np.array(rows);f=t*(len(p)-1);ix=np.minimum(f.astype(int),len(p)-2);a=(f-ix)[:,None]
    lo=p[np.maximum(ix-1,0)];s=p[ix];e=p[ix+1];hi=p[np.minimum(ix+2,len(p)-1)]
    return .5*((2*s)+(-lo+e)*a+(2*lo-5*s+4*e-hi)*a*a+(-lo+3*s-3*e+hi)*a**3)

xc=-.004;cy=.032;zc=1.688;rx=.103;ry=.101;rz=.113
def dome_y(x,z):
    # The forehead bends gradually into the temples even below the equator.
    r=np.maximum(.018,1-((x-xc)/rx)**2-((z-zc)/rz)**2)
    return cy-ry*np.sqrt(r)
v=np.linspace(.002,1,90)[:,None];a=np.linspace(-pi,pi,216,endpoint=False)[None,:]
end=np.interp(abs(a),[0,.55,1.15,1.6,2.2,pi],[1.51,1.60,1.96,2.37,2.65,2.75])
theta=end*v;ridge=.00042*np.sin(theta)**1.6*np.cos(31*a+5.8*theta+.62*np.sin(7*a))
cap=np.stack([xc+(rx+ridge)*np.sin(theta)*np.sin(a),cy-(ry+ridge)*np.sin(theta)*np.cos(a),zc+(rz+ridge)*np.cos(theta)],-1)
gridmesh('发根 · 整体颅顶',cap,indigo)

def traced(name,rows,depth,mat):
    t=np.linspace(0,1,92);x,z,w=spline(rows,t).T
    x=(x-461)*.00194+xc;z=1.552+(162-z)*.00213
    w=np.maximum(.00013,w*.00194)
    dx=np.gradient(x);dz=np.gradient(z);norm=np.maximum(.000001,np.hypot(dx,dz))
    a=np.linspace(0,2*pi,36,endpoint=False)[None,:]
    across=w[:,None]*np.cos(a)
    xx=x[:,None]-dz[:,None]/norm[:,None]*across;zz=z[:,None]+dx[:,None]/norm[:,None]*across
    turn=np.clip((abs(xx-xc)-.035)/.045,0,1);turn=turn*turn*(3-2*turn)
    if name in ('分缝刘海 00','分缝刘海 01','分缝刘海 02','分缝刘海 03'):
        arc=np.exp(-((zz-1.632)/.026)**4)
        xx+=np.sign(xx-xc)*arc*np.maximum(.068-abs(xx-xc),0)
    yy=dome_y(xx,zz)-depth-.002*np.sin(pi*t[:,None])-.0037*np.sin(a)*np.minimum(1,w[:,None]/.009)
    yy+=.042*turn*np.exp(-((zz-1.634)/.043)**4)
    surface=np.stack([xx,yy,zz],-1);gridmesh(name,surface,mat)
    # Two much finer locks break the broad tips. They follow the convex
    # surface, then separate slightly where the parent lock tapers away.
    for j in range(2):
        pick=4+12*j;cent=surface[:,pick].copy()
        cent[:,1]-=.00054;cent[:,0]+=(j-.45)*.0035*t**3
        cent[:,2]-=(.0026+.0008*j)*t**4
        ang=np.linspace(0,2*pi,10,endpoint=False)[None,:]
        rr=(.00032+.00015*j)*np.sin(pi*t)**.60
        fine=cent[:,None,:]+rr[:,None,None]*np.stack([np.cos(ang),.77*np.sin(ang),np.zeros_like(ang)],-1)
        gridmesh(name+' · 丝梢 '+str(j),fine,silk)

# Trace the principal locks separately, including the two cheek-facing tips.
front=[
([(449,51,.18),(434,59,4),(418,82,6),(411,111,7),(417,134,6),(431,143,.15)],.0015,indigo),
([(472,51,.18),(487,62,5),(500,87,7),(502,112,7),(495,134,5.4),(482,142,.12)],.002,indigo),
([(452,51,.2),(437,62,5.8),(424,84,7),(420,108,6.8),(423,126,4.2),(433,136,.12)],.0038,silk),
([(465,51,.2),(481,60,5.5),(492,81,7),(497,105,7.8),(492,124,5),(484,135,.1)],.004,indigo),
([(453,53,.16),(443,65,5),(437,85,6.8),(432,104,6.8),(426,121,.16)],.005,indigo),
([(465,54,.18),(475,64,5),(482,82,7.7),(489,101,5),(495,117,.12)],.0057,silk),
([(455,52,.14),(450,67,4),(447,88,5.6),(447,106,4.4),(454,120,.13)],.0062,indigo),
([(458,52,.13),(463,65,5.3),(468,85,7),(467,102,5.5),(461,117,.13)],.0067,indigo),
([(455,54,.13),(453,71,4.7),(454,91,6.4),(457,108,4.4),(456,121,.09)],.008,silk),
]
for i,(path,d,m) in enumerate(front):
    if i>=4:traced('分缝刘海 %02d'%i,path,d,m)

# Swept crown sections start on the part and follow the skull all the way
# behind the ears. Their roots merge under the neighbouring forelock.
for s in (-1,1):
    for j in range(4):
        t=np.linspace(0,1,88);f=j/10
        th=.085+.13*f+t*(1.69+.62*f)
        phi=s*(.87+2.24*f-.48*(1-t)**2+.14*np.sin(pi*t*1.5+f)*np.sin(pi*t))
        a=np.linspace(0,2*pi,30,endpoint=False)[None,:]
        width=(.09+.115*np.sin(pi*t)**.62)*np.minimum(1,(1-t)/.19+.012)*np.minimum(1,t/.10+.10)
        ang=phi[:,None]+width[:,None]*np.cos(a)
        E=th[:,None]-.055*np.cos(a)*np.sin(pi*t[:,None])
        raised=(.0005+.0028*(np.sin(a)+1)*.5)*np.sin(pi*t[:,None])**.6
        q=np.stack([xc+(rx+raised)*np.sin(E)*np.sin(ang),cy-(ry+raised)*np.sin(E)*np.cos(ang),zc+(rz+raised)*np.cos(E)],-1)
        gridmesh('分区梳理 · 冠发 %d %d'%(s,j),q,indigo if j%3 else silk)

def lock(name,pts,side,mat,width,thickness=.36,phase=0,temple=False):
    t=np.linspace(0,1,96);q=spline(pts,t);q[:,0]*=side
    tg=np.gradient(q,axis=0);tg/=np.maximum(1e-8,np.linalg.norm(tg,axis=1)[:,None])
    look=np.tile(np.array([0.,-1.,.04]),(len(q),1))
    if temple:
        look=q-np.array([xc,cy,zc]);look[:,2]*=.42;look/=np.maximum(.001,np.linalg.norm(look,axis=1)[:,None])
    wide=np.cross(tg,look);wide/=np.maximum(.0001,np.linalg.norm(wide,axis=1)[:,None])
    depth=np.cross(wide,tg)
    twist=(phase+(.13 if temple else .49)*np.sin(t*5.8+phase)+(.07 if temple else .38)*t)[:,None]
    ww=wide*np.cos(twist)+depth*np.sin(twist);dd=depth*np.cos(twist)-wide*np.sin(twist)
    w=width*np.interp(t,[0,.12,.36,.64,.79,.92,1],[.018,.72,1,.91,.66,.27,.003])
    a=np.linspace(0,2*pi,28,endpoint=False)[None,:]
    surface=q[:,None,:]+w[:,None,None]*(ww[:,None,:]*np.cos(a)[:,:,None]+dd[:,None,:]*(thickness*np.sin(a))[:,:,None])
    if name.startswith(('后中层','后发','耳前')):
        center=np.array([xc,cy,zc]);unit=(surface-center)/[rx,ry,rz];length=np.linalg.norm(unit,axis=2)
        fade=np.clip((surface[:,:,2]-1.653)/.078,0,1);fade=fade*fade*(3-2*fade)
        surface=center+(surface-center)*(1-fade+fade*np.minimum(1,.992/np.maximum(.001,length)))[:,:,None]
    gridmesh(name,surface,mat)

for side in (-1,1):
    for j in range(3):
        f=j*.5
        pts=[(.013+.010*f,.019+.019*f,1.791),(.044+.009*f,-.015+.014*f,1.775),
             (.069+.010*f,-.033+.015*f,1.742),(.083+.008*f,-.037+.013*f,1.70),(.089+.008*f,-.021+.018*f,1.663),
             (.087+.010*f,-.004+.020*f,1.636),(.078+.013*f,-.006+.024*f,1.611),(.065+.014*f,-.010+.026*f,1.596-.007*f),
             (.054+.018*f,-.009+.025*f,1.594-.009*f)]
        lock('鬓边 · 掩耳层次 %d %d'%(side,j),pts,side,indigo if j!=1 else silk,.017+.005*f,.24,.11*j,True)
    for j in range(3):
        f=j/2
        pts=[(.065,.019+.015*f,1.753),(.094,.005+.017*f,1.697),(.092,.014+.017*f,1.641),(.077,-.001+.016*f,1.586),
             (.069+.024*f,-.008+.018*f,1.543),(.071+.032*f,-.033+.018*f,1.503+.013*f),(.054+.046*f,-.054+.019*f,1.451+.058*f)]
        lock('耳前 · 贴颊长束 %d %d'%(side,j),pts,side,(silk,indigo,deep)[j],.013+.003*f,.36,.32*j)

# A section follows the skull, nape and wave in a single sweep. Its width
# grows with the cranial radius, so no broad cut ends emerge from the scalp.
sections=[(1.8,.011,.012,.03),(1.792,.041,.040,.032),(1.776,.065,.065,.032),(1.75,.089,.088,.032),
          (1.72,.102,.102,.032),(1.686,.106,.105,.033),(1.65,.105,.102,.039),(1.61,.100,.101,.046),
          (1.567,.096,.102,.058),(1.518,.104,.105,.075),(1.46,.135,.112,.099),(1.406,.162,.111,.117),
          (1.35,.155,.104,.129),(1.293,.130,.091,.131),(1.238,.144,.082,.139),(1.18,.177,.082,.144),
          (1.124,.189,.070,.149),(1.076,.160,.064,.147),(1.05,.127,.055,.142)]
def fall(j,phi,fine=False):
    t=np.linspace(0,1,180);z,rx3,ry3,center=spline(sections,t).T
    lightness=(.5+.5*np.sin(j*2.69));lo=np.clip((1.60-z)/.24,0,1)
    heading=phi+.10*np.sin(2.7*t+j*.13)+lo*(.17*np.sin(13*t+phi*1.8)+.07*np.sin(21*t+.51*j))
    a=np.linspace(0,2*pi,30,endpoint=False)[None,:];w=.142 if not fine else .019+.014*lightness
    width=w*(1+.20*np.sin(t*6+.5*j))*np.clip((1-t)/(.223 if fine else .16)+.002,0,1)**.77
    aa=heading[:,None]+width[:,None]*np.cos(a)
    zz=z[:,None]+lo[:,None]*t[:,None]**3*.082*(lightness-.39)
    height=np.clip(t/.14,0,1)*np.clip((1-t)/.19,0,1)
    rib=height[:,None]*((.0019 if fine else .0036)*np.sin(a)+(.0014 if fine else .001)*np.cos(2*a))
    lift=.001 if fine else 0
    if fine:rib+=lo[:,None]*(.007+.006*np.sin(t[:,None]*19+.9*j))
    drift=lo*(.015*np.sin(t*15+j*.41)+.011*np.sin(t*22+.29*j))
    q=np.stack([xc+(rx3[:,None]+rib+lift+drift[:,None])*np.sin(aa),
                center[:,None]-(ry3[:,None]+rib+lift+drift[:,None]*.8)*np.cos(aa),
                np.broadcast_to(zz,aa.shape)+.005*lo[:,None]*np.cos(a)*np.cos(heading[:,None])],-1)
    gridmesh('后发 · '+('细卷 ' if fine else '通长发束 ')+str(j),q,silk if j%4==1 else indigo)
for j,phi in enumerate(np.linspace(1.23,2*pi-1.23,19)):
    fall(j,phi)
    if j%2==1:fall(j,phi+.085,True)

# A continuous underlayer closes the nape beneath the outer waves. Individual
# flyaway strands and cheek tips sit in front of those larger sections.
t=np.linspace(0,1,98)[:,None];a=np.linspace(0,2*pi,134,endpoint=False)[None,:]
levels=[0,.17,.34,.53,.70,.87,1]
def row(vals):return spline(np.array(vals)[:,None],t[:,0])
z=row([1.68,1.634,1.575,1.50,1.398,1.277,1.18]);yy=row([.045,.066,.084,.106,.129,.143,.157])
rx2=row([.036,.061,.075,.076,.096,.089,.050]);ry2=row([.024,.039,.049,.041,.042,.034,.02])
wave=.0038*np.sin(17*a+3.4*t)+.002*np.cos(29*a-5*t)
q=np.stack([xc+(rx2+wave)*np.sin(a),yy+(ry2+wave)*np.cos(a),np.broadcast_to(z,t.shape[:1]+a.shape[1:])+.018*t**4*np.cos(5*a)],-1)
gridmesh('发幕 · 后颈内层',q,deep)
for side in (-1,1):
    for j in range(2):
        v=j
        pts=[(.083,.025,1.682),(.093+.002*v,.022,1.651),(.091,.014,1.626),
             (.084+.003*v,.009,1.608),(.075+.004*v,.006,1.591),(.064+.006*v,.004,1.586-.004*v)]
        lock('颊侧细梢 %d %d'%(side,j),pts,side,silk if j else indigo,.0018+.0013*v,.29,.1*j,True)
    for j in range(7):
        v=j/6;phase=.82*j
        pts=[(.077,.056,1.715),(.095+.005*v,.043+.013*v,1.639),
             (.079+.022*v,.035+.015*v,1.57),(.091+.034*v,.022+.025*v,1.518),
             (.085+.056*v+.01*np.sin(phase),.03+.044*v,1.457),(.099+.073*v,.045+.056*v,1.398),
             (.112+.06*v,.070+.070*v,1.352+.04*np.sin(phase))]
        lock('掠肩散丝 %d %d'%(side,j),pts,side,silk if j%3==0 else indigo,.00050+.0013*(j%3),.44,.63*j)

# Seat the existing satin bows on the new temple volume so the folds can
# be read in both frontal and lateral views.
for o in scene.objects:
    if o.name.startswith('宝蓝耳结'):
        center=np.mean([o.matrix_world@Vector(c) for c in o.bound_box],axis=0)
        m=o.matrix_world.copy();m.translation+=Vector((np.sign(center[0])*.0055,-.040,.0015));o.matrix_world=m

show('base')
cam=scene.camera;cam.location=(1.44,-2.41,1.667);cam.rotation_euler=(Vector((0,.026,1.648))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=.394;scene.render.resolution_x=660;scene.render.resolution_y=720
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·头部精修.blend'),compress=True)
show('dressed')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·着装精修.blend'),compress=True,copy=True)
