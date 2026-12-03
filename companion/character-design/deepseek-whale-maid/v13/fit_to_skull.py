"""Conform the V12 groom and its supports to the evaluated donor head in metres."""
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

out = Path(__file__).resolve().parent
group = bpy.data.collections['靛蓝 · 单根发丝']
cap = bpy.data.objects['靛色发根衬底']
body = bpy.data.objects['小可爱 · 原始身体及表情']
head = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
skull = BVHTree.FromPolygons([head.matrix_world @ v.co for v in head.data.vertices],
    [p.vertices[:] for p in head.data.polygons if p.material_index in (0,103)])
center = np.array([0., .027, 1.681])
# Correspondence field in the dressed pose. The forehead and occiput meet
# across a UV seam, so sample their union rather than their bounding box.
az = np.radians(np.arange(-180,180))
elev = np.radians(np.arange(-25,91))
a,e = np.meshgrid(az,elev)
rays = np.stack((np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)),-1)
surface = np.array([skull.ray_cast(center,d)[3] or np.nan for d in rays.reshape(-1,3)]).reshape(a.shape)
for row in surface:
    valid = np.flatnonzero(np.isfinite(row))
    row[:] = np.interp(np.arange(len(row)),valid,row[valid],period=len(row))
for _ in range(2):
    padded = np.pad(surface,((1,1),(0,0)),mode='edge')
    surface = (4*surface+np.roll(surface,1,1)+np.roll(surface,-1,1)+padded[2:]+padded[:-2])/8

# V9's original hair guides and inset cap use this ellipsoid in head-bone space.
mw=np.array(cap.matrix_world)
ell_center = mw[:3,:3] @ [-.004,.032,1.688] + mw[:3,3]
ell_axes = mw[:3,:3] @ np.diag([.103*.971,.101*.966,.113*.972])
inv_axes = np.linalg.inv(ell_axes)
origin = inv_axes @ (center-ell_center)
def smooth(t):
    t = np.clip(t,0,1)
    return t*t*(3-2*t)

def coordinate(p):
    vec = p-center
    r = np.linalg.norm(vec,axis=-1)
    direction = vec/np.maximum(r[...,None],1e-8)
    angle = np.degrees(np.arctan2(direction[...,0],-direction[...,1]))
    elevation = np.degrees(np.arcsin(direction[...,2].clip(-1,1)))
    u = (angle+180)%360
    v = (elevation+25).clip(0,len(elev)-1.00001)
    i,j = u.astype(int)%360,v.astype(int)
    s,t = u%1,v-j
    f = (1-t)*((1-s)*surface[j,i]+s*surface[j,(i+1)%360])+t*((1-s)*surface[j+1,i]+s*surface[j+1,(i+1)%360])
    d = direction @ inv_axes.T
    aa = (d*d).sum(-1)
    b = d @ origin
    ref = (-b+np.sqrt(np.maximum(0,b*b-aa*(origin@origin-1))))/aa
    return direction,r,f,ref,angle

def fit(p, is_cap=False):
    d,r,skin,ref,angle=coordinate(p)
    front = 1-smooth((np.abs(angle)-65)/65)
    front += (1-front)*smooth((d[...,2]-.82)/.17)
    amount = smooth((p[...,2]-1.620)/.055)
    # The long hair outside the head retains its free fall and volume.
    shell = np.maximum(.001,ref-skin)
    clearance = r-skin
    target = .0012 + .0028*(1-front)
    delta = np.maximum(0,shell-target)*np.clip(clearance/shell,0,1)
    if is_cap:
        # Bury the frontal backing in the actual cranium; from below the
        # part now ends on forehead skin even where wind uncovers the rim.
        delta += .0038*front
    return p-d*(amount*delta)[...,None]

def apply(obj):
    curves=obj.type=='CURVES'
    data=obj.data
    items=data.position_data if curves else data.vertices
    attr='vector' if curves else 'co'
    points=np.empty((len(items),3),'f')
    items.foreach_get(attr,points.ravel())
    matrix=np.array(obj.matrix_world)
    world=points@matrix[:3,:3].T+matrix[:3,3]
    new=fit(world,obj==cap)
    if curves and obj.name.startswith(('冠发','刘海')):
        old=world.reshape(-1,58,3)
        new=new.reshape(old.shape)
        direction,r,skin,*_=coordinate(new[:,0])
        root_depth=r-skin
        # The first section starts at its follicle and gradually rises into the lock.
        offset=direction*np.maximum(0,root_depth-.00045)[:,None]
        new-=offset[:,None,:]*(1-smooth(np.arange(58)/18))[None,:,None]
        if obj.name.startswith('刘海'):
            # Keep loft over the forehead, with a shallower arc through the
            # free section so an upward sightline cannot reach behind the roots.
            shaft,radius,base,*_=coordinate(new)
            new-=shaft*(.68*np.maximum(0,radius-base-.003))[...,None]
        _,a,b,*_=coordinate(old[:,0]);_,c,d,*_=coordinate(new[:,0])
        print('root mm',obj.name,np.quantile(1000*(a-b),[.1,.5,.9]),np.quantile(1000*(c-d),[.1,.5,.9]),flush=True)
        new=new.reshape(-1,3)
    if obj.name.startswith('宝蓝耳结'):
        anchor=np.array([np.sign(world[:,0].mean())*.091,.004,1.698])
        new=world+(fit(anchor)-anchor)
    local=(new-matrix[:3,3])@np.linalg.inv(matrix[:3,:3]).T
    items.foreach_set(attr,local.astype('f').ravel())
    if not curves:data.update()
for obj in group.objects:
    if obj.type in ('MESH','CURVES') and not obj.hide_render and not obj.name.startswith('发根内衬'):
        apply(obj)

# Once the fringe is bound to the scalp, the widely spaced V12 guide cores
# would put rigid undersides between the skin and the fine moving strands.
for obj in group.objects:
    if obj.name.startswith('发根内衬'):
        obj['试衣可见'] = obj['着装可见'] = False
        obj.hide_render = True
        obj.hide_set(True)
for obj in bpy.context.scene.objects:
    if obj.name.startswith(('前倾褶边发箍','发箍缎面包边','宝蓝耳结')) and not obj.hide_render:
        apply(obj)
scene=bpy.context.scene
scene['眉眼版本']='V13 · 按原头骨贴合发根'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'深蓝鲸女仆·颅形贴合.blend'),compress=True)
