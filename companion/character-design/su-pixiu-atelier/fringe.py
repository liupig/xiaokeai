import numpy as np
from model import curve,mix,param
from PIL import Image
from textures import sample,HEAD_Y,ART_Y

def fringe(st):
    filename,uv=sample(st,199,(32,62,650,428),'parted-silver',(680,680))
    im=np.array(Image.open(st.tex/filename).convert('RGBA'))
    rgb=im[:,:,:3].astype(float)
    # Fine boundary hairs carry their own coverage at the flyaway ends.
    im[:,:,3]=np.uint8(255*np.clip((247-rgb.min(2))/21,0,1))
    Image.fromarray(im).save(st.tex/filename)
    mat=st.material('月银 · 中分前发',filename,alpha=.999,gloss=.055)
    crown=[(340,83),(355,78),(380,78),(412,91),(449,113),(474,145),(500,183),
           (512,219),(524,254),(544,285),(568,313),(601,330),(627,331),(638,327)]
    rim=[(340,232),(354,228),(370,230),(382,239),(387,264),(388,294),(405,321),
         (444,339),(462,359),(479,375),(516,393),(554,393),(602,373),(638,327)]
    t,u=param(88,43);a=curve(crown,t);b=curve(rim,t);xy=mix(a,b,u[...,None])
    from model import pixels
    from scipy.spatial import cKDTree
    surfaces=np.unique(np.concatenate([st.faces[n][0].ravel() for n in ('Face_','QingyiScalp','月银 · 分缝发根')]))
    skull=pixels([st.model.vertices[i].co for i in surfaces])
    tree=cKDTree(skull[:,:2])
    for side in (-1,1):
        xx=340+side*(xy[:,:,0]-340);yy=xy[:,:,1]
        wx=(xx*940/680-469)/240
        wy=np.interp(yy*940/680,ART_Y[::-1],HEAD_Y[::-1])
        px=wx/.02825;py=950-wy/.02825
        z=14-39*np.sqrt(np.maximum(.095,1-(px/36.5)**2-((py-200)/51.)**2))
        z+=6*np.clip((abs(px)-34)/22,0,1)
        dist,near=tree.query(np.stack((px,py),axis=-1),k=17)
        surf=np.min(np.where(dist<9.5,skull[near,2],100),axis=-1)
        z=np.minimum(z,surf-4.2)
        depth=1.4*np.sin(5.5*np.pi*t-3*u)+.6*np.sin(12*np.pi*t+u)
        st.grid(mat,np.stack((wx/.02825,950-wy/.02825,z-depth),2),uv(xx,yy),'頭',[side*.18,0,-1])

    # Fine temple locks break away from the swept fringe before rejoining the
    # shoulder-length groom. They retain their own tapered volume in profile.
    from model import unit
    silver='月银 · 顺丝长发'
    def strand(side,points,r):
        v=np.linspace(0,1,36);xy=curve(points,v)
        xp=(xy[:,0]*940/680-469)/240/.02825
        yp=950-np.interp(xy[:,1]*940/680,ART_Y[::-1],HEAD_Y[::-1])/.02825
        zz=9+.26*(xp-33)+.075*(xy[:,1]-350)+2*np.sin(v*4)
        p=np.column_stack((side*xp,yp,zz))
        st.tube(silver,p,r*(.035+.965*np.sin(np.pi*(.14+.86*v))**.8),'頭',6,aspect=.49)
    for side in (-1,1):
        strand(side,[(451,177),(486,216),(500,266),(537,303),(581,318),(601,294)],.38)
        strand(side,[(470,225),(492,285),(543,324),(576,347),(622,349),(636,325)],.27)
        strand(side,[(449,309),(472,358),(510,381),(551,393),(581,385)],.44)
        strand(side,[(465,331),(488,372),(535,400),(584,419),(593,406)],.25)
        strand(side,[(451,347),(477,393),(492,427),(519,445),(545,446)],.39)
        strand(side,[(457,348),(474,392),(479,423),(490,452),(493,468)],.22)
        strand(side,[(458,371),(467,415),(476,461),(494,486),(528,499)],.31)
        strand(side,[(476,393),(496,432),(511,472),(536,506),(567,514)],.17)