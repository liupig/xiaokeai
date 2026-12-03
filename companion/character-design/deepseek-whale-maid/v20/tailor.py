"""Fit the yoke and collar on the posed donor; dress the V19 sleeves and skirt."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

folder=Path(__file__).resolve().parent
dg=bpy.context.evaluated_depsgraph_get()
body=bpy.data.objects['小可爱 · 原始身体及表情']
arm=bpy.data.objects['衣装跟随骨架']
pieces=bpy.data.collections['深蓝 · 上衣裁片']
cn=np.array([0.,.052])
tau=2*np.pi

def positions(obj):
    e=obj.evaluated_get(dg)
    return np.array([e.matrix_world @ v.co for v in e.data.vertices])
def support(objects):
    points=[];tri=[]
    for obj in objects:
        mesh=obj.evaluated_get(dg).data
        xyz=positions(obj)
        mesh.calc_loop_triangles()
        idx=np.array([f.vertices[:] for f in mesh.loop_triangles])
        keep=np.ones(len(idx),bool)
        if obj==body:
            keep=np.array([f.material_index in (30,70) for f in mesh.loop_triangles])
        mid=xyz[idx].mean(axis=1)
        keep &= (mid[:,2]>1.475)&(mid[:,2]<1.585)&(abs(mid[:,0])<.135)
        tri.extend((idx[keep]+len(points)).tolist())
        points.extend(xyz.tolist())
    return BVHTree.FromPolygons(points,tri,all_triangles=True)

upper=[o for o in pieces.objects if o.name.startswith(('侧身与肩桥','袖窿侧片','白胸襟 · 纵向','胸襟 · 白色门襟'))]
surface=support([body]+upper)
skin=support([body])
chest=arm.pose.bones['Chest']
to_rest=np.linalg.inv(np.array(arm.matrix_world @ chest.matrix @ chest.bone.matrix_local.inverted()))

def xyz(a,r,z):
    return np.stack([cn[0]+r*np.sin(a),cn[1]-r*np.cos(a),np.broadcast_to(z,np.shape(a))],axis=-1)
def drape(q,gap,torso=surface,relax=False):
    # Cast up and away from the torso to handle both the throat and the shoulder slope.
    flat=q.reshape(-1,3)
    d=np.column_stack([flat[:,:2]-cn,np.zeros(len(flat))])
    d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-8)
    d[:,:2]*=.62;d[:,2]=.785
    out=[]
    for pt,n in zip(flat,d):
        hit,normal,_,_=torso.ray_cast(pt+.064*n,-n,.13)
        offset=0
        if hit is not None:
            dot=abs(np.dot(n,normal))
            offset=np.dot(np.asarray(hit)-pt,n)+gap/max(.50,dot)
            offset=max(-.009 if relax else 0.,offset)
        out.append(pt+offset*n)
    return np.array(out).reshape(q.shape)
def set_points(obj,q):
    rest=q.reshape(-1,3)@to_rest[:3,:3].T+to_rest[:3,3]
    assert len(rest)==len(obj.data.vertices)
    obj.data.vertices.foreach_set('co',rest.astype('f').ravel())
    obj.data.update()

def panel(name,q,mat):
    h,w=q.shape[:2];ind=np.arange(h*w).reshape(h,w)
    faces=np.stack([ind[:-1,:-1],ind[1:,:-1],ind[1:,1:],ind[:-1,1:]],axis=-1).reshape(-1,4)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(np.zeros((h*w,3)).tolist(),[],faces.tolist())
    mat0=mat if isinstance(mat,list) else [mat]
    for m in mat0:mesh.materials.append(m)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    obj=bpy.data.objects.new(name,mesh);pieces.objects.link(obj)
    obj.parent=arm
    obj['试衣可见']=False;obj['着装可见']=True
    obj.vertex_groups.new(name='Chest').add(list(range(h*w)),1,'REPLACE')
    mod=obj.modifiers.new('衣装随动','ARMATURE');mod.object=arm
    set_points(obj,q)
    return obj

def grid(h,w,left,right):
    return np.meshgrid(np.linspace(0,1,h),np.linspace(left,right,w),indexing='ij')

def collar_line(a,outer):
    f=np.maximum(0,np.cos(a));back=np.maximum(0,-np.cos(a))
    if outer:
        r=.069+.024*f**3-.010*back
        z=1.538-.032*f**2+.005*back
    else:
        r=.038+.004*f+.001*back
        z=1.561-.020*f**2+.005*back
    return xyz(a,r,z)
# A regular seam surface bridges discontinuities between the bodice, neck and
# shoulders. Smooth the clearance along and across the grain before cutting
# individual pieces, otherwise every hidden panel edge prints through the collar.
row,theta=grid(57,217,-np.pi,np.pi)
row=row[:,:-1]*1.4-.12;theta=theta[:,:-1]
neck=collar_line(theta,False);hem=collar_line(theta,True)
base=neck+(hem-neck)*row[...,None]
direction=np.stack((.62*np.sin(theta),-.62*np.cos(theta),np.full_like(theta,.785)),axis=-1)
demand=((drape(base,.002)-base)*direction).sum(axis=-1)
shell=demand.copy()
for _ in range(32):
    p=np.pad(shell,((1,1),(0,0)),mode='edge')
    mean=(p[:-2]+p[2:]+np.roll(shell,1,1)+np.roll(shell,-1,1))/4
    shell=np.maximum(demand,mean)
for _ in range(4):
    p=np.pad(shell,((1,1),(0,0)),mode='edge')
    shell=(2*shell+p[:-2]+p[2:]+np.roll(shell,1,1)+np.roll(shell,-1,1))/6
def fall(a,t,extra=0):
    ai=((a+np.pi)%tau)*216/tau
    ti=np.clip((t+.12)*56/1.4,0,55.9999)
    i=ai.astype(int)%216;j=ti.astype(int);i1=(i+1)%216
    u=ai-np.floor(ai);v=ti-j
    height=(1-v)*((1-u)*shell[j,i]+u*shell[j,i1])+v*((1-u)*shell[j+1,i]+u*shell[j+1,i1])
    n=np.stack((.62*np.sin(a),-.62*np.cos(a),np.full_like(a,.785)),axis=-1)
    q=collar_line(a,False)*(1-t[...,None])+collar_line(a,True)*t[...,None]
    return q+n*(height+.0015+extra)[...,None]

# The upper bodice previously ended outside the bottom of the separate collar.
# Bridge its actual cut edge to the collar, including the back of each shoulder.
rim=[]
for o in upper:
    if o.name.startswith('侧身与肩桥') or (o.name.startswith('袖窿侧片') and 'True' in o.name):
        width=104 if o.name.startswith('袖窿') else 50
        rim.extend(positions(o).reshape(-1,width,3)[-1])
rim=np.array(rim)
az=np.arctan2(rim[:,0]-cn[0],cn[1]-rim[:,1])
t,a=grid(28,217,-np.pi,np.pi)
cut=np.stack([np.interp(a,az,rim[:,k],period=tau) for k in range(3)],axis=-1)
inside=fall(a,np.full_like(a,.09),-.0012)
foundation=drape(cut+(inside-cut)*t[...,None],.0011)
# Slight overlap at the join covers the upper lip of the stitch line.
foundation[0]=cut[0]
yoke=panel('V20 · 肩颈过肩',foundation,[bpy.data.materials['靛青 · 哑光斜纹'],bpy.data.materials['珍珠白 · 密褶细棉']])
mid=(foundation[:-1,:-1]+foundation[1:,1:])*.5
white=(abs(mid[:,:,0])<.030)&(mid[:,:,1]<.006)
yoke.data.polygons.foreach_set('material_index',white.astype('i').ravel())

t,a=grid(24,128,-np.pi,np.pi)
stand=bpy.data.objects['象牙白 · 立领']
stand_shape=fall(a,.36-.43*t)
# Turn the upper allowance inward until it actually meets the neck. The outer
# fold remains further out and can keep its roll without exposing the hair behind it.
def neck_edge(height,angles,gap):
    outline=[]
    for z,angle in zip(height,angles):
        d=np.array([np.sin(angle),-np.cos(angle),0])
        start=np.r_[cn,z]
        hit,n,_,_=skin.ray_cast(start+.115*d,-d,.115)
        if hit is None:raise ValueError(('open neck section',angle,z))
        outline.append(np.asarray(hit)+d*(gap/max(.48,abs(np.array(n)@d))))
    return np.array(outline)
edge=neck_edge(stand_shape[-1,:,2],a[-1],.0018)
blend=np.clip((t-.36)/.64,0,1)
blend=blend*blend*(3-2*blend)
stand_shape+=blend[...,None]*(edge-stand_shape[-1])[None,:,:]
set_points(stand,stand_shape)
inner=neck_edge(edge[:,2]-.005,a[-1],.00135)
turn=np.linspace(0,1,7)[:,None,None]
return_shape=edge*(1-turn)+inner*turn
facing=panel('V20 · 领座内折边',return_shape,bpy.data.materials['珍珠白 · 密褶细棉'])

# Follow the donor's actual neck deformation at the throat, blending to the
# chest at the seam. Copy the underlying skin weights around the inner ring.
from mathutils.kdtree import KDTree
from mathutils import Matrix
donor_rig=bpy.data.objects['小可爱 · 原始骨架']
pose=donor_rig.pose.bones
chest_name=next(c.subtarget for c in chest.constraints if getattr(c,'subtarget',''))
coords=positions(body);near=KDTree(len(coords))
skin_ids={int(i) for poly in body.evaluated_get(dg).data.polygons if poly.material_index in (30,70)
          for i in poly.vertices if 1.49<coords[i,2]<1.59}
for i in skin_ids:near.insert(coords[i],i)
near.balance()
donor_verts=body.evaluated_get(dg).data.vertices
ring_weights=[]
for pt in edge:
    w={}
    for _,i,dist in near.find_n(pt,5):
        for g in donor_verts[i].groups:
            name=body.vertex_groups[g.group].name
            if name in pose:w[name]=w.get(name,0)+g.weight/(.0005+dist)**2
    sw=sum(w.values())
    ring_weights.append({n:k/sw for n,k in w.items()})
def neck_bind(o,points,follow):
    o.parent=None;o.matrix_world=Matrix.Identity(4)
    o.modifiers[0].object=donor_rig;o.vertex_groups.clear()
    D={n:np.array(donor_rig.matrix_world@pose[n].matrix@pose[n].bone.matrix_local.inverted()@donor_rig.matrix_world.inverted()) for n in {chest_name}|set.union(*(set(v) for v in ring_weights))}
    groups={n:o.vertex_groups.new(name=n) for n in D}
    rest=[]
    for i,pt in enumerate(points.reshape(-1,3)):
        r,c=divmod(i,points.shape[1]);f=follow[r,c]
        w={n:v*f for n,v in ring_weights[c].items()}
        w[chest_name]=w.get(chest_name,0)+1-f
        top=sorted(((v,n) for n,v in w.items() if v>1e-5),reverse=True)[:4]
        total=sum(v for v,n in top);matrix=np.zeros((4,4))
        for value,n in top:
            weight=value/total;groups[n].add([i],weight,'REPLACE');matrix+=weight*D[n]
        rest.append(np.linalg.solve(matrix[:3,:3],pt-matrix[:3,3]))
    o.data.vertices.foreach_set('co',np.array(rest,'f').ravel());o.data.update()
neck_bind(stand,stand_shape,blend)
neck_bind(facing,return_shape,np.ones(return_shape.shape[:2]))
# An ivory underlap joins the two points to the existing pleated bib, including
# the portion visible edge-on behind the bow.
bib=positions(bpy.data.objects['白胸襟 · 纵向细褶']).reshape(108,215,3)
u=np.linspace(0,1,71)
lower=bib[-4,np.rint(u*180+17).astype(int)].copy()
lower[:,1]-=.0003
t,a=grid(32,71,-.68,.68)
upper_edge=fall(a[0],np.full(71,.12),-.001)
insert=(1-t[...,None])*lower+t[...,None]*upper_edge
insert=drape(insert,.0022)
insert[:,:,1]-=.0020*np.sin(np.pi*t)
panel('V20 · 领下白色搭襟',insert,bpy.data.materials['珍珠白 · 密褶细棉'])
# The turn-down collar shares a fold line and each leaf ends in a long front point.
for s in [-1,1]:
    t,u=grid(32,57,0,1)
    a=s*((.024+.16*t)*(1-u)+np.pi*u)
    # The collar points sit to either side of the pin. The long perimeter
    # sweeps cleanly upward at the shoulder and runs to the nape.
    tip=np.maximum(0,1-abs(u-.078)/.118)
    reach=.06+t*(.64+.43*tip+.12*np.cos(np.pi*u))
    q=fall(a,reach,.0025+.0018*np.sin(np.pi*t))
    name='翻领尖 '+str(s);set_points(bpy.data.objects[name],q)
    edge=q[-1]
    tangent=np.gradient(edge,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    side=np.cross(tangent,[0,0,1]);side/=np.linalg.norm(side,axis=1)[:,None]
    up=np.cross(tangent,side)
    ang=np.linspace(0,tau,10)[None,:,None]
    roll=edge[:,None,:]+.00082*(np.cos(ang)*side[:,None,:]+np.sin(ang)*up[:,None,:])
    rolled=bpy.data.objects['翻领压边 '+str(s)]
    rolled.data.materials[0]=bpy.data.materials['淡紫灰 · 压线']
    set_points(rolled,roll)

def textile(kind,name):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    tree=mat.node_tree;bs=tree.nodes['Principled BSDF']
    albedo=bpy.data.images.load(str(folder/(kind+'-color.png')));albedo.pack()
    detail=bpy.data.images.load(str(folder/(kind+'-finish.png')));detail.colorspace_settings.name='Non-Color';detail.pack()
    dye=tree.nodes.new('ShaderNodeTexImage');dye.image=albedo
    tree.links.new(dye.outputs['Color'],bs.inputs['Base Color'])
    sample=tree.nodes.new('ShaderNodeTexImage');sample.image=detail
    channels=tree.nodes.new('ShaderNodeSeparateColor');tree.links.new(sample.outputs['Color'],channels.inputs[0])
    rough=.78 if kind=='sleeve' else .79
    for channel,socket,factor in [('Green','Roughness',rough),('Blue','Metallic',.36)]:
        multiply=tree.nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY';multiply.inputs[1].default_value=factor
        tree.links.new(channels.outputs[channel],multiply.inputs[0]);tree.links.new(multiply.outputs[0],bs.inputs[socket])
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00012;bump.inputs['Strength'].default_value=.16
    tree.links.new(channels.outputs['Red'],bump.inputs['Height']);tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    bs.inputs['Sheen Weight'].default_value=.30
    anisotropy=next((socket for socket in bs.inputs if socket.name in ('Anisotropic','Anisotropic IOR Level','Anisotropic Weight')),None)
    if anisotropy:anisotropy.default_value=.26
    mat['woven_detail']=detail
    mat['woven_finish']=json.dumps(dict(roughness=rough,metalness=.36,bump=.00028,anisotropy=.28,sheen=.26,
        sheenTint='#a6b0dc',sheenRough=.61,coat=.012,coatRough=.59,specular=.38,env=.30,fill=.025))
    return mat

def dress(obj,h,w,mat,sleeve):
    mesh=obj.data
    attr=mesh.color_attributes.get('面料明暗')
    if attr:mesh.color_attributes.remove(attr)
    ids=np.array([l.vertex_index for l in mesh.loops])
    row,col=np.divmod(ids,w)
    assert len(mesh.vertices)==h*w
    uv=mesh.uv_layers.active or mesh.uv_layers.new(name='裁片经纬')
    v=row/(h-1)
    uv.data.foreach_set('uv',np.stack([col/(w-1),v if sleeve else 1-v],axis=1).astype('f').ravel())
    mesh.materials[0]=mat;mesh.update()
satin=textile('sleeve','潮纹提花 · 灯笼袖')
for side in ('R','L'):dress(bpy.data.objects['分段灯笼袖 '+side],112,129,satin,True)
dress(bpy.data.objects['02_钟形外裙'],125,221,textile('skirt','潮纹织锦 · 外裙'),False)
bpy.context.view_layer.update()
for name in ['象牙白 · 立领','翻领尖 -1','翻领尖 1']:
    obj=bpy.data.objects[name];q=positions(obj);obj.data.calc_loop_triangles()
    tri=np.array([f.vertices[:] for f in obj.data.loop_triangles])
    distances=[]
    for pt in np.vstack((q,q[tri].mean(axis=1))):
        hit,normal,_,_=skin.find_nearest(pt);distances.append((pt-np.array(hit))@np.array(normal))
    print(name,'skin clearance mm',np.round(np.percentile(distances,[0,1,50,100])*1000,2),flush=True)
bpy.context.scene['眉眼版本']='V20 · 潮纹织锦与合体翻领'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'深蓝鲸女仆·潮纹织锦.blend'),compress=True)
