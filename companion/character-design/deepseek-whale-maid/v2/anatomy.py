import numpy as np
import bpy
from pathlib import Path
def scan(body,rig):
    m=body.data
    idx=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',idx)
    loops=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',loops)
    counts=np.empty(len(idx),'i');m.polygons.foreach_get('loop_total',counts)
    ids=np.repeat(idx,counts)
    evalmesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=np.empty(len(evalmesh.vertices)*3,'f');evalmesh.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    rest=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',rest);rest=rest.reshape(-1,3)
    assert len(v)==len(rest)
    ix=np.unique(loops[np.isin(ids,[30,70])]);original=rest[ix]
    arm=original[:,0]>.10+np.clip((1.50-original[:,2])*.5,0,.08)
    torso=v[ix[(~arm)&(original[:,0]>=0)]]
    arm=v[ix[arm]]
    feet=v[np.unique(loops[(ids==38)|(ids==39)])];feet=feet[feet[:,0]>0]
    return torso,arm,feet

def measure(points,levels):
    out=[]
    for z in levels:
        delta=np.abs(points[:,2]-z)
        sel=points[delta<=max(.008,np.partition(delta,12)[12])]
        out.append([z,*np.min(sel[:,:2],0),*np.max(sel[:,:2],0)])
    return np.array(out)
