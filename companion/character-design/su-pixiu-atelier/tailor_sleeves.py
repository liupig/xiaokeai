"""Wrap the shoulder organza continuously from its strap around the arm, as shown in plate 192."""
import json,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
from scipy.interpolate import PchipInterpolator
from model import pmx,UNIT,bdef
from restore_body import faces_by_material
from wardrobe_patterns import normalize
from fitting import DressedPose
from tailor_volume import smooth


def finish(runtime,output):
    file=next(runtime.glob('*.pmx'));m=pmx.load(str(file));groups=faces_by_material(m)
    by={mat.name:i for i,mat in enumerate(m.materials)}
    rig=DressedPose(type('Rig',(),{'model':m})());rig.pose=json.loads((runtime/'preview-pose.json').read_text('utf8'))
    bones={b.name:i for i,b in enumerate(m.bones)};skin=np.array([rig.skin(i) for i in range(len(m.bones))])
    xyz=np.array([v.co for v in m.vertices]);changed=set()
    def fit(vv,coords,side):
        flat=coords.reshape(-1,3);x,y,z=flat.T
        arm=smooth((y-199)/31.+(229-x)/42)
        shoulder=(1-arm)*.61
        elbow=.28*smooth((y-268)/35)
        w=np.stack((1-arm-shoulder,shoulder,arm*(1-elbow),arm*elbow),1)
        bs=[bones[n] for n in ('上半身2',side+'肩',side+'腕',side+'ひじ')]
        matrix=np.einsum('ni,ijk->njk',w,skin[bs])
        q=np.stack(((x-267)*(1 if side=='右' else -1),765-y,z),1)*UNIT/.852
        rest=np.linalg.solve(matrix[:,:3,:3],(q-matrix[:,:3,3])[:,:,None])[:,:,0]
        for i,pt,ww in zip(vv.ravel(),rest,w):
            xyz[i]=pt;m.vertices[i].co=pt.tolist();m.vertices[i].weight=bdef(bs,ww.tolist())
    def bind_tube(slot,line,radius,side):
        ids=np.unique(groups[slot]);n=len(ids)//len(line);assert n in (7,8)
        tangent=normalize(np.gradient(line,axis=0))
        # Transport the cross-section round the silk's curved rim.
        e=normalize(np.cross(tangent,np.broadcast_to([0,.92,.38],tangent.shape)))
        other=normalize(np.cross(tangent,e));a=np.linspace(0,2*np.pi,n)
        q=line[:,None]+radius*(e[:,None]*np.cos(a)[None,:,None]+other[:,None]*np.sin(a)[None,:,None])
        fit(ids.reshape(len(line),n),q,side);changed.add(slot)
    def path(points,s):
        return PchipInterpolator(np.linspace(0,1,len(points)),points,axis=0)(s)
    for side in ('右','左'):
        for layer,ch in enumerate('一二三四'):
            # Each bias strip is fan-pleated at the narrow shoulder strap.
            # The top and bottom edges cross the outer arm and return behind it.
            pin=np.array([237.,202.,-19.])
            top_outer=np.array([[193,218,9],[191,235,11],[187,251,11],[183,267,12]])[layer]
            hem_outer=np.array([[183,250,10],[178,265,10],[169,283,11],[161,298,10]])[layer]
            front_hem=np.array([[224,223,-22],[219,243,-23],[213,261,-23],[209,284,-21]])[layer]
            rear_hem=np.array([[226,230,30],[218,248,29],[215,271,27],[209,295,25]])[layer]
            for back in (False,True):
                posname=side+('后' if back else '前')+'肩纱'+ch
                slot=next(i for n,i in by.items() if n.startswith(posname+'·') and n.endswith(('面料','薄绡')))
                ids=np.unique(groups[slot]).reshape(37,21);s=np.linspace(0,1,37);u=np.linspace(0,1,21)
                if not back:
                    start=pin+[0,layer*.55,layer*.55]
                    top=path([start,[226,205+4.4*layer,-17.5],[208-layer*2,214+10.7*layer,-12.5],top_outer],s)
                    bottom=path([front_hem,[214-layer*1.4,232+18*layer,-20],[191-layer*4.3,246+15.5*layer,-11.8],hem_outer],s)
                else:
                    top=path([top_outer,[199-layer*2,218+15.8*layer,23],[217-layer*2,213+11.5*layer,34],[232,207+8.5*layer,30]],s)
                    bottom=path([hem_outer,[193-layer*4,249+16*layer,24],[211-layer*3,243+18*layer,33],rear_hem],s)
                q=top[:,None]*(1-u[None,:,None])+bottom[:,None]*u[None,:,None]
                q[:,:,2]+=(1 if back else -1)*3.5*np.sin(np.pi*u)[None,:]*np.sin(np.pi*s)[:,None]
                q[:,:,1]+=(1.1+layer*.55)*np.sin(np.pi*u)[None,:]*np.sin(np.pi*s)[:,None]
                fit(ids,q,side);changed.add(slot)
                for i,uv in zip(ids.ravel(),np.stack(np.broadcast_arrays(s[:,None],u[None,:]),axis=2).reshape(-1,2)):
                    m.vertices[i].uv=uv.tolist()
                bind_tube(by[posname+'·金线'],q[:,-1],.24 if layer<2 else .16,side)
                if not back:
                    rolled=by[posname+'·卷边'];fv=np.unique(groups[rolled]).reshape(-1,7)
                    # The original rolled binding has 21 + 57 stations in two
                    # distinct runs. Seat both sections on their cloth edges.
                    for vv,line in [(fv[:21],q[-1]),(fv[21:],np.vstack((q[::-1,0],q[0,1:])))]:
                        tangent=normalize(np.gradient(line,axis=0));e=normalize(np.cross(tangent,[0,.7,.7]));o=normalize(np.cross(tangent,e));a=np.linspace(0,2*np.pi,7)
                        fit(vv,line[:,None]+.17*(e[:,None]*np.cos(a)[None,:,None]+o[:,None]*np.sin(a)[None,:,None]),side)
                    changed.add(rolled)
                mat=m.materials[slot];mat.diffuse=[1,1,1,[.34,.30,.28,.32][layer] if not back else [.26,.25,.23,.25][layer]]
    for j in changed:
        ids=np.unique(groups[j]);f=groups[j];v=xyz[f];n=-np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        if '金线' not in m.materials[j].name and '卷边' not in m.materials[j].name:
            # Forward-facing normals at the crowned centre of each bias-cut leaf.
            front='前肩纱' in m.materials[j].name
            if np.sum(n[:,2])*(1 if front else -1)>0:f=f[:,::-1];n=-n;groups[j]=f
        ns=np.zeros((len(ids),3))
        for col in np.searchsorted(ids,f).T:np.add.at(ns,col,n)
        for i,val in zip(ids,normalize(ns)):m.vertices[i].normal=val.tolist()
    m.faces=np.concatenate(groups).tolist()
    pmx.save(str(file),m)
    with ZipFile(output/'苏貔貅-立体裁衣-PMX.zip','w',ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(runtime.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(runtime))
    print('Shoulder panels and their bindings',len(changed),flush=True)

if __name__=='__main__':
    finish(*(Path(v).resolve() for v in sys.argv[1:3]))
