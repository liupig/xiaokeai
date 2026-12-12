"""Add a tapered underlayer between the middle fringe locks of the V34 groom."""
import base64
import hashlib
import importlib.util
import json
import struct
import zipfile
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

here = Path(__file__).resolve().parent
root = here.parent
runtime = here / 'runtime'
header = struct.Struct('<4sIII7f')


def underlayer():
    rng = np.random.default_rng(35021)
    count = 144
    t = np.linspace(0, 1, 58)
    u = ((np.arange(count) + rng.uniform(.20,.80,count)) / count * 2 - 1)[:,None]
    root_y = rng.uniform(22.32,22.47,(count,1)) - .045*u**2
    tip_y = rng.uniform(21.53,21.70,(count,1)) + .045*u**2
    y = root_y + (tip_y-root_y)*t
    # Front of the middle fringe, measured in the head's bind space. Keep these
    # paths between the skin and the outer fibers, and tuck both ends inside.
    depth = PchipInterpolator(
        [21.46,21.55,21.70,21.80,21.90,22,22.10,22.20,22.30,22.40,22.50],
        [.735,.744,.733,.710,.672,.628,.578,.500,.414,.323,.203])
    flow = PchipInterpolator([21.46,21.67,21.82,22.04,22.22,22.50],
                             [.056,.058,.034,.000,-.024,-.018])
    height = np.clip((22.46-y)/.93,0,1)
    phase = 3.4*u + .45*np.sin(9*u) + rng.uniform(-.12,.12,(count,1))
    x = flow(y) + u*(.036+.044*np.sin(np.pi*height)**.8)
    x += .0035*np.sin(4*height+phase)*np.sin(np.pi*height)
    z = depth(y) - .014*u*u + rng.uniform(-.0008,.0008,(count,1))
    z += .0038*np.sin(5*height+phase) - .016*np.abs(2*t-1)**6
    xyz = np.stack((x,y,z),axis=-1)
    thick = rng.uniform(.00140,.00182,(count,1)) * (1-.22*np.abs(u)**3)
    taper = np.minimum(1,t/.13) * np.minimum(1,(1-t)/.32)
    return xyz, thick*(.055+.945*taper**.72)


def append_strands(payload, profile, xyz, radii):
    kind,count,rows,crown,*bounds = header.unpack_from(payload)
    assert kind == b'XHS1' and rows == xyz.shape[1] and len(payload) == header.size+count*rows*8
    origin, span, rmax = bounds[:3], bounds[3:6], bounds[6]
    q = np.concatenate([(xyz-origin)/span, radii[:,:,None]/rmax],axis=2)
    assert q.min()>=0 and q.max()<=1
    new = header.pack(kind,count+len(xyz),rows,crown,*bounds)+payload[header.size:]+np.rint(q*65535).astype('<u2').tobytes()
    ids = base64.b64decode(profile['strandPhysics']['assignment'])
    assert len(ids)==count
    profile['strandPhysics']['assignment'] = base64.b64encode(ids+bytes(len(xyz))).decode('ascii')
    name = 'hair-'+hashlib.sha256(new).hexdigest()[:16]+'.bin'
    (runtime/name).write_bytes(new)
    profile['strandGroom']=name


def add_pmx_ribbons(filename, xyz):
    spec = importlib.util.spec_from_file_location('pmx',root.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
    pmx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pmx)
    model = pmx.load(str(filename))
    head = next(i for i,b in enumerate(model.bones) if b.name=='頭')
    offset = 0
    for mat in model.materials:
        offset += mat.vertex_count//3
        if mat.name=='MoonHair_Fibres':
            break
    else:
        raise ValueError('Missing original fringe atlas')
    # Five overlapping narrow alpha ribbons are the ordinary PMX fallback.
    # Extending the original slot leaves every existing vertex and morph index intact.
    triangles=[]
    for k,fibers in enumerate(np.array_split(xyz,5)):
        length=25
        t=np.linspace(0,1,length)
        h=np.linspace(np.median(fibers[:,0,1]),np.median(fibers[:,-1,1]),length)
        samples=np.array([np.stack([np.interp(h,f[::-1,1],f[::-1,axis]) for axis in (0,1,2)],axis=1) for f in fibers])
        center=samples.mean(axis=0)
        width=(np.percentile(samples[:,:,0],94,axis=0)-np.percentile(samples[:,:,0],6,axis=0))*.54
        width*=.10+.90*np.minimum(np.minimum(t/.14,(1-t)/.25),1)
        front=np.stack([np.zeros(length),-np.gradient(center[:,2],h),np.ones(length)],axis=1)
        front/=np.linalg.norm(front,axis=1)[:,None]
        start=len(model.vertices)
        for j,(p,w,no) in enumerate(zip(center,width,front)):
            for side in (-1,0,1):
                v=pmx.Vertex()
                v.co=[p[0]+side*w,p[1],-p[2]+(.0012 if side else 0)]
                v.normal=(no*[1,1,-1]).tolist()
                v.uv=[(k+.02+.48*(side+1))/8,t[j]]
                v.edge_scale=0
                bw=pmx.BoneWeight();bw.type=0;bw.bones=[head];bw.weights=[]
                v.weight=bw
                model.vertices.append(v)
        for j in range(length-1):
            for side in (0,1):
                a=start+3*j+side
                triangles.extend([[a,a+1,a+3],[a+1,a+4,a+3]])
    model.faces[offset:offset]=triangles
    mat.vertex_count+=3*len(triangles)
    pending=filename.with_suffix('.pending')
    pmx.save(str(pending),model)
    pending.replace(filename)


def build():
    xyz,radii=underlayer()
    with zipfile.ZipFile(next((root/'v34').glob('*.zip'))) as old:
        manifest='xiaokeai-pbr.json'
        profile=json.loads(old.read(manifest))
        old_bin=profile['strandGroom']
        members=[n for n in old.namelist() if n not in (manifest,old_bin)]
        old.extractall(runtime,members)
        append_strands(old.read(old_bin),profile,xyz,radii)
    (runtime/manifest).write_text(json.dumps(profile,ensure_ascii=False),encoding='utf8')
    add_pmx_ribbons(next(runtime.glob('*.pmx')),xyz)
    package=here/'深蓝鲸女仆·刘海补丝-PMX.zip'
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(members+[manifest,profile['strandGroom']]):
            z.write(runtime/name,name)
    print(package.name,len(xyz),profile['strandGroom'],flush=True)


if __name__=='__main__':
    build()
