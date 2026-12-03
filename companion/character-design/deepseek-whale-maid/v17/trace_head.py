"""Register the frontal and profile design to the donor eyes and trace the head groom."""
from pathlib import Path
import bpy
import numpy as np

folder = Path(__file__).parent
group = bpy.data.collections['靛蓝 · 单根发丝']
time = np.linspace(0,1,58)
# Reuse the V16 curve transforms, spline sampling and recessed lock core builder.
# Import those helpers without opening or saving another edition.
import sys
sys.path.insert(0,str(folder.parent/'v16'))
from comb_fringe import ease, spline, ranked, front
palette = np.load(folder/'色卡.npz')
rng = np.random.default_rng(92304)
eye_z = 1.658
front_scale = .00081
height_scale = .00086
side_scale = .00066
stop_x=[127,134,141,148,155,162,165,170,178,183,190,197,202,
        206,211,216,221,225,230,236,243,250,257,265,270]
stop_h=[193,186,172,174,157,135,158,173,179,187,194,194,187,
        194,174,166,159,133,142,155,167,177,177,190,193]

# Each guide records frontal abscissa, profile abscissa, height in the registered
# front drawing, and half width. The two sides of the fringe have different arcs.
guides = [
 [(194,158,63,2),(170,140,69,7),(153,127,83,10),(144,114,104,11),(138,105,129,12),(135,102,152,11),(134,106,174,7),(133,117,192,1)],
 [(202,162,63,2),(221,151,68,7),(233,140,83,10),(244,135,105,12),(251,137,129,13),(254,143,151,11),(261,151,172,7),(265,159,186,1)],
 [(192,146,65,2),(177,120,72,5),(169,101,87,7),(163,87,110,9),(161,78,137,8),(162,78,161,7),(169,86,184,5),(182,104,194,1)],
 [(201,146,63,2),(212,125,70,6),(217,107,91,9),(218,96,116,9),(217,91,142,8),(211,94,163,6),(204,101,185,4),(211,110,194,1)],
 [(195,141,66,2),(187,117,70,8),(183,97,88,15),(190,81,111,20),(195,72,135,20),(197,72,158,16),(195,82,179,10),(185,101,196,1)]]

def read_world(o):
    data = o.data
    a = np.empty((len(data.curves),58,3) if o.type=='CURVES' else (len(data.vertices),3),'f')
    (data.position_data if o.type=='CURVES' else data.vertices).foreach_get('vector' if o.type=='CURVES' else 'co',a.ravel())
    m=np.array(o.matrix_world)
    return a@m[:3,:3].T+m[:3,3]

def write_world(o,q):
    m=np.array(o.matrix_world)
    local=(q-m[:3,3])@np.linalg.inv(m[:3,:3]).T
    if o.type=='CURVES':
        o.data.position_data.foreach_set('vector',local.astype('f').ravel())
        o.data.update_tag()
    else:
        o.data.vertices.foreach_set('co',local.astype('f').ravel());o.data.update()

def fit_crown(q):
    z=q[...,2].copy()
    # Carry the band and the crown together. The maximum compression leaves
    # clearance over the donor skull, whose apex is at 1.786 m.
    q[...,2]-=.023*ease((z-1.687)/.130)
    # The width below the band is present on both frontal temple silhouettes.
    q[...,0]*=1+.040*np.exp(-((z-1.733)/.055)**2)
    return q

def profile_surface(x,height):
    # Rounded forehead-to-bridge silhouette, registered against the profile.
    depths=[-.017,-.035,-.049,-.059,-.067,-.069,-.065,-.050,-.039]
    return spline(np.asarray(depths)[:,None],(height-55)/160)[...,0]+4.3*x*x

def trace_fringe(q):
    for k,stations in enumerate(guides):
        lock=q[k*690:(k+1)*690]
        across=ranked(lock[:,28,0])*2-1
        layer=ranked(lock[:,29,1])-.5
        end=ease((time-.66)/.34)
        trim=.007+.015*(across+.32)**2+rng.uniform(-.002,.014,(len(lock),1))
        x,s,h,width=spline(stations,time-trim*end).transpose(2,0,1)
        # The central locks share their silhouette up to the crossing at the
        # bridge. The brow parting is visible between the curtain and that group.
        if k in (2,3,4):
            width += (3.8 if k==4 else 2.8)*np.sin(time*np.pi)**.80
        x+=across*width
        h+=end*(1.9*np.sin(3*across+.5*k)+1.2*layer)
        # Study projection for depth. Neighboring fibers share a rounded,
        # convex section rather than a stack of flat, opaque cards.
        s+=3.8*across**2+6.6*layer
        shaped=np.stack(((x-197)*front_scale,-.024+(s-139)*side_scale,
                         eye_z+(193-h)*height_scale),axis=-1)
        if k in (2,3):
            # The central fringe is continuous behind the three small crossing
            # tips. End each underlying fiber on the traced hair/skin contour.
            end_x=np.interp(across[:,0],[-1,1],[128,200] if k==2 else [196,269])[:,None]
            end_h=np.interp(end_x,stop_x,stop_h)+rng.normal(0,1.3,(len(lock),1))
            u=time[None,:]
            x=196+(end_x-196)*np.sin(.5*np.pi*u)**.80
            x+=2.6*np.sin(np.pi*u)*(1 if k==2 else -1)
            h=65+(end_h-65)*u
            xx=(x-197)*front_scale
            zz=eye_z+(193-h)*height_scale
            centerline=np.interp(h,[63,78,100,125,150,170,188,198],
                                 [155,116,94,83,82,88,103,109])
            yy=-.024+(centerline-139)*side_scale+6.9*xx**2+.0025*layer
            shaped=np.stack((xx,yy,zz),axis=-1)
            # Two narrow locks cross below the main petal in the original.
            pick=np.arange(len(lock))%5==1
            tip_guides=([(191,67,3),(178,93,6),(176,127,7),(176,158,6),
                         (180,180,4),(191,191,3),(207,195,1)]
                        if k==2 else [(201,66,2),(213,89,6),(220,123,8),
                         (218,153,6),(212,174,4),(202,189,3),(186,197,1)])
            tx,th,tw=spline(tip_guides,time-trim[pick]*end).transpose(2,0,1)
            shaped[pick,:,0]=(tx+across[pick]*tw-197)*front_scale
            shaped[pick,:,2]=eye_z+(193-th)*height_scale
        # The donor cranium and the design have different forehead slopes.
        # Keep the outline bowed, while tucking the underside towards the brow.
        xx,yy,zz=shaped.transpose(2,0,1)
        reference_skin=front(xx,zz)
        approx=np.interp(zz,[1.65,1.67,1.69,1.71,1.73,1.75,1.78],
                         [-.034,-.039,-.042,-.051,-.052,-.047,-.022])+5.7*xx*xx
        surface=np.minimum(reference_skin,approx)
        clearance=(.004 if k in (2,3) else .006)+.0015*(1-across**2)+.001*layer
        yy[:]=np.maximum(np.minimum(yy,surface-clearance),surface-clearance-.007)
        if k in (2,3,4):
            height=193-(zz-eye_z)/height_scale
            outer=profile_surface(xx,height)
            thickness=ease((height-68)/39)
            depth_fraction=(.80+.20*(1-across**2)) if k==4 else (.15+.80*(layer+.5))
            yy[:]+=thickness*depth_fraction*np.minimum(outer-yy,0)
        blend=ease((time-.025)/.30)[None,:,None]
        lock+=(shaped-lock)*blend
        for _ in range(2):
            lock[:,1:-1] = (lock[:,:-2]+2*lock[:,1:-1]+lock[:,2:])*.25
        # A continuous inset across the parted fringe is built below, after
        # all five sections have been traced. Disconnected cores show through
        # the interlocking tips when the camera orbits to a true profile.
        ob=bpy.data.objects[f'发根内衬 · 分缝刘海 {k+4:02d}']
        ob.hide_render=True
        ob.hide_set(True)

def line_fringe():
    # This is the inside of the hair volume. It follows the negative spaces
    # of the drawn fringe and stops before the fine fiber edges.
    u,t=np.meshgrid(np.linspace(0,1,97),np.linspace(0,1,50))
    xe=129+137*u
    he=np.interp(xe,stop_x,stop_h)-7
    x=196+(xe-196)*(.65+.35*np.sin(t*np.pi/2))
    h=85+(he-85)*t
    xx=(x-197)*front_scale
    zz=eye_z+(193-h)*height_scale
    approx=np.interp(zz,[1.65,1.67,1.69,1.71,1.73,1.75,1.78],
                     [-.034,-.039,-.042,-.051,-.052,-.047,-.022])+5.7*xx*xx
    face=np.minimum(front(xx,zz),approx)
    outer=profile_surface(xx,h)
    width=ease((1-np.abs(2*u-1))/.38)
    near=np.minimum(face-.001,face+(outer-face)*width*.78+.0040)
    near+=(face-near)*(.59*ease((t-.88)/.12))
    # Closed, rounded folded underside. The reverse side tends toward the face
    # rather than cutting across the brow as a visible straight card edge.
    lining=np.stack((xx,near,zz),axis=-1)
    reverse=lining.copy();reverse[:,:,1]=face+.0006;reverse[:,:,2]+=.0013
    points=np.concatenate((lining,reverse[::-1]),axis=0)
    i=np.arange(points.shape[0]*points.shape[1]).reshape(points.shape[:2])
    j=np.roll(i,-1,axis=0)
    faces=np.stack((i[:,:-1],j[:,:-1],j[:,1:],i[:,1:]),axis=-1).reshape(-1,4)
    cap=bpy.data.objects['靛色发根衬底'];m=np.array(cap.matrix_world)
    geo=bpy.data.meshes.new('刘海 · 内侧发束')
    local=(points.reshape(-1,3)-m[:3,3])@np.linalg.inv(m[:3,:3]).T
    geo.from_pydata(local.tolist(),[],faces.tolist());geo.update()
    geo.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    uv=np.stack((u,1-t),axis=-1)
    uv=np.concatenate((uv,uv[::-1])).reshape(-1,2)
    geo.uv_layers.new().data.foreach_set('uv',uv[faces].astype('f').ravel())
    mat=bpy.data.materials.new('刘海 · 内侧靛蓝');mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.074,.089,.29,1)
    bs.inputs['Roughness'].default_value=.60
    # Use the same strand-directional blue pigment inside the lock. The
    # underside of a parted fringe is visible when viewed from the side.
    from struct import pack
    from zlib import crc32,compress
    uu,tt=np.meshgrid(np.linspace(0,1,640),np.linspace(0,1,256))
    endx=129+137*uu
    px=196+(endx-196)*(.65+.35*np.sin(tt*np.pi/2))
    ph=85+(np.interp(endx,stop_x,stop_h)-7-85)*tt
    rgb=palette['front'][np.rint(ph).astype(int),np.rint(px).astype(int),:3].astype(float)
    rgb*= (.91+.041*np.sin(uu*1880+.9*np.sin(tt*5))+.023*np.cos(uu*694+tt))[...,None]
    rgb=np.uint8(np.clip(rgb,0,255))
    def chunk(tag,body):
        return pack('>I',len(body))+tag+body+pack('>I',crc32(tag+body)&0xffffffff)
    file=folder.parent/'work/tmp/reference-fringe-lining.png'
    file.write_bytes(bytes.fromhex('89504e470d0a1a0a')+
                     chunk(b'IHDR',pack('>IIBBBBB',640,256,8,2,0,0,0))+
                     chunk(b'IDAT',compress(b''.join(b'\0'+row.tobytes() for row in rgb)))+
                     chunk(b'IEND',b''))
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(file),check_existing=False);tex.image.pack()
    mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    geo.materials.append(mat)
    ob=bpy.data.objects.new(geo.name,geo);group.objects.link(ob)
    ob.parent=cap.parent;ob.parent_type=cap.parent_type;ob.parent_bone=cap.parent_bone
    ob.matrix_parent_inverse=cap.matrix_parent_inverse.copy()
    ob['试衣可见']=ob['着装可见']=True

def trace_cowlick(q):
    # The large open hook is visible both to the left of the front crown and
    # in front of the side crown. The middle of the arc is above the crop.
    stations=[(196,162,63),(192,157,31),(183,146,1),(163,125,-20),
              (138,98,-29),(101,66,-22),(67,38,-1),(41,19,29),
              (24,12,65),(23,19,89),(34,33,102),(54,53,98)]
    path=spline(stations,time)
    x,s,h=path.T
    z=eye_z+(193-h)*height_scale
    z-=.010*np.sin(np.pi*time)**.72
    crest_y=-.024+(s-139)*side_scale*.90-.011*(1-ease(time/.54))
    mean=np.stack(((x-197)*front_scale*.91,crest_y,z),axis=-1)
    scatter=q-q.mean(axis=0)
    q[:]=mean[None]+scatter*.67

def color_fibers(o,q):
    # Sample pigment along the real 3D fibers. The mask-building step excludes
    # skin, brows, eyes, hair ornaments and the portrait background.
    x,y,z=q.transpose(2,0,1)
    fx=197+x/front_scale
    fy=193-(z-eye_z)/height_scale
    sx=139+(y+.024)/side_scale
    sy=189-(z-eye_z)/.00084
    def lookup(img,u,v):
        u=np.clip(u,0,img.shape[1]-1.001);v=np.clip(v,0,img.shape[0]-1.001)
        i,j=u.astype(int),v.astype(int)
        a,b=(u%1)[...,None],(v%1)[...,None]
        return (1-b)*((1-a)*img[j,i]+a*img[j,i+1])+b*((1-a)*img[j+1,i]+a*img[j+1,i+1])
    azimuth=np.arctan2(np.abs(x),.025-y)
    weight=ease((azimuth-.58)/1.08)[...,None]
    dye=(lookup(palette['front'],fx,fy)*(1-weight)+lookup(palette['side'],sx,sy)*weight)/255
    rgb=dye[:,:,:3]
    blend=ease((z-1.46)/.14)
    if o.name.startswith('鲸须'):
        rgb[:]=[.39,.48,.80]
    else:
        blend *= dye[:,:,3]*.87
    if '颈侧湖蓝' in o.name:
        # The long sections pass a light blue streak over either side of the collar.
        amount=ease((1.632-z)/.08)
        swatch=palette['side'][314:326,150:161,:3].mean(axis=(0,1))/255
        rgb[:]=rgb*(1-amount[...,None]) + np.maximum(swatch,[.28,.45,.73])*amount[...,None]
        blend=np.maximum(blend,.84*amount)
    rgba=np.empty((*x.shape,4),'f')
    rgba[:,:,:3]=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    rgba[:,:,3]=blend
    attr=o.data.attributes.new('ReferenceFiber','FLOAT_COLOR','POINT')
    attr.data.foreach_set('color',rgba.ravel())

for o in group.objects:
    if o.type!='CURVES' or o.hide_render: continue
    q=fit_crown(read_world(o))
    if o.name.startswith('刘海'):trace_fringe(q)
    if o.name.startswith('鲸须'):trace_cowlick(q)
    if o.name.startswith('鬓角 · 耳前垂丝') or o.name.startswith('鬓边与'):
        # The two tips in profile end at roughly 225 and 245 on the drawing.
        pieces=[q] if o.name.startswith('鬓角') else [q[2130:2350],q[4480:4700]]
        for piece in pieces:
            taper=ease((time-.62)/.38)
            piece[:,:,2]+=(.013 if len(piece)==780 else .012)*taper
            piece[:,:,0]-=np.sign(piece[:,:,0])*.002*taper
    write_world(o,q)
    color_fibers(o,q)

# Carry the original cap, forehead continuation and band with their overlying roots.
line_fringe()
for name in ['靛色发根衬底','刘海下 · 额顶延续面','前倾褶边发箍','发箍缎面包边']:
    o=bpy.data.objects[name]
    q=read_world(o);old_z=q[...,2].copy()
    fit_crown(q)
    if name=='前倾褶边发箍':
        q[...,2]+=.009*ease((old_z-1.785)/.041)
    write_world(o,q)

for mat in {o.data.materials[0] for o in group.objects if o.type=='CURVES' and not o.hide_render}:
    tree=mat.node_tree
    hair=next(n for n in tree.nodes if n.type=='BSDF_HAIR_PRINCIPLED')
    orig=hair.inputs['Color'].links[0].from_socket
    dye=tree.nodes.new('ShaderNodeAttribute');dye.attribute_name='ReferenceFiber'
    mix=tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(dye.outputs['Alpha'],mix.inputs[0]);tree.links.new(orig,mix.inputs[1])
    tree.links.new(dye.outputs['Color'],mix.inputs[2]);tree.links.new(mix.outputs[0],hair.inputs['Color'])

bpy.context.scene['眉眼版本']='V17 · 蓝发正侧设定'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'深蓝鲸女仆·设定发型.blend'),compress=True)
