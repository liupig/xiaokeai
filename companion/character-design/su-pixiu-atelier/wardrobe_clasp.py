"""Antique-gold waist fitting, projected from the standing drawing and backed by a pin."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
from scipy.interpolate import splprep,splev
from model import pmx,native
from wardrobe_patterns import sheet_path,triangulate,perimeter,normalize
from wardrobe_register import stage_xy

def clasp(m,groups,components,refs,runtime,register):
    # The lower leaf is a pendant; the little round drop on the right has its own stem.
    loops=[
    [(143,179),(130,172),(111,157),(102,137),(100,111),(105,99),(113,104),(127,125),(144,149),(154,145),(156,168)],
    [(135,166),(141,141),(156,124),(177,107),(187,98),(186,119),(181,142),(171,159),(158,173),(143,184)],
    [(157,185),(173,173),(191,166),(209,153),(235,133),(242,129),(238,153),(229,173),(214,190),(199,198),(185,203),(171,199)],
    [(180,195),(194,198),(203,204),(216,220),(233,241),(236,250),(231,252),(213,233),(192,213),(180,208)],
    [(150,197),(150,212),(137,222),(119,232),(89,248),(61,259),(51,272),(42,294),(38,296),(36,277),(22,292),(8,313),(12,293),(23,263),(37,236),(45,216),(53,208),(52,230),(67,223),(89,220),(115,209),(136,197)],
    [(152,208),(159,216),(159,237),(167,261),(184,290),(192,310),(196,329),(190,347),(186,348),(176,335),(169,310),(161,291),(155,270),(150,259),(150,285),(144,300),(141,301),(145,276),(147,248),(148,227)],
    [(135,175),(143,164),(157,154),(169,156),(172,169),(186,164),(198,166),(203,177),(204,193),(200,205),(188,218),(174,225),(161,220),(152,211),(143,224),(138,228),(136,216),(139,201),(132,193)],
    [(225,255),(231,252),(238,255),(241,263),(238,270),(231,271),(225,266)]]
    W,H=282,420
    mask=np.zeros((H,W),np.uint8)
    for loop in loops:
        pts=np.asarray(loop,float);sp,_=splprep(np.vstack((pts,pts[0])).T,s=0,per=True,k=2)
        curve=np.column_stack(splev(np.linspace(0,1,len(pts)*6),sp));cv2.fillPoly(mask,[np.round(curve).astype('i')],1)
    pic=Image.open(sheet_path(refs,200)).convert('RGB')
    # Keep the chart in the exact same pixel coordinate system as the full reprojection.
    full=pic.resize((533*4,800*4),Image.LANCZOS);art=np.array(full.crop((207*4,304*4,254*4,374*4)).resize((W,H),Image.LANCZOS))
    dist=distance_transform_edt(mask);bump=.030*np.clip(dist/8,0,1)+.016*np.clip(dist/22,0,1)
    bright=art.astype(float)@[.299,.587,.114];bump+=gaussian_filter(bright/255,1)*.014
    gy,gx=np.gradient(bump);xy,tr=triangulate(mask,3);ix=xy[:,0].astype(int);iy=xy[:,1].astype(int)
    col=art.astype(float);R,G,B=col.transpose(2,0,1);gold=mask.astype(bool)&(G>R*.46)&(G>B*1.09)
    take=distance_transform_edt(~gold,return_distances=False,return_indices=True);col=col[tuple(take)]
    txfile=runtime/'textures/200-antique-gold-clasp.png';Image.fromarray(np.uint8(np.clip(.79*col+np.array([31,22,12]),0,255))).save(txfile)
    tex=pmx.Texture();tex.path=str(txfile);m.textures.append(tex);ti=len(m.textures)-1
    tags=components(groups[19]);ids=np.unique(groups[19][np.isin(tags,range(40,48))])
    centre=np.array([m.vertices[i].co for i in np.unique(groups[19][tags==44])]).mean(0)
    # Compress the old nail, hinge and pin together directly behind the ornament.
    for j in ids:
        v=m.vertices[j];pt=np.array(v.co);v.co=(centre+(pt-centre)*[.26,.21,.52]+[0,0,.022]).tolist()
    xf=207+xy[:,0]/6.;yf=304+xy[:,1]/6.;xx,yy=stage_xy(xf,yf)
    z=centre[2]-.105-.0014*(xf-235)+.0012*(yf-334)-bump[iy,ix]
    pp=native(np.stack((xx,yy,np.zeros(len(xx))),1));pp[:,2]=z
    normals=normalize(np.stack((-gx[iy,ix]*168,gy[iy,ix]*168,-np.ones(len(ix))),1))
    weight=m.vertices[ids[0]].weight;first=len(m.vertices);cnt=len(xy)
    for p,n in [(pp,normals),(pp+[0,0,.052],-normals)]:
        for loc,no,uv in zip(p,n,xy/[W-1,H-1]):
            v=pmx.Vertex();v.co=loc.tolist();v.normal=no.tolist();v.uv=uv.tolist();v.weight=weight;v.edge_scale=0;m.vertices.append(v)
    t=tr.copy();fc=np.cross(pp[t[:,1]]-pp[t[:,0]],pp[t[:,2]]-pp[t[:,0]]);use=fc[:,2]<0;t[use]=t[use,::-1]
    edge=perimeter(t);l,r=edge.T
    faces=np.vstack((t,t[:,::-1]+cnt,np.column_stack((r,l,l+cnt)),np.column_stack((r,l+cnt,r+cnt))))
    mat=pmx.Material();mat.name=mat.name_e='腰扣錾金叶与垂珠';mat.texture=ti;mat.diffuse=[1,1,1,1]
    mat.ambient=[.04]*3;mat.specular=[.25]*3;mat.shininess=64;mat.edge_color=[0,0,0,0]
    register(mat,faces+first,'腰侧花扣与垂珠',None,dict(tint=[.96,.88,.75],map='',roughness=.37,metalness=.56,sheen=.02,specular=.48,anisotropy=.21,coat=.12,env=.38,fill=.12,bump=0))
