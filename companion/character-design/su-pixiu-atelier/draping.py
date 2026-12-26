"""Tailor the pendant back of the sleeves and the long, turned silk stoles."""
import cv2
import numpy as np
from scipy.ndimage import maximum_filter,gaussian_filter
from model import pixels,param,curve,bdef
from pattern import Atelier,rails,strip
from fitting import DressedPose

def details(st):
    at=Atelier(st);pose=DressedPose(st);gold='香槟金 · 鎏线'
    # The open sleeve turns over the base of the brushes. Fit its return to
    # the actual posed volume, preserving the attachment on the upper arm.
    furids=np.unique(np.concatenate([np.concatenate(g).flatten() for n,g in st.faces.items() if n.startswith('霜绒')]))
    pts=pixels([st.model.vertices[j].co for j in furids])
    xx=np.clip(np.rint(pts[:,0]+340).astype(int),0,682);yy=np.clip(np.rint(pts[:,1]).astype(int),0,1023)
    depth=np.zeros((1024,683),dtype='f');np.maximum.at(depth,(yy,xx),pts[:,2])
    depth=gaussian_filter(maximum_filter(depth,size=13),4.5)
    t,u=param(54,35)
    def rück(p,offset):
        x=np.clip(np.rint(p[:,:,0]+340).astype(int),0,682);y=np.clip(np.rint(p[:,:,1]).astype(int),0,1023)
        return np.maximum(p[:,:,2],depth[y,x]+offset)
    for side in (-1,1):
        tag='左' if side==1 else '右';arm=tag+'腕';elbow=tag+'ひじ'
        first=len(st.model.vertices)
        def reverse(q):
            x=q[:,:,0] if side==1 else 680-q[:,:,0]
            return np.stack(((340-x)/1.036,950+(q[:,:,1]-950)/1.036,np.zeros_like(x)),2)
        def weight(p):return [st.blend(arm,elbow,np.clip((y-377)/38,0,1)) for y in p[:,:,1].ravel()]
        L=[(235,392),(228,407),(216,423),(205,438),(191,453),(182,469)]
        R=[(269,381),(264,422),(260,468),(256,512),(253,562),(247,601)]
        back=at.textile('贝缎 · '+tag+'垂袖后襟','rear-cuff-'+str(side),185,strip(L,R),size=(512,860))
        q=rails(L,R,t,u);p=reverse(q)
        p[:,:,2]=26+70*t+10*np.sin(np.pi*u)
        fitted=rück(p,6)
        fade=np.clip(t/.25,0,1)
        p[:,:,2]=np.minimum(181,p[:,:,2]+fade*(fitted-p[:,:,2]))
        st.grid(back,p,np.stack((u,t),2),weight(p),[0,0,1])
        st.tube(gold,p[:,-1],.39,weight(p[:,-1:]),6)
        st.tube(gold,p[-1],.43,weight(p[-1:]),6)
        # The back edge turns into a separate, translucent pointed wrist scarf.
        l=[(189,472),(198,500),(209,538),(206,582),(191,617),(174,656),(175,693),(191,721)]
        r=[(227,494),(243,526),(247,569),(240,612),(217,650),(195,683),(183,705),(191,721)]
        veil=at.textile('绢绡 · '+tag+'腕后飘纱','rear-wrist-'+str(side),185,strip(l,r),size=(440,810),alpha=.72,gain=.96)
        q=rails(l,r,t,u);p=reverse(q);p[:,:,2]=58+94*t+9*np.cos(4*t+np.pi*u)
        p[:,:,2]=np.minimum(193,rück(p,3.3))
        st.grid(veil,p,np.stack((u,t),2),elbow,[0,0,1])
        st.tube(gold,p[:,0],.31,elbow,6)
        pose.to_bind(first)
    # Double-sided gossamer falls from the crossed waist to the floor.
    for side in (-1,1):
        tag='左' if side>0 else '右'
        if side<0:
            L=[(297,446),(279,486),(260,544),(234,608),(204,665),(170,706),(133,730),(98,751),(68,779),(51,810)]
            R=[(302,453),(291,505),(275,561),(251,632),(227,689),(206,723),(177,747),(141,762),(104,784),(51,810)]
            L2=[(172,707),(122,736),(84,760),(60,785),(64,806),(80,831),(99,857)]
            R2=[(216,716),(181,742),(132,765),(103,790),(99,807),(100,837),(99,857)]
        else:
            L=[(366,435),(380,474),(398,524),(418,579),(443,640),(466,683),(494,709),(523,729),(552,751),(568,775)]
            R=[(381,435),(397,474),(414,518),(437,571),(466,627),(493,668),(515,691),(541,711),(565,739),(568,775)]
            L2=[(477,681),(502,710),(531,736),(540,761),(536,787),(531,820),(532,853)]
            R2=[(511,685),(540,708),(560,733),(568,757),(572,779),(558,816),(532,853)]
        for k,(a,b) in enumerate(((L,R),(L2,R2))):
            mat=at.textile('绢绡 · '+tag+('腰侧长带' if k==0 else '回折纱尖'),'front-stole-'+str(side)+'-'+str(k),
                           187,strip(a,b),size=(390,900),alpha=.66 if k==0 else .53)
            q=rails(a,b,t,u);y=q[:,:,1];x=q[:,:,0]-340
            z=-56+21*t+9*np.sin(7*t+2*u)+13*(u-.5)*np.sin(5*t+side)
            p=np.stack((x,y,z),2)
            bones=['裾'+tag+str(j) for j in range(4)]
            weight=[st.chain(bones,np.clip((h-442)/487,0,1)) for h in y.ravel()]
            st.grid(mat,p,np.stack((u,t),2),weight,[side*.15,0,-1])
            st.tube(gold,p[:,0],.24,[st.chain(bones,np.clip((h-442)/487,0,1)) for h in y[:,0]],6)
