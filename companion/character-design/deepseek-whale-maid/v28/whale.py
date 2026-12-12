"""Author a closed tail from paired dorsal/ventral landmarks on the drawing.

All sections meet at shared vertices. Both sides of the fork inherit the
peduncle's cross-section, with the thickness pinched out at the notch.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import Image
import cv2

here=Path(__file__).resolve().parent
source=np.asarray(Image.open(here/'鱼尾设定.png').convert('RGB')).astype('f')
tau=2*np.pi

def ease(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)

# Each row gives the two silhouette points, half thickness in depth, transverse
# sweep in depth, and the height of the same station in the lowered front pose.
shaft=[
 (1007,394,989,419,12,0,407),(1039,419,1007,454,25,0,435),
 (1070,450,1029,497,29,0,467),(1094,479,1053,534,29,0,498),
 (1115,497,1076,556,26,0,523),(1131,507,1095,571,24,0,544),
 (1146,527,1117,587,22,0,563),(1165,547,1141,600,19,0,583),
 (1188,568,1168,612,17,0,602),(1213,582,1200,619,14,0,618),
 (1239,592,1236,620,12,1,630),(1263,591,1266,615,10,2,640),
 (1283,585,1291,605,8,3,647),(1294,578,1313,587,6.5,4,652)]
fan=[
 shaft[-1],(1299,572,1329,576,5.7,9,659),(1302,564,1347,565,5.1,16,670),
 (1300,553,1368,553,4.8,25,680),(1295,541,1381,541,4.1,33,692),
 (1286,528,1393,528,3.8,41,704),(1278,516,1402,516,3.4,46,713),
 (1273,507,1405,507,3.,49,718)]
# Left and right lobes have different lengths and curl in opposite directions.
left=[
 (1273,507,1335,507),(1270.4,496,1330,496),(1270.3,484,1319,484),
 (1273,471,1305,471),(1278.5,457,1295,457),(1286.5,445,1294,445),
 (1295,436.8,1299,436.8),(1304.5,430,1304.5,430)]
right=[
 (1335,507,1405,507),(1340,488,1411.5,488),(1354,467,1414,467),
 (1373,452,1413.5,452),(1387,442,1411.5,442),(1393,429,1408.5,429),
 (1393,417,1403,417),(1389,407,1396,407),(1382.3,396.5,1382.3,396.5)]
fork=(1335-1273)/(1405-1273)

def stations(rows):
    a=np.asarray(rows,dtype=float)
    metric=np.r_[0,np.linalg.norm(np.diff((a[:,:2]+a[:,2:4])*.5,axis=0),axis=1).cumsum()]
    return PchipInterpolator(metric/metric[-1],a)

traces=[stations(x) for x in (shaft,fan,left,right)]

def surface(zone,t,u):
    t,u=np.broadcast_arrays(t,u)
    local=(1-np.cos(tau*u))*.5
    cross=np.sin(tau*u)
    v=traces[zone](t)
    xp=v[...,0]*(1-local)+v[...,2]*local
    yp=v[...,1]*(1-local)+v[...,3]*local
    if zone<2:
        depth=v[...,4]
        spread=v[...,5]
        fz=v[...,6]; span=local
    else:
        s0,s1=(0,fork) if zone==2 else (fork,1.)
        span=s0+(s1-s0)*local
        depth=(3.-1.5*t)*(1-t**3)**.8
        # Keep the notch position, then make each lobe taper towards its tip.
        sign=-1 if zone==2 else 1
        hub=49*(2*span-1)
        tip=sign*(98 if zone==2 else 103)
        spread=None
        fz=718+(65 if zone==2 else 69)*t
    # The faces meet at the cleft; match the two smaller semicircles at the
    # last large ring. Ease their profiles into the oval body over the fan.
    a0=np.where(span<fork,span/fork,(span-fork)/(1-fork))
    pair=np.sign(cross)*np.sqrt(np.maximum(0,4*a0*(1-a0)))
    if zone==1:
        q=ease((t-.55)/.45)
        thickness=cross*(1-q)+pair*q
    else: thickness=cross
    if zone<2: sweep=spread*(2*span-1)
    else: sweep=hub*(1-t)+tip*t
    rays=2*np.pi*(span*18+.28*np.sin(2*np.pi*span)+.36*t*np.sin(np.pi*span))
    strength=(.72*ease(t/.7) if zone==1 else .72*(1-t**2) if zone>1 else 0)
    relief=strength*(.68*np.cos(rays)+.32*np.cos(2*rays))*abs(thickness)
    if zone>0:
        progress=ease((584-yp)/78)
        spine=1303+.16*(582-yp)
        global_sweep=(xp-spine)*(.15+.89*progress)+.004*(xp-spine)**2*progress
        q=ease(t/.38) if zone==1 else 1
        sweep=sweep*(1-q)+global_sweep*q
    depthx=sweep+depth*thickness+relief*.24
    world=np.stack([.00188*depthx,.00188*(xp-974),.00190*(978-yp)],-1)
    # Front drawing uses a dropped pose. This is a native, animatable morph.
    if zone==0:
        radius=np.interp(t,[0,.28,.50,.75,1],[12,23,14,9,6.7])
        dx=radius*cross+4*(2*span-1)*ease((t-.75)/.25)
        cy=(v[...,0]+v[...,2])*.5
        behind=.00188*(cy-974)-.00188*(2*span-1)*(radius*.89)
    else:
        if zone==1:
            half=np.interp(fz,[652,659,670,680,692,704,713,718],[4,14,34,51,65,78,87,91])
            spread=np.where(span<fork,span/fork-1,(span-fork)/(1-fork))
            dx=half*((2*span-1)*(1-t)+spread*t)+6.7*(1-t)*cross
            behind=.629+.022*t-.0112*(2*span-1)*(1-t)+.006*thickness*t
        else:
            near=zone==2
            heights=[0,.12,.24,.38,.53,.70,.86,1.]
            outer=np.interp(t,heights,[91,95,99,102,104,104,103,99 if near else 103])
            inner=np.interp(t,heights,[0,2,6,15,35,66,89,99 if near else 103])
            dx=-(outer*(1-local)+inner*local) if near else inner*(1-local)+outer*local
            behind=.651+.055*t+.006*thickness*(1-t)
    low=np.stack([dx*.00188,behind,.00190*(978-fz)],-1)
    if zone==0:
        q=ease((t-.23)/.39)[...,None]
        low=world+q*(low-world)
        # Settle the neck onto the start of the folded fin.
        q=ease((t-.83)/.17)
        low[...,1]+=q*(.629-.00188*(cy-974))
    return world,low,xp,yp,span

def swatch(zone,t,u):
    _,lowered,x,y,s=surface(zone,t,u)
    # Sample inside the silhouette at the final texel to exclude the grey
    # backdrop. Estimate the hidden sacral and under-skirt scales from skin
    # on the adjacent exposed shaft.
    mid=traces[zone](t)
    x=.973*x+.027*(mid[...,0]+mid[...,2])*.5
    y=.973*y+.027*(mid[...,1]+mid[...,3])*.5
    def sample(x,y):
        return cv2.remap(source,x.astype('f'),y.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    color=sample(x,y)
    if zone==0:
        sx=1140+44*(.5-.5*np.cos(t*8*np.pi))
        high=np.interp(sx,[1140,1150,1160,1170,1184],[521,534,545,555,568])
        low=np.interp(sx,[1140,1150,1160,1170,1184],[600,604,609,612,615])
        under=sample(sx,high+3+(low-high-7)*s)
        visible=ease((x-1082)/55)*ease((y-514)/14)
        color=color*visible[...,None]+under*(.44+.48*ease(t/.54))[...,None]*(1-visible[...,None])
        fx=462+lowered[...,0]/.00188;fy=978-lowered[...,2]/.00190
        # The front meridian is visible when the tail drops between the legs.
        span=np.interp(fy,[516,536,557,586,610,632,651],[8,10,12,13,12,8,8])
        fx=462+span*np.tanh((fx-462)/span)
        front_color=sample(fx,np.clip(fy,529,652))
        weight=ease((s-.54)/.37)*ease((fy-512)/25)
        color+=weight[...,None]*(front_color-color)
        phase=t*41+.13*np.sin(u*tau*2)
        facets=(np.cos(tau*(phase+u*17))+np.cos(tau*(phase-u*17)))*.25+.5
        ridge=np.exp(-((facets-.38)/.11)**2)
        height=.31+.42*facets+.18*ridge
        metal=.32+.20*facets
        rough=.71-.24*facets
        color+=((facets-.5)*5.5-ridge*2.0)[...,None]
    else:
        rays=tau*(s*30+.45*np.sin(s*tau)+.35*t*np.sin(np.pi*s))
        fine=.5+.5*np.cos(rays)
        height=.30+.35*fine+.09*np.cos(rays*3)
        metal=.12+.20*fine
        rough=.76-.22*fine
        color+=((fine-.5)*4)[...,None]
    # Reduce the baked studio peak and leave a real varnish reflection
    # available to the stage lamp. Bright veins retain their cool cyan hue.
    luma=np.maximum(0,color@np.array([.22,.60,.18]))/255
    pigment=np.clip(color,0,255)
    detail=np.stack([height,rough,metal],-1)*255
    return pigment,detail

def save_rgb(name,data):
    Image.fromarray(np.uint8(np.clip(data+.5,0,255))).save(here/(name+'.png'))

def stage_pigment(rgb,name,x,y,weight):
    measured=np.load(here/'鲸尾舞台响应.npz')
    illum=cv2.remap(measured[name+'照度'],(x-970).astype('f'),(y-380).astype('f'),
                    cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    target=np.clip(rgb/(1+(illum-1)*weight)[...,None],0,255)
    result=np.empty_like(target)
    for i in range(3):
        display=measured[name][:,i]
        level=np.interp(target[:,:,i],display,measured['levels'])/255
        linear=np.where(level<.04045,level/12.92,((level+.055)/1.055)**2.4)/4.25
        result[:,:,i]=255*np.where(linear<.0031308,linear*12.92,1.055*linear**(1/2.4)-.055)
    return result

def hue_match(rgb,zone):
    gain=np.load(here/'鲸尾色相校准.npz')[zone]
    gain=cv2.resize(gain,(rgb.shape[1],rgb.shape[0]),interpolation=cv2.INTER_LINEAR)
    s=np.clip(rgb/255,0,1)
    linear=np.where(s<.04045,s/12.92,((s+.055)/1.055)**2.4)*gain
    return 255*np.where(linear<.0031308,linear*12.92,1.055*linear**(1/2.4)-.055)

def textures():
    for i,name in enumerate(['蓝晶鳞']):
        w,h=(768,1536) if i==0 else (768,768)
        u,t=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
        col,fin=swatch(i,t,u)
        _,_,x,y,_=surface(i,t,u)
        col=stage_pigment(col,'鳞',x,y,.25+.75*ease(np.sin(tau*u)))
        save_rgb(name,hue_match(col,'鳞'));save_rgb(name+'表面',fin)
    # One continuous tangent frame and one sampling field across the branching fin.
    # Extend the membrane pigment at the contour before filtering the atlas.
    from scipy.ndimage import distance_transform_edt
    patch=source[386:607,1250:1426].copy()
    r,g,b=patch.transpose(2,0,1)
    valid=((b-r>69)&(b-g>32)) | ((b>230)&(g>170))
    valid=cv2.morphologyEx(valid.astype('uint8'),cv2.MORPH_CLOSE,np.ones((3,3),'uint8')).astype(bool)
    idx=distance_transform_edt(~valid,return_distances=False,return_indices=True)
    patch=patch[tuple(idx)]
    color=cv2.resize(patch,(880,1105),interpolation=cv2.INTER_CUBIC)
    # Dress the cut edge with the pale membrane rim seen in the drawing.
    # Using actual geometry for coverage prevents backdrop and isolated specks
    # from leaking along the thin outer lobe at glancing angles.
    coverage=np.zeros((1105,880),'uint8')
    for z in (1,2,3):
        pts=traces[z](np.linspace(0,1,260))
        edge=np.vstack((pts[:,:2],pts[::-1,2:4]))
        cv2.fillPoly(coverage,[np.int32(np.round((edge-[1250,386])*5+2))],1)
    dist=cv2.distanceTransform(coverage,cv2.DIST_L2,5)
    safe=dist>8
    near=distance_transform_edt(~safe,return_distances=False,return_indices=True)
    color=color[tuple(near)]
    rim=(1-ease((dist-1)/6))[...,None]
    row=np.indices(dist.shape)[0]/5+386
    rim*=ease((578-row)/42)[...,None]
    color=color*(1-.71*rim)+np.array([186,195,250])*.71*rim
    # Use the front drawing on the opposite face. Restore parts hidden by the
    # knees from the side, and feather the visible zones into that pigment.
    from scipy.interpolate import LinearNDInterpolator
    pts=[];mapped=[]
    for zone in (1,2,3):
        t,s=np.meshgrid(np.linspace(0,1,72),np.linspace(.503,.997,72),indexing='ij')
        _,q,x,y,_=surface(zone,t,s)
        pts.append(np.column_stack([x.ravel(),y.ravel()]))
        mapped.append(np.column_stack([462+q[...,0].ravel()/.00188,978-q[...,2].ravel()/.00190]))
    yy,xx=np.indices(dist.shape)
    xy=LinearNDInterpolator(np.concatenate(pts),np.concatenate(mapped),fill_value=-100)(1250+(xx-2)/5,386+(yy-2)/5)
    front=cv2.remap(source,xy[...,0].astype('f'),xy[...,1].astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    red,green,blue=front.transpose(2,0,1)
    blue_conf=ease((blue-red-45)/27)*ease((blue-green-25)/23)*(xy[...,0]>0)
    blue_conf=cv2.GaussianBlur(blue_conf,(0,0),3)*blue_conf
    back=color+(front-color)*blue_conf[...,None]
    luma=color@np.array([.24,.59,.17])/255
    ridges=luma-cv2.GaussianBlur(luma,(0,0),6)
    sx,sy=1250+(xx-2)/5,386+(yy-2)/5
    color=stage_pigment(color,'鳍',sx,sy,1.)
    back=stage_pigment(back,'鳍',sx,sy,.11)
    save_rgb('双叶鳍膜',hue_match(np.concatenate([color,back],axis=1),'鳍'))
    finish=np.stack([.45+.6*ridges,.69-.15*luma,.16+.14*luma],-1)*255
    save_rgb('双叶鳍膜表面',np.concatenate([finish,finish],axis=1))

def shell():
    vertices=[];lowered=[];weights=[];faces=[];uv=[];mats=[]
    # The two sub-rings sample the very same span coordinates at the fork.
    spans=np.r_[fork*(1-np.cos(np.linspace(0,np.pi,41)))/2,
                fork+(1-fork)*(1-np.cos(np.linspace(0,np.pi,45)[1:]))/2]
    def angles(s):
        f=np.arccos(np.clip(1-2*s,-1,1))/tau
        return np.r_[f,1-f[-2:0:-1]]
    axes=[angles(spans),angles(spans),np.arange(80)/80,np.arange(88)/88]
    def add(pos,low,b):
        i=len(vertices);vertices.append(pos);lowered.append(low);weights.append(b);return i
    def row(zone,t):
        a=axes[zone]
        p,d,*_=surface(zone,t,a)
        centers=[0,.31,.59,.84,1.]
        axis=t if zone==0 else 1
        ids=np.arange(5)
        w=np.array([np.interp(axis,centers,(ids==i).astype(float)) for i in ids])
        return [add(v,alt,w) for v,alt in zip(p,d)]
    def quad(a,b,zone,t0,t1):
        u=np.r_[axes[zone],1.]
        for j in range(len(a)):
            k=(j+1)%len(a)
            ids=[a[j],a[k],b[k],b[j]]
            coords=[(u[j],t0),(u[j+1],t0),(u[j+1],t1),(u[j],t1)]
            # Tip/cap collapses naturally to a single triangle.
            for c in [(0,1,2),(0,2,3)]:
                tri=[ids[n] for n in c]
                if len(set(tri))<3:continue
                faces.append(tri);uv.append([coords[n] for n in c]);mats.append(zone)
    ring=row(0,0);p=np.array(vertices);d=np.array(lowered)
    cap=add(p.mean(0),d.mean(0),weights[0])
    for i in range(len(ring)):
        faces.append([cap,ring[(i+1)%len(ring)],ring[i]]);uv.append([(0,0)]*3);mats.append(0)
    for zone,n in [(0,124),(1,58)]:
        for j in range(1,n+1):
            next_ring=row(zone,j/n)
            if zone==1 and j==n:
                # Front/back faces pinch together at the single fork vertex.
                next_ring[-40]=next_ring[40]
            quad(ring,next_ring,zone,(j-1)/n,j/n);ring=next_ring
    for zone,start,end,n in [(2,0,40,55),(3,40,84,68)]:
        half=ring[start:end+1]
        other=[ring[-i] for i in range(end-1,start,-1)]
        parent=half+other
        for j in range(1,n+1):
            if j==n:
                p,d,*_=surface(zone,1.,0.)
                tip=add(p,d,[0,0,0,0,1]);child=[tip]*len(parent)
            else: child=row(zone,j/n)
            quad(parent,child,zone,(j-1)/n,j/n);parent=child
    p,d,f=np.array(vertices),np.array(lowered),np.array(faces)
    used,inv=np.unique(f.ravel(),return_inverse=True)
    f=inv.reshape(-1,3);p=p[used];d=d[used];w=np.asarray(weights)[used]
    # Consistent outward orientation and two-face adjacency, including cleft.
    edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
    assert (np.unique(edges,axis=0,return_counts=True)[1]==2).all()
    uv=np.asarray(uv)
    mats=np.asarray(mats,'i')
    mask=mats>0
    fin=p[f[mask]]
    flip=(uv[mask,:,0].mean(axis=1)>.5).astype('f')
    uv[mask,:,0]=.5*((fin[:,:,1]/.00188+974-1250+.5)/176+flip[:,None])
    uv[mask,:,1]=(978-fin[:,:,2]/.00190-386+.5)/221
    mats[mask]=1
    if np.einsum('ij,ij->i',p[f[:,0]],np.cross(p[f[:,1]],p[f[:,2]])).sum()<0:
        f=f[:,::-1];uv=uv[:,::-1]
    np.savez_compressed(here/'尾部裁片.npz',p=p.astype('f'),low=d.astype('f'),f=f.astype('i'),
                        w=w.astype('f'),uv=uv.astype('f'),mat=mats)

if __name__=='__main__':
    textures();shell()
    for name,box in [('鱼尾侧面',(1018,376,1441,653)),('鱼尾正面',(333,462,592,812))]:
        Image.fromarray(source.astype('uint8')).crop(box).save(here/(name+'.png'))
