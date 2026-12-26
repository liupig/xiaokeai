"""Face, reverse, metallic couching and woven motifs for the recut silk."""
import json
from copy import deepcopy
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from model import pmx
from tailor_volume import smooth
from wardrobe_patterns import sheet_path
from restore_body import faces_by_material


def finish(runtime,refs):
    tex=runtime/'textures'
    path=next(runtime.glob('*.pmx'))
    m=pmx.load(str(path))
    profile=runtime/'xiaokeai-pbr.json'
    cfg=json.loads(profile.read_text('utf8'))
    h,w=1536,768
    yy,xx=np.mgrid[:h,:w];t=yy/(h-1);u=xx/(w-1)
    grain=.54*np.sin(2.03*xx+.27*np.sin(yy*.11))+.46*np.sin(1.68*yy+.36*np.cos(xx*.057))
    gold=np.array([191.,151.,99.])

    def read(name):
        with Image.open(tex/name) as im:
            return np.asarray(im.convert('RGB').resize((w,h),Image.LANCZOS),dtype=float)

    def save(name,color,height,rough,metal):
        rgb=np.uint8(np.clip(color,0,255))
        Image.fromarray(rgb).save(tex/(name+'.jpg'),quality=96,subsampling=0)
        channels=np.stack(np.broadcast_arrays(height,rough,metal),2)
        Image.fromarray(np.uint8(np.clip(channels,0,255))).save(tex/('yuexiao-'+name+'-finish.png'))

    def assign(slots,name,alpha=None,**properties):
        texture=pmx.Texture();texture.path=str(tex/(name+'.jpg'))
        m.textures.append(texture)
        matches={m.materials[j].name for j in slots}
        for j in slots:
            mat=m.materials[j];mat.texture=len(m.textures)-1
            mat.diffuse=[1,1,1, mat.diffuse[3] if alpha is None else alpha]
        for item in list(cfg['finishes']):
            selected=matches.intersection(item['materials'])
            if not selected:continue
            item['materials']=[n for n in item['materials'] if n not in selected]
            cfg['finishes'].append(dict(item)|properties|dict(materials=sorted(selected),map=name))
        cfg['finishes']=[f for f in cfg['finishes'] if f['materials']]

    # Bias-cut satin has broad longitudinal reflected bands and fine crossgrain.
    # The short folded facing uses the darker yarn visible inside the slit.
    wave=2*np.pi*(3.1*u+.16*np.sin(2.9*t)+.15*t)
    crest=np.maximum(0,np.cos(wave-.45))
    dyestreak=(10*crest**3-6*np.cos(1.4*wave+1.3*t))*smooth((t-.1)/.62)
    side=np.array([111,27,32]) + dyestreak[:,:,None]*[1.67,.58,.66] + 1.7*grain[:,:,None]
    # Scrolls sampled only from the red ground at the lower right of plate 195.
    # The narrow hem motif traverses the grain and follows the rounded cut edge.
    picture=np.array(Image.open(sheet_path(refs,195)).convert('RGB').resize((1100,1100),Image.LANCZOS))
    repeats=(u*2.2)%1
    sample_x=362 + 95*repeats+22*np.sin(np.pi*repeats)
    sample_y=107 + 49*repeats + (t-.865)*762
    art=cv2.remap(picture,(2*sample_x).astype('f'),(2*sample_y).astype('f'),cv2.INTER_CUBIC,
                  borderMode=cv2.BORDER_REPLICATE).astype(float)
    r,g,b=art.transpose(2,0,1)
    motif=smooth((r-b-24)/26)*smooth((g-b-2.5)/17)*smooth((g-52)/70)
    motif*=smooth((t-.85)/.024)*smooth((.960-t)/.018)*smooth(repeats/.06)*smooth((1-repeats)/.08)
    curve=.956-.022*np.sin(np.pi*u)
    def stroke(d,sw):return np.exp(-.5*(d/sw)**2)
    edge=.49*stroke(t-curve,.0016)+.28*stroke(t-curve+.007,.0012)
    thread=np.maximum(.56*motif,edge)
    side=side*(1-thread[:,:,None])+np.array([163,111,77])*thread[:,:,None]
    save('brocade-flank',side,124+5*grain+45*thread,150-54*thread-18*crest,8+180*thread)
    assign([89,90],'brocade-flank',roughness=.76,metalness=.50,sheen=.46,env=.29,fill=.033,
           specular=.30,anisotropy=.57,tint=[.99,.95,.95],sheenTint='#e1a9a5')
    reverse=np.array([111,43,53])+(6*np.cos(wave)+6*t)[:,:,None]*[1,.61,.72]+grain[:,:,None]
    save('brocade-facing',reverse,126+4*grain,173-7*np.cos(wave),7+0*t)
    assign([77,78],'brocade-facing',1.,roughness=.85,metalness=.055,sheen=.26,tint=[.94,.88,.9],
           specular=.25,env=.23,fill=.04,coat=0)

    # Folded waist gauze over the wine skirt, rose toward the hip and lilac
    # along the turned hem. Make the fold legible against both skin and silk.
    for returning,slots in [(False,[158,160]),(True,[159,161])]:
        k=np.sin(2*np.pi*(u+.17*np.sin(4.1*t)-.18*t))
        rim=np.exp(-(u/.031)**2)+np.exp(-((1-u)/.031)**2)
        blend=smooth((t-.23)/.63)
        rose=np.array([195,157,163])
        lilac=np.array([162,143,175]) if not returning else np.array([186,161,181])
        q=rose*(1-blend[:,:,None])+lilac*blend[:,:,None]+(8.5*k+3*np.cos(2*k)-11*rim+grain*.65)[:,:,None]
        stitch=.56*stroke(u-.026,.0034)+.4*stroke(u-.975,.0024)
        q=q*(1-stitch[:,:,None])+gold*stitch[:,:,None]
        name='waist-organza-'+('turn' if returning else 'fall')
        save(name,q,125+grain*4+16*stitch,148-17*stitch+5*grain,5+85*stitch)
        assign(slots,name,.44 if returning else .54,roughness=.82,sheen=.41,specular=.32,
               env=.29,fill=.045,layeredGauze=True,tint=[.99,.975,.995])

    # The train has a wine face, a deep plum reflection and a lilac return.
    # Recover only the magenta flame-shaped reflection from its registered
    # standing chart. Keep the bright paper and other garments out of the dye.
    for side_number,(outer,inner,veil) in enumerate([(111,85,92),(112,86,94)]):
        base=read('200-fire-train-'+str(side_number)+'.jpg')
        r,g,b=base.transpose(2,0,1)
        violet=smooth((b-g-8)/55)*smooth((b-r+20)/65)*smooth((t-.51)/.18)
        violet*=smooth(u/.09)*smooth((1-u)/.09)
        caustic=2*np.pi*(1.30*u+.13*np.sin(5*t)+side_number*.08)
        ripple=7*np.sin(caustic-2*t)+3*np.cos(2*caustic+1.2*t)
        pigment=np.array([96,25,36])+ripple[:,:,None]*[1.34,.58,.82]+grain[:,:,None]
        violet_face=base*.56+np.array([143,81,156])*.44
        q=violet[:,:,None]
        face=pigment*(1-q)+violet_face*q
        name='brocade-train-'+str(side_number)
        save(name,face,125+5*grain+7*violet,153+6*grain-34*violet,8+14*violet)
        assign([outer],name,1.,roughness=.86,sheen=.39,metalness=.10,specular=.29,env=.27,fill=.048)
        under=np.array([84,46,69])+ripple[:,:,None]*[1, .80,1.06]+1.4*grain[:,:,None]
        name='mulberry-reverse-'+str(side_number)
        save(name,under,126+5*grain,164+4*grain,6+0*t)
        assign([inner],name,1.,roughness=.88,sheen=.36,metalness=.08,specular=.26,fill=.048)
        voile=np.array([132,100,144])+ripple[:,:,None]*[1.7,1.64,1.55]
        voile=voile*(1-.26*q)+violet_face*.26*q
        name='wisteria-train-'+str(side_number)
        save(name,voile,128+4*grain,157+5*grain,6+0*t)
        assign([veil],name,.48,roughness=.81,sheen=.41,metalness=.08,layeredGauze=True,
               specular=.30,tint=[.98,.95,1],fill=.05)

    # Each fan has an individually dyed body. A turned, two-ply edge stays
    # visible against pale skin; the rest transmits the color of the layer below.
    for level,ch in enumerate('一二三四'):
        name='organza-fan-'+str(level)
        depth=([200,166,172],[183,151,169],[161,135,163],[150,125,157])[level]
        bow=np.sin(2*np.pi*(.80*u+.29*t)) + .32*np.sin(2*np.pi*(2.2*u-.25*t))
        light=10*bow+3.2*np.sin(8*t+2*u)
        glint=stroke(t-.979,.005)+.4*stroke(t-.032,.006)
        nameplate=np.array(depth)+(light-8*(t**2))[:,:,None]*[1,.87,1]+grain[:,:,None]*.55
        nameplate=nameplate*(1-.28*glint[:,:,None])+np.array([242,219,196])*.28*glint[:,:,None]
        save(name,nameplate,127+3*grain+12*glint,145+5*grain-16*glint,5+52*glint)
        for back in (False,True):
            slots=[j for j,mat in enumerate(m.materials) if
                   ('后' if back else '前')+'肩纱'+ch+'·' in mat.name and mat.name.endswith(('面料','薄绡'))]
            assign(slots,name,([.48,.43,.43,.48] if not back else [.33,.30,.30,.34])[level],
                   specular=.34,roughness=.80,sheen=.43,anisotropy=.44,tint=[1,.98,.99],
                   layeredGauze=True,fill=.033,env=.29,sheenTint='#e8c2cf')

    cuff=read('tailored-ivory.jpg')
    cuff=cuff*np.array([.992,.948,.929])+np.array([.5,1.,1.])
    roll=np.maximum(.79*stroke(t-.941,.004),.68*stroke(t-.992,.0022))
    cuff=cuff*(1-roll[:,:,None])+np.array([185,146,91])*roll[:,:,None]
    details=read('yuexiao-tailored-ivory-finish.png')
    save('pearl-bell',cuff,details[:,:,0],np.minimum(details[:,:,1]+12,208),np.maximum(details[:,:,2],roll*180))
    assign([118,119],'pearl-bell',1.,roughness=.82,specular=.32,sheen=.46,anisotropy=.64,
           tint=[.99,.965,.955],fill=.035,sheenTint='#f3d4c2')

    # Front and back of a woven panel catch the light differently. Looking
    # through the high slit should reveal the maroon underside, even in motion.
    backing=np.array([72,29,43]) + (5*np.sin(wave+.7)+2.2*grain)[:,:,None]*[1,.75,.89]
    save('mulberry-lining',backing,125+5*grain,174+5*grain,5+0*t)
    group=faces_by_material(m)
    linings=[]
    for base in (87,89,90):
        mat=m.materials[base]
        mat.is_double_sided=False
        inner=deepcopy(mat)
        inner.name=inner.name_e=mat.name.split('·')[0]+'·酒红织里'
        new_slot=len(m.materials)
        m.materials.append(inner)
        faces=group[base]
        ids=np.unique(faces)
        local={int(vi):len(m.vertices)+i for i,vi in enumerate(ids)}
        for vi in ids:
            v=deepcopy(m.vertices[vi])
            # The native PBR renderer draws both sides of each surface. Give
            # the warp and weft actual separation, as in a lined garment.
            x,y,z=v.co
            center=.28+1.35*np.clip(1-y/15.5,0,1)**1.7
            toward=np.array([x,0,z-center])
            toward/=max(1e-8,np.linalg.norm(toward))
            v.co=(np.asarray(v.co)-.072*toward).tolist()
            v.normal=(-np.array(v.normal)).tolist()
            m.vertices.append(v)
        m.faces.extend([[local[int(vi)] for vi in f[::-1]] for f in faces])
        cfg['meshLayers'][inner.name]=cfg['meshLayers'][mat.name]
        cfg['wardrobeParts'][inner.name]=dict(cfg['wardrobeParts'][mat.name])
        recipe=next(p for p in cfg['finishes'] if mat.name in p['materials'])
        cfg['finishes'].append(dict(recipe,materials=[inner.name]))
        for morph in m.morphs:
            if isinstance(morph,(pmx.VertexMorph,pmx.UVMorph)):
                more=[]
                for off in morph.offsets:
                    if off.index in local:
                        o=deepcopy(off);o.index=local[off.index];more.append(o)
                morph.offsets.extend(more)
            if isinstance(morph,pmx.MaterialMorph):
                for off in list(morph.offsets):
                    if off.index==base:
                        o=deepcopy(off);o.index=new_slot;morph.offsets.append(o)
        linings.append(new_slot)
    assign(linings,'mulberry-lining',1.,roughness=.89,metalness=.045,sheen=.23,
           tint=[1,.97,.98],fill=.045,env=.25,specular=.23,layeredGauze=False)
    cfg['finishes']=[f for f in cfg['finishes'] if f['materials']]
    profile.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    pmx.save(str(path),m)
    print('Finished shoulder, outer silk, turned facing and train materials.',flush=True)


if __name__=='__main__':
    import sys
    finish(*(Path(n).resolve() for n in sys.argv[1:3]))
