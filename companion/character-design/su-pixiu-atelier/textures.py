"""Extract motif and makeup samples from the supplied character design."""
import shutil
import cv2
import numpy as np
from PIL import Image

HEAD_Y=np.array([19.79,20.,20.18,20.32,20.44,20.64,20.74,20.83,20.99,21.30,21.52,21.9,22.32,22.5])
ART_Y=np.array([744,696,652,623,596,521,495,476,449,387,330,235,134,98])


def retouch_base(st,i,source,base,ids):
    if i==0:
        face=np.array(st.ref(199,(940,940)))
        mask=np.zeros((940,940),np.uint8)
        # Repaint the skin under the articulated iris, lashes and eyebrow cards.
        for poly in [[(295,467),(326,463),(367,467),(406,483),(428,512),(400,520),(346,519),(319,506)],
                     [(307,446),(320,432),(385,432),(423,453),(420,464),(371,451)]]:
            a=np.array(poly,np.int32)
            for flip in (False,True):
                q=a.copy()
                if flip: q[:,0]=938-q[:,0]
                cv2.fillPoly(mask,[q],255)
        face=cv2.inpaint(face,cv2.dilate(mask,np.ones((3,3),np.uint8)),7,cv2.INPAINT_TELEA)
        # At the hairline extend the visible complexion underneath the separate fringe.
        yy,xx=np.mgrid[:940,:940]
        width=np.interp(yy,[0,321,343,383,441,488,530,580,640,700,731,744,940],
                        [1,1,36,64,110,142,152,145,120,69,31,1,1])
        alpha=np.clip((width-abs(xx-469))/16,0,1)*np.clip((yy-326)/26,0,1)*np.clip((744-yy)/14,0,1)
        skin=np.broadcast_to(np.array([217,175,167]),face.shape)
        clean=(face*alpha[:,:,None]+skin*(1-alpha[:,:,None])).astype('uint8')
        Image.fromarray(clean).save(st.tex/'face.png')
        for j in ids:
            v=base.vertices[j];x,y,_=v.co
            v.uv=[np.clip((469+240*x)/940,.01,.99),np.interp(y,HEAD_Y,ART_Y)/940]
        return 'face.png'
    if i==11:
        # The donor uses this auxiliary mesh as an eye-surface overlay.
        Image.new('RGBA',(8,8),(251,232,227,0)).save(st.tex/'eye-overlay.png')
        return 'eye-overlay.png'
    if i==10:
        name='cinnabar-iris.png'
        if not (st.tex/name).exists():
            eye=np.asarray(st.ref(198,(1200,1200)))
            yy,xx=np.mgrid[:512,:512]/511
            px=240+(xx-.5)*141
            py=251+(yy-.5)*141
            sampled=cv2.remap(eye,(px*2.4).astype('f'),(np.where(py<222,444-py,py)*2.4).astype('f'),cv2.INTER_LINEAR)
            r=np.hypot(xx-.5,yy-.5)
            shade=(.72+.28*np.clip((py-201)/43,0,1))*(1-.42*np.clip((r-.39)/.08,0,1))
            Image.fromarray(np.uint8(np.clip(sampled*shade[:,:,None],0,255))).save(st.tex/name)
        return name
    if i in (13,15,17,18):
        a=np.array(Image.open(source).convert('RGBA'))
        lum=a[:,:,:3].astype(float)@np.array([.30,.55,.15])
        if i==15:
            lift=np.clip((lum-104)/175,-.12,.15)
            a[:,:,:3]=np.clip(np.array([223,182,172])*(1+lift[:,:,None]),0,255)
        elif i==18:
            a[:,:,:3]=np.clip(np.array([206,198,209])*(.89+.15*lum[:,:,None]/255),0,255)
        else:
            lift=np.clip((lum-179)/260,-.22,.15)
            a[:,:,:3]=np.clip(np.array([227,189,180])*(1+lift[:,:,None]),0,255)
        name=f'skin-{i}.png'
        Image.fromarray(a).save(st.tex/name)
        return name
    if source:
        if not (st.tex/source.name).exists(): shutil.copyfile(source,st.tex/source.name)
        return source.name


def sample(st,ref,box,basename,size=(683,1024)):
    raw=Image.open(st.refs[ref]).convert('RGB')
    scale=np.array(raw.size)/size
    rect=tuple(np.rint(np.array(box)*np.tile(scale,2)).astype(int))
    raw.crop(rect).save(st.tex/(basename+'.png'))
    def uv(x,y):
        return np.stack(np.broadcast_arrays((x-box[0])/(box[2]-box[0]),(y-box[1])/(box[3]-box[1])),axis=-1)
    return basename+'.png',uv
