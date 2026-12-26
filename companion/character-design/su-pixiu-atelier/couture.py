"""Su Pixiu's standing costume, cut from plates 184, 187 and the fabric details."""
import numpy as np
from model import curve, mix, param, bdef, pixels
from pattern import Atelier, elliptic, strip, rails, PI
from fitting import DressedPose


def dress(st):
    at=Atelier(st);pose=DressedPose(st)
    gold=st.material('香槟金 · 鎏线',color=(.48,.284,.13),gloss=.43)
    pearl=st.material('月白 · 珠面',color=(.83,.70,.63),gloss=.34)
    coral=st.material('朱砂 · 耳坠',color=(.45,.018,.032),gloss=.40)
    dark=st.material('绛色 · 折边里缎',color=(.24,.035,.052),gloss=.12)
    def trunk(y):
        if y<375:return st.blend('上半身2','上半身1',np.clip((y-350)/40,0,1))
        if y<420:return st.blend('上半身1','上半身',np.clip((y-385)/33,0,1))
        return st.blend('上半身','下半身',np.clip((y-415)/30,0,1))
    def waistweights(p,t,u):return [trunk(y) for y in p[:,:,1].ravel()]
    def close_tube(p,r,w,mat=gold):
        st.tube(mat,p,np.broadcast_to(r,(len(p),)),w,7)

    # Every plated panel has a distinct curved section and a rear surface.
    width_y=[275,295,314,330,345,363,380,398,415,435,457,480,510,550]
    width_r=[48,53,52,51,48,44,40,38,42,49,57,64,68,70]
    depth=[34,42,50,52,48,40,33,31,35,40,46,49,52,51]
    def torso(a,y,pad=0):
        rx=np.interp(y,width_y,width_r)+pad
        rz=np.interp(y,width_y,depth)+pad
        p=np.stack((rx*np.sin(a),y,11-rz*np.cos(a)),2)
        bump=13*np.exp(-((abs(np.sin(a))-.52)/.32)**2-((y-328)/24)**2)
        p[:,:,2]-=bump*np.maximum(np.cos(a),0)
        p[:,:,2]+=6*np.exp(-(p[:,:,0]/7.2)**2-((y-323)/26)**2)*np.maximum(0,np.cos(a))
        return p
    def facing(a):return np.stack((np.sin(a),a*0,-np.cos(a)),2)
    def frontx(u):return np.sin((u-.5)*PI)
    def bodice_chart(t,u):
        s=frontx(u);x=343+244*s*(1-.105*t)
        top=np.interp(x,[94,127,146,177,222,244,286,338,381,430,467,532,548,581,592],
            [261,225,228,213,237,241,261,318,262,235,232,203,204,214,244])
        bottom=np.interp(x,[95,150,238,294,410,513,588],[509,548,594,620,537,501,483])
        return np.stack((x,mix(top+2,bottom-3,t)),2)
    chest=at.textile('Moon_MagnoliaSatin','pearl-petals',193,bodice_chart,size=(1000,660),gain=.90)
    def fronttop(s):
        return np.interp(s,[-1,-.87,-.74,-.59,-.37,-.14,-.015,.16,.43,.64,.84,1],
                         [322,313,315,309,311,319,327,319,313,310,306,319])
    for front in (True,False):
        t,u=param(45,93);a=(u-.5)*PI+(0 if front else PI);s=frontx(u)
        top=fronttop(s) if front else 309+27*np.cos((u-.5)*PI)**2
        y=mix(top,390+5*s,t)
        p=torso(a,y,3.4)
        if not front:
            back=at.textile('贝母 · 背身斜襟','bodice-back',184,
                lambda t,u:np.stack((341+46*frontx(u)*(1-.1*t),mix(310+25*(1-abs(frontx(u))),360-7*abs(frontx(u)),t)),2),gain=.89)
        st.grid(chest if front else back,p,np.stack((u,t),2),waistweights(p,t,u),facing(a))
        close_tube(p[0],.36,[trunk(q[1]) for q in p[0]],pearl)
    for side in (-1,1):
        t=np.linspace(0,1,32)
        strap=curve([(side*34,315,-30),(side*37.5,297,-14),(side*31,279,1),
                     (side*25,276,16),(side*32,289,37),(side*43,311,40)],t)
        close_tube(strap,.75,'上半身2',pearl)
        close_tube(strap+[side*.7,0,.05],.34,'上半身2')

    # The crimson cross-wrap has an underbelt and a thicker diagonal top fold.
    def sash_chart(t,u):
        s=frontx(u);x=341+166*s*(1-.14*np.sin(PI*t))
        top=np.interp(x,[170,232,288,320,365,400,462,511],[110,119,138,127,102,82,72,72])
        hem=np.interp(x,[159,200,245,272,339,389,434,493,522],[309,362,393,380,309,259,281,304,300])
        return np.stack((x,mix(top+3,hem-4,t)),2)
    sash=at.textile('绛金 · 绕腰交襟','cross-sash',191,sash_chart,'red',(1000,768),gain=.89)
    backsash=at.textile('绛金 · 背腰织锦','back-sash',184,lambda t,u:np.stack((341+39*frontx(u),mix(361-4*abs(frontx(u))+8*(1-abs(frontx(u))),405-4*frontx(u),t)),2),'red',gain=.91)
    for front in (True,False):
        t,u=param(42,85);s=frontx(u);a=(u-.5)*PI+(0 if front else PI)
        top=np.interp(s,[-1,-.62,-.26,-.11,.27,.71,1],[372,373,377,376,368,361,363]) if front else 374-5*abs(s)
        hem=np.interp(s,[-1,-.75,-.49,-.26,.12,.45,.78,1],[432,445,458,442,420,409,420,427]) if front else 427-9*abs(s)
        y=mix(top,hem,t);offset=5.7+1.5*np.sin(PI*t)+.8*np.exp(-((t-.48-.2*s)/.07)**2)
        p=torso(a,y,offset)
        st.grid(sash if front else backsash,p,np.stack((u,t),2),waistweights(p,t,u),facing(a))
        close_tube(p[-1],.6,[trunk(q[1]) for q in p[-1]],dark)
    chains={}
    for side in (-1,1):
        leg='左' if side>0 else '右';names=[]
        for j in range(4):
            names.append(st.bone('裾'+leg+str(j),names[-1] if names else '下半身',
                                 [side*(40+j*12),440+140*j,20+j*9],[side*(52+j*12),580+140*j,29+j*9]))
        for j,bone_name,pct in [(0,leg+'足',.38),(2,leg+'ひざ',.19)]:
            bone=st.model.bones[st.bones[names[j]]];bone.hasAdditionalRotate=True
            bone.additionalTransform=(st.bones[bone_name],pct);bone.transform_order=2
        chains[side]=names
    def skirtweights(p,t,u):
        weights=[]
        for x,y,_ in p.reshape(-1,3):
            along=np.clip((y-445)/480,0,1)*3;k=min(int(along),2);v=along-k
            if abs(x)>=17:weights.append(st.chain(chains[1 if x>0 else -1],along/3))
            else:
                left=.5+x/34
                names=[chains[s][i] for s in (1,-1) for i in (k,k+1)]
                weights.append(bdef([st.bones[n] for n in names],[left*(1-v),left*v,(1-left)*(1-v),(1-left)*v]))
        return weights
    lining=at.textile('绯缎 · 内层','skirt-lining',187,
                      strip([(340,458),(341,475),(344,504),(346,532)],[(358,458),(361,475),(365,504),(364,532)]),'red',gain=.73)
    t,u=param(36,89);a=(u-.5)*2*PI
    y=mix(396+3*np.sin(a),518+11*np.cos(a)-16*np.sin(a),t)
    p=torso(a,y,3.)
    st.grid(lining,p,np.stack((u,t),2),waistweights(p,t,u),facing(a))

    # Leave the front leg openings clear. A separate back wrap and long
    # front-facing facings give the hem a readable underside on low angles.
    t,u=param(65,87);a=.87+u*(2*PI-1.74)
    rx=51+25*np.sin(np.minimum(t*3,1)*PI/2)+56*t**1.75
    rz=44+13*np.sin(t*PI/2)+72*t**1.78
    y=mix(420+4*np.cos(a),879+30*np.sin(a)**2+16*np.sin(a*2),t)
    pleat=(2+8*t)*np.sin(9*a+2*t)
    p=np.stack(((rx+pleat)*np.sin(a),y,14-(rz+pleat)*np.cos(a)),2)
    st.grid(lining,p,np.stack((u,t),2),skirtweights(p,t,u),facing(a))
    # Central rear phoenix scroll, cut with the asymmetric hem visible on 184.
    leftback=[(307,431),(301,489),(282,597),(263,709),(247,809),(232,879),(226,931)]
    rightback=[(370,427),(377,492),(380,594),(386,690),(385,781),(374,847),(351,885)]
    rear=at.textile('流云金绣 · 后裙主片','rear-scroll',184,strip(leftback,rightback),'red',(720,1300),gain=.91)
    t,u=param(64,41);xy=rails(leftback,rightback,t,u)
    x=-(xy[:,:,0]-341);y=np.interp(xy[:,:,1],[410,600,850,940],[428,606,829,937])
    z=87+110*t**1.35+24*t**2-18*((u-.5)*2)**2+4*np.sin(4*PI*u+t)
    p=np.stack((x,y,z),2)
    st.grid(rear,p,np.stack((u,t),2),skirtweights(p,t,u),[0,0,1])

    front_left=[(302,443),(297,477),(300,523),(310,585),(319,650),(323,712),(333,769),(351,796),(419,847)]
    front_right=[(351,430),(367,465),(373,516),(374,576),(376,643),(385,704),(394,764),(407,811),(422,847)]
    # Sample the high-resolution detail independently of its flat outline.
    tongue=at.textile('鎏金火纹 · 前裙主片','front-scroll',187,
        lambda t,u:rails(front_left,front_right,.008+.977*t,.04+.92*u),
        'silk',(480,1152),gain=.98)
    t,u=param(70,39);xy=rails(front_left,front_right,t,u)
    z=-47+28*np.exp(-(t/.12)**2)-14*np.sin(t*PI)-7*np.sin(u*PI*1.7+6*t)+7*(2*u-1)**2
    p=np.dstack((xy[:,:,0]-340,xy[:,:,1],z))
    st.grid(tongue,p,np.stack((u,t),2),skirtweights(p,t,u),[0,0,-1])
    for edge in (0,-1):close_tube(p[:,edge],.30,skirtweights(p[:,edge:edge+1] if edge==0 else p[:,-1:],t,u),pearl)

    flank=at.textile('凤翎回纹 · 侧开衩','side-embroidery',195,
        strip([(473,3),(480,81),(506,164),(540,245),(526,328),(543,387),(616,438)],
              [(506,4),(530,85),(552,157),(565,229),(593,298),(635,379),(664,465)]),'red',(500,1120),gain=.86)
    ribbon=at.textile('烟霞 · 双面透纱','gauze',192,
        strip([(139,242),(179,325),(214,408),(242,466),(330,511)],[(205,249),(234,310),(296,406),(358,464),(439,504)]),
        size=(540,800),alpha=.55,gain=.95)
    rosé=at.textile('桃金 · 袖内绡','rose-silk',190,
        strip([(176,393),(175,427),(164,468),(151,507)],[(201,409),(202,438),(187,468),(158,505)]),
        size=(360,720),alpha=.72,gain=.98)
    for side in (-1,1):
        t,u=param(65,41);a=side*(.39+1.64*u+.32*t+.12*np.sin(t*4+u*3))
        r=57+20*np.sin(np.minimum(1,t*3)*PI/2)+60*t**1.9+43*t**4
        roll=np.clip((t-.77)/.23,0,1)**1.4
        fold=(2+6*t)*np.sin(5*u+3*t)+roll*17*np.sin(2*PI*u)
        y=mix(429+14*(1-u),840+22*np.sin(PI*u)-16*u,t)
        x=(r+fold)*np.sin(a)+np.where(side>0,15*t,0)
        z=11-(46+14*np.sin(t*PI/2)+55*t**2+fold)*np.cos(a)
        p=np.stack((x,y,z),2)
        st.grid(flank,p,np.stack((u,t),2),skirtweights(p,t,u),facing(a))
        # The returning hem is an actual inner fold.
        h,v=param(9,41);edge=p[-1]
        rev=edge[None,:,:]+h[:,:,None]*np.stack((-side*(5+7*np.sin(PI*v)),8+6*np.sin(PI*v),14+10*np.sin(PI*v)),2)
        st.grid(dark,rev,np.stack((v,h),2),skirtweights(rev,h,v),[0,.4,-.5])
        # Helically turned scarf winds away from the hip, makes a second
        # crossing at knee height, then tapers into the long gilded point.
        mid=curve([(side*21,418,-40),(side*49,471,-50),(side*78,565,-46),
                   (side*104,662,-13),(side*145,710,5),(side*207,752,15),
                   (side*239,800,8),(side*237,855,22)],t[:,0])
        wide=curve([3,16,21,20,24,21,12,.18],t[:,0])
        ang=curve([.06,.25,.62,1.12,.29,-.34,-.18,1.32],t[:,0])
        f=(2*u-1)*wide[:,None]
        p=mid[:,None]+np.stack((side*f*np.cos(ang)[:,None],f*.55*np.sin(5*t),f*np.sin(ang)[:,None]+3*np.cos(u*2*PI+5*t)),2)
        st.grid(ribbon,p,np.stack((u,t),2),skirtweights(p,t,u),[side*.15,0,-1])
        close_tube(p[:,0],.40*(1-t[:,0])+.12,skirtweights(p[:,:1],t,u))
        # Trailing satin lies close to the floor and turns over at its tip.
        mid=curve([(side*49,452,42),(side*65,600,58),(side*83,747,114),(side*125,845,162),
                   (side*165,902,224),(side*210,922,286),(side*266,918,357),(side*319,932,415)],t[:,0])
        width=curve([13,19,25,26,24,19,12,.05],t[:,0])
        twist=curve([0,.29,.48,.82,1.18,1.73,2.3,2.7],t[:,0])
        f=(2*u-1)*width[:,None]
        p=mid[:,None]+np.stack((side*f*np.cos(twist)[:,None],f*np.sin(twist)[:,None],7*np.sin(PI*u+4*t)+4*f/15),2)
        st.grid(lining,p,np.stack((u,t),2),skirtweights(p,t,u),[side*.25,-.7,-.4])
        p2=p.copy();p2[:,:,0]*=.79;p2[:,:,1]+=8*(1-u)*t;p2[:,:,2]-=9
        st.grid(ribbon,p2,np.stack((u,t),2),skirtweights(p2,t,u),[side*.4,-.8,-.2])
    # The lower skirt returns from the open side seam in a second long sweep.
    # Retain the exact gold and pale foxfire threads where the train touches ground.
    for side in (-1,1):
        if side<0:
            outer=[(286,448),(270,544),(253,659),(228,748),(190,808),(155,829),(152,852),
                   (166,868),(120,901),(82,918),(34,925),(18,932)]
            inner=[(289,448),(282,550),(276,671),(263,770),(245,830),(239,855),(247,875),
                   (241,897),(224,921),(195,937),(91,943),(18,932)]
        else:
            outer=[(385,437),(407,535),(430,655),(463,750),(498,802),(521,827),(524,847),
                   (508,857),(523,891),(567,903),(624,916),(660,932)]
            inner=[(381,438),(394,541),(409,667),(421,765),(432,824),(449,862),(459,885),
                   (470,905),(485,925),(512,940),(587,937),(660,932)]
        mat=at.textile('绯霞 · '+('左' if side==1 else '右')+'裙幅与曳地绣火',
                       'flame-train-'+str(side),187,
                       lambda t,u:rails(outer,inner,t,.035+.93*u),size=(390,1296))
        t,u=param(77,28);xy=rails(outer,inner,t,u)
        fold=curve([18,22,36,52,68,85,123,162,230,305,373,414],t)
        z=fold-24*np.sin(PI*u)+21*np.sin(2*PI*u+3*t)*t**1.2
        p=np.dstack((xy[:,:,0]-340,xy[:,:,1],z))
        st.grid(mat,p,np.stack((u,t),2),skirtweights(p,t,u),[side*.45,0,-1])
    bow=at.textile('月白绡 · 背腰结与飘带','obi-silk',185,
        strip([(267,440),(276,439),(291,436),(310,438),(329,447)],
              [(270,449),(280,449),(295,450),(310,448),(330,454)]),
        size=(256,576),alpha=.88,gain=1.04)
    # The rear view shows a silver bow over the tail roots. Each loop folds
    # into the knot, then a separate scarf unfurls along the outside of the train.
    for side in (-1,1):
        t,u=param(39,21)
        loop=curve([(3,448,82),(22,434,112),(48,422,142),(68,439,162),
                    (60,458,164),(32,450,129),(6,448,94)],t[:,0])
        w=curve([2,6,11,12,9,6,2],t[:,0])[:,None]*(2*u-1)
        p=np.stack((side*(loop[:,0,None]+2*w),loop[:,1,None]+w,loop[:,2,None]+3*np.sin(PI*u)),2)
        st.grid(bow,p,np.stack((u,t),2),skirtweights(p,t,u),[0,0,1])
        mid=curve([(side*8,447,96),(side*32,459,103),(side*49,497,122),(side*66,551,142),
                   (side*75,624,160),(side*111,711,178),(side*155,754,193),(side*217,795,231),
                   (side*236,850,256)],t[:,0])
        width=curve([4,14,24,22,17,22,18,16,.23],t[:,0])[:,None]
        v=(2*u-1)*width;ang=1.2*np.sin(7*t+.5)
        p=mid[:,None]+np.stack((side*v*np.cos(ang),v*.53*np.sin(6*t),v*np.sin(ang)),2)
        st.grid(bow,p,np.stack((u,t),2),skirtweights(p,t,u),[0,0,1])
        close_tube(p[:,0],.36,skirtweights(p[:,:1],t,u))
    elliptic(st,bow,[0,447,98],[14,9,7],'下半身')
    sleeves(st,at,pose,ribbon,rosé,gold,pearl)
    jewelry(st,gold,pearl,coral)


def sleeves(st,at,pose,gauze,rose,gold,pearl):
    # Front and back of the bell are cut separately: the outside point sits
    # high, and the long inside edge returns below the model's wrist.
    cuff=at.textile('白缎 · 金羽阔袖','bell-outer',190,
        strip([(533,88),(475,128),(425,175),(370,231),(335,260),(323,286)],
              [(570,122),(586,175),(600,250),(626,353),(660,446),(678,508)]),
        size=(820,940),gain=.91)
    folded=at.textile('丁香 · 折光肩绡','shoulder-gauze',192,
        strip([(84,162),(108,196),(136,256),(161,310),(218,391),(278,452)],
              [(174,196),(210,228),(245,278),(288,351),(343,397),(401,474)]),
        size=(660,760),alpha=.51,gain=.91)
    for side in (-1,1):
        tag='左' if side>0 else '右';arm,elbow,wrist=[tag+n for n in ('腕','ひじ','手首')]
        first=len(st.model.vertices)
        def blend(y):
            return st.blend(arm,elbow,np.clip((y-379)/36,0,1))
        def skin(p):return [blend(y) for y in p[:,:,1].ravel()]
        t,u=param(48,55);a=(u-.5)*2*PI;s=np.sin(a);c=np.cos(a)
        root=side*(73+15*s);end=side*(117+38*s)
        # Top of the bell is fitted on the triceps. At the forearm it
        # hangs in a deep asymmetric U, exposing the hand and the inner silk.
        x=mix(root,end,t)+side*3*np.sin(PI*t+4*u)
        y=mix(373-7*s,492-26*s+17*(-s)**3+12*(1-c)-10*np.maximum(0,c),t)
        z=mix(14-18*c,12-30*c,t)+3*np.sin(6*u+2*t)
        z+=(np.maximum(-c,0)**1.6)*(15+77*t**1.4)
        p=np.stack((x,y,z),2)
        st.grid(cuff,p,np.stack(((.5+.5*np.sin(a)),t),2),skin(p),np.stack((side*s,0*s,-c),2))
        st.tube(gold,p[-1],.68,[blend(y) for y in p[-1,:,1]],7)
        st.tube(pearl,.55*p[-1]+.45*p[-2],.41,[blend(y) for y in p[-1,:,1]],7)
        # Matching shorter returns keep the inside of a raised bell finished.
        inside=p[-8:][::-1].copy();inside[:,:,0]+=side*(-1.1*s[-8:]);inside[:,:,2]+=1.8*c[-8:]
        v,h=param(len(inside),inside.shape[1])
        st.grid(rose,inside,np.stack((h,v),2),skin(inside),np.stack((-side*s[:8],0*s[:8],c[:8]),2))
        # Each veil is a long, pointed bias-cut petal. A separate reverse
        # follows the back of the upper arm and leaves the outer shoulder bare.
        for rear in (False,True):
            for layer in range(4):
                t,u=param(37,21)
                span=[72,85,103,119][layer]
                end=[375,390,401,410][layer]
                right=[(42+layer*1.5,294+layer*.9),(65+2*layer,311+2*layer),
                       (70+3*layer,339+3*layer),(span-10,end-13),(span,end)]
                left=[(35+layer,293+layer*.9),(45+2*layer,321+3*layer),
                      (52+2*layer,351+4*layer),(span-12,end-2),(span,end)]
                q=rails(left,right,t,u)
                x=side*q[:,:,0];y=q[:,:,1]
                around=(q[:,:,0]-38)/(46+26*t)
                z=11+(1 if rear else -1)*(15+8*np.sin(PI*np.clip(around,0,1))+
                        (1.4+layer*.62)*np.sin(PI*u)+1.8*np.sin(3*t+PI*u))
                z+=2.5*layer*(1 if rear else -1)
                if rear:z+=t**1.25*(14+17*u)
                p=np.stack((x,y,z),2)
                st.grid(folded if layer%2==0 else gauze,p,np.stack((u,t),2),skin(p),[side*.26,0,1 if rear else -1])
                border=p[:,0]
                st.tube(gold,border,.26+.13*np.sin(PI*t[:,0]),[blend(y) for y in border[:,1]],7)
        # Sleeve lining emerges from the cuff and rolls over into the rose train.
        for k in range(2):
            t,u=param(45,19);mid=curve([(side*(113-9*k),482+4*k,12+8*k),
                (side*(107-5*k),525,19+4*k),(side*(119+5*k),573,19),
                (side*(149+7*k),614,-6+13*k),(side*(163+8*k),644,-5+15*k),
                (side*(158+2*k),686+21*k,12)],t[:,0])
            w=curve([9,20,20,17,12,.15],t[:,0])*(1-.29*k)
            a=curve([.2,-.35,.55,1,.24,-.60],t[:,0]);f=(2*u-1)*w[:,None]
            p=mid[:,None]+np.stack((side*f*np.cos(a)[:,None],f*.44*np.sin(3*t+.4),f*np.sin(a)[:,None]+4*np.cos(u*PI)),2)
            st.grid(rose if k==0 else gauze,p,np.stack((u,t),2),elbow,[side*.35,0,-1])
            st.tube(gold,p[:,0],.38*(1-t[:,0])+.1,elbow,6)
        # Open wrist torque, two gold bells and a gilded translucent tassel.
        a=np.linspace(0,PI*2,47)
        ring=np.stack((side*(128+10*np.cos(a)),487-3*np.cos(a),11+11*np.sin(a)),1)
        st.tube(gold,ring,1.16,wrist,9,width_axis=[0,1,0])
        for j,(dx,dy,dz,r) in enumerate([(-8,13,-5,4.4),(8,3,-7,4.8)]):
            elliptic(st,gold,(side*(128+dx),487+dy,11+dz),(r,r*1.08,r),wrist)
        line=curve([(side*137,490,9),(side*151,496,7),(side*164,501,9),(side*178,505,12)],np.linspace(0,1,22))
        st.tube(gold,line,.65,wrist,7);elliptic(st,gold,line[-4],(2.5,2,2),wrist)
        t,u=param(24,9);f=(u-.5)*12*(np.sin(PI*t)**.72)
        p=np.stack((side*(175+43*t),503+30*t+f,10+4*np.sin(4*t)+f*.55),2)
        st.grid(gauze,p,np.stack((u,t),2),wrist,[0,0,-1]);st.tube(gold,p[:,0],.42,wrist,6)
        pose.to_bind(first)


def jewelry(st,gold,pearl,coral):
    # Waist brooch with two chased leaves, four pointed petals and a linked drop.
    c=np.array([-37.,438.,-49.])
    for j,(dx,dy) in enumerate([(-12,-13),(10,-14),(10,7),(-7,15)]):
        t,u=param(18,11)
        w=np.sin(PI*t)**.8*(2.4 if j%2 else 3.1)
        p=c+np.stack((dx*t+(u-.5)*2*w,dy*t-(u-.5)*w*np.sign(dx*dy),-2*np.sin(PI*u)*np.sin(PI*t)),2)
        st.grid(gold,p,np.stack((u,t),2),'下半身',[0,0,-1])
    elliptic(st,gold,c,(3.8,4.3,2.6),'下半身')
    for dy in (8,14):elliptic(st,gold,c+[0,dy,-1],(1.8,2.4,1.4),'下半身')
    line=curve([c+[0,15,0],c+[-2,25,-1],c+[-1,33,0]],np.linspace(0,1,12))
    st.tube(gold,line,.65,'下半身',6)
    for s in (-1,1):
        tag='左' if s>0 else '右';bone=tag+'足首'
        base=pixels(st.model.bones[st.bones[bone]].location)
        for j in range(2):
            a=np.linspace(0,PI*2,61)
            ring=base+np.stack(((13-j)*np.cos(a),-4+4.3*np.sin(a+.6)+6*j,(18-2*j)*np.sin(a)-3),1)
            st.tube(gold,ring,.74,bone,8,width_axis=[0,1,0])
        chain=curve([base+[2,-4,-18],base+[4,4,-20],base+[2,10,-20]],np.linspace(0,1,13))
        st.tube(gold,chain,.56,bone,7)
        a=np.linspace(0,2*PI,41);c=chain[-1]
        moon=c+np.stack((3.7*np.cos(a),4.6*np.sin(a),.45*np.sin(2*a)),1)
        st.tube(pearl,moon,.77,bone,8,width_axis=[0,1,0])
        elliptic(st,gold,c+[0,7,0],(1.15,2.1,1.1),bone)
