"""Lay the wine and plum trains across the floor as separate curved lengths."""
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import Image

from fitting import DressedPose
from model import pmx, UNIT
from restore_body import faces_by_material
from wardrobe_patterns import normalize
from tailor_volume import smooth


def finish(runtime):
    fn=next(runtime.glob('*.pmx'))
    m=pmx.load(str(fn))
    groups=faces_by_material(m)
    pose=DressedPose(type('Figure',(),{'model':m})())
    pose.pose=json.loads((runtime/'preview-pose.json').read_text('utf8'))
    bones=np.array([pose.skin(i)[:3] for i in range(len(m.bones))])
    axes=np.array([1.,-1.,1.])*.852/UNIT
    origin=np.array([267.,765.,0.])
    stations=[0,.26,.51,.66,.78,.865,.93,.972,1.]
    # Independent front and rear selvedges for the red and violet fabric.
    # The violet strip rides inboard, crossing the red once at the calf.
    red_outer=[[233,306,6],[208,429,23],[190,551,34],[170,633,47],
               [146,682,54],[120,708,63],[88,716,69],[49,722,74],[9,746,81]]
    red_inner=[[250,310,22],[234,433,41],[220,562,54],[211,647,69],
               [194,706,86],[174,744,99],[146,761,110],[103,762,119],[58,759,131]]
    plum_outer=[[235,310,12],[222,433,8],[204,556,10],[191,637,19],
                [174,688,33],[154,722,39],[143,743,51],[122,753,58],[92,758,66]]
    plum_inner=[[248,314,28],[239,439,31],[222,562,39],[209,646,45],
                [198,690,52],[187,728,67],[173,752,80],[155,759,87],[124,761,94]]
    for k in range(2):
        for slot,cols,plum,reverse in [(111+k,28,False,False),(85+k,41,False,True),
                                        (92+2*k,41,True,False),(163-k,30,True,True)]:
            ids=np.unique(groups[slot])
            grid=ids.reshape(-1,cols);rows=len(grid)
            skin=[]
            for vi in ids:
                w=m.vertices[vi].weight
                values=[1.] if w.type==0 else ([w.weights[0],1-w.weights[0]] if len(w.bones)==2 else w.weights)
                skin.append(np.einsum('w,wij->ij',values,bones[w.bones]))
            skin=np.array(skin)
            old=np.array([m.vertices[i].co for i in ids])
            old=(np.einsum('nij,nj->ni',skin[:,:,:3],old)+skin[:,:,3])*axes+origin
            old=old.reshape(rows,cols,3)
            t,u=np.meshgrid(np.linspace(0,1,rows),np.linspace(0,1,cols),indexing='ij')
            rails=(plum_outer,plum_inner) if plum else (red_outer,red_inner)
            a,b=[PchipInterpolator(stations,line,axis=0)(t[:,0])[:,None] for line in rails]
            q=a*(1-u[:,:,None])+b*u[:,:,None]
            floor=smooth((t-.67)/.29)
            phi=2*np.pi*(u+.18*np.sin(4*t)+(.14 if plum else 0)+.04*k)
            ridge=np.sin(np.pi*u)
            q[:,:,2]+=ridge*(7*np.sin(phi-.8*t)+4*np.sin(4*t))*smooth(t/.38)
            q[:,:,1]-=floor*ridge*(9+7*np.sin(phi-1.2*t))
            q[:,:,0]-=floor*9*np.sin(2*np.pi*u)
            if plum:
                # The inboard chiffon finishes on the bias. Keep the body of
                # the piece broad and release only the final handspan to a tip.
                taper=1-.93*smooth((t-.884)/.116)
                mid=q.mean(1,keepdims=True)
                q=mid+(q-mid)*taper[:,:,None]
                q[:,:,1]-=2.2*smooth((t-.92)/.08)
            if reverse:
                # Turn under normal to the cut. An offset in world Z alone
                # causes the two sides of pooled silk to intersect on the floor.
                normal=normalize(np.cross(np.gradient(q,axis=0),np.gradient(q,axis=1)))
                q+=normal*(1.28 if plum else 1.48)
                q[:,:,0]+=floor*(2.1 if plum else 1.2)
                q[:,:,1]=np.minimum(q[:,:,1],763.)
            if k:q[:,:,0]=534-q[:,:,0]
            fade=smooth((t-.14)/.29)[:,:,None]
            q=old*(1-fade)+q*fade
            p=(q.reshape(-1,3)-origin)/axes
            p=np.linalg.solve(skin[:,:,:3],(p-skin[:,:,3])[:,:,None])[:,:,0]
            tri=np.searchsorted(ids,groups[slot])
            a,b,c=p[tri].transpose(1,0,2)
            n=-np.cross(b-a,c-a)
            normals=np.zeros_like(p)
            for j in tri.T:np.add.at(normals,j,n)
            for vi,pos,normal in zip(ids,p,normalize(normals)):
                m.vertices[vi].co=pos.tolist()
                if np.linalg.norm(normal)>.1:m.vertices[vi].normal=normal.tolist()

    cfgpath=runtime/'xiaokeai-pbr.json'
    cfg=json.loads(cfgpath.read_text('utf8'))
    # Dye the inboard strips in the muted violet of 200. They are transparent
    # silks front and back, with a continuous, darkened rolled edge at the foot.
    for k in range(2):
        base=runtime/'textures'/('wisteria-train-'+str(k)+'.jpg')
        rgb=np.asarray(Image.open(base).convert('RGB')).astype(float)
        h,w=rgb.shape[:2];yy,xx=np.mgrid[:h,:w];t=yy/(h-1);u=xx/(w-1)
        dye=np.array([118,78,126])+7*np.sin(2*np.pi*(u+.24*np.sin(5*t)))[:,:,None]
        rgb=rgb*.43+dye*.57
        dark=(smooth((t-.56)/.35)*(.70 if k==0 else .79))[:,:,None]
        rgb=rgb*(1-dark)+np.array([78,34,56])*dark
        # A soft violet-to-rose highlight curls through the lower strip.
        line=.44+.21*np.sin(11*t+.32*k)
        fire=smooth((t-.56)/.12)*smooth((.98-t)/.12)*np.exp(-((u-line)/.14)**2)
        rgb+=fire[:,:,None]*([48,19,67] if k==0 else [33,11,33])
        Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(base,quality=97,subsampling=0)
        slot=92+2*k;inner=163-k
        m.materials[slot].diffuse=[1,1,1,.68]
        m.materials[inner].texture=m.materials[slot].texture
        m.materials[inner].diffuse=[.89,.84,.91,.43]
        lab=m.materials[inner].name
        for r in cfg['finishes']:
            if lab in r['materials']:
                r.update(map='wisteria-train-'+str(k),tint=[.83,.76,.87],roughness=.88,specular=.24,
                         sheen=.32,fill=.025,env=.21,metalness=.055,layeredGauze=True)
    # A turned-back satin edge has a broad quiet reflection under the warm stage key.
    for r in cfg['finishes']:
        if r.get('map')=='brocade-facing':
            r.update(specular=.16,sheen=.17,anisotropy=.28,metalness=.025,roughness=.95,env=.16)
    cfgpath.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    pmx.save(str(fn),m)


if __name__=='__main__':
    import sys
    finish(Path(sys.argv[1]).resolve())
