"""Cut silk panels around measured sections of the V37 body."""
import numpy as np
from PIL import Image
import cv2
from scipy.ndimage import gaussian_filter
from scipy.interpolate import PchipInterpolator
from scipy.interpolate import RegularGridInterpolator
from model import param, curve, mix, pixels, unit, bdef
from textures import sample

PI=np.pi


def silk(st):
    y,x=np.mgrid[:512,:512]/511
    phase=2*PI*(x+.074*np.sin(y*5+.4)+.037*np.sin(9*y+5*x))
    shine=np.cos(phase*3)*.034+np.maximum(0,np.cos(phase*4+y*3))**9*.09
    grain=.005*np.sin(x*1357)*np.cos(y*1149)
    for name,base in [('ivory',(224,205,201)),('chiffon',(201,165,191)),('garnet',(121,34,47))]:
        Image.fromarray(np.uint8(np.clip(np.array(base)*(1+(shine+grain)[:,:,None]),0,255))).save(st.tex/(name+'.png'))
    motif=np.array(st.ref(188,(720,720))).astype(float)
    # Isolate the vermilion/gold ink from the neutral design sheet.
    chroma=motif.max(2)-motif.min(2)
    ink=np.clip((chroma-11)/66,0,1)*np.clip((246-motif[:,:,2])/42,0,1)
    ink[:27]=0;ink[665:]=0;ink[:,:68]=0;ink[:,655:]=0
    yy,xx=np.mgrid[:1024,:512]/np.array([1023,511])[:,None,None]
    fold=.78+.22*np.cos(2*PI*(xx*2.15+.088*np.sin(7*yy)))+.1*np.maximum(0,np.cos(2*PI*(xx*3-.105*np.sin(7*yy))))**8
    woven=1+.014*np.sin(2*PI*xx*190)*np.cos(2*PI*yy*349)
    ground=np.array([129,39,48])*fold[:,:,None]*woven[:,:,None]
    mx=(360+(xx-.50)*1320).astype('f');my=((yy-.34)*1140).astype('f')
    plume=cv2.remap(ink.astype('f'),mx,my,cv2.INTER_LINEAR)
    plain=np.array([226,211,204])*(.95+.045*np.cos(12*xx+2*yy))[:,:,None]
    pearl=mix(plain,np.array([178,143,140]),(.51*plume)[:,:,None])
    Image.fromarray(np.uint8(np.clip(pearl,0,255))).save(st.tex/'pearl-plume.png')
    for fname,span,origin in [('side-brocade',.54,.39),('back-brocade',.68,.28)]:
        mx=(360+(xx-.51)*880+100*np.sin(3.4*yy)).astype('f')
        my=(720*(yy-origin)/span).astype('f')
        stamp=cv2.remap(ink.astype('f'),mx,my,cv2.INTER_LINEAR)
        foil=mix(np.array([186,113,86]),np.array([250,207,150]),(.5+.5*np.sin(xx*3+yy*9))[:,:,None])
        col=mix(ground,foil*(.84+.16*fold[:,:,None]),(.79*stamp)[:,:,None])
        border=(np.exp(-((xx-.043)/.0024)**2)+np.exp(-((xx-.060)/.0019)**2)+np.exp(-((xx-.958)/.0024)**2))*.77
        col=mix(col,foil,border[:,:,None])
        Image.fromarray(np.uint8(np.clip(col,0,255))).save(st.tex/(fname+'.png'))


def dress(st):
    silk(st)
    gold=st.material('香槟金 · 鎏线',color=(.80,.51,.24),gloss=.47)
    st.material('朱砂 · 耳坠',color=(.57,.042,.062),gloss=.26)
    # The host identifies this exact satin slot before reading its PBR manifest.
    ivory=st.material('Moon_MagnoliaSatin','ivory.png',gloss=.13)
    chinoiserie=st.material('羽纹 · 珍珠袖面','pearl-plume.png',gloss=.12)
    chiffon=st.material('烟紫 · 透绡','chiffon.png',alpha=.61,gloss=.11)
    lining=st.material('绛红 · 缎里','garnet.png',gloss=.13)
    textile={}
    for name,index,rect,key,size in [
        ('贝母 · 交叠胸衣',193,(40,130,359,398),'bodice',(400,450)),
        ('绛金 · 交襟束腰',191,(81,40,314,263),'sash',(400,450)),
        ('流金 · 前裙',187,(290,427,425,855),'tabard',(683,1024)),
        ]:
        texture,uv=sample(st,index,rect,key,size)
        textile[key]=(st.material(name,texture,gloss=.10),uv)
    textile['train']=(st.material('凤纹 · 后裾','back-brocade.png',gloss=.12),None)
    textile['overskirt']=(st.material('绯红 · 侧裾','side-brocade.png',gloss=.12),None)

    # Intersect the fitting mesh with horizontal planes, then cast rays from
    # the trunk centre. Separate arms and the two thighs can coexist in a slice.
    groups=[st.faces[n][0] for n in ('Up_Skin','Down_Skin','QingyiTorso')]
    co=pixels([v.co for v in st.model.vertices])
    tris=co[np.concatenate(groups)]
    levels=np.arange(282.,505.,2)
    angles=np.linspace(-PI,PI,121)
    radii=[]
    for y in levels:
        f=tris[(tris[:,:,1].min(1)<=y)&(tris[:,:,1].max(1)>y)]
        sections=[]
        for tri in f:
            hits=[]
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                if (a[1]<=y<b[1]) or (b[1]<=y<a[1]):
                    hits.append((a+(b-a)*(y-a[1])/(b[1]-a[1]))[[0,2]]-[0,12])
            if len(hits)==2: sections.append(hits)
        rs=[]
        if sections:
            a,b=np.array(sections).transpose(1,0,2)
            edges=b-a
            cross=lambda x,z:x[...,0]*z[...,1]-x[...,1]*z[...,0]
            for ang in angles:
                ray=np.array([np.sin(ang),-np.cos(ang)])
                det=cross(ray,edges)
                det[np.abs(det)<1e-9]=np.nan
                r=cross(a,edges)/det
                t=cross(a,ray)/det
                h=r[(r>1)&(t>=0)&(t<=1)]
                rs.append(np.min(h) if len(h) else 0.)
        else:rs=[35.]*len(angles)
        radii.append(rs)
    fitted=RegularGridInterpolator((levels,angles),np.array(radii),bounds_error=False,fill_value=None)
    def surface(y,a,allow):
        a,y=np.broadcast_arrays(a,y)
        level=[282,298,310,322,340,360,379,393,411,430,452,478,504]
        rx=np.interp(y,level,[45,50,50,48,44,40,36,35,39,46,53,57,58])
        rz=np.interp(y,level,[35,46,48,48,42,35,30,29,32,36,40,41,42])
        ellipse=1/np.sqrt((np.sin(a)/rx)**2+(np.cos(a)/rz)**2)
        measured=fitted(np.stack((np.clip(y,levels[0],levels[-1]),(a+PI)%(2*PI)-PI),-1))
        # The fitted donor has openings under its original outfit. For rays
        # crossing an arm or an opening, use the local torso envelope.
        ok=(measured>ellipse*.71)&(measured<ellipse*1.26)
        ease=gaussian_filter(np.maximum(np.where(ok,measured,0)-ellipse,0),sigma=(2.8,3.5))
        width=PchipInterpolator(level,[45,50,50,48,44,40,36,35,39,46,53,57,58])(y)
        depth=PchipInterpolator(level,[35,47,52,53,44,35,30,29,32,36,40,41,42])(y)
        return np.stack(((width+allow+.42*ease)*np.sin(a),y,12-(depth+allow+.42*ease)*np.cos(a)),-1)
    def trunk(t):
        y=float(t)
        if y<360:return st.blend('上半身2','上半身1',np.clip((y-349)/43,0,1))
        if y<416:return st.blend('上半身1','上半身',np.clip((y-382)/33,0,1))
        return st.blend('上半身','下半身',np.clip((y-415)/30,0,1))
    def rim(mat,p,r,weights):
        st.tube(mat,p,np.full(len(p),r),weights,6)
    # White sweetheart neckline and crossed crimson belt, continuous around the torso.
    for front in (True,False):
        t,u=param(26,81);a=(u-.5)*PI+(0 if front else PI)
        s=np.sin((u-.5)*PI);c=np.cos((u-.5)*PI)
        if front:
            top=299-8*np.sin(abs(s)*PI)**.8+14*abs(s)**3+13*np.exp(-(s/.21)**2)
        else:top=319+12*c**2
        bottom=393+5*c
        y=mix(top,bottom,t)
        p=surface(y,a,4.)
        if front:
            # A convex silk cup bridges the neckline seam in the donor torso.
            cup=8*np.exp(-((abs(s)-.47)/.34)**2-((y-315)/22)**2)
            p[:,:,2]-=cup
        if front:
            mat,uv=textile['bodice']
            sx=202+s*121*(1-.11*t)
            sy=mix(198-30*np.sin(abs(s)*PI)+18*abs(s)**3+15*np.exp(-(s/.2)**2),346-12*s,t)
            tc=uv(sx,sy)
        else:mat=ivory;tc=np.stack((u,t),2)
        outward=np.stack((np.sin(a),0*a,-np.cos(a)),2)
        st.grid(mat,p,tc,[trunk(v) for v in y.ravel()],outward)
        st.tube(ivory,p[0],.65,[trunk(v) for v in y[0]],6,width_axis=[0,1,0])
        top=371-11*s-7*abs(s)+9*np.exp(-((s+.15)/.42)**2) if front else 370-6*abs(s)
        bottom=427+22*np.exp(-((s+.40)/.36)**2)-9*s if front else 430-9*abs(s)
        y=mix(top,bottom,t)
        p=surface(y,a,5.7+.6*np.cos(t*6*PI+.6*s))
        mat,uv=textile['sash']
        sx=198+83*s*(1-.12*np.sin(t*PI))
        sy=mix(92-15*s-11*abs(s)+24*np.exp(-((s+.04)/.43)**2),
               182+31*np.exp(-((s+.43)/.36)**2)-15*s,t)
        st.grid(mat,p,uv(sx,sy),[trunk(v) for v in y.ravel()],outward)
    # A slender crescent and linked drops catch the hip twist.
    for side in (-1,1):
        ys=np.linspace(288,317,22)
        path=np.stack((side*np.linspace(32,40,len(ys)),ys,np.linspace(2,-19,len(ys))),1)
        st.tube(gold,path,.55,'上半身2',7)

    def hem_chain(side):
        leg='左' if side>0 else '右'
        names=[st.bone('裾'+leg+str(i), '下半身' if i==0 else '裾'+leg+str(i-1),
                        (side*(42+9*i),448+140*i,23+9*i),(side*(51+9*i),588+140*i,32+9*i))
                for i in range(4)]
        for i,driver,factor in [(0,leg+'足',.36),(2,leg+'ひざ',.17)]:
            bone=st.model.bones[st.bones[names[i]]]
            bone.hasAdditionalRotate=True
            bone.additionalTransform=(st.bones[driver],factor)
            bone.transform_order=2
        return names
    chains={s:hem_chain(s) for s in (-1,1)}
    def skirt_weights(t,x):
        result=[]
        for v,h in zip(t.ravel(),x.ravel()):
            if abs(h)>=16:
                result.append(st.chain(chains[1 if h>0 else -1],v))
                continue
            at=v*3;k=min(int(at),2);blend=at-k
            left=.5+h/32
            names=[chains[s][j] for s in (1,-1) for j in (k,k+1)]
            result.append(bdef([st.bones[n] for n in names],
                               [left*(1-blend),left*blend,(1-left)*(1-blend),(1-left)*blend]))
        return result
    def panel(key,p,uv,t,out):
        st.grid(textile[key][0],p,uv,skirt_weights(t,p[:,:,0]),out)
    # Fitted upper skirt continues underneath the crossed waist and closes
    # both side seams before the separate gores and leg openings begin.
    t,u=param(31,97);a=(u-.5)*2*PI;c=np.cos(a)
    y=mix(398+2*np.sin(a),527-14*np.cos(a)+9*np.sin(a-.5),t)
    rx=np.interp(y,[392,405,420,438,462,488,525,554],[35,41,47,55,64,69,73,72])
    rz=np.interp(y,[392,405,420,438,462,488,525,554],[30,33,38,42,47,50,51,51])
    p=np.stack(((rx+1.5*np.cos(6*a+3*t))*np.sin(a),y,12-rz*c),2)
    st.grid(lining,p,np.stack((u,t),2),[trunk(v) for v in y.ravel()],np.stack((np.sin(a),0*a,-c),2))
    # Back wrap, continuous across the seat with a long brocade train.
    t,u=param(55,83);a=mix(.91,2*PI-.91,u)
    flare=t**1.6
    r=45+22*np.sin(np.minimum(t*2,1)*PI/2)+47*flare+68*t**4
    y=mix(420+4*np.cos(a),918+23*np.cos(2*a)+11*np.sin(3*a),t)
    pleat=(3+7*t)*np.sin(9*a+2.8*t)
    p=np.stack(((r+pleat)*np.sin(a),y,14-(37+25*t+83*t**3+pleat)*np.cos(a)),2)
    panel('train',p,np.stack((u,t),2),t,np.stack((np.sin(a),0*a,-np.cos(a)),2))

    # Two flared side gores leave the front leg openings. The inside is also textured.
    for side in (-1,1):
        t,u=param(45,23)
        a=side*(.47+u*1.22+.25*t)
        turn=np.clip((t-.74)/.26,0,1)**1.7
        w=56+19*np.sin(np.minimum(1,t*4)*PI/2)+10*np.sin(t*PI)+50*t**1.7+33*t**4+3*np.cos(u*PI*4+t*3)+turn*(10+12*np.sin(PI*u*2))
        y=mix(426+16*(1-u),852-20*u+18*np.sin(u*PI),t)-turn*11*np.cos(PI*2*u)
        p=np.stack((w*np.sin(a),y,11-(51+10*np.sin(np.minimum(1,t*4)*PI/2)+13*t+34*t**3)*np.cos(a)+5*np.sin(5*u+t*3)-turn*11*np.sin(2*PI*u)),2)
        panel('overskirt',p,np.stack((u,t),2),t,np.stack((np.sin(a),0*a,-np.cos(a)),2))
        # Long split organza panels, with a turned edge and a pointed hem.
        t,u=param(46,12)
        x=side*(mix(37,171,t**1.08)+17*np.sin(PI*1.65*t)+(u-.5)*(19+31*np.sin(PI*t)**.7)*(1-t**7))
        y=mix(423+19*u,830+28*(1-u),t)
        z=-46-15*np.sin(PI*t)+9*np.sin(t*8+2*u)+10*u
        p=np.stack((x,y,z),2)
        wts=skirt_weights(t,x)
        st.grid(chiffon,p,np.stack((u,t),2),wts,[side*.5,0,-1])
        st.tube(gold,p[:,0],.46*(1-t[:,0]**4)+.05,[st.chain(chains[side],v) for v in t[:,0]],5)
        # Floor-length leaves of the train spread beyond the legs.
        x=side*(50+109*t**1.7+140*t**4+(u-.5)*(24+56*np.sin(t*PI))*(1-t**5))
        y=452+492*np.sin(t*PI/2)**1.11+5*np.sin(PI*u)*(1-t)
        z=28+102*t**1.8+15*np.sin(u*PI+6*t)
        p=np.stack((x,y,z),2)
        st.grid(lining,p,np.stack((u,t),2),skirt_weights(t,x),[side*.45,-.4,-1])
        inner=p.copy()
        inner[:,:,0]=x*.81+side*8*np.sin(3*PI*t)
        inner[:,:,1]-=7*np.sin(PI*t)
        inner[:,:,2]-=7+8*np.sin(4.5*t+u)
        st.grid(chiffon,inner,np.stack((u,t),2),skirt_weights(t,x),[side*.5,-.35,-1])
    # Asymmetric front tongue, with the exact curling gold motif from plate 187.
    t,u=param(50,23)
    left=curve([-42,-36,-30,-16,-7,5,65],t)
    right=curve([29,33,29,28,36,53,80],t)
    x=mix(left,right,u);y=mix(423+14*u,802+49*u,t)
    z=-46-12*np.sin(t*PI/2)-4*np.sin(2*u*PI+6*t)-6*np.sin(t*PI)
    p=np.stack((x,y,z),2)
    mat,uv=textile['tabard']
    sx=mix(curve([302,305,311,318,326,339,395],t),curve([360,372,369,372,381,397,418],t),u)
    sy=mix(435+10*u,802+43*u,t)
    panel('tabard',p,uv(sx,sy),t,[0,0,-1])
    st.tube(gold,p[:,-1],np.linspace(.52,.18,len(p)),[st.chain(chains[1],v) for v in t[:,-1]],5)

    for side in (-1,1):
        lab='左' if side==1 else '右'
        arm,elbow,wrist=[lab+n for n in ('腕','ひじ','手首')]
        A,B,C=[pixels(st.model.bones[st.bones[n]].location) for n in (arm,elbow,wrist)]
        v=unit(C-A);perp=unit(np.cross(v,[0,0,1]))*side
        # Use the downward-pointing section axis on both arms.
        if perp[1]<0:perp=-perp
        def sleeve(start,end,r1,r2,kind,extra):
            t,u=param(27,41);a=2*PI*u
            along=mix(start,end,t)
            along+=t**1.3*(.075*np.cos(a+.6)+.025*np.sin(2*a))
            center=A+(C-A)*along[:,:,None]
            radius=mix(r1,r2,t)*(1+.035*np.sin(5*a+2*t))
            droop=np.maximum(0,np.cos(a))**1.15
            offset=perp*(((radius+extra*t**1.8*droop)*np.cos(a))[:,:,None])+np.array([0,0,1])*(radius*np.sin(a))[:,:,None]
            p=center+offset
            ws=[st.blend(arm,elbow,np.clip((j-.38)/.20,0,1)) for j in along.ravel()]
            mat=chinoiserie if kind==ivory else kind
            tc=np.stack((u,t),2)
            st.grid(mat,p,tc,ws,offset)
            rim(gold,p[-1],.56,[ws[-p.shape[1]+j] for j in range(p.shape[1])])
            if kind==ivory:
                edge=p[-2]*.60+p[-1]*.40
                rim(gold,edge,.27,ws[-p.shape[1]:])
        sleeve(.31,.94,16,27,ivory,26)
        for k in range(2):
            sleeve(.07+.09*k,.29+.14*k,17.5+k,22+k*1.4,chiffon,12+4*k)
        # Cuff streamer is cut on the bias so it hangs down in the review pose.
        t,u=param(39,10)
        x=C[0]+side*(11+53*t+13*np.sin(8*t)+(u-.5)*26*np.sin(PI*t)**.62)
        y=C[1]+25+178*t+12*u*(1-t)
        z=C[2]+8+11*np.sin(9*t+2*u)
        p=np.stack((x,y,z),2)
        st.grid(chiffon,p,np.stack((u,t),2),elbow,[side*.25,0,-1])
        st.tube(gold,p[:,0],.42*(1-t[:,0])+.10,elbow,5)
        for level,center,bone in [('腕',C,wrist),('踝',pixels(st.model.bones[st.bones[lab+'足首']].location),lab+'足首')]:
            a=np.linspace(0,2*PI,65)
            if level=='腕':
                center=center-v*4
                ring=center+perp*(8*np.cos(a))[:,None]+np.array([0,0,1])*(9*np.sin(a))[:,None]
            else:
                center=center+np.array([0,-2,-3])
                ring=center+np.stack((12.2*np.cos(a),3.3*np.sin(a),16*np.sin(a)),1)
                instep=center+np.stack((8*np.cos(a+.5),11+8*np.cos(a),-9+14*np.sin(a)),1)
                st.tube(gold,instep,.72,bone,7,width_axis=[0,1,0])
                tip=ring[48]+[0,8,-1]
                st.tube(gold,np.array([tip+[0,i,-.04*i] for i in [0,3,6,9,12]]),[.45,1.55,2.1,1.55,.12],bone,9)
            st.tube(gold,ring,.77,bone,8,width_axis=[0,1,0])
            for fall in (0,1):
                anchor=ring[11+20*fall]
                path=np.array([anchor+[0,j,0] for j in (0,2,4,6,9,12)])
                st.tube(gold,path,[.45,.48,2,2.8,1.6,.12],bone,12)
    # Raised hip clasp with paired gilded loops and garnet pendant.
    center=np.array([-29,430,-52])
    for sign in (-1,1):
        a=np.linspace(0,2*PI,43)
        p=center+np.stack((sign*(4.2+5.1*np.cos(a)),5*np.sin(a)-sign*3.1*np.cos(a),-.7*np.sin(a)),1)
        st.tube(gold,p,1.02,'下半身',7,width_axis=[0,1,0])
    st.tube(gold,np.array([center+[2*np.sin(i/6),i,-1] for i in range(28)]),.65,'下半身',6)
    st.tube(gold,np.array([center+[2,i,-1] for i in [25,28,31,34,37]]),[.5,1.4,2.1,1.25,.12],'下半身',8)
