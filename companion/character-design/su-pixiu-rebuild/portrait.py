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
    # Duplicate only the front neckline vertices to give the exposed clavicles
    # an independent UV island. Adjacent donor skin retains its original UVs.
    original=st.faces['Up_Skin'][0]
    pts=pixels([v.co for v in st.model.vertices])
    cen=pts[original].mean(1)
    selected=(abs(cen[:,0])<57)&(cen[:,1]>250)&(cen[:,1]<346)&(cen[:,2]<16)
    faces=original[selected];st.faces['Up_Skin']=[original[~selected]]
    image=np.asarray(st.ref(193,(680,680))).astype(float)
    y,x=np.mgrid[:680,:680]
    width=np.interp(y,[0,40,88,165,205,235,252,312,345,680],[60,91,118,143,155,139,100,7,0,0])
    inside=np.clip((width-abs(x-338))/25,0,1)*np.clip((y-1)/25,0,1)
    img=image*inside[...,None]+np.array([222,183,173])*(1-inside[...,None])
    Image.fromarray(np.uint8(img)).save(st.tex/'collarbones.png')
    name=st.material('肌肤 · 锁骨与肩颈','collarbones.png',gloss=.035)
    indices,inv=np.unique(faces,return_inverse=True)
    start=len(st.model.vertices)
    for i in indices:
        v=deepcopy(st.model.vertices[i]);px,py,z=pts[i]
        v.uv=[np.clip((338+px*4.5)/680,0,1),np.clip((24+(py-266)*4.6)/680,0,1)];st.model.vertices.append(v)
    st.faces[name].append(start+inv.reshape(faces.shape))
