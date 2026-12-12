"""Author seamless navy damask and metallic couching in cylindrical pattern space."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

folder=Path(__file__).parent
tau=2*np.pi

def fabric(kind,w,h,repeats):
    # Work in repeat units around the circumference. Curves wrap across the back seam.
    sleeve=kind=='sleeve'
    mask=Image.new('L',(w,h))
    pale=Image.new('L',(w,h))
    jac=Image.new('L',(w,h))
    unit=w/repeats

    def stroke(im, points, width, strength):
        xy=np.asarray(points)*[unit,h]
        ImageDraw.Draw(im).line([tuple(p) for p in xy],fill=int(strength),width=width,joint='curve')
    def bez(im,pts,width,strength):
        t=np.linspace(0,1,80)[:,None]
        p=np.array(pts)
        stroke(im,(1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3],width,strength)
    def dot(im,x,y,r,strength):
        x,y=x*unit,y*h
        ImageDraw.Draw(im).ellipse((x-r,y-r,x+r,y+r),fill=strength)
    def vine(i,bottom,height,im,thread,fill):
        # A rolling wave with a returning crest, an inner current and a pearl of spray.
        def curve(coords,weight=1,ink=fill):
            bez(im,[(i+x,bottom-height*y) for x,y in coords],max(1,round(thread*weight)),ink)
        curve([(0,0),(.21,-.12),(.39,.20),(.54,.55)])
        curve([(.54,.55),(.78,1.12),(.94,.80),(.82,.66)])
        curve([(.82,.66),(.77,.61),(.72,.67),(.76,.71)],.7)
        curve([(.54,.55),(.60,.23),(.72,.02),(1,0)])
        curve([(.24,.02),(.45,.02),(.65,.39),(.67,.54)],.55,int(fill*.89))
        curve([(.66,.19),(.72,.30),(.85,.36),(.89,.30)],.55,int(fill*.82))
        dot(im,i+.88,bottom-height*.97,thread*.83,fill)
        dot(im,i+.95,bottom-height*.86,thread*.44,fill)
    base=.929 if sleeve else .944
    height=.076 if sleeve else .101
    for i in range(-1,repeats+1):
        vine(i,base,height,mask,3 if sleeve else 4,193 if sleeve else 217)
        # A spray of willow-shaped leaves grows from the returning wave.
        # Work the longer frond intermittently so plain satin remains visible.
        sprig=(sleeve or i%2==0)
        if sprig:
            length=.247 if sleeve else .122
            foot=base-height*.18
            def spray(points,ink=146,lw=2):
                bez(mask,[(i+x,foot-length*y) for x,y in points],lw,ink)
            spray([(.39,0),(.38,.28),(.10,.62),(.31,.98)],173)
            for x,y,dx,dy in [(.33,.31,.14,.12),(.25,.50,-.13,.14),(.24,.69,.12,.12),(.25,.81,-.08,.12)]:
                spray([(x,y),(x+dx*.75,y+.015),(x+dx,y+dy*.72),(x+dx,y+dy)],165,2)
                spray([(x+dx,y+dy),(x+dx*.38,y+dy*.70),(x+dx*.17,y+.04),(x,y)],138,2)
            dot(pale,i+.315,foot-length*1.04,2.4,211)
            dot(pale,i+.362,foot-length*1.10,1.3,154)
        # One isolated four-stitch glint, offset from each crest.
        for dx,dy in [(0,.010),(.026,0)]:
            stroke(pale,[(i+.28-dx,base-height*.62-dy),(i+.28+dx,base-height*.62+dy)],2,157)
        if sleeve:
            vine(i,.205,.034,jac,2,146)
        for j in range(4 if sleeve else 3):
            y=(.30+j*.145) if sleeve else (.26+j*.204)
            vine(i+(.5 if j%2 else 0),y,.045 if sleeve else .065,jac,3,155)
    for y,width,intensity in [(base+.013,3,215),(base+.023,2,125),(.048 if sleeve else base-.112,1,110)]:
        stroke(mask,[(-1,y),(repeats+1,y)],width,intensity)
    yy,xx=np.ogrid[:h,:w]
    u=(xx+.5)/w;v=(yy+.5)/h
    a=np.asarray(mask,dtype='f')/255
    silver=np.asarray(pale,dtype='f')/255
    j=np.asarray(jac,dtype='f')/255
    warp=np.cos(tau*(u*(w//4)+v*(h//11)))
    weft=np.cos(tau*(u*(w//11)-v*(h//4)))
    satin=.58*warp+.42*weft
    # Alternating woven lobes read as tone-on-tone figured silk in the broad panels.
    arc=np.cos(tau*(u*repeats*1.5+.22*np.sin(tau*(v*3+u*repeats*.5))))
    figured=np.maximum(0,arc)**5*(.5+.5*np.cos(tau*(v*5-u*repeats*.5)))**2
    field=.04*np.cos(tau*(v*1.5+.13*np.cos(tau*u*repeats)))+.04*satin+.105*figured
    ground=np.array([49,53,113] if sleeve else [47,54,121])
    color=ground*(1+field[:,:,None])+j[:,:,None]*[24,28,40]
    # The hem has a darker facetted facing behind the gold; the field above stays quiet.
    facing=np.clip((v-base-.027)*200,0,1)
    color*=1-.14*facing[:,:,None]
    stitch=.87+.13*np.cos(tau*(u*(w//5)-v*(h//8)))
    gold=np.array([208,178,132] if sleeve else [220,184,127])*stitch[:,:,None]
    color=color*(1-a[:,:,None])+gold*a[:,:,None]
    color=color*(1-silver[:,:,None])+np.array([179,190,224])*silver[:,:,None]
    detail=np.stack([.45+.055*satin+.21*a+.085*j,
                     .78+.065*warp-.29*a-.095*j,
                     .04+0*satin+.88*a],axis=-1)
    Image.fromarray(np.uint8(np.clip(color,0,255))).save(folder/(kind+'-color.png'))
    Image.fromarray(np.uint8(np.clip(detail*255,0,255))).save(folder/(kind+'-finish.png'))
fabric('sleeve',1024,1024,4)
fabric('skirt',2304,768,12)
