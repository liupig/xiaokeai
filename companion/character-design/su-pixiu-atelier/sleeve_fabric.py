"""Flat patterns with separate satin, lining, organza and couched-gold responses."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt
from model import pmx
from wardrobe_patterns import sheet_path


def plate(refs, number):
    return np.asarray(Image.open(sheet_path(refs,number)).convert('RGB'))


def sample(art, x, y):
    scale = art.shape[1]/800
    return cv2.remap(art,(x*scale).astype('f'),(y*scale).astype('f'),
                     cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')


def rails(knots, u):
    return PchipInterpolator(np.linspace(0,1,len(knots)),knots,axis=0)(u)


def chart(image, root, hem, u, v):
    a,b=rails(root,u),rails(hem,u)
    p=a*(1-v[:,:,None])+b*v[:,:,None]
    return sample(image,p[:,:,0],p[:,:,1])


def design_sample(art, panel):
    from wardrobe_register import SCALE
    x=267+SCALE*panel[:,:,0]
    y=765+SCALE*(panel[:,:,1]-950)
    return cv2.remap(art,(x*art.shape[1]/533.33333).astype('f'),
                     (y*art.shape[0]/800).astype('f'),cv2.INTER_CUBIC).astype('f')


def make_fabrics(refs, runtime, model):
    from sleeve_cut import cuff,shoulder_panel,trailing,wrist_turn
    plain=plate(refs,190);silk=plate(refs,192);full=plate(refs,200)
    n=896
    yy,xx=np.mgrid[0:n,0:n]
    u,v=xx/(n-1),yy/(n-1)
    warp=np.sin(2*np.pi*xx/3.7+1.2*np.sin(v*7))
    weft=np.sin(2*np.pi*yy/3.13+.23*np.cos(u*22))
    grain=(warp*.72+weft*.28)
    def save(name,rgb,height,rough,metal):
        target=runtime/'textures'
        rgb=np.clip(rgb,0,255).astype(np.uint8)
        file=target/(name+'.png');Image.fromarray(rgb).save(file)
        tx=pmx.Texture();tx.path=str(file);model.textures.append(tx)
        channels=np.broadcast_arrays(height,rough,metal)
        detail=np.stack(channels,axis=-1)
        Image.fromarray(np.uint8(np.clip(detail,0,255))).save(target/('yuexiao-'+name+'-finish.png'))
        return len(model.textures)-1
    # Front and outside correspond to the two separate views in 190. Their
    # meeting edges sit on the turned sides of the tube, never across its face.
    frac=np.clip((u-.25)*2,0,1)
    front=chart(plain,[(340,146),(305,119),(274,113),(240,124),(207,154)],
                [(257,520),(221,434),(190,357),(151,292),(94,259),(45,258)],frac,v)
    backfrac=np.where(u<.5,(.25-u)*2,(1.25-u)*2).clip(0,1)
    # Outside the embroidered shoulder-to-wrist contour the macro shows white
    # paper. Extend the nearest fabric texel into that narrow UV gutter.
    backmask=np.zeros(plain.shape[:2],np.uint8)
    cut=[(370,349),(385,324),(408,299),(434,277),(460,242),(484,215),(511,190),
         (539,164),(565,144),(596,126),(622,146),(664,202),(694,247),(710,294),
         (732,345),(751,399),(776,452),(799,491),(799,625),(705,581),
         (626,537),(554,465),(503,395),(462,353),(425,337),(394,337)]
    cv2.fillPoly(backmask,[np.rint(np.array(cut)*plain.shape[1]/800).astype('i')],1)
    within=(backmask>0)&~((plain.min(2)>235)&(np.ptp(plain.astype('i'),axis=2)<13))
    near=distance_transform_edt(~within,return_distances=False,return_indices=True)
    back=chart(plain[tuple(near)],[(504,214),(537,179),(570,151),(592,133),(613,154),(632,178)],
               [(368,350),(410,335),(475,366),(551,478),(654,566),(795,635)],backfrac,v)
    transition=np.clip(np.minimum(u-.25,.75-u)*30+.5,0,1)[:,:,None]
    raw=front*transition+back*(1-transition)
    # Gold and satin occupy the same chart but have independent specular response.
    red,green,blue=raw.transpose(2,0,1)
    gilt=np.clip((red-blue-19)/22,0,1)*np.clip((green-blue-7)/14,0,1)
    rgb=raw*.84+np.array([231,212,201])*.16+1.7*grain[:,:,None]
    # Use the front drawing for the distribution of the long reflected light
    # on the outward satin. Keep the embroidered back chart in its own view.
    registered=design_sample(full,cuff(v,u,-1))
    core=np.sin(np.pi*frac)**.42*np.clip(v*5,0,1)*transition[:,:,0]
    neutral=(registered[:,:,0]>registered[:,:,1])&(registered[:,:,1]>113)
    amount=(.70*core*neutral*(1-.87*gilt))[:,:,None]
    rgb=rgb*(1-amount)+(registered+np.array([1,-7,-6]))*amount
    fabrics={}
    fabrics['satin']=save('190-cuff-satin',rgb,112+grain*17+gilt*95,
                           196+10*grain-65*gilt,3+246*gilt)
    # Rose and cream turns are sampled away from the hand and the gilt edge.
    rose=chart(plain,[(206,418),(214,438),(226,464)],
               [(178,596),(202,573),(238,552)],u,v)
    soft=4*np.sin(2*np.pi*(u*1.3+.18*np.cos(v*5)))
    rose=.32*rose+.68*np.array([234,176,168])+soft[:,:,None]
    fabrics['rose']=save('190-coral-return',rose,104+grain*21,202+grain*14,4+0*u)
    cream=chart(plain,[(79,340),(99,359),(125,391)],
                [(99,530),(123,573),(145,605)],u,v)
    cream=.49*cream+.51*np.array([235,216,201])+soft[:,:,None]
    fabrics['return']=save('190-pearl-reverse',cream,112+grain*19,209+grain*11,3+0*u)
    inside=chart(plain,[(77,304),(108,319),(141,335)],[(111,449),(133,461),(149,473)],u,v)
    turn=np.clip(.18+.19*np.cos(2*np.pi*u),0,1)[:,:,None]
    inside=(inside*.59+.41*np.array([176,153,163]))*(1-turn)+rose*turn
    inside*=(.94-.12*v)[:,:,None]
    fabrics['inside']=save('190-cuff-interior',inside,111+grain*14,216+grain*12,3+0*u)
    panel=trailing(v,u,-1,False)
    silkback=design_sample(full,panel)
    # The rear fall is visible on the inner side of the forearm. Pixels
    # directly behind the hand are supplied by the separate ivory reverse.
    px=267+.852*panel[:,:,0];py=765+.852*(panel[:,:,1]-950)
    weight=np.maximum(np.clip((px-153)/12,0,1),np.clip((py-420)/13,0,1))*np.clip((py-307)/25,0,1)
    weight*=np.clip((silkback[:,:,1]-95)/55,0,1)
    weight=np.minimum(weight,.81)[:,:,None]
    satinback=cream*(1-weight)+(silkback+[4,-2,-2])*weight
    fabrics['fall']=save('200-ivory-fall',satinback,112+grain*18,212+grain*9,3+0*u)
    panel=wrist_turn(v,u,-1,True)
    actual=design_sample(full,panel)
    # Avoid reproducing the hand, the bracelet, or the surrounding fox fur
    # on a removed garment. Only transfer the uninterrupted lower turn.
    py=765+.852*(panel[:,:,1]-950)
    mix=(np.clip((py-413)/24,0,1)*.86)[:,:,None]
    warming=np.array([25,11,6])
    face=(1-u[:,:,None])*np.array([208,184,185])+u[:,:,None]*np.array([187,127,124])
    fold=12*np.sin(2*np.pi*(u+.18*np.cos(v*7)))+5*np.cos(4*np.pi*u-v*5)
    upper=.44*rose+.56*face+fold[:,:,None]
    falling=upper*(1-mix)+(actual+warming)*mix+2.2*grain[:,:,None]
    fabrics['lining']=save('200-rose-turn',falling,112+grain*21,205+grain*9,3+0*u)
    for level in range(4):
        # Thin silks transmit skin and the ivory sleeve. Retain the high-frequency
        # weave from the macro, suppressing the underlying arm's broad illumination.
        cut=chart(silk,[(80,165),(83,163),(84,160)],
                  [(169,539+level*13),(213,582+level*18),(279,630+level*12)],u,v)
        luma=cut@np.array([.25,.61,.14])
        high=luma-cv2.GaussianBlur(luma,(0,0),5)
        base=np.array([[218,182,184],[194,154,173],[164,124,153],[132,93,131]])[level]
        amplitude=10*np.sin(np.pi*(u*1.7+.25*v))+3*np.cos(6*v+u)
        rgb=base+amplitude[:,:,None]+(.62*high+grain*1.5)[:,:,None]
        registered=design_sample(full,shoulder_panel(v,u,-1,level,False))
        # Isolate the narrow highlights, brocaded filaments and local dye on
        # this specific piece; low-frequency arm shading remains in the scene.
        smooth=cv2.GaussianBlur(registered,(0,0),13)
        local=(registered-smooth)*1.65
        transfer=np.clip((v-.12)*3,0,1)[:,:,None]
        under=np.array([197,158,156]) if level<2 else np.array([187,157,174])
        dye=(registered-(1-.78)*under)/.78
        rgb=rgb*(1-.69*transfer)+(.78*dye+.22*base+local)*(.69*transfer)
        rgb+=np.array([8,-6,-7]) if level<2 else np.array([1,-6,0])
        # A woven band carries a continuous rectangular key. Its period is
        # scaled to the physical length of a sweeping shoulder leaf.
        if level<2:
            mask=np.zeros((n,n),np.uint8)
            def path(coords,width):
                cv2.polylines(mask,[np.rint(np.asarray(coords)*(n-1)).astype('int32')],False,255,width,cv2.LINE_AA)
            path([(0.025,0.08),(.025,.98)],3)
            path([(.98,.94),(.94,.975),(.73,.989),(.42,.99),(.19,.978),(.04,.955)],4)
            for j in range(5):
                x=.12+j*.148
                path([(x,.958),(x,.932),(x+.097,.932),(x+.097,.952),
                      (x+.031,.952),(x+.031,.941),(x+.067,.941)],2)
        else:
            mask=np.zeros((n,n),np.uint8)
            for offset in (.25,.50,.73):
                tt=np.linspace(0,1,150)
                xx1=offset+.085*np.sin(2*np.pi*tt+offset*5)*np.sin(np.pi*tt)
                xy=np.stack((xx1,.48+.47*tt),1)
                cv2.polylines(mask,[np.rint(xy*(n-1)).astype('int32')],False,168,2,cv2.LINE_AA)
        embroidery=mask/255.
        rgb=rgb*(1-embroidery[:,:,None]) + np.array([215,183,138] if level<2 else [228,202,221])*embroidery[:,:,None]
        fabrics[level]=save('192-shoulder-'+str(level),rgb,109+grain*19+embroidery*80,
                            202+grain*12-54*embroidery,4+185*embroidery)
    mist=np.array([228,208,219])+(5*np.cos(u*5+v*2)+1.5*grain)[:,:,None]
    fabrics['rim']=save('192-lilac-top-turn',mist,108+grain*15,201+grain*12,3+0*u)
    return fabrics


def assign_fabric(slot, piece, mat, recipe, fabrics):
    kind=None
    if '肩纱' in piece:
        level='一二三四'.index(piece[-1])
        if slot==19:
            mat.texture=-1
            # The upper lip and the two underside tiers have bound lilac silk edges.
            lilac=level>=2 or '后肩' in piece
            mat.diffuse=([.53,.36,.49,1] if lilac else [.68,.45,.25,1])
            return dict(map='',tint=[1,1,1],roughness=.48 if lilac else .34,
                        metalness=.08 if lilac else .58,sheen=.29,specular=.35,fill=.09,bump=0)
        if slot in (31,37):
            kind=level;alpha=([.31,.34,.38,.63] if '前' in piece else [.29,.20,.22,.38])[level]
            if level==0 and '后' in piece:kind='rim';alpha=.33
    if piece.endswith('象牙白阔袖') and slot in (32,36):
        kind='satin' if slot==36 else 'inside';alpha=1.
    if piece.endswith('袖口桃绡') and slot==32:kind='lining';alpha=.89
    if piece.endswith('袖口薄纱') and slot==31:kind='return';alpha=.48
    if slot in (64,66):kind='fall';alpha=1.
    if slot in (65,67):kind=1;alpha=.30
    if kind is None:return recipe
    mat.texture=fabrics[kind];mat.diffuse=[1,1,1,alpha]
    mat.specular=[.25,.22,.21];mat.shininess=52
    charts={'satin':'190-cuff-satin','inside':'190-cuff-interior','rose':'190-coral-return','return':'190-pearl-reverse','fall':'200-ivory-fall','rim':'192-lilac-top-turn','lining':'200-rose-turn'}
    key=charts[kind] if isinstance(kind,str) else '192-shoulder-'+str(kind)
    organza=isinstance(kind,int) or kind=='rim'
    return dict(map=key,tint=[.99,.965,.98],roughness=.59 if organza else .54,
                metalness=.58 if kind=='satin' or organza else .08,sheen=.34 if organza else .49,
                sheenTint='#e6cbdc' if organza else '#fae3d9',sheenRough=.48,anisotropy=.62,
                specular=.36,coat=.025,env=.26,fill=.09,bump=.00016,layeredGauze=alpha<.8)
