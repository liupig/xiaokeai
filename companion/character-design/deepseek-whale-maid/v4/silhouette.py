"""Hair guides, dressmaker's trim and facial expression on the fitted copy."""
from mathutils import Matrix

def sheet(name,points,mat,bone):
    h,w=points.shape[:2]
    ids=np.arange(h*w).reshape(h,w)
    faces=np.stack([ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]],-1).reshape(-1,4)
    me=bpy.data.meshes.new(name);me.from_pydata(points.reshape(-1,3).tolist(),[],faces.tolist());me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    v,u=np.meshgrid(np.linspace(1,0,h),np.linspace(0,1,w),indexing='ij')
    uv=me.uv_layers.new();uv.data.foreach_set('uv',np.stack([u,v],-1).reshape(-1,2)[faces.ravel()].astype('f').ravel())
    ob=bpy.data.objects.new(name,me);outfit.objects.link(ob);me.materials.append(mat)
    ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone
    ob.matrix_parent_inverse=(rig.pose.bones[bone].matrix@Matrix.Translation((0,rig.data.bones[bone].length,0))).inverted()
    return ob

def guide(points,t):
    q=np.array(points);f=t*(len(q)-1);i=np.minimum(f.astype(int),len(q)-2)
    f=(f-i)[:,None];a,b,c,d=q[np.maximum(0,i-1)],q[i],q[i+1],q[np.minimum(len(q)-1,i+2)]
    return .5*(2*b+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f*f*f)

def curl(name,path,radius,mat,twist):
    t=np.linspace(0,1,108);s=guide(path,t);tan=np.gradient(s,axis=0)
    tan/=np.maximum(np.linalg.norm(tan,axis=1)[:,None],.00001)
    across=np.cross(tan,[0,1,0]);across/=np.maximum(np.linalg.norm(across,axis=1)[:,None],.00001)
    deep=np.cross(across,tan);roll=twist*np.sin(t*8+.4)
    along=across*np.cos(roll[:,None])+deep*np.sin(roll[:,None])
    deep=np.cross(along,tan);a=np.linspace(0,2*np.pi,28)
    width=np.interp(t,[0,.12,.36,.65,.84,.96,1],[.26,.80,1,.92,.63,.19,.008])*radius
    return sheet(name,s[:,None,:]+width[:,None,None]*(along[:,None,:]*np.cos(a)[None,:,None]+deep[:,None,:]*np.sin(a)[None,:,None]*.22),mat,'頭')

def tint(m,weight,color):
    if m.library:m=m.copy()
    nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    c=b.inputs['Base Color'];src=c.links[0].from_socket if c.links else None
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=weight
    mix.inputs[2].default_value=(*color,1)
    if src:nt.links.new(src,mix.inputs[1])
    else:mix.inputs[1].default_value=c.default_value
    nt.links.new(mix.outputs[0],c)
    return m

fringe=bpy.data.objects['层次刘海 · 弧面与眉峰']
fringe.data.materials[0]=tint(fringe.data.materials[0],1,(.66,.67,.90))
# Give the fringe a break over each eye and a fine, bevelled edge at the part.
q=meshcoords(fringe).reshape(90,221,3)
v=np.linspace(0,1,90)[:,None]
q[:,:,2]+=v**2*(.010*np.exp(-((q[:,:,0]-.049)/.018)**2)+.006*np.exp(-((q[:,:,0]+.055)/.014)**2))
writecoords(fringe,q.reshape(-1,3))
for idx in (92,93,94,95,96,99):
    orig=body.data.materials[idx]
    src=orig.node_tree.nodes.get('mmd_base_tex') if orig.use_nodes else None
    if not src or not src.image:continue
    m=body.material_slots[idx].material
    tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=src.image
    bs=m.node_tree.nodes['Principled BSDF'];m.node_tree.links.new(tex.outputs['Alpha'],bs.inputs['Alpha'])
    bs.inputs['Roughness'].default_value=.44

ribbon,b=material('发梢 · 海蓝丝光',(.075,.13,.39),.42)
t=texture(ribbon,'waterfall-silk.png');nt=ribbon.node_tree
mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.29
mix.inputs[2].default_value=(.06,.115,.39,1);nt.links.new(t.outputs[0],mix.inputs[1])
nt.links.new(mix.outputs[0],b.inputs['Base Color']);b.inputs['Anisotropic'].default_value=.37
for s in [-1,1]:
    # Three face-framing strands sit in front of the shoulders. Their twists
    # expose the thinner edge at the jaw, then broaden over the collar.
    for j in range(3):
        d=j*.005
        coords=[(.063+d,-.024,1.737),(.079+d,-.035,1.67),(.075+d,-.032,1.624),
                (.061+d,-.013,1.588),(.056+d,-.022,1.558),(.062+d,-.052,1.529),
                (.079+d,-.071,1.505),(.093+d,-.073,1.492+j*.003)]
        curl('颊侧垂落 '+str(s)+' '+str(j),[(s*x,y-d,z) for x,y,z in coords],.010-j*.002,ribbon,.45+j*.12)
    for j in range(8):
        shift=j*.010;rho=.018+(.006 if j%3==0 else 0);phase=.5*np.sin(j*2+s)
        coords=[(.056+shift*.30,.056,1.70-shift*.55),(.089+shift*.60,.108,1.60-shift*.45),
                (.146+shift,.19,1.53-shift*.5),(.208+shift,.238+shift*.5,1.49-shift*.5),
                (.238+shift,.263+shift*.58,1.45-shift*.7),(.230+shift,.260+shift*.60,1.39-shift*.63),
                (.192+shift,.235+shift*.65,1.354-shift*.64),(.180+shift,.221+shift*.65,1.308-shift*.65),
                (.225+shift,.263+shift*.65,1.275-shift*.65),(.265+shift,.307+shift*.65,1.227-shift*.70),
                (.253+shift,.306+shift*.65,1.17-shift*.70),(.222+shift,.276+shift*.65,1.157-shift*.70),
                (.213+shift,.267+shift*.65,1.174-shift*.70)]
        curl('叠浪卷 '+str(s)+' '+str(j),[(s*(x+.010*np.sin(k*1.2+phase)),y+.025*phase,z) for k,(x,y,z) in enumerate(coords)],rho*(1 if j%2==0 else .42),ribbon,.7+j*.12)

lace,b=material('胸襟细牙边',(.68,.60,.72),.58)
for side in (-1,1):
    t,w=np.meshgrid(np.linspace(0,1,90),np.linspace(0,1,8),indexing='ij')
    x=side*(.0073+.0029*w+.0014*w*np.cos(t*88));z=1.517-.174*t+.0006*w
    y=np.array([garment_front(a,h,-.075) for a,h in zip(x.flat,z.flat)]).reshape(t.shape)-.0017
    sheet('胸衣门襟细牙 '+str(side),np.stack([x,y,z],-1),lace,'上半身2')

# Intensify the original open-mouth morph slightly to keep the mouth corners soft.
helper=bpy.data.objects['原表情采样']
delta=meshcoords(helper);base=meshcoords(body);key=np.empty_like(base)
for name,fac in [('あ',.38),('ワ',.13),('口角上げ左',.14),('口角上げ右',.14)]:
    body.data.shape_keys.key_blocks[name].data.foreach_get('co',key.ravel());delta+=fac*(key-base)
writecoords(helper,delta)

# Use a softly filled eye material. The donor has several coplanar MMD cards
# which otherwise cast multiple overlapping shadows inside the sockets.
nt=eye.node_tree;iris_tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
lit=nt.nodes['Principled BSDF']
fill=nt.nodes.new('ShaderNodeEmission');nt.links.new(iris_tex.outputs[0],fill.inputs[0])
fill.inputs[1].default_value=1.05
blend=nt.nodes.new('ShaderNodeMixShader');blend.inputs[0].default_value=.78
nt.links.new(lit.outputs[0],blend.inputs[1]);nt.links.new(fill.outputs[0],blend.inputs[2])
nt.links.new(blend.outputs[0],nt.nodes['Material Output'].inputs[0])
for idx in (2,7):
    m=body.material_slots[idx].material;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value=b.inputs['Base Color'].default_value
    b.inputs['Emission Strength'].default_value=.55

# Trace independent S-shaped guides from the masses in the drawing. Each of
# the eight routes has a separate silhouette and depth at its returning tip.
paths=[
 [(507,117),(522,159),(551,189),(579,195),(590,182),(585,171)],
 [(510,126),(531,171),(563,197),(605,217),(630,240),(640,268),(630,292),(610,304),(592,300)],
 [(512,145),(533,180),(560,203),(592,218),(612,242),(612,260),(592,280),(577,295),(583,310),(608,322),(624,345),(622,365),(610,373)],
 [(513,143),(533,181),(558,208),(584,229),(589,252),(577,271),(563,286),(565,308),(589,326),(606,347),(605,371),(589,392),(575,395)],
 [(507,146),(522,180),(547,206),(569,231),(572,255),(558,275),(547,292),(550,310),(572,331),(581,350),(572,370),(557,375)],
 [(516,155),(534,189),(575,218),(610,233),(634,250),(644,273),(639,291),(622,301),(608,300)],
 [(517,163),(533,196),(562,229),(575,252),(569,273),(557,291),(565,315),(603,334),(631,352),(644,375),(635,398),(616,410),(608,404)],
 [(510,165),(526,198),(545,228),(554,250),(551,271),(540,292),(548,314),(579,338),(590,365),(580,384),(560,388)]
]
paint,b=material('长发 · 逐束采色',(.08,.14,.38),.44)
nt=paint.node_tree;t=texture(paint,'curl-palette.png')
nt.links.new(t.outputs[0],b.inputs['Base Color']);nt.links.new(t.outputs[0],b.inputs['Emission Color'])
b.inputs['Emission Strength'].default_value=.10;b.inputs['Specular IOR Level'].default_value=.22
b.inputs['Anisotropic'].default_value=.36
for ob in outfit.objects:
    if ob.name.startswith(('叠浪卷','外层轻卷')):
        ob.hide_render=True;ob.hide_set(True)
for s in (-1,1):
    for j,path in enumerate(paths):
        g=np.linspace(0,1,len(path))
        xs,zs=np.array(path).T
        xs=462+s*(xs-462)*(1+.028*np.sin(2+5*g+s))
        zs=zs+3.3*np.sin(g*7+s*j)
        ys=np.interp(g,[0,.2,.45,.62,.80,1],[.038,.105,.190,.224,.274,.314])+.029*np.sin(j*.9+8*g)*g
        for sub in range(2):
            points=list(zip((xs-462)*.00188+sub*.008*s,ys+.012*sub,1.847-(zs-10)*.00190+.007*sub))
            ob=curl('逐束海浪 %s.%d.%d'%(s,j,sub),points,(.020 if sub==0 else .005)*(.60 if j==0 else 1),paint,.85+j*.21)
            q=meshcoords(ob);ids=np.array([loop.vertex_index for loop in ob.data.loops])
            px=462+q[:,0]/.00188;py=10+(1.847-q[:,2])/.00190
            uv=np.stack([(px-224)/454,1-(py-24)/414],-1)
            ob.data.uv_layers.active.data.foreach_set('uv',uv[ids].astype('f').ravel())

for ob in outfit.objects:
    if ob.name.startswith('10_'):
        q=meshcoords(ob);z=q[:,2].copy()
        heights,idx=np.unique(z.round(5),return_inverse=True);profile=[]
        for i,h in enumerate(heights):
            ring=q[idx==i,:2];profile.append(np.r_[(ring.max(0)+ring.min(0))/2,np.ptp(ring,axis=0)/2])
        profile=np.array(profile)
        for _ in range(6):
            profile[1:-1]=.25*profile[:-2]+.50*profile[1:-1]+.25*profile[2:]
        for i,h in enumerate(heights):
            mask=idx==i;center=profile[i,:2];rad=np.maximum(profile[i,2:],.001)
            local=(q[mask,:2]-center)/rad;a=np.arctan2(local[:,1],local[:,0])
            fold=.038*np.cos(a*7+(h-1.20)*9)+.020*np.sin(3*a+(h-1.22)*19)
            puff=1+.18*np.exp(-((h-1.385)/.029)**2)-.11*np.exp(-((h-1.335)/.012)**2)
            q[mask,:2]=center+rad*np.stack([np.cos(a),np.sin(a)],-1)*(puff+fold[:,None])
        writecoords(ob,q)
    elif ob.name.startswith('宝蓝耳结'):
        m=ob.data.materials[0]
        if not m.library:
            b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if b:b.inputs['Roughness'].default_value=.34
    elif ob.name.startswith('领结蓝宝石'):
        p=ob.matrix_world.translation
        ob.location.y+=min(0,garment_front(p.x,p.z,p.y)-p.y-.007)
    elif ob.name.startswith('双折缎结'):
        q=meshcoords(ob);r=np.abs(q[:,0])/.046
        q[:,1]=np.minimum(q[:,1],np.array([garment_front(x,z,y) for x,y,z in q])-.0025)
        q[:,1]-=.005*r*np.cos(4*np.pi*(q[:,2]-1.51)/.04)
        writecoords(ob,q)
head=rig.pose.bones['頭']
from mathutils import Quaternion
head.rotation_quaternion=head.rotation_quaternion@Quaternion(head.bone.matrix_local.to_quaternion().inverted()@Vector((0,1,0)),math.radians(-3.5))
bpy.context.view_layer.update()

# Bring cloth highlights back below the value of the whites in the face.
nt=vest.node_tree;cloth=nt.nodes['Principled BSDF'];t=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
mix.inputs[2].default_value=(.78,.74,.84,1);nt.links.new(t.outputs[0],mix.inputs[1]);nt.links.new(mix.outputs[0],cloth.inputs['Base Color'])
cloth.inputs['Specular IOR Level'].default_value=.22
for mat_name in ['长发 · 逐束采色','海蓝色顺纹卷发']:
    hm=bpy.data.materials[mat_name];nt=hm.node_tree;b=nt.nodes['Principled BSDF']
    old=b.inputs['Base Color'].links[0].from_socket
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.50 if mat_name.startswith('长发') else .21
    mix.inputs[2].default_value=(.053,.067,.235,1);nt.links.new(old,mix.inputs[1]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
    b.inputs['Coat Weight'].default_value=.035
    if b.inputs['Emission Color'].links:nt.links.new(mix.outputs[0],b.inputs['Emission Color'])

for name,rgb,rough in [('04_Pleated_dress_and_apron',(.04,.04,.14),.48),('05_Fluted_petticoat',(.58,.50,.66),.62)]:
    ob=bpy.data.objects[name];m,b=material(name+' · 衬与绣',rgb,rough);b.inputs['Sheen Weight'].default_value=.16
    if name.startswith('04_'):
        tx=texture(m,'embroidered-hem.png');m.node_tree.links.new(tx.outputs[0],b.inputs['Base Color'])
    ob.data.materials[0]=m
    q=meshcoords(ob);a=np.arctan2(q[:,0],-(q[:,1]-.005));weight=np.clip((1.13-q[:,2])/.28,0,1)
    q[:,2]+=.006*weight**2*np.sin(a*5+.8);writecoords(ob,q)

band,b=material('腰封 · 淡丁香缎',(.52,.45,.59),.46)
t,a=np.meshgrid(np.linspace(0,1,18),np.linspace(-np.pi,np.pi,145),indexing='ij')
z=1.22+.037*t+.0016*np.cos(a*3+.4)*t
x=(.097+.004*np.cos(t*np.pi))*np.sin(a)
y=.014-(.085+.004*np.cos(t*np.pi)+.0015*np.sin(t*5*np.pi+a*.4))*np.cos(a)
sheet('围裙交叠腰封',np.stack([x,y,z],-1),band,'上半身')

# Stand the apron frill off the skirt as a gathered strip. Keep the whale
# embroidery on the unbroken centre panel.
apron=bpy.data.objects['24_Embroidered_apron'];xyz=meshcoords(apron)
ids=np.empty(len(apron.data.loops),'i');apron.data.loops.foreach_get('vertex_index',ids)
uv=np.empty((len(ids),2),'f');apron.data.uv_layers.active.data.foreach_get('uv',uv.ravel())
uvp=np.zeros((len(xyz),2));uvp[ids]=uv
v=1-uvp[:,1];u=2*uvp[:,0]-1
frill=np.maximum(np.clip((v-.82)/.18,0,1),np.clip((abs(u)-.8)/.2,0,1))
xyz[:,1]-=.0028+.0047*frill*np.cos(u*38+v*33);xyz[:,2]+=.0024*frill*np.sin(u*38+v*33)
writecoords(apron,xyz)

# Satin bindings and delicate loops along the sleeve edge suppress the hard
# triangulated highlights of the original photo-textured cuff.
cuffmat,b=material('袖克夫 · 珠白棉缎',(.63,.56,.68),.52)
for ob in outfit.objects:
    if ob.name.startswith('11_'):ob.data.materials[0]=cuffmat
    if ob.name.startswith('前倾褶边发箍'):
        q=meshcoords(ob).reshape(192,20,3);t,w=np.meshgrid(np.linspace(-1.48,1.48,192),np.linspace(0,1,20),indexing='ij')
        q[:,:,1]+=.0048*np.cos(t*39+.3)*w;q[:,:,2]+=.0035*w*np.cos(t*39)
        writecoords(ob,q.reshape(-1,3));ob.data.materials[0]=cuffmat

ink,b=material('鞋头 · 海军蓝漆皮',(.024,.022,.096),.27,.21)
b.inputs['Coat Weight'].default_value=.28;b.inputs['Coat Roughness'].default_value=.22
sole,b=material('鞋台压边',(.022,.019,.045),.42)
for s,lr in [(1,'左'),(-1,'右')]:
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,121),np.linspace(0,1,18),indexing='ij')
    # Slightly squared toe and a continuously bevelled front platform.
    x=s*.097+.042*np.sign(np.sin(a))*abs(np.sin(a))**.72*(.987+.013*np.sin(t*np.pi))
    y=-.020+.073*np.sign(np.cos(a))*abs(np.cos(a))**.76*(.98+.02*np.sin(t*np.pi))
    z=-.007+.012*t+np.maximum(0,y-.018)*.28
    sheet('玛丽珍鞋台 '+lr,np.stack([x,y,z],-1),sole,lr+'足首')
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,121),np.linspace(0,1,42),indexing='ij')
    width=.041*np.cos(t*np.pi*.5)**.73+.00015
    x=s*.097+width*np.sin(a);y=-.041+(.052*(1-t*.77))*np.cos(a)+.009*t
    z=.003+.038*np.sin(t*np.pi*.5)+.008*t*np.cos(a)
    sheet('漆皮圆楦 '+lr,np.stack([x,y,z],-1),ink,lr+'足首')
    for ob in outfit.objects:
        if ob.name.startswith('鞋尖') and lr in ob.name:ob.location.z+=.012

def vertex_uv(ob):
    ids=np.empty(len(ob.data.loops),'i');ob.data.loops.foreach_get('vertex_index',ids)
    uvs=np.empty((len(ids),2),'f');ob.data.uv_layers.active.data.foreach_get('uv',uvs.ravel())
    q=np.zeros((len(ob.data.vertices),2));q[ids]=uvs;return q

outer=bpy.data.objects['04_Pleated_dress_and_apron'];lining=bpy.data.objects['05_Fluted_petticoat']
ou=vertex_uv(outer);edge=ou[:,1]<.004;q=meshcoords(outer)[edge];angles=np.arctan2(q[:,0],-(q[:,1]-.005))
lu=vertex_uv(lining);p=meshcoords(lining);ang=np.arctan2(p[:,0],-(p[:,1]-.005))
ex,ey,ez=[np.interp(ang,angles,q[:,i],period=2*np.pi) for i in range(3)]
t=1-lu[:,1];scale=np.interp(t,[0,.4,.7,.88,1],[.805,.93,.991,1.022,1.007])
p[:,0]=ex*scale;p[:,1]=.005+(ey-.005)*scale
p[:,2]=ez+.025-.061*t+.003*t*np.cos(ang*28)
writecoords(lining,p)

belt=bpy.data.objects['围裙交叠腰封'];q=meshcoords(belt);v=vertex_uv(belt)
skirtmesh=BVHTree.FromPolygons([v.co for v in outer.data.vertices],[f.vertices[:] for f in outer.data.polygons])
for i,pt in enumerate(q):
    x,y,z=pt;direction=Vector((x,y-.014,0)).normalized();center=Vector((0,.014,z));r=(Vector(pt)-center).length
    for bvh in [surface,skirtmesh]:
        hit,*_=bvh.ray_cast(center+direction*.22,-direction,.219)
        if hit is not None:r=max(r,(hit-center).length+.004)
    q[i]=center+direction*(r+.0015*math.cos(v[i,1]*np.pi*3))
writecoords(belt,q)

band=bpy.data.objects['前倾褶边发箍'];q=meshcoords(band).reshape(192,20,3)
t,w=np.meshgrid(np.linspace(-1.48,1.48,192),np.linspace(0,1,20),indexing='ij')
radius=.091+.014*w+.0013*np.cos(t*39)*w
q[:,:,0]=radius*np.sin(t);q[:,:,1]=-.025+.048*np.sin(t)**2+.013*w+.005*np.sin(t*39)*w
q[:,:,2]=1.675+(.129+.021*w+.0013*np.cos(t*39)*w)*np.cos(t)
writecoords(band,q.reshape(-1,3))
m,b=material('褶边头箍 · 阴褶',(.67,.57,.71),.56)
nt=m.node_tree;uvnode=nt.nodes.new('ShaderNodeTexCoord');se=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uvnode.outputs['UV'],se.inputs[0])
f=nt.nodes.new('ShaderNodeMath');f.operation='MULTIPLY';nt.links.new(se.outputs['Y'],f.inputs[0]);f.inputs[1].default_value=115.5
wave=nt.nodes.new('ShaderNodeMath');wave.operation='COSINE';nt.links.new(f.outputs[0],wave.inputs[0])
mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(wave.outputs[0],mix.inputs[0]);mix.inputs[1].default_value=(.70,.60,.73,1);mix.inputs[2].default_value=(.40,.32,.47,1)
nt.links.new(mix.outputs[0],b.inputs['Base Color']);band.data.materials[0]=m

# Keep the original legs and feet and bring the two ankles into the narrow
# standing pose of the front elevation by rotating the existing thigh bones.
for s,lr in [(1,'左'),(-1,'右')]:
    for suffix in ['足','足D']:
        pb=rig.pose.bones.get(lr+suffix)
        if pb is None or (suffix=='足D' and lr+'足' in [par.name for par in pb.parent_recursive]):continue
        axis=pb.bone.matrix_local.to_quaternion().inverted()@Vector((0,1,0))
        pb.rotation_quaternion=pb.rotation_quaternion@Quaternion(axis,s*math.radians(1.43))
    pb=rig.pose.bones[lr+'腕'];axis=pb.bone.matrix_local.to_quaternion().inverted()@Vector((0,1,0))
    pb.rotation_quaternion=pb.rotation_quaternion@Quaternion(axis,-s*math.radians(2.8))
base=meshcoords(body);delta=meshcoords(helper);x,y,z=base.T
mask=np.exp(-((abs(x)-.034)/.031)**6-((z-1.659)/.026)**4)*np.clip((.014-y)/.017,0,1)
delta[:,2]-=.12*(z-1.659)*mask
writecoords(helper,delta)
bpy.context.view_layer.update()

head.location+=head.bone.matrix_local.to_3x3().inverted()@Vector((0,0,-.015))
head.scale.x*=1.026
# Add light and dark grain in the silk at the bottom of each iris, where the
# upper lid does not cover it. Keep the small highlights sharp at portrait scale.
nt=eye.node_tree;t=next(n for n in nt.nodes if n.type=='TEX_IMAGE');t.interpolation='Linear'
for ob in outfit.objects:
    if ob.name.startswith(('白色立领','领结蓝宝石','领结燕尾','双折缎结')):
        ob.location.z-=.018
    if ob.name.startswith(('领结燕尾','双折缎结','领结蓝宝石')):
        ob.location.y-=.035
    if ob.name.startswith(('一字踝带','金色踝扣')):
        ob.location.z+=.069
    if ob.name.startswith(('25_','26_')):ob.hide_render=True;ob.hide_set(True)
bpy.context.view_layer.update()

def folded_bow(name,cx,cy,cz,width,height,depth,mat,bone,reverse=False):
    t,a=np.meshgrid(np.linspace(0,1,61),np.linspace(-np.pi,np.pi,32),indexing='ij')
    for s in (-1,1):
        flare=.28+.72*np.sin(np.pi*t*.62)
        x=cx+s*width*(t-.15*t**6*(1-np.cos(a)))
        y=cy+depth*(.3*t+flare*np.cos(a))+.002*np.cos(t*5)*np.sin(a)
        if reverse:y=cy+depth*(t*.7+flare*np.cos(a))
        z=cz+height*(.37*t+flare*np.sin(a)-.21*t*t)
        sheet(name+'折环 '+str(s),np.stack([x,y,z],-1),mat,bone)
        k,w=np.meshgrid(np.linspace(0,1,55),np.linspace(-1,1,11),indexing='ij')
        x=cx+s*(width*(.14+k*.77)+w*height*(.18+.29*k))
        y=cy+(.067 if reverse else -.012)*k+.003*np.sin(w*np.pi+k*2)*k
        z=cz-(height*(3.85 if reverse else 2.15))*k+.004*k*abs(w)
        sheet(name+'燕尾 '+str(s),np.stack([x,y,z],-1),mat,bone)
folded_bow('围裙背结',0,.138,1.244,.124,.034,.034,pearl,'上半身',True)
hem_bow,b=material('裙摆缎结 · 墨蓝',(.037,.031,.14),.39)
loc,_,_,_=skirtmesh.ray_cast((.176,-.5,1.014),(0,1,0))
if loc:
    folded_bow('裙侧小结',loc.x,loc.y-.014,loc.z,.029,.012,.005,hem_bow,'下半身')
    for ob in outfit.objects:
        if ob.name.startswith('裙侧小结'):
            q=meshcoords(ob);u=vertex_uv(ob)
            if '燕尾' in ob.name:keep=(u[:,0]>.76)&(u[:,0]<.86)
            else:keep=(u[:,0]>.40)&(u[:,0]<.49)
            ob.data.materials.append(bpy.data.materials['淡金扣'])
            for f in ob.data.polygons:
                if keep[f.vertices[0]]:f.material_index=1

# Reattach the button hardware to the fitted placket and retain warm pinhole
# shadows inside the four large buttons, visible even at a slight angle.
bronze,b=material('纽扣暗金内圈',(.17,.075,.027),.37,.46)
for ob in list(outfit.objects):
    if ob.hide_render or not ob.name.startswith('缝制金纽'):continue
    p=ob.matrix_world@Vector(meshcoords(ob).mean(0))
    if p.z>1.33:continue
    a,r=np.meshgrid(np.linspace(0,2*np.pi,45),np.linspace(0,1,5),indexing='ij')
    rad=.0059+.00065*r
    sheet('金扣细圈',np.stack([p.x+rad*np.cos(a),p.y-.0021-.00045*np.sin(r*np.pi),p.z+rad*np.sin(a)],-1),bronze,'上半身')

# A soft shadow catcher gives the full-length studio frame its contact shadow.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.009))
floor=bpy.context.object;floor.name='摄影棚 · 接触阴影';floor.is_shadow_catcher=True

# Shape the balloon and gathered seam relative to the actual fitted sleeve,
# independent of the donor's arm length and shoulder angle.
for s,lr in [(1,'左'),(-1,'右')]:
    sleeve=bpy.data.objects['10_Gathered_sleeve_'+('R' if s==1 else 'L')]
    q=meshcoords(sleeve);zs,ix=np.unique(q[:,2].round(5),return_inverse=True)
    for i,z in enumerate(zs):
        sel=ix==i;f=(zs[-1]-z)/(zs[-1]-zs[0]);ring=q[sel,:2]
        center=.5*(ring.max(0)+ring.min(0));a=np.arctan2(ring[:,1]-center[1],ring[:,0]-center[0])
        factor=np.interp(f,[0,.04,.12,.178,.24,.29,.33,.39,.55,.77,.91,1],[.84,.95,1.15,1.22,1.14,.90,.84,.98,1.05,1.05,1.13,.94])
        wave=.06*np.cos(a*9+f*4)*(np.exp(-((f-.19)/.15)**2)+.6*np.exp(-((f-.88)/.15)**2))
        q[sel,:2]=center+(ring-center)*(factor+wave[:,None]);q[sel,2]+=.0032*np.cos(a*7)*np.sin(np.pi*f)
    writecoords(sleeve,q)
    # Continuous ruched edging follows the true upper sleeve ellipse.
    cap=q[ix==len(zs)-1];center=.5*(cap.max(0)+cap.min(0));rr=.5*np.ptp(cap,axis=0)
    a,w=np.meshgrid(np.linspace(0,2*np.pi,193),np.linspace(0,1,18),indexing='ij')
    ripple=.0022*np.cos(22*a)*w
    pts=np.stack([center[0]+(rr[0]+.002+.004*w+ripple)*np.cos(a),
                  center[1]+(rr[1]+.002+.004*w+ripple)*np.sin(a),
                  center[2]-.001+.012*w+.0015*w*np.sin(22*a)],-1)
    original=bpy.data.objects.get('袖山白褶'+lr)
    if original:original.hide_render=True;original.hide_set(True)
    edge=sheet('抽褶泡袖花边 '+lr,pts,cuffmat,lr+'腕')
    # The pre-fitted sleeve follows the additional shoulder pose through its armature.
    if original:edge.matrix_parent_inverse=original.matrix_parent_inverse.copy()
    t,w=np.meshgrid(np.linspace(0,1,45),np.linspace(0,1,19),indexing='ij')
    x=s*(.002+.032*t+.004*w*t)
    z=1.551-.009*t-.017*w+.005*t*w
    y=np.array([garment_front(xx,zz,-.019) for xx,zz in zip(x.flat,z.flat)]).reshape(t.shape)-.003
    sheet('立领翻折 '+lr,np.stack([x,y,z],-1),cuffmat,'上半身2')

nt=vest.node_tree;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord')
grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=490
grain.inputs['Detail'].default_value=1.5;nt.links.new(tc.outputs['UV'],grain.inputs[0])
bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.095;bump.inputs['Distance'].default_value=.00012
nt.links.new(grain.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],b.inputs['Normal'])
scene.camera.location=(0,-4,1.058);scene.camera.rotation_euler=(Vector((0,0,.918))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.ortho_scale=1.98

# The side elevations show hair between the shoulders and outer curls. Give
# those locks their own depth profiles and turns, independent of the front fan.
sm,b=material('侧后发层 · 蓝紫缎光',(.06,.083,.28),.45);nt=sm.node_tree;tx=texture(sm,'profile-curls.png')
mx=nt.nodes.new('ShaderNodeMixRGB');mx.inputs[0].default_value=.32;mx.inputs[2].default_value=(.038,.053,.21,1)
nt.links.new(tx.outputs[0],mx.inputs[1]);nt.links.new(mx.outputs[0],b.inputs['Base Color'])
nt.links.new(mx.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.09;b.inputs['Anisotropic'].default_value=.34
rows=np.array([117,145,181,205,230,255,279,302,326,349,374,395,409])
near=np.array([1006,997,1002,1009,1006,1000,1007,1016,1033,1043,1059,1085,1104])
far=np.array([1040,1057,1104,1125,1153,1167,1165,1180,1190,1193,1181,1168,1148])
for side in (-1,1):
    for j in range(9):
        f=(j+.45)/9
        profile=near*(1-f)+far*f+7*np.sin(rows*.071+j*.84)
        front=np.array([45,51,72,86,99,117,111,99,116,136,146,140,131])+j*4.1
        front+=np.sin(rows*.061+j*.48)*10
        last=9+j%5
        pts=list(zip(side*front[:last]*.00189,(profile[:last]-966)*.00190,1.847-(rows[:last]-10)*.00190))
        t=np.linspace(0,1,110);mid=guide(pts,t);d=np.gradient(mid,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
        wide=np.cross(d,[1,0,0]);wide/=np.linalg.norm(wide,axis=1)[:,None]
        deep=np.cross(wide,d);a=np.linspace(0,2*np.pi,32)
        wr=np.interp(t,[0,.2,.44,.75,.86,.96,1],[.21,.8,1,.91,.71,.30,.008])*(.031 if j%3 else .039)
        xyz=mid[:,None,:]+wr[:,None,None]*(wide[:,None,:]*np.cos(a)[None,:,None]+deep[:,None,:]*np.sin(a)[None,:,None]*.32)
        ob=sheet('侧后垂卷 %d.%d'%(side,j),xyz,sm,'頭')
        co=meshcoords(ob);ids=np.array([lp.vertex_index for lp in ob.data.loops])
        sx=966+co[:,1]/.00190;sy=10+(1.847-co[:,2])/.00190
        uv=np.stack([(sx-972)/243,1-(sy-65)/365],-1)
        ob.data.uv_layers.active.data.foreach_set('uv',uv[ids].astype('f').ravel())

# Recessed fine seams distinguish the bib pleats from the broad satin vest.
nt=vest.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.57
se=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['UV'],se.inputs[0])
angle=nt.nodes.new('ShaderNodeMath');angle.operation='MULTIPLY_ADD'
nt.links.new(se.outputs[0],angle.inputs[0]);angle.inputs[1].default_value=2*np.pi;angle.inputs[2].default_value=-np.pi
arc=nt.nodes.new('ShaderNodeMath');arc.operation='SINE';nt.links.new(angle.outputs[0],arc.inputs[0])
rate=nt.nodes.new('ShaderNodeMath');rate.operation='MULTIPLY';rate.inputs[1].default_value=109;nt.links.new(arc.outputs[0],rate.inputs[0])
wave=nt.nodes.new('ShaderNodeMath');wave.operation='COSINE';nt.links.new(rate.outputs[0],wave.inputs[0])
tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
mask=nt.nodes.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.35;nt.links.new(tx.outputs[0],mask.inputs[0])
gain=nt.nodes.new('ShaderNodeMath');gain.operation='MULTIPLY';nt.links.new(wave.outputs[0],gain.inputs[0]);nt.links.new(mask.outputs[0],gain.inputs[1])
raised=nt.nodes.new('ShaderNodeBump');raised.inputs['Distance'].default_value=.00038;raised.inputs['Strength'].default_value=.28
nt.links.new(gain.outputs[0],raised.inputs['Height']);nt.links.new(bump.outputs[0],raised.inputs['Normal']);nt.links.new(raised.outputs[0],b.inputs['Normal'])

# Recess the temple locks behind the outer canthus in a true profile. Attach a
# second curved crown surface across the old MMD wig's trimmed front boundary.
for ob in outfit.objects:
    if ob.name.startswith(('颊侧垂落','鬓角细束')):
        q=meshcoords(ob);q[:,1]+=.052*np.exp(-((q[:,2]-1.657)/.084)**4)
        writecoords(ob,q)
q=meshcoords(fringe).reshape(90,221,3);z=q[:,:,2]
w=np.clip((np.abs(q[:,:,0])-.052)/.038,0,1)
q[:,:,1]+=(.053*w**1.45)*np.exp(-((z-1.665)/.056)**4)
q[:,:,2]+=.012*w*np.exp(-((z-1.65)/.040)**2)
drop=np.linspace(0,1,90)[:,None]
temple=np.clip((np.abs(q[:,:,0])-.049)/.031,0,1)
q[:,:,2]+=.046*temple*drop**1.7
q[:,:,0]+=np.sign(q[:,:,0])*.007*temple*np.sin(drop*np.pi*.83)
writecoords(fringe,q.reshape(-1,3))
rim=q[0].copy()
t=np.linspace(0,1,60)[:,None];sx=rim[None,:,0]*(1-.15*t)
sy=rim[None,:,1]+.064*t
sz=rim[None,:,2]-.002+.002*np.sin(t*np.pi)-.043*t**1.4
cap=sheet('头箍下的弧形发顶',np.stack([sx,sy,sz],-1),hair,'頭')
cap.matrix_parent_inverse=fringe.matrix_parent_inverse.copy()
