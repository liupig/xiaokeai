"""Sculpt the short cheek layers and longer ear-front sections from both design views."""
from pathlib import Path
import math
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

out=Path(__file__).resolve().parent
scene=bpy.context.scene
group=bpy.data.collections['靛蓝 · 单根发丝']
cap=bpy.data.objects['靛色发根衬底']
rng=np.random.default_rng(25750)
steps=58
t=np.linspace(0,1,steps)
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def unit(q):
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-10)
def spline(points,time):
    p=np.asarray(points);value=np.clip(time,0,1)*(len(p)-1)
    i=np.minimum(value.astype(int),len(p)-2);a=(value-i)[...,None]
    p0,p1,p2,p3=p[np.maximum(i-1,0)],p[i],p[i+1],p[np.minimum(i+2,len(p)-1)]
    return .5*(2*p1+(-p0+p2)*a+(2*p0-5*p1+4*p2-p3)*a*a+(-p0+3*p1-3*p2+p3)*a*a*a)

# Width in the frontal crop, depth in the profile crop and common height,
# registered to the model's eye line and chin. Each bank controls a real edge.
def from_drawing(rows,side):
    f,s,h=np.array(rows).T
    return np.stack((side*f*.000755, -.024+(s-143)*.00073, 1.658-(h-193)*.000815),axis=1)
inner=[(15,159,24),(36,142,57),(52,129,95),(62,135,130),(67,149,164),
       (69,157,191),(67,160,209),(62,155,226),(54,148,237),(46,144,242)]
outer=[(18,166,23),(59,172,54),(85,182,89),(100,199,124),(105,215,156),
       (109,220,186),(102,210,207),(86,194,225),(68,170,237),(49,144,242)]
long_inner=[(51,205,80),(76,209,127),(89,216,176),(86,212,218),(80,202,259),
            (73,194,297),(76,177,331),(85,155,358),(108,135,382),(117,119,399)]
long_outer=[(57,217,79),(88,232,125),(104,240,172),(105,232,214),(95,226,257),
            (92,217,297),(91,201,333),(105,183,358),(121,154,382),(117,119,399)]
# Above the jaw, project clearance against the actual donor head. A straight
# line between the two silhouettes would run through the sides of the cheeks.
body=bpy.data.objects['小可爱 · 原始身体及表情'].evaluated_get(bpy.context.evaluated_depsgraph_get())
skull=BVHTree.FromPolygons([body.matrix_world@v.co for v in body.data.vertices],
    [p.vertices[:] for p in body.data.polygons if p.material_index in (0,103)])
center=np.array([0.,.027,1.681])
az,el=np.meshgrid(np.radians(np.arange(-180,180)),np.radians(np.arange(-65,91)))
directions=np.stack((np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)),-1)
skin=np.array([skull.ray_cast(center,ray)[3] or np.nan for ray in directions.reshape(-1,3)]).reshape(el.shape)
for j,row in enumerate(skin):
    valid=np.flatnonzero(np.isfinite(row))
    row[:]=np.interp(np.arange(360),valid,row[valid],period=360) if len(valid) else .06
def clear_head(pts):
    vec=pts-center;dir=unit(vec)
    u=(np.degrees(np.arctan2(dir[...,0],-dir[...,1]))+180)%360
    v=(np.degrees(np.arcsin(dir[...,2].clip(-1,1)))+65).clip(0,154.999)
    i,j=u.astype(int),v.astype(int);s,h=u%1,v%1
    r=(1-h)*((1-s)*skin[j,i]+s*skin[j,(i+1)%360])+h*((1-s)*skin[j+1,i]+s*skin[j+1,(i+1)%360])
    delta=np.maximum(0,r+.0022-np.linalg.norm(vec,axis=-1))*smooth((pts[...,2]-1.584)/.028)
    return pts+dir*delta[...,None]

def comb(n,side,kind):
    long=kind in ('long','neck')
    a=from_drawing(long_inner if long else inner,side);b=from_drawing(long_outer if long else outer,side)
    if long:
        # Sweep forward over the sloping bodice. At the final section the
        # fabric is 74 mm forward of the rig origin in the dressed pose.
        extension=np.array([0,0,0,0,0,.001,.005,.012,.024,.030])
        a[:,2]-=extension;b[:,2]-=extension
        front=np.array([0,0,0,0,0,0,.004,.015,.029,.045])
        a[:,1]-=front;b[:,1]-=front
        a[-1,0]+=.004*side;b[-1]=a[-1]
    else:
        a[4:8,0]+=side*np.array([.0015,.0031,.0026,.0015])
        a[-1,0]+=.0023*side
    bend=np.sin(np.linspace(0,np.pi,len(a)))
    if kind=='lower':
        a[:,1]+=.008;b[:,1]+=.013;a[:,0]+=.004*side;b[:,0]+=.004*side
        a[-3:,2]+=[.002,.005,.006];b[-3:,2]+=[.002,.005,.006]
        a[-1,0]+=.004*side;b[-1]=a[-1]
    if kind=='tip':
        a[:,0]-=.001*side;b=a+(b-a)*.53
        a[:,1]-=.002;b[:,1]-=.002
        a[-1,0]-=.002*side;b[-1]=a[-1]
        a[-3:,2]+=[.002,.003,.003];b[-3:,2]+=[.002,.003,.003]
    if kind=='neck':
        width=b-a
        a+=.16*width;b-=.12*width
        a[:,1]+=.009;b[:,1]+=.012
        a[-4:,0]+=side*np.array([.002,.005,.007,.010]);b[-4:,0]+=side*np.array([.002,.005,.007,.010])
        a[-4:,2]+=[.002,.005,.009,.014];b[-4:,2]+=[.002,.005,.009,.014]
    # Slightly different parting and tip lengths on each cheek.
    a[:,0]+=side*(.0018*side*bend);b[:,0]+=side*(.0018*side*bend)
    a[-4:,2]+=side*np.array([0,.0007,.0012,.0018]);b[-4:,2]+=side*np.array([0,.0007,.0012,.0018])
    across=((np.arange(n)+rng.random(n))/n)[:,None]
    rng.shuffle(across,axis=0)
    ph=rng.uniform(-np.pi,np.pi,(n,1))
    depth=rng.uniform(-1,1,(n,1))
    tip=smooth((t-.67)/.33)
    trim=.006+.015*(1+np.cos(across*17))+.006*rng.random((n,1))
    u=t[None,:]-trim*tip
    path_a,path_b=spline(a,u),spline(b,u)
    frac=np.clip(across+.014*np.sin(7*u+ph)*np.sin(np.pi*u),0,1)
    sheet=path_a+(path_b-path_a)*frac[...,None]
    # Rounded section around the head, with fine coherent divisions at the tips.
    outward=unit(np.stack((sheet[...,0],sheet[...,1]-.027,np.zeros_like(u)),-1))
    fill=np.sin(frac*np.pi)
    shaft=np.sin(np.pi*u)**.65
    relief=(.0068 if not long else .0035)*fill+.0016*fill*np.cos(across*6*np.pi+u*1.5)
    relief+=.0023*depth*np.sqrt(fill)
    sheet+=outward*(shaft*relief)[...,None]
    sheet[...,0]+=side*.0013*np.sin(across*13+1.4)*tip
    sheet[...,2]+=.0027*np.sin(across*16+1.0)*tip
    return clear_head(sheet)

def set_paths(obj,segments):
    data=obj.data
    q=np.empty((len(data.curves),steps,3),'f');data.position_data.foreach_get('vector',q.ravel())
    m=np.array(obj.matrix_world)
    for begin,world in segments:
        q[begin:begin+len(world)]=(world-m[:3,3])@np.linalg.inv(m[:3,:3]).T
    data.position_data.foreach_set('vector',q.ravel())
    data.update_tag()
segments=[]
for side in (-1,1):
    begin=0 if side==-1 else 1980
    for n,kind in [(540,'long'),(390,'lower'),(1050,'main')]:
        segments.append((begin,comb(n,side,kind)));begin+=n
set_paths(bpy.data.objects['鬓角 · 耳前垂丝'],segments)
segments=[]
for side,begin in [(-1,1785),(1,4135)]:
    for n,kind in [(220,'neck'),(125,'long'),(220,'tip')]:
        segments.append((begin,comb(n,side,kind)));begin+=n
set_paths(bpy.data.objects['鬓边与外卷 · 风中回梢'],segments)
import sys
sys.path.insert(0,str(out))
from temple_clips import make_clips
from dyed_sections import split_dyes
split_dyes(group,bpy.data.objects['鬓角 · 耳前垂丝'],out)
make_clips(group,cap)
scene['眉眼版本']='V15 · 设定图脸侧层发'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'深蓝鲸女仆·脸侧层发.blend'),compress=True)
