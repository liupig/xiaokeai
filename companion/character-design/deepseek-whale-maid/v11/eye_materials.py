"""Repaint the donor's UV islands in sRGB while retaining its registration and alpha."""
import bpy
import numpy as np


def srgb(v):
    return np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v,0)**(1/2.4)-.055)


def linear(v):
    return np.where(v <= .04045,v/12.92,((v+.055)/1.055)**2.4)


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def palette(t,stops,colors):
    colors=np.asarray(colors)/255
    return np.stack([np.interp(t,stops,colors[:,i]) for i in range(3)],-1)


def blend(a,b,w):
    return a+(b-a)*w[...,None]


def replate(original,name,paint,size=None):
    orig=original
    if size and original.size[0]>size:
        orig=original.copy()
        orig.scale(size,size)
    w,h=orig.size
    pixels=np.empty((h,w,4),np.float32)
    orig.pixels.foreach_get(pixels.ravel())
    # Blender's first row is at the bottom. The atlas charts are in image coordinates.
    image=pixels[::-1]
    v,u=np.ogrid[0:h,0:w]
    u=(u+.5)/w
    v=(v+.5)/h
    rgb=np.clip(srgb(image[:,:,:3]) if orig.is_float else image[:,:,:3],0,1)
    paint(image,rgb,u,v)
    # foreach_set writes an 8-bit generated image's storage values directly.
    # Encode once here so the browser's sRGB texture decode recovers linear light.
    image[:,:,:3]=srgb(np.clip(image[:,:,:3],0,1))
    result=bpy.data.images.new(name,w,h,alpha=True)
    result.pixels.foreach_set(pixels.ravel())
    result.update()
    result.pack()
    if orig!=original:bpy.data.images.remove(orig)
    return result


def brows(im,rgb,u,v):
    distance=np.abs(u-.5)
    upper=v>.65
    across=np.clip(np.where(upper,(distance-.004)/.252,(distance-.464)/.027),0,1)
    # Both brow shells retain their native pointed ends. The upper shell carries
    # the graphite body and softens at both ends along the eyebrow's axis.
    value=rgb@np.array([.31,.53,.16])
    fill=palette(value,[0,.22,.50,1],[(64,55,73),(81,69,89),(96,82,102),(121,102,117)])
    ends=.50*(1-smooth(.01,.22,across))+.30*smooth(.77,1,across)
    fill=blend(fill,np.array([132,109,121])/255,ends)
    fiber=(.5+.5*np.cos(175*across+410*v))**5
    fill*=1-(fiber*.08*(1-smooth(.05,.55,across)))[...,None]
    im[:,:,:3]=linear(fill)
    im[:,:,3]*=(.4+.56*smooth(0,.22,across))*(1-.55*smooth(.84,1.,across))


def lids(im,rgb,u,v):
    # This face atlas has a glossy coral stripe baked onto the moving lid.
    # Sample adjacent skin in the same UV column so cheek blush and face gradients join up.
    h=rgb.shape[0]
    high,low=.267,.338
    band=np.clip((v-high)/(low-high),0,1)
    skin=rgb[round(h*high)][None]*(1-band[...,None])+rgb[round(h*low)][None]*band[...,None]
    side=np.abs(u-.5)
    orbit=smooth(.056,.078,side)*(1-smooth(.284,.312,side))
    mask=orbit*smooth(.265,.277,v)*(1-smooth(.330,.340,v))
    shadow=np.exp(-((v-.302)/.026)**2)*orbit
    skin=blend(skin,np.array([171,132,153])/255,.22*shadow)
    im[:,:,:3]=linear(blend(rgb,skin,mask))


def lashes(im,rgb,u,v):
    lum=rgb@np.array([.34,.50,.16])
    # Replace the red lacquer of the folded lash cards with a low-gloss plum ink.
    color=palette(lum,[0,.11,.28,.55,.85,1],
                  [(30,25,40),(41,33,49),(54,42,61),(71,52,71),(83,65,85),(98,79,96)])
    crease=(v>.727)&(v<.741)
    color=np.where(crease[...,None],np.array([147,115,129])/255,color)
    # Discrete lower lashes on the atlas are finer and warmer than the upper rim.
    lower=(v>.942)|((v>.905)&(v<.934)&(np.abs(u-.5)>.15)&(np.abs(u-.5)<.17))
    color=np.where(lower[...,None],color*.72+np.array([47,32,38])/255,color)
    im[:,:,:3]=linear(color)
    im[:,:,3]*=np.where(crease,.48,np.where(lower,.55,.97))


def iris(im,rgb,u,v):
    x=(u-.5)/.42
    y=(v-.5)/.46
    r=np.hypot(x,y)
    mask=1-smooth(.985,1.075,r)
    lum=rgb@np.array([.26,.57,.17])
    t=np.clip(.58*lum+.37*smooth(-.52,.85,y)+.10,0,1)
    iris_color=palette(t,[0,.20,.36,.52,.69,.84,1],
                       [(31,37,70),(44,51,93),(57,69,125),(71,99,165),(97,144,206),(139,188,231),(178,215,245)])
    angle=np.arctan2(y,x)
    rays=(np.sin(61*angle+2.3*np.sin(8*angle)+r*7)
          +.50*np.sin(103*angle-5*r)+.32*np.sin(153*angle+3*r))/1.82
    annulus=smooth(.28,.43,r)*(1-smooth(.82,1,r))
    iris_color*=1+((.06+.07*smooth(-.2,1,y))*rays*annulus)[...,None]
    rim=smooth(.80,.99,r)
    iris_color=blend(iris_color,np.array([38,38,72])/255,rim*.86)
    iris_color=blend(iris_color,np.array([26,25,47])/255,1-smooth(.285,.368,r))
    result=blend(rgb,np.clip(iris_color,0,1),mask)
    # The donor also samples two rectangular eye-white swatches beyond the iris.
    white_uv=(np.abs(u-.5)>.29)&((v<.110)|(v>.875))
    white=np.where((v<.5)[...,None],np.array([222,218,231]),np.array([246,234,239]))/255
    result=blend(result,white,.87*white_uv*(1-mask))
    im[:,:,:3]=linear(result)


def cornea(im,rgb,u,v):
    # Keep donor catchlight positions on the eye bone and soften their hard edges.
    centers=[]
    for region in (u<.52,u>=.52):
        alpha=im[:,:,3]*region
        total=alpha.sum()
        if total>1:centers.append(((alpha*u).sum()/total,(alpha*v).sum()/total))
    opacity=np.zeros(im.shape[:2],np.float32)
    for (cx,cy),(rx,ry,strength) in zip(sorted(centers),[(.060,.049,.88),(.023,.019,.64)]):
        du=u-cx; dv=v-cy
        rad=np.hypot((du+.22*dv)/rx,dv/ry)
        opacity=np.maximum(opacity,strength*(1-smooth(.60,1.12,rad)))
    im[:,:,:3]=linear(np.array([.91,.955,1.]))
    im[:,:,3]=opacity


def whites(im,rgb,u,v):
    # Face_Eyewhite uses two dedicated swatches at the edge of the donor face atlas.
    tint=np.where((v>.72)[...,None],np.array([246,231,235]),np.array([227,220,233]))/255
    im[:,:,:3]=linear((.12*rgb+.88*tint).clip(0,1))


def apply(scene,body,study):
    for slots,label,painter,size in [
        ([0],'眼周薄雾',lids,None),([3],'雾紫棕眉',brows,1024),([4],'深梅靛睫线',lashes,1024),
        ([5],'淡藕眼白',whites,512),([10,11],'靛蓝渐层虹膜',iris,None),
        ([12],'冷白角膜反光',cornea,None)]:
        source=scene['原脸微调'+str(slots[0])]
        tex=replate(source.node_tree.nodes['mmd_base_tex'].image,'鲸女仆 · '+label,painter,size)
        for i in slots:
            m=scene['原脸微调'+str(i)].copy()
            m.name='鲸女仆 · '+label+' '+str(i)
            m.node_tree.nodes['mmd_base_tex'].image=tex
            scene['原脸微调'+str(i)]=m
            for ob in (body,study):
                ob.material_slots[i].link='OBJECT'
                ob.material_slots[i].material=m
