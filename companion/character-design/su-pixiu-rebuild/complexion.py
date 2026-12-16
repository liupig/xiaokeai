"""Skin tone along the knees, shin and instep in the wide standing costume."""
from copy import deepcopy
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d,gaussian_filter
from model import pixels

def legs(st):
    groups=st.faces['Down_Skin'];faces=groups[0]
    xyz=pixels([v.co for v in st.model.vertices]);centres=xyz[faces].mean(1)
    groups[0]=faces[centres[:,1]<501]
    photo=np.asarray(st.ref(187,(683,1024))).astype(float)
    red,green,blue=photo.transpose(2,0,1)
    # Sample skin colour alone where it is visible between the open skirt panels.
    good=(red-green>15)&(red-green<65)&(green-blue>-6)&(green-blue<18)&(red>121)&(red<228)&(green>85)
    rng=np.random.default_rng(200)
    for side in (-1,1):
        sub=faces[(centres[:,1]>=501)&(centres[:,0]*side>=0)]
        ids,inv=np.unique(sub,return_inverse=True);p=xyz[ids]
        ys=np.linspace(500,952,92);cx=[];cz=[];radius=[]
        for y in ys:
            sl=p[abs(p[:,1]-y)<9]
            if not len(sl):sl=p[np.argsort(abs(p[:,1]-y))[:8]]
            a,b=np.percentile(sl,[4,96],axis=0)
            cx.append((a[0]+b[0])*.5);cz.append((a[2]+b[2])*.5);radius.append(max(2,(b[0]-a[0])*.5))
        cx,cz,radius=[gaussian_filter1d(a,1.4) for a in (cx,cz,radius)]
        yy,uu=np.mgrid[0:920,0:256]
        y=500+yy/919*452;ang=(uu/255-.5)*2*np.pi
        x=340+np.interp(y,ys,cx)+np.sin(ang)*np.interp(y,ys,radius)
        sine=np.sin(ang);front=np.maximum(0,np.cos(ang))
        color=np.zeros((*yy.shape,3))+[197,157,149]
        color+=((4.1*np.cos(ang-.5)+3.6*np.exp(-((y-793)/80)**2))*front)[...,None]
        knee=np.exp(-((y-702)/19)**2)*front**2
        foot=np.clip((y-890)/55,0,1)
        color+=knee[...,None]*[1,-5,-4]+foot[...,None]*[4,-4,-3]
        mask=cv2.remap(good.astype('f'),x.astype('f'),y.astype('f'),cv2.INTER_LINEAR)
        orig=cv2.remap(photo,x.astype('f'),y.astype('f'),cv2.INTER_CUBIC)
        # Remove the opaque bracelet from the pigment so the real gold chain
        # and bare instep have distinct materials at every camera angle.
        mask*=np.clip(abs(y-887)/12,0,1)*np.clip((948-y)/7,0,1)
        mask=gaussian_filter(mask,2)*(.43+.22*front)*front**.7
        color=color*(1-mask[...,None])+np.clip(orig+13,[154,108,106],[228,184,180])*mask[...,None]
        color+=rng.normal(0,.8,yy.shape)[...,None]
        file=f'calf-{side}.png';Image.fromarray(np.uint8(np.clip(color,0,255))).save(st.tex/file)
        mat=st.material('肌肤 · '+('左' if side>0 else '右')+'腿与足背',file,gloss=.025)
        angles=np.arctan2(p[:,0]-np.interp(p[:,1],ys,cx),-(p[:,2]-np.interp(p[:,1],ys,cz)))
        uv=np.stack((.5+angles/(2*np.pi),np.clip((p[:,1]-500)/452,0,1)),1)
        def vertex(i,offset):
            v=deepcopy(st.model.vertices[ids[i]]);v.uv=[uv[i,0]+offset,uv[i,1]]
            st.model.vertices.append(v);return len(st.model.vertices)-1
        numbers={};output=[]
        for face in inv.reshape(-1,3):
            wrap=np.ptp(uv[face,0])>.5
            keys=[(i,int(wrap and uv[i,0]<.5)) for i in face]
            for key in keys:
                if key not in numbers:numbers[key]=vertex(*key)
            output.append([numbers[k] for k in keys])
        st.faces[mat].append(np.array(output))
    st.mats['Down_Nail'].diffuse=[.64,.335,.315,1.]
