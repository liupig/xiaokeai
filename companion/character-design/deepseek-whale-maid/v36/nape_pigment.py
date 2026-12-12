"""Bake the V35 neck seam colour onto the matching rim of the donor scalp UV."""
import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from nape_shape import ease


def paint(model, path):
    offset=0
    for material in model.materials:
        end=offset+material.vertex_count//3
        if material.name in ('QingyiScalp','Up_Skin','Face_'):
            ids=np.unique(model.faces[offset:end])
            pos=np.array([model.vertices[i].co for i in ids])
            uv=np.array([model.vertices[i].uv for i in ids])
            if material.name=='QingyiScalp':
                cap,cp,cu=material,pos,uv
            elif material.name=='Up_Skin':
                skin,sp,su=material,pos,uv
        offset=end
    # Use actual neighbouring neck UVs, including their baked shadow below the head.
    rim=np.linalg.norm(cu-.5,axis=1)>.483
    dist,near=cKDTree(sp).query(cp[rim])
    valid=dist<.035
    assert valid.sum()>=5
    source=np.asarray(Image.open(path/model.textures[skin.texture].path).convert('RGB'))
    h,w=source.shape[:2]
    point=np.rint(np.clip(su[near[valid]],0,1)*[w-1,h-1]).astype(int)
    color=source[point[:,1],point[:,0]]/255
    color=np.where(color<=.04045,color/12.92,((color+.055)/1.055)**2.4)*skin.diffuse[:3]
    theta=np.arctan2(*(cu[rim][valid]-.5).T[::-1])
    resolution=768
    v,u=(np.mgrid[:resolution,:resolution]+.5)/resolution
    dx,dy=u-.5,v-.5
    rad=np.hypot(dx,dy)
    angle=np.arctan2(dy,dx)
    edge=np.stack([np.interp(angle,theta,c,period=2*np.pi) for c in color.T],axis=-1)
    clip=np.minimum(1,.476/np.maximum(rad,1.e-8))
    xyz=LinearNDInterpolator(cu,cp)(.5+dx*clip,.5+dy*clip)
    assert np.isfinite(xyz).all()
    x,y,z=xyz.transpose(2,0,1)
    ring=1-rad/(124/256)
    fine=.018*np.sin(115*angle+1.5*np.sin(15*angle))+.009*np.sin(247*angle+12*ring)
    coverage=ease((.31+.037*np.sin(17*angle)+fine-ring)/.23)
    amount=coverage*ease((21.36-y)/.45)*ease((z-.06)/.40)
    original=np.array(cap.diffuse[:3])
    shade=edge*amount[:,:,None]+original*(1-amount[:,:,None])
    srgb=np.where(shade<.0031308,12.92*shade,1.055*np.maximum(shade,0)**(1/2.4)-.055)
    Image.fromarray(np.uint8(np.clip(srgb,0,1)*255+.5)).save(path/'textures/nape-hairline.png')
    return cap
