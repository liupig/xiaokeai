import numpy as np
from sewing import *

def make_sleeves(armR,armL,indigo,ivory,ribbon,trim,gold,button):
    zs=np.linspace(1.025,1.43,130)
    ang=np.linspace(0,tau,120,endpoint=False)
    levels=[1.025,1.055,1.100,1.135,1.186,1.24,1.28,1.31,1.331,1.344,1.362,1.379,1.402,1.43]
    xpos=[.293,.284,.263,.248,.222,.186,.169,.158,.154,.153,.152,.150,.148,.145]
    def cx(z):return interp(z,levels,xpos)
    def cy(z):return .025+.006*smooth((z-1.20)/.22)
    for side,letter,tree in [(1,'R',armR),(-1,'L',armL)]:
        skin=section_table(tree,zs,ang,side*cx(zs),cy(zs),.09)
        zcuts=[1.092,1.104,1.126,1.162,1.205,1.255,1.291,1.310,1.318,1.331,1.353,1.371,1.390]
        widths=[.026,.036,.047,.046,.041,.034,.030,.028,.029,.044,.052,.048,.036]
        depths=[.031,.042,.050,.048,.041,.036,.033,.032,.032,.047,.056,.049,.038]
        def fabric_point(t,a):
            h=1.092+.299*t
            top=smooth((t-.66)/.34)
            bottom=smooth((.22-t)/.22)
            z=h-.019*np.sin(a)*top+.010*np.sin(a)*bottom
            wr=interp(h,zcuts,widths);dp=interp(h,zcuts,depths)
            gather=(.0024+.0038*np.exp(-((h-1.348)/.022)**2)+.0040*np.exp(-((h-1.124)/.033)**2))
            phase=7*a+2.7*np.sin(5.7*t)+3.2*t+.66*np.sin(3*a+3.3*t)
            fold=gather*(.8*np.cos(phase)+.29*np.cos(2*phase+.4))
            bishop=np.exp(-((h-1.235)/.090)**4)
            fold+=bishop*(.0020*np.cos(4*a+18*t+.85*np.sin(3*a))+
                         .0018*np.cos(5*a-17*t+.60*np.cos(3*a)))
            puff=np.exp(-((h-1.342)/.023)**2)
            fold+=puff*.0025*np.cos(11*a+1.3*np.sin(2*a)+14*t)
            dx=side*(wr+fold)*np.sin(a);dy=-(dp+fold)*np.cos(a)
            rr=np.hypot(dx,dy);ph=np.arctan2(dx,-dy)
            minimal=periodic_sample(skin,z,ph,zs)+.0038
            r=(rr+minimal+np.sqrt((rr-minimal)**2+.0014**2))*.5
            gather_end=smooth((t-.915)/.085)
            r=r*(1-gather_end)+gather_end*(np.maximum(.025,minimal)-.0012)
            return xyz(side*cx(z)+r*np.sin(ph),cy(z)-r*np.cos(ph),z)
        t,u=grid(112,129);a=(u-.5)*tau
        cloth=fabric_point(t,a)
        bind='sleeve'+letter
        sleeve=patch('分段灯笼袖 '+letter,cloth,indigo,bind,side>0)
        contrast=np.load(Path(__file__).resolve().parents[1]/'work/tmp/v10-folds.npy')
        row=np.rint(t*(len(contrast)-1)).astype(int)
        uv=.5+.485*np.sin(a+.16*np.sin(2*a))
        col=np.rint(uv*(contrast.shape[1]-1)).astype(int)
        cloth_value(sleeve,contrast[row,col])
        t,u=grid(12,129);a=(u-.5)*tau
        band=fabric_point((1.315+.006*t-1.092)/.299,a)
        band+=xyz(side*np.sin(a)*.0012,-np.cos(a)*.0012,0)
        patch('袖山 · 抽褶束线 '+letter,band,trim,bind)
        # Frilled shoulder opening is finished on both sides, with the hem curling away from the arm.
        t,u=grid(24,231);a=(u-.5)*tau
        lip=fabric_point(t*0+1,a)
        wave=np.cos(19*a+.28*np.sin(3*a))
        spread=.0015+t*(.0097+.0047*wave)
        lip+=xyz(side*np.sin(a)*spread,-np.cos(a)*spread,.009-t*(.0145+.0036*wave))
        patch('露肩 · 密褶缘 '+letter,lip,ivory,bind)
        t2,u2=grid(19,231);aa=(u2-.5)*tau
        smock=fabric_point(t2*0+1,aa)
        ridge=.0014+.0013*(.5+.5*np.cos(30*aa+.5*t2))**2
        smock+=xyz(side*np.sin(aa)*ridge,-np.cos(aa)*ridge,.0095*t2)
        patch('露肩 · 抽褶窄带 '+letter,smock,ribbon,bind)
        tube('袖山 · 粉白细滚边 '+letter,lip[-1],.00064,ribbon,bind)
        tube('袖山 · 压皱嵌条 '+letter,lip[0],.0022,ribbon,bind)
        # Construct the wrist finish from the actual sleeve opening, preserving its slope.
        t,u=grid(32,151);a=(u-.5)*tau
        start=fabric_point(t*0,a)
        z=start[:,:,2]-.035*t
        dr=.0018-.0040*np.sin(np.pi*t)
        c=start.copy()
        c[:,:,0]+=side*(cx(z)-cx(start[:,:,2])+dr*np.sin(a))
        c[:,:,1]-=dr*np.cos(a)
        c[:,:,2]=z
        patch('腕口 · 缎带 '+letter,c,ribbon,bind)
        for row in (0,-1):
            tube('腕带嵌边 '+letter+str(row),c[row],.0009,ivory,bind)
        for bottom in (False,True):
            t,u=grid(23,170);a=(u-.5)*tau
            rim=fabric_point(t*0,a)
            z0=rim[:,:,2].copy()
            if bottom:
                rim[:,:,2]-=.033
                rim[:,:,0]+=side*(cx(rim[:,:,2])-cx(z0))
            w=np.cos(15*a+.24*np.cos(4*a))
            flare=t*((.013 if bottom else .005)+(.0040 if bottom else .0022)*w)
            rz=t*((-.026 if bottom else .010)+.0024*w)
            rim+=xyz(side*(np.sin(a)*flare-.42*rz),-np.cos(a)*flare,rz)
            patch('翻腕荷叶 '+letter+str(bottom),rim,ivory,bind)
            tube('腕褶细边 '+letter+str(bottom),rim[-1],.00055,ribbon,bind)
        ix=c.shape[1]//2
        x,y,z=c[len(c)//2,ix]
        button('腕扣 '+letter,x,y-.001,z,.0036,bind)
