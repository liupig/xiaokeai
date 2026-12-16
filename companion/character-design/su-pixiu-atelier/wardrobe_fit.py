"""Fit the opaque silk shells on the intact body and connect the jewelry mount points."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator,PchipInterpolator
from scipy.spatial import cKDTree
from model import pmx,UNIT
from restore_body import section_radius
from wardrobe_patterns import chart,normalize,sheet_path

def put(m,ids,p,n):
    for index,point,normal in zip(ids.ravel(),p.reshape(-1,3).tolist(),n.reshape(-1,3).tolist()):
        m.vertices[index].co=point;m.vertices[index].normal=normal

def tube(m,ids,centre,radius):
    segments,sides=ids.shape;tangent=normalize(np.gradient(centre,axis=0))
    a=normalize(np.cross(tangent,np.broadcast_to([0.,1.,0.],tangent.shape)));b=normalize(np.cross(tangent,a))
    circ=np.linspace(0,2*np.pi,sides)
    normal=a[:,None]*np.cos(circ)[None,:,None]+b[:,None]*np.sin(circ)[None,:,None]
    put(m,ids,centre[:,None]+normal*radius,normal)

def fit(m,groups,refs,runtime,find_components):
    # Extract the radial support from the complete V37/V20 skin with the same weights.
    levels,angles,rr=section_radius(m.vertices,[g.tolist() for g in groups[:19]])
    smooth=gaussian_filter(rr,(2.5,2.1),mode=('nearest','wrap'))
    radius=RegularGridInterpolator((levels,angles),np.maximum(rr,smooth-.012),bounds_error=False,fill_value=None)
    def radius_at(y,a):return radius(np.stack([np.clip(y,levels[0],levels[-1]),(a+np.pi)%(2*np.pi)-np.pi],-1))
    def sline(x,xp,yp):return PchipInterpolator(xp,yp)(np.clip(x,xp[0],xp[-1]))
    shells={}
    for idx,shape in [(23,(45,93)),(24,(45,93)),(25,(42,85)),(26,(42,85))]:
        t,u=np.meshgrid(np.linspace(0,1,shape[0]),np.linspace(0,1,shape[1]),indexing='ij')
        front=idx in (23,25);chest=idx in (23,24)
        a=(u-.5)*np.pi+(0 if front else np.pi);s=np.sin((u-.5)*np.pi)
        if chest:
            top=sline(s,[-1,-.84,-.64,-.30,0,.36,.68,.86,1],[321,309,307,315,326,313,305,309,321]) if front else 321+19*(1-s*s)
            bottom=np.full_like(t,387)
            ease=.055+.014*np.sin(t*np.pi)
        else:
            top=sline(s,[-1,-.82,-.40,-.08,.30,.75,1],[368,368,373,378,366,356,368]) if front else 368+5*(1-s*s)
            bottom=sline(s,[-1,-.8,-.46,-.16,.38,.73,1],[423,431,451,435,412,416,423]) if front else 423-6*(1-s*s)
            ease=.25+.025*np.sin(t*np.pi)
        h=(950-((1-t)*top+t*bottom))*UNIT;r=radius_at(h,a)+ease
        p=np.stack((r*np.sin(a),h,.28-r*np.cos(a)),2)
        norm=normalize(np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)))
        expected=np.stack((np.sin(a),0*a,-np.cos(a)),2)
        norm[np.sum(norm*expected,axis=2)<0]*=-1
        ids=np.unique(groups[idx]).reshape(shape);put(m,ids,p,norm);shells[idx]=(p,norm)
    # Match both side seams exactly; cloth normals remain per-piece.
    for fr,bk in [(23,24),(25,26)]:
        pf,nf=shells[fr];pb,nb=shells[bk]
        for left,right in [(0,-1),(-1,0)]:
            mid=(pf[:,left]+pb[:,right])/2;pn=normalize(nf[:,left]+nb[:,right])
            pf[:,left]=pb[:,right]=mid;nf[:,left]=nb[:,right]=pn
        for i,pp,nn in [(fr,pf,nf),(bk,pb,nb)]:put(m,np.unique(groups[i]),pp,nn)
    def component(i,k):
        tags=find_components(groups[i]);return np.unique(groups[i][tags==k])
    for k,idx in [(0,23),(1,24)]:
        edge=shells[idx][0][0]
        tube(m,component(20,k).reshape(len(edge),-1),edge,.012)
    for k,idx in [(0,25),(1,26)]:
        edge=shells[idx][0][-1]
        tube(m,component(22,k).reshape(len(edge),-1),edge,.020)
    # Art follows the garment pattern domain on the complete underlayer as well as the cut overlays.
    for i,num,shape in [(23,193,(45,93)),(25,191,(42,85)),(29,200,(70,39))]:
        t,u=np.meshgrid(np.linspace(0,1,shape[0]),np.linspace(0,1,shape[1]),indexing='ij')
        q=chart(i,t,u)/[800,1200 if num==200 else 800]
        for index,uv in zip(np.unique(groups[i]),q.reshape(-1,2)):m.vertices[index].uv=uv.tolist()
        tex=pmx.Texture();tex.path=str(runtime/'textures'/f'cut-fabric-{num}.jpg')
        m.materials[i].texture=len(m.textures);m.textures.append(tex)
    # Attach the pair of articulated drops directly to their surviving metal stems.
    for k in (0,1):
        link=component(19,59+2*k).reshape(4,-1)
        drop=component(21,k).reshape(4,-1)
        read=lambda ids:np.array([m.vertices[i].co for i in ids.ravel()]).reshape(*ids.shape,3)
        wire,gem=read(link),read(drop)
        delta=wire[-1].mean(0)-gem[0].mean(0)
        for index in drop.ravel():
            v=m.vertices[index];v.co=(np.array(v.co)+delta).tolist()
    # The right ankle has a fine crossed chain and drop. Only the left carries a crescent (187/200).
    right=component(20,8);points=np.array([m.vertices[i].co for i in right])
    centre=points.mean(0);points=centre+(points-centre)*[.27,.63,.69]
    for i,p in zip(right,points):m.vertices[i].co=p.tolist()
