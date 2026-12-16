"""Spectrally tinted cloth, engraved gold and direction-dependent hair sheen."""
from pathlib import Path
from PIL import Image
import cv2
import numpy as np

def finish(st,recipes):
    for item in recipes:
        n=item['materials'][0];mat=st.mats[n]
        if n.startswith('狐火'):
            item.update(fill=.43,roughness=.84,coat=0.,sheen=.15,specular=.08,env=.14,tint=[.92,.82,.95])
            continue
        metal='鎏线' in n
        fur='霜绒' in n
        hair='月银' in n or '玄尖' in n
        gauze=any(k in n for k in ('绡','透纱','肩绡','袖内'))
        red=any(k in n for k in ('绛','裙','流云','鎏金','侧开','绯','腰'))
        pearl=n=='Moon_MagnoliaSatin' or '阔袖' in n or '贝母' in n
        skin='肌肤' in n or n in ('Face_','Up_Skin','Down_Skin','QingyiTorso')
        if not (metal or fur or hair or gauze or red or pearl or skin):continue
        if metal:
            item.update(metalness=.76,roughness=.30,fill=.035,env=.72,specular=.55,sheen=0.,coat=.10)
            continue
        if mat.texture<0:continue
        path=Path(st.model.textures[mat.texture].path);src=Image.open(path).convert('RGB')
        src.thumbnail((896,1024),Image.LANCZOS)
        rgb=np.asarray(src).astype('f')/255;yy,xx=np.mgrid[:rgb.shape[0],:rgb.shape[1]]
        lum=rgb@np.array([.27,.58,.15]);relief=lum-cv2.GaussianBlur(lum,(0,0),2.3)
        embroidery=np.clip((rgb[:,:,1]-.46*rgb[:,:,0])/.26,0,1)*np.clip((rgb[:,:,0]-.78*rgb[:,:,2])/.26,0,1)
        warp=.5+.5*np.sin(xx*2.42+.35*np.sin(yy*.48));weft=.5+.5*np.cos(yy*1.91+xx*.045)
        bump=.51+relief*.8+.04*(warp-.5)+.025*(weft-.5)
        rough=.78+relief*.4;metalness=np.zeros_like(lum)
        if skin:
            item.update(roughness=.83,fill=.15,env=.19,sheen=.03,specular=.20,coat=.02,bump=.0013)
            rough=.85-.07*lum
        elif fur:
            item.update(roughness=.96,fill=.24,env=.25,sheen=.28,sheenTint='#d9c6df',sheenRough=.87,anisotropy=.32,specular=.12,coat=0.,bump=.0018)
            rough=.9-.10*lum
        elif hair:
            item.update(roughness=.66,fill=.15,env=.28,sheen=.26,sheenTint='#dcd2dd',sheenRough=.55,anisotropy=.65,specular=.30,coat=.025,bump=.0014)
        elif gauze:
            item.update(roughness=.71,fill=.18,env=.25,sheen=.26,sheenRough=.66,coat=0.,anisotropy=.30,metalness=.19,bump=.0012)
            metalness=embroidery*.72;rough=.89-.28*embroidery
        elif pearl:
            item.update(roughness=.60,fill=.11,env=.37,sheen=.35,sheenTint='#f1d7cb',sheenRough=.56,anisotropy=.62,coat=.055,specular=.33,bump=.0020)
            rough=.92-.27*lum
        else:
            item.update(roughness=.68,fill=.23 if '后裙' in n else .09,env=.31,sheen=.29,sheenTint='#d9a19a',sheenRough=.62,anisotropy=.48,metalness=.36,coat=.055,specular=.32,bump=.0019)
            rough=.90-.37*embroidery;metalness=embroidery;bump+=.12*embroidery
        code='fabric-'+path.stem.encode('ascii','ignore').decode('ascii').lower().replace('_','-').strip('-')
        code=''.join(c for c in code if c in 'abcdefghijklmnopqrstuvwxyz0123456789-')
        item['map']=code
        Image.fromarray(np.uint8(np.clip(np.dstack((bump,rough,metalness)),0,1)*255)).save(st.tex/('yuexiao-'+code+'-finish.png'))
