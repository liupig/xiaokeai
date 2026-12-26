"""Anatomical eye fitting, portrait makeup and collarbone skin projection."""
import cv2
import numpy as np
from PIL import Image
from copy import deepcopy
from model import unit,pixels
from textures import HEAD_Y,ART_Y

def shape(p):
    q=np.array(p, dtype=float,copy=True)
    px=469-240*abs(q[...,0]); py=np.interp(q[...,1],HEAD_Y,ART_Y)
    outer=np.clip((423-px)/112,0,1)
    band=np.exp(-((py-497)/43)**4)*np.clip((px-271)/35,0,1)*np.clip((456-px)/25,0,1)
    delta=(.31*np.maximum(py-484,0)+(8.2+9*np.clip((py-487)/24,0,1))*outer**2+2.9*np.exp(-((px-420)/18)**2))*band
    q[...,1]+=np.interp(py-delta,ART_Y[::-1],HEAD_Y[::-1])-np.interp(py,ART_Y[::-1],HEAD_Y[::-1])
    q[...,0]*=1-.067*np.exp(-((py-685)/56)**2)
    return q

def portrait(st):
    ids=np.unique(np.concatenate([g[0].ravel() for name,g in st.faces.items() if name.startswith(('Face','Eye'))]))
    verts=st.model.vertices
    old={i:np.array(verts[i].co) for i in ids}
    positions=np.array(list(old.values()))
    target=shape(positions)
    normal=np.array([verts[i].normal for i in ids])
    jac=np.stack([(shape(positions+v*.0002)-target)/.0002 for v in np.eye(3)],axis=2)
    norm=unit(np.linalg.solve(np.swapaxes(jac,1,2),normal[...,None])[...,0])
    for i,p,n in zip(ids,target,norm):verts[i].co,verts[i].normal=p.tolist(),n.tolist()
    for m in st.model.morphs:
        offsets=[o for o in m.offsets if o.index in old]
        if offsets:
            base=np.array([old[o.index] for o in offsets]);vec=np.array([o.offset for o in offsets])
            for o,new in zip(offsets,(shape(base+vec)-shape(base)).tolist()):o.offset=new
    art=np.array(st.ref(199,(940,940)))
    yy,xx=np.mgrid[:940,:940]
    X=np.minimum(xx,938-xx)
    # Deconstruct the photograph into moving pigment, sclera and face paint.
    # Constrain the sclera to the aperture; preserve the lower lid and blush.
    mask=np.zeros((940,940),np.uint8)
    for side in (-1,1):
        outline=np.array([(316,485),(333,477),(355,471),(378,473),(402,482),(422,507),
                         (416,514),(381,518),(354,516),(332,508)],dtype=np.int32)
        if side==1:outline[:,0]=938-outline[:,0]
        cv2.fillPoly(mask,[outline],255)
    clean=cv2.inpaint(art,mask,8,cv2.INPAINT_TELEA)
    width=np.interp(yy,[0,321,343,383,434,478,524,558,617,674,708,731,750,940],
                      [1,1,37,65,117,155,163,161,141,109,65,34,1,1])
    alpha=np.clip((width-abs(xx-469))/12,0,1)*np.clip((yy-321)/20,0,1)*np.clip((751-yy)/13,0,1)
    skin=np.array([208,162,152])
    def save(name,rgb):Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(st.tex/name)
    save('face.png',clean*alpha[...,None]+skin*(1-alpha[...,None]))
    red,green,blue=art.transpose(2,0,1).astype(float)
    pigment=np.clip((164-green)/66,0,1)
    save('silk-lashes.png',np.dstack((art,255*pigment)))
    save('soft-brows.png',np.dstack((art,185*np.clip((171-green)/68,0,1))))
    irisfade=np.clip((np.hypot((X-375)*.96,yy-491)-22)/10,0,1)
    sclera=np.array([211.,171.,170.])+np.clip((yy-477)/29,0,1)[...,None]*np.array([26.,32.,30.])
    save('rose-sclera.png',art*irisfade[...,None]+sclera*(1-irisfade[...,None]))
    save('eye-portrait.png',art[457:531,285:655])
    mapping={'Face_':('face.png',False),'Face_Eyebrow':('soft-brows.png',False),
             'Face_Eyelash':('silk-lashes.png',False),'Face_Eyewhite':('rose-sclera.png',False),
             'Eye_':('eye-portrait.png',True)}
    for name,(file,small) in mapping.items():
        mat=st.mats[name];mat.texture=st.texture(file);mat.diffuse=[1,1,1,mat.diffuse[3]]
        for i in np.unique(st.faces[name][0]):
            v=verts[i];x,y,_=v.co;px=469+240*x;py=np.interp(y,HEAD_Y,ART_Y)
            v.uv=[(px-285)/370,(py-457)/74] if small else [px/940,py/940]
    st.mats['Eye_Hi'].texture=st.texture('eye-overlay.png')
    collar(st)

def collar(st):
    # One continuous UV island carries the complexion from clavicle to neck.
    # The 193 study feathers into the same donor skin used on both shoulders.
    from hull import raster
    faces=st.faces['Up_Skin'][0];verts=st.model.vertices
    xyz=pixels([v.co for v in verts]);uv=np.asarray([v.uv for v in verts])
    center=xyz[faces].mean(1)
    selected=faces[(abs(center[:,0])<72)&(center[:,1]>231)&(center[:,1]<356)&(center[:,2]<22)]
    file=st.tex/'skin-13.png';src=np.array(Image.open(file).convert('RGBA'));h,w=src.shape[:2]
    values=np.column_stack((xyz,np.ones(len(verts)))).astype('f');buf=np.zeros((h,w,4),'f')
    raster(buf,uv,selected,values)
    X,Y,Z=buf[:,:,0],buf[:,:,1],buf[:,:,2]
    qx=(338+X*4.5).astype('f');qy=(24+(Y-266)*4.6).astype('f')
    photo=np.asarray(st.ref(193,(680,680)))
    pigment=cv2.remap(photo,qx,qy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')
    width=np.interp(qy,[0,40,88,165,205,235,252,312,345,680],[60,91,118,143,155,139,100,7,0,0])
    feather=np.clip((width-abs(qx-338))/30,0,1)*np.clip((qy-3)/40,0,1)
    feather*=np.clip((18-Z)/15,0,1)*np.clip((58-abs(X))/15,0,1)*np.clip((343-Y)/12,0,1)
    feather*=buf[:,:,3]
    # The study's local shadows convey form without a rectangular painted border.
    skin=src[:,:,:3].astype('f')
    out=skin+feather[:,:,None]*.86*(pigment-np.array([217,176,167]))
    src[:,:,:3]=np.uint8(np.clip(out,0,255));Image.fromarray(src).save(file)