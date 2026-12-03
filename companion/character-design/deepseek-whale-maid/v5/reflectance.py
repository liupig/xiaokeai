"""Fit the studio diffuse response in UV space, keeping the reference's pattern in place."""
from pathlib import Path
import json,sys,cv2,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt
here=Path(__file__).resolve().parent;cache=here.parent/'work/v5-patterns'
def read(name):return cv2.imread(str(cache/(name+'.png')),cv2.IMREAD_UNCHANGED)[:,:,[2,1,0]].astype('f')/65535
def linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x):return np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,0)**(1/2.4)-.055)
views=[]
source=Image.open(sys.argv[1]).convert('RGB')
outlines=np.load(cache/'masks.npz')
for view in ['front','profile','back','left']:
    uv=read('uv-'+view);black=read('black-'+view);grey=read('grey-'+view)
    views.append((uv,np.clip((grey-black)/.10,.15,9.5),np.clip(black,0,.18)))

def registered_albedo(base,kind,name,j):
    # Align the woven pattern on the *fitted* and rigged surface, including the
    # shoulder allowances added after cutting. Transfer only where this fabric
    # is visible in both the model and the corresponding reference exposure.
    h,w=base.shape[:2];sums=np.zeros_like(base);weights=np.zeros((h,w,1),'f')
    for i,(cx,(uv,L,S)) in enumerate(zip((462,990),views[:2])):
        rect=(cx-215,131,cx+215,561)
        mask=np.unpackbits(outlines[kind+str(i)]).reshape(source.height,source.width)
        area=mask[131:561,cx-215:cx+215]
        shot=source.crop(rect)
        if kind=='cuff' and i==0 and name.endswith('L'):
            area=area[:,::-1]
            shot=shot.transpose(Image.FLIP_LEFT_RIGHT)
        mask=cv2.resize(area,(720,720),interpolation=cv2.INTER_NEAREST)>0
        dist,index=distance_transform_edt(~mask,return_indices=True)
        photo=np.asarray(shot.resize((720,720),Image.BICUBIC),dtype='f')[tuple(index)]/255
        allowed=np.uint8(abs(uv[:,:,2]*255-(j+1))<.075)
        good=cv2.erode(allowed,np.ones((3,3),'uint8')).astype(bool)&(dist<15)
        co=uv[good];x=np.clip(np.rint(co[:,0]*(w-1)).astype(int),0,w-1);y=np.clip(np.rint((1-co[:,1])*(h-1)).astype(int),0,h-1)
        gain=np.exp(-(dist[good]/8)**2)
        desired=srgb(np.clip((linear(photo[good])-S[good])/L[good],.001,.95))
        diff=desired-base[y,x]
        weight=np.zeros((h,w,1),'f');field=np.zeros_like(base)
        np.add.at(weight[:,:,0],(y,x),gain);np.add.at(field,(y,x),diff*gain[:,None])
        # Front and profile share a seam. The better-resolved view of a texel
        # gets more weight, then the adjustment fades into unobserved regions.
        field=gaussian_filter(field,(1.35,1.35,0))
        weight=gaussian_filter(weight,(1.35,1.35,0))
        sums+=field*weight;weights+=weight*weight
    strength=.95*weights/(weights+.00045)
    return np.clip(base+strength*sums/np.maximum(weights,1e-7),0,1)
for j,(name,kind,bone) in enumerate(json.loads((cache/'parts.json').read_text(encoding='utf8'))):
    ref=np.asarray(Image.open(cache/(name+'.png')).convert('RGB'),dtype='f')/255
    h,w=ref.shape[:2];weight=np.zeros((h,w),'f');sums=np.zeros((h,w,6),'f')
    for uv,L,S in views:
        good=cv2.erode(np.uint8(abs(uv[:,:,2]*255-(j+1))<.08),np.ones((3,3),'uint8')).astype(bool)
        co=uv[good];x=np.clip(np.rint(co[:,0]*(w-1)).astype(int),0,w-1);y=np.clip(np.rint((1-co[:,1])*(h-1)).astype(int),0,h-1)
        np.add.at(weight,(y,x),1);np.add.at(sums,(y,x),np.c_[L[good],S[good]])
    spread=gaussian_filter(weight,4.8);field=gaussian_filter(sums,(4.8,4.8,0))/np.maximum(spread[:,:,None],1e-5)
    valid=spread>.02
    if valid.any():
        dist,ix=distance_transform_edt(~valid,return_indices=True);field=field[tuple(ix)]
        mid=np.median(field[valid],axis=0);fade=np.exp(-dist/(.17*max(h,w)))[:,:,None]
        field=mid+(field-mid)*fade
    else:field=np.broadcast_to([1,1,1,.004,.004,.004],(h,w,6))
    L,S=np.split(field,2,axis=2)
    # Remove broad studio shading from the painted colour. The final shader
    # supplies that shading through real diffuse, satin sheen and shadow.
    albedo=np.clip((linear(ref)-S)/np.maximum(L,.15),.001,.96)
    base=srgb(albedo)
    corrected=registered_albedo(base,kind,name,j)
    if kind=='skirt':
        # A narrow gold welt is sewn at a constant distance from the cut
        # edge. Interpolating colours from two camera views breaks that welt
        # wherever the projected line falls on opposite sides of a pleat.
        mesh=np.load(cache/(name+'.npz'))['xyz']
        depth=cv2.resize(mesh[-1:,:,2]-mesh[:,:,2],(w,h),interpolation=cv2.INTER_CUBIC)
        embroidery=np.clip((37-depth)/9,0,1)[:,:,None]
        corrected=corrected*(1-.87*embroidery)+base*(.87*embroidery)
        a=np.linspace(-np.pi,np.pi,w)
        line=12.3+.65*np.cos(13*a+.38)+.33*np.sin(4*a)
        welt=np.clip((1.18-abs(depth-line[None,:]))/.57,0,1)[:,:,None]
        lustre=.89+.115*np.cos(13*a+.35)+.028*np.sin(27*a)
        gold=np.array([196,161,133],dtype='f')[None,None,:]*lustre[None,:,None]/255
        dyed=srgb(np.clip((linear(gold)-S)/np.maximum(L,.15),.001,.96))
        corrected=corrected*(1-welt)+dyed*welt
    im=np.uint8(corrected*255+.5);Image.fromarray(im).save(cache/(name+'-graded.png'))
