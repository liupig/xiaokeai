"""Refit from the linked original body with independently editable clothing surfaces."""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
sc=bpy.context.scene
rig=bpy.data.objects['小可爱 · 原始骨架'];body=bpy.data.objects['小可爱 · 原始身体及表情']
collection=bpy.data.collections['深蓝鲸 · 饰件与衣装']

def mat(name,color,rough,metal=0,picture=None):
    m=bpy.data.materials.new(name);m.use_nodes=True
    tree=m.node_tree;p=tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if picture:
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/(picture+'.png')),check_existing=True)
        tex.image.pack();tree.links.new(tex.outputs[0],p.inputs['Base Color'])
    return m
hair=mat('蓝发丝束 · 顺发纹理',(.08,.12,.38),.37,.12,'indigo-strands')
hair.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value=.42
fabric=mat('群青袖缎',(.05,.04,.2),.44,.02,'indigo-sleeves')
vest=mat('束腰与褶胸',(.06,.05,.20),.48,0,'tailored-bodice')
lace=mat('珍珠白细棉',(.78,.72,.84),.59)
navy=mat('靛蓝丝带',(.040,.041,.15),.35,.1)
gold=mat('浅金镶边',(.76,.48,.19),.28,.72)

def panel(name,coords,material,bone,arm=rig):
    h,w=coords.shape[:2];i=np.arange(h*w).reshape(h,w)
    faces=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    me=bpy.data.meshes.new(name);me.from_pydata(coords.reshape(-1,3).tolist(),[],faces.tolist());me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    v,u=np.meshgrid(np.linspace(1,0,h),np.linspace(0,1,w),indexing='ij')
    uv=me.uv_layers.new();uv.data.foreach_set('uv',np.stack([u,v],-1).reshape(-1,2)[faces.ravel()].astype('f').ravel())
    ob=bpy.data.objects.new(name,me);collection.objects.link(ob);me.materials.append(material)
    ob.parent=arm;ob.parent_type='BONE';ob.parent_bone=bone
    ob.matrix_parent_inverse=(arm.pose.bones[bone].matrix@Matrix.Translation((0,arm.data.bones[bone].length,0))).inverted()
    return ob

def hide(ob):
    ob.hide_render=True;ob.hide_set(True)
def guide(points,t):
    q=np.array(points);seg=np.minimum((t*(len(q)-1)).astype(int),len(q)-2)
    f=(t*(len(q)-1)-seg)[:,None]
    a,b,c,d=q[np.maximum(0,seg-1)],q[seg],q[seg+1],q[np.minimum(len(q)-1,seg+2)]
    return .5*(2*b+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3)
def lock(name,points,radius,twist=0):
    t=np.linspace(0,1,90);p=guide(points,t);tangent=np.gradient(p,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    a=np.cross(tangent,[0,1,0]);a/=np.maximum(.0001,np.linalg.norm(a,axis=1)[:,None])
    b=np.cross(tangent,a);rot=(twist*np.sin(t*5.6))[:,None]
    wide=a*np.cos(rot)+b*np.sin(rot);deep=np.cross(tangent,wide)
    angle=np.linspace(0,2*math.pi,28)[None,:,None]
    r=np.interp(t,[0,.13,.35,.63,.81,.93,1],[.12,.62,1,.93,.59,.26,.014])*radius
    xyz=p[:,None,:]+r[:,None,None]*(wide[:,None,:]*np.cos(angle)+deep[:,None,:]*np.sin(angle)*.22)
    panel(name,xyz,hair,'頭')

for ob in list(collection.objects):
    if ob.name.startswith(('海蓝层叠','肩带双层','立体荷叶','胸前缎结','缝制金纽')):hide(ob)
    if ob.name.startswith('深海波浪'):
        ob.data.materials[0]=hair
        # Separate the fork of each neighbouring curl along its own path.
        co=np.empty(len(ob.data.vertices)*3,'f');ob.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        side=np.sign(co[:,0]);f=np.clip((1.43-co[:,2])/.38,0,1)
        phase=sum(map(ord,ob.name))*.57
        co[:,0]+=side*f*(.013*np.sin(co[:,2]*28+phase))
        co[:,1]+=f*.017*np.sin(co[:,2]*24+phase);ob.data.vertices.foreach_set('co',co.ravel())
    elif ob.name.startswith('10_'):
        ob.data.materials[0]=fabric
        mod=ob.modifiers.new('袖山及肘部顺褶','SMOOTH');mod.factor=.78;mod.iterations=9
    elif ob.name.startswith('03_'):ob.data.materials[0]=vest

# Preserve the original shape-key datablock. Sample its facial deltas in rest
# space, before the armature, for a slight open smile and lifted upper eyelids.
keys=body.data.shape_keys.key_blocks
base=np.empty(len(body.data.vertices)*3,'f');keys[0].data.foreach_get('co',base)
delta=np.zeros_like(base);v=np.empty_like(base)
for name,w in [('あ',.53),('い',.10),('ワ',.13),('口角上げ左',.24),('口角上げ右',.24),('びっくり',.21),('にこり',.08)]:
    keys[name].data.foreach_get('co',v);delta+=w*(v-base)
me=bpy.data.meshes.new('原表情位移');me.vertices.add(len(delta)//3);me.vertices.foreach_set('co',delta);me.update()
helper=bpy.data.objects.new('原表情采样',me);sc.collection.objects.link(helper);helper.hide_render=True
gn=bpy.data.node_groups.new('造型 · 微笑张口','GeometryNodeTree')
gn.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
gn.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
ns=gn.nodes;ln=gn.links.new;ins=ns.new('NodeGroupInput');out=ns.new('NodeGroupOutput')
obj=ns.new('GeometryNodeObjectInfo');obj.inputs['Object'].default_value=helper
sam=ns.new('GeometryNodeSampleIndex');sam.data_type='FLOAT_VECTOR';sam.domain='POINT'
ln(obj.outputs['Geometry'],sam.inputs['Geometry']);ln(ns.new('GeometryNodeInputPosition').outputs[0],sam.inputs['Value'])
ln(ns.new('GeometryNodeInputIndex').outputs[0],sam.inputs['Index']);off=ns.new('GeometryNodeSetPosition')
ln(ins.outputs[0],off.inputs[0]);ln(sam.outputs[0],off.inputs['Offset']);ln(off.outputs[0],out.inputs[0])
m=body.modifiers.new('静态笑容 · 原表情','NODES');m.node_group=gn;body.modifiers.move(len(body.modifiers)-1,0)

# Curved, overlapping fringe, with unequal ends around brows and cheekbones.
for i,(start,tip,zend,r) in enumerate([(-.030,-.065,1.637,.013),(-.025,-.043,1.663,.019),
    (-.018,-.023,1.670,.022),(-.009,.002,1.654,.020),(.002,.031,1.674,.021),(.018,.049,1.684,.017),(.028,.060,1.650,.013)]):
    lock('斜裁刘海 %02d'%i,[(start*.34,.000,1.798),(start*.76,-.027,1.775),(start,-.049,1.735),
         (tip*.85,-.060,1.697),(tip,-.055,zend+.012),(tip+.005,-.049,zend)],r,.18)

# Actual gathered lace across the upper crown, widening over the zenith.
t,u=np.meshgrid(np.linspace(-1.48,1.48,192),np.linspace(0,1,20),indexing='ij')
fold=np.cos(t*39);radius=.087+.014*u+.003*fold*u
panel('前倾褶边发箍',np.stack([radius*np.sin(t),.008+.032*np.sin(t)**2+.018*u+.005*np.sin(t*39)*u,
      1.675+(.130+.023*u+.003*fold*u)*np.cos(t)],-1),lace,'頭')
panel('发箍缎面包边',np.stack([(.087+.001*u)*np.sin(t),.003+.032*np.sin(t)**2+.010*u,
    1.675+(.132+.004*u)*np.cos(t)],-1),navy,'頭')

# Shape cap-sleeve edges and apron frills in depth instead of painting scallops.
for s,lr in [(1,'左'),(-1,'右')]:
    t,u=np.meshgrid(np.linspace(0,1,96),np.linspace(0,1,18),indexing='ij')
    g=guide([(.078,-.080,1.472),(.092,-.054,1.509),(.100,-.010,1.538),
             (.100,.043,1.551),(.093,.082,1.535),(.079,.108,1.494)],t[:,0])
    x=g[:,0,None]+(.009+.018*u+.003*np.sin(t*67)*u)
    panel('肩峰扇褶 '+lr,np.stack([s*x,g[:,1,None]+.004*np.cos(t*67)*u,
          g[:,2,None]+.012*u+.005*np.sin(t*67)*u],-1),lace,'上半身2')
    # A wide collar bow with a soft fold and pointed falling ends.
    x=s*(.006+.041*t);y=-.022+.007*t-.006*np.sin(math.pi*t)*np.cos(math.pi*u)
    z=1.531+(.009+.022*t)*(u-.5)*2+.005*t-.002*np.sin(2*math.pi*u)
    panel('领结折翼 '+lr,np.stack([x,y,z],-1),navy,'上半身2')
    x=s*(.007+.030*t+(.004+.003*t)*(u-.5)*2)
    panel('领结燕尾 '+lr,np.stack([x,-.022-.051*t-.003*np.sin(math.pi*u),1.531-.041*t+.004*(u-.5)],-1),navy,'上半身2')
    # Asymmetric scroll tips fill the negative spaces around the lower hair.
    for j in range(5):
        d=.008*j;h=.013*np.sin(j+s)
        lock('外层轻卷 %s%d'%(lr,j),[(s*(.070+d),.112,1.61),(s*(.112+d),.182,1.51),
             (s*(.183+d),.274,1.47+h),(s*(.251+d),.333,1.422+h),(s*(.258+d),.334,1.375+h),
             (s*(.210+d),.298,1.342+h),(s*(.213+d),.327,1.306+h),(s*(.280+d),.382,1.27+h),
             (s*(.322+d),.397,1.213+h),(s*(.298+d),.366,1.165+h),(s*(.27+d),.346,1.17+h)],
             .008 if j%2==0 else .004,.8+j*.14)

# Thicker front sole and toe box, using the accepted human foot underneath.
for ob in collection.objects:
    if ob.name.startswith(('圆头玛丽珍','深蓝薄鞋底')):
        co=np.empty(len(ob.data.vertices)*3,'f');ob.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        f=np.clip((.057-co[:,1])/.115,0,1);cx=np.sign(co[:,0])*.097
        co[:,0]=cx+(co[:,0]-cx)*(1+.13*f)
        if ob.name.startswith('圆头'):co[:,2]+=.011*f*np.clip((co[:,2]+.003)/.024,0,1)
        else:co[:,2]-=.004*f
        ob.data.vertices.foreach_set('co',co.ravel())
head=rig.pose.bones['頭'];head.scale=(1.16,1.085,1.12)
# Move the head vertically in world space while preserving its rest orientation.
head.location+=head.bone.matrix_local.to_3x3().inverted()@Vector((0,-.004,-.015))
bpy.context.view_layer.update()
# Build a single convex frontal hair shell with separate tapering lower edges.
# The original linked cranium, eyes and expression surfaces remain underneath.
for ob in list(collection.objects):
    if ob.name.startswith(('斜裁刘海','肩峰扇褶','领结折翼')):hide(ob)
v,u=np.meshgrid(np.linspace(0,1,90),np.linspace(0,1,221),indexing='ij')
px=458+53*np.sin((u-.5)*np.pi)
top=97-52*np.sqrt(np.maximum(0,1-((px-458)/53)**2))
low=np.interp(px,[405,409,414,420,424,428,431,435,440,442,445,448,451,453,457,460,463,466,469,472,475,477,480,484,489,493,496,499,502,506,511],
       [132,143,146,137,122,117,117,104,88,88,108,114,120,117,119,116,118,108,95,83,92,99,106,110,115,113,123,139,141,138,128])
low=np.interp(px,np.arange(405,512),np.load(root/'fringe-edge.npy'))
py=top+(low-top)*v
X=(px-458)*.00186;Z=1.666+(118-py)*.00208-.016*v
Y=np.interp(py,[45,51,64,84,106,124,147],[.009,-.014,-.041,-.060,-.066,-.063,-.052])
Y+=.079*(1-np.cos((u-.5)*np.pi))-.003*np.cos(u*34+v*3)*np.sin(v*np.pi)
shell=mat('弧面分缝刘海',(.08,.11,.32),.49,.04,'fringe-pigment')
panel('层次刘海 · 弧面与眉峰',np.stack([X,Y,Z],-1),shell,'頭')

# Refit the bodice by its actual per-height front surface. Sample shirt cloth
# without reprinting the neck bow or the button hardware onto the textile.
shirt=bpy.data.objects['03_Bodice']
mt=shirt.data.materials[0];tt=mt.node_tree
image_node=next(n for n in tt.nodes if n.type=='TEX_IMAGE')
im=image_node.image;W,H=im.size
pixels=np.empty(W*H*4,'f');im.pixels.foreach_get(pixels);pixels=pixels.reshape(H,W,4)
rgb=pixels[:,:,:3]
for j in range(H):
    yref=343-j/max(1,H-1)*167
    if yref<218:
        # Satin continues behind the separate collar and neck bow.
        blend=np.clip((218-yref)/11,0,1)
        rgb[j]=rgb[j]*(1-blend)+rgb[int((343-221)/167*H)]*blend
tex=bpy.data.images.new('胸襟裁片去重',width=W,height=H);tex.pixels.foreach_set(pixels.ravel());tex.pack();image_node.image=tex
tree=BVHTree.FromPolygons([p.co for p in shirt.data.vertices],[f.vertices[:] for f in shirt.data.polygons])
def front_y(x,z,default):
    loc,*_=tree.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
    return loc.y if loc else default
for sign,lr in [(1,'左'),(-1,'右')]:
    t,w=np.meshgrid(np.linspace(0,1,68),np.linspace(0,1,20),indexing='ij')
    xs=.079+.018*np.sin(t*np.pi*.75);zs=1.544-.100*t
    # Broad shoulder flounces face the model camera and drop onto the front straps.
    X=sign*(xs+.023*w*(.52+.48*np.sin(np.pi*t)**.6))
    Z=zs+.008*w+.005*w*np.cos(35*t)
    Y=np.interp(t,[0,.28,.55,.78,1],[-.008,-.053,-.090,-.112,-.109])-.006*w*np.sin(35*t)
    panel('扇形肩褶前片 '+lr,np.stack([X,Y,Z],-1),lace,'上半身2')
    # Tie the inner edge into the existing white shirt with a dark piped seam.
    panel('肩褶细滚边 '+lr,np.stack([sign*(xs+.002*w),Y[:,0,None]+.0003*w,zs+.0004*w],-1),navy,'上半身2')
    t,w=np.meshgrid(np.linspace(0,1,54),np.linspace(-1,1,24),indexing='ij')
    X=sign*(.005+.041*t);Z=1.530+.004*t+w*(.005+.012*t)
    Y=-.021-.008*np.sin(t*np.pi)-.003*np.cos(w*np.pi)*t
    panel('双折缎结 '+lr,np.stack([X,Y,Z],-1),navy,'上半身2')
    sleeve=bpy.data.objects['10_Gathered_sleeve_'+('R' if sign==1 else 'L')]
    coords=np.asarray([tuple(p.co) for p in sleeve.data.vertices])
    cap=coords[coords[:,2]>coords[:,2].max()-.006];c=(cap.max(0)+cap.min(0))/2
    a,w=np.meshgrid(np.linspace(0,2*np.pi,125),np.linspace(0,1,13),indexing='ij')
    for obj,cen,rx,ry,zoff,ht in [('袖山白褶',c,np.ptp(cap[:,0])*.50,np.ptp(cap[:,1])*.50,0,.014)]:
        pleat=.0032*np.sin(a*21)*w
        X=cen[0]+(rx+.002+.004*w+pleat)*np.cos(a)
        Y=cen[1]+(ry+.002+.004*w+pleat)*np.sin(a)
        Z=cen[2]+zoff+ht*w+.0042*np.sin(a*21)*w-.007*np.cos(a)*sign
        panel(obj+lr,np.stack([X,Y,Z],-1),lace,lr+'腕')
    # Compress crosswise painted bands and leave most of the sleeve to physical lighting.
    p=fabric.node_tree.nodes['Principled BSDF']
    if not fabric.node_tree.nodes.get('Sleeve satin'):
        mix=fabric.node_tree.nodes.new('ShaderNodeMixRGB');mix.name='Sleeve satin'
        mix.inputs[0].default_value=.74;mix.inputs[2].default_value=(.042,.037,.145,1)
        fabric.node_tree.links.new(next(n for n in fabric.node_tree.nodes if n.type=='TEX_IMAGE').outputs[0],mix.inputs[1])
        fabric.node_tree.links.new(mix.outputs[0],p.inputs['Base Color']);p.inputs['Sheen Weight'].default_value=.23
# Trim only the donor wig's front overlapping faces under the new frontal hair cap.
wardrobe=body.modifiers['本地衣柜'].node_group
nodes=wardrobe.nodes;wire=wardrobe.links.new
output=next(n for n in nodes if n.type=='GROUP_OUTPUT')
before=output.inputs[0].links[0].from_socket
sep=nodes.new('ShaderNodeSeparateXYZ');wire(nodes.new('GeometryNodeInputPosition').outputs[0],sep.inputs[0])
def mathgate(op,a,b):
    n=nodes.new('ShaderNodeMath');n.operation=op
    for i,sock in enumerate((a,b)):
        if isinstance(sock,(float,int)):n.inputs[i].default_value=sock
        else:wire(sock,n.inputs[i])
    return n.outputs[0]
mi=nodes.new('GeometryNodeInputMaterialIndex').outputs[0]
sel=mathgate('MULTIPLY',mathgate('GREATER_THAN',mi,91.5),mathgate('LESS_THAN',mi,100.5))
sel=mathgate('MULTIPLY',sel,mathgate('GREATER_THAN',sep.outputs[2],1.628))
sel=mathgate('MULTIPLY',sel,mathgate('LESS_THAN',sep.outputs[1],.028))
cut=nodes.new('GeometryNodeDeleteGeometry');cut.domain='FACE';wire(before,cut.inputs[0]);wire(sel,cut.inputs['Selection']);wire(cut.outputs[0],output.inputs[0])
for ob in collection.objects:
    if ob.name.startswith('鬓边垂发'):hide(ob)
for s in [-1,1]:
    lock('鬓角细束 '+str(s),[(s*.052,-.008,1.765),(s*.070,-.032,1.726),(s*.077,-.038,1.673),
        (s*.070,-.046,1.638),(s*.058,-.046,1.606),(s*.064,-.043,1.573)],.006,.25)

# Restore the bib with a fine pintuck weave and a separate centre placket.
# Use spatially smooth cloth tones to avoid painting extra jewellery under the 3D bow.
v,u=np.meshgrid(np.linspace(0,1,H),np.linspace(0,1,W),indexing='ij');a=(u-.5)*2*np.pi
border=np.interp(v,[0,.32,.42,.55,.72,.90,1],[.8,.85,.89,1.01,.94,.86,.70])
coverage=np.clip((border-abs(a))*85,0,1)*np.clip((v-.425)*220,0,1)
fold=(.5+.5*np.cos(a*52+.36*np.sin(v*8)))**8
f=bpy.data.images.new('褶胸缎面与中门襟',width=W,height=H)
silk=np.array([.84,.80,.90])*(.96-.075*fold+.015*np.cos(16*a))[...,None]
placket=np.clip((.075-abs(a))*150,0,1)
silk=silk*(1-placket[...,None])+np.array([.82,.78,.87])*placket[...,None]
deep=np.array([.218,.204,.42])*(.92+.105*np.cos(12*a+.4*np.sin(10*v)))[...,None]
color=silk*coverage[...,None]+deep*(1-coverage[...,None]);f.pixels.foreach_set(np.dstack([color,np.ones_like(v)]).astype('f').ravel());f.pack();image_node.image=f
for ob in collection.objects:
    if ob.name.startswith('缝制金纽'):ob.hide_render=False;ob.hide_set(False)
skin=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
skin_faces=[p.vertices[:] for p in skin.polygons if p.material_index in (30,70)]
skin_tree=BVHTree.FromPolygons([v.co for v in skin.vertices],skin_faces)
def nearest_front(x,z,default):
    ys=[]
    for bvh in (skin_tree,tree):
        hit,*_=bvh.ray_cast(Vector((x,-.60,z)),Vector((0,1,0)))
        if hit is not None:ys.append(hit.y)
    return min(ys) if ys else default
for ob in list(collection.objects):
    if ob.name.startswith(('扇形肩褶前片','肩褶细滚边')):
        co=np.array([tuple(q.co) for q in ob.data.vertices]);base=co.reshape(68,-1,3)
        for j in range(68):
            xx,yy,zz=base[j,0];yf=nearest_front(xx,zz,yy)
            base[j,:,1]+=yf-yy-.002
        ob.data.vertices.foreach_set('co',co.astype('f').ravel())
    if ob.name.startswith('领结燕尾'):
        co=np.array([tuple(q.co) for q in ob.data.vertices])
        for row,pnt in enumerate(co):
            pnt[1]=min(pnt[1],front_y(pnt[0],pnt[2],pnt[1])-.003)
        ob.data.vertices.foreach_set('co',co.astype('f').ravel())
# Original eyes retain their mesh, UVs and alpha cutouts. Translate the warm
# painted outlines to ink blue, and preserve highlights in the iris.
for idx in [3,4,11]:
    slot=body.material_slots[idx];old=slot.material;new=old.copy();nt=new.node_tree
    node=nt.nodes.get('mmd_base_tex')
    if not node:continue
    links=[l.to_socket for l in node.outputs['Color'].links]
    ramp=nt.nodes.new('ShaderNodeValToRGB');r=ramp.color_ramp
    c1,c2,c3=((.012,.013,.031),(.044,.037,.085),(.22,.22,.38)) if idx!=11 else ((.009,.022,.068),(.055,.14,.43),(.40,.60,.91))
    r.elements[0].color=(*c1,1);r.elements[1].color=(*c3,1);r.elements.new(.20).color=(*c2,1)
    nt.links.new(node.outputs['Color'],ramp.inputs[0])
    for link in links:nt.links.new(ramp.outputs[0],link)
    slot.link='OBJECT';slot.material=new

face=body.material_slots[0].material;ft=face.node_tree;node=ft.nodes['mmd_base_tex'];old=node.image
w,h=old.size;data=np.empty(w*h*4,'f');old.pixels.foreach_get(data);data=data.reshape(h,w,4)
me=body.data;uv=me.uv_layers.active;me.calc_loop_triangles()
xyz=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
uvco=np.empty(len(uv.data)*2,'f');uv.data.foreach_get('uv',uvco);uvco=uvco.reshape(-1,2)*[w,h]
blush=np.zeros((h,w),'f')
for tri in me.loop_triangles:
    if tri.material_index!=0:continue
    p=uvco[np.array(tri.loops)];lo=np.maximum(0,np.floor(p.min(0)).astype(int));hi=np.minimum([w,h],np.ceil(p.max(0)).astype(int)+1)
    if (hi<=lo).any():continue
    det=np.cross(p[1]-p[0],p[2]-p[0])
    if abs(det)<.01:continue
    yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
    px=xx+.5-p[0,0];py=yy+.5-p[0,1]
    b=(px*(p[2,1]-p[0,1])-py*(p[2,0]-p[0,0]))/det;c=((p[1,0]-p[0,0])*py-(p[1,1]-p[0,1])*px)/det
    mask=(b>=0)&(c>=0)&(b+c<=1)
    P=xyz[np.array(tri.vertices)]
    x=P[0,0]+b*(P[1,0]-P[0,0])+c*(P[2,0]-P[0,0])
    z=P[0,2]+b*(P[1,2]-P[0,2])+c*(P[2,2]-P[0,2])
    gain=.29*np.exp(-((abs(x)-.040)/.026)**2-((z-1.639)/.016)**2)+.17*np.exp(-(x/.012)**2-((z-1.629)/.012)**2)
    tile=blush[lo[1]:hi[1],lo[0]:hi[0]];tile[mask]=gain[mask]
data[:,:,:3]*=np.array([1,.97,.98])*(1-blush[:,:,None]*np.array([.03,.40,.28]))
edited=bpy.data.images.new('小可爱 · 双颊与鼻尖暖色',width=w,height=h,alpha=True)
edited.pixels.foreach_set(data.ravel());edited.pack();node.image=edited
# Larger radiating folds at the skirt hem, aligned on both layers.
for name in ('04_Pleated_dress_and_apron','05_Fluted_petticoat'):
    ob=bpy.data.objects[name];arr=np.array([tuple(q.co) for q in ob.data.vertices]);z=arr[:,2]
    k=np.clip((1.12-z)/.26,0,1);a=np.arctan2(arr[:,0],-(arr[:,1]-.005))
    radius=1+.034*k*np.cos(14*a+.35)
    arr[:,0]*=radius;arr[:,1]=.005+(arr[:,1]-.005)*radius
    arr[:,2]+=.012*k**2*np.cos(14*a+.35)-.009*k
    ob.data.vertices.foreach_set('co',arr.astype('f').ravel())
smooth=shirt.modifiers.new('胸廓衣面细修','SMOOTH');smooth.factor=.75;smooth.iterations=20
for sign,lr in [(1,'左'),(-1,'右')]:
    cuff=bpy.data.objects['11_Lace_cuff_'+('R' if sign==1 else 'L')]
    co=np.array([tuple(v.co) for v in cuff.data.vertices]);edge=co[co[:,2]<co[:,2].min()+.004]
    mid=(edge.max(0)+edge.min(0))/2;rx,ry=np.ptp(edge,axis=0)[:2]*.5
    a,w=np.meshgrid(np.linspace(0,2*np.pi,128),np.linspace(0,1,14),indexing='ij')
    r=.002+.012*w+(.001+.004*w)*np.sin(18*a)
    X=mid[0]+(rx+r)*np.cos(a)+sign*.005*w
    Y=mid[1]+(ry+r)*np.sin(a)
    Z=mid[2]-.015*w+.004*w*np.cos(18*a)
    panel('袖口波浪花边 '+lr,np.stack([X,Y,Z],-1),lace,lr+'手首')
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.59
sc.cycles.samples=12
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·造型返修.blend'),compress=True)
