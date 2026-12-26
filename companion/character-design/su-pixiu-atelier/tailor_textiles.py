"""Dye the independent pattern pieces from plate 182. Transfer thread motifs without adjacent garment pixels."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
import numpy as np
import cv2
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from model import pmx
from wardrobe_patterns import sheet_path
from tailor_volume import smooth


def finish(runtime,refs,output):
    fn=next(runtime.glob('*.pmx'));m=pmx.load(str(fn));dst=runtime/'textures'
    cfgfile=runtime/'xiaokeai-pbr.json';cfg=json.loads(cfgfile.read_text('utf8'))
    palette=np.array(Image.open(sheet_path(refs,182)).convert('RGB').resize((910,512)))
    def swatch(x,y):return np.median(palette[y-16:y+16,x-16:x+16],axis=(0,1))
    red,ivory,lilac,gold=[swatch(*p) for p in [(384,143),(92,146),(671,149),(95,348)]]
    print('Source dyes',red,ivory,lilac,gold,flush=True)
    def fabric(name,color,rough,fold=.04,thread=None,slub=.7):
        v,u=np.mgrid[:1024,:512];t=v/1023;s=u/511
        fibres=.7*np.sin(u*2.2+.16*np.sin(v*.18))+.5*np.cos(v*2.98+u*.12)
        rib=np.cos(8.5*s+1.5*t)+.46*np.cos(18*s-2.2*t)
        rgb=color[None,None,:]*(1+fold*rib[:,:,None])+slub*fibres[:,:,None]
        mask=np.zeros_like(t) if thread is None else thread
        rgb=rgb*(1-mask[:,:,None])+gold*mask[:,:,None]
        name='tailored-'+name
        Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(dst/(name+'.jpg'),quality=96,subsampling=0)
        data=np.stack([128+7*fibres+39*mask,255*(rough+.021*fibres-.15*mask),8+160*mask],2)
        Image.fromarray(np.uint8(np.clip(data,0,255))).save(dst/('yuexiao-'+name+'-finish.png'))
        return name
    t,s=np.mgrid[:1024,:512];t=t/1023;s=s/511
    def stroke(distance,w):return np.exp(-.5*(distance/w)**2)
    # Raised edge in the weave and an inset key-fret at the free lilac hem
    # visible in plate 192. All thread sits in the UV of the fabric it borders.
    key=np.zeros((1024,512),'uint8')
    for u in range(277,499,37):
        points=np.array([[u,937],[u,973],[u+29,973],[u+29,945],[u+9,945],[u+9,964],[u+20,964],[u+20,952]],dtype=np.int32)
        cv2.polylines(key,[points],False,255,2,cv2.LINE_AA)
    organza=fabric('lilac',lilac*.88+ivory*.12,.44,.018,.31*key/255+.30*stroke(t-.987,.002),.50)
    rose=fabric('blush',ivory*.68+lilac*.18+np.array([228,162,161])*.14,.49,.026,.42*stroke(s-.027,.0027))
    cream=fabric('ivory',ivory*.88+np.array([232,207,183])*.12,.39,.045,.37*stroke(t-.925,.003)+.63*stroke(t-.994,.002))
    # Plate 195 supplies the embroidered scroll itself. Mask its fine gold and
    # plum silk stitches; never bake the overlaid veil or photographed shadows.
    picture=np.asarray(Image.open(sheet_path(refs,195)).convert('RGB').resize((1120,1120)))
    def sample_coords(left,right):
        L=PchipInterpolator(np.linspace(0,1,len(left)),left,axis=0)(t[:,0])
        R=PchipInterpolator(np.linspace(0,1,len(right)),right,axis=0)(t[:,0])
        xy=L[:,None,:]*(1-s[:,:,None])+R[:,None,:]*s[:,:,None]
        return cv2.remap(picture,(xy[:,:,0]*2).astype('f'),(xy[:,:,1]*2).astype('f'),cv2.INTER_CUBIC).astype(float)
    motif=sample_coords([(177,53),(173,127),(170,197),(164,267),(158,335),(153,393),(165,443),(188,470)],
                        [(240,53),(244,127),(236,197),(229,267),(233,335),(239,393),(246,443),(249,480)])
    R,G,B=motif.transpose(2,0,1)
    goldmask=smooth((G-B-2)/20)*smooth((G-48)/59)*smooth((R-B-17)/25)
    plum=smooth((B-G-1)/20)*smooth((G-38)/43)*smooth((R-G-12)/20)*(1-goldmask)
    goldmask*=smooth(s/.06)*smooth((1-s)/.06)*smooth((1-t)/.075)
    crimson=fabric('front-wine',red,.47,.081,goldmask*.82)
    frontfile=dst/(crimson+'.jpg');base=np.asarray(Image.open(frontfile)).astype(float)
    mult=(.37*plum*smooth(t/.22)*smooth((1-t)/.12))[:,:,None]
    Image.fromarray(np.uint8(np.clip(base*(1-mult)+np.array([177,124,151])*mult,0,255))).save(frontfile,quality=96,subsampling=0)
    # A quieter side field with gold curves near its flared hem. The reference
    # has most of the embroidery on the centre gore.
    hem=.76+.095*np.sin(np.pi*(s+.11))-.105*s
    thread=(stroke(t-hem,.0035)+.7*stroke(t-hem-.014,.0023))*smooth((s-.13)/.17)*smooth((1-s)/.12)
    curl=(stroke((t-hem+.052*np.sin(np.pi*s))/.8,.0021)*smooth(s/.24)*smooth((1-s)/.20))
    flank=fabric('side-wine',red*.94,.51,.084,np.minimum(.86,.66*thread+.53*curl))
    train=fabric('train-wine',red*.77+np.array([43,21,40])*.23,.50,.075,.39*stroke(s-.027,.0025)+.38*stroke(s-.972,.0025))
    lining=fabric('wine-lining',red*.61+np.array([57,37,61])*.39,.55,.045)
    def setmap(slots,name,rough,opacity=None):
        tx=pmx.Texture();tx.path=str(dst/(name+'.jpg'));m.textures.append(tx);tex=len(m.textures)-1
        labels={m.materials[i].name for i in slots}
        for j in slots:
            mat=m.materials[j];mat.texture=tex;mat.diffuse=[1,1,1,mat.diffuse[3] if opacity is None else opacity]
        for f in list(cfg['finishes']):
            match=labels.intersection(f['materials'])
            if not match:continue
            f['materials']=[n for n in f['materials'] if n not in match]
            cfg['finishes'].append(dict(f)|dict(materials=sorted(match),map=name,roughness=rough,metalness=.085,
              sheen=.39 if opacity is None else .30,sheenRough=.52,fill=.058,bump=.0018,coat=.015,
              specular=.31,env=.30,anisotropy=.36,layeredGauze=(opacity is not None or 'lilac' in name)))
        cfg['finishes']=[f for f in cfg['finishes'] if f['materials']]
    setmap([88],crimson,.76);setmap([89,90],flank,.76);setmap([111,112],train,.79)
    setmap([85,86,83,84],lining,.82)
    shoulder=[i for i,v in enumerate(m.materials) if '肩纱' in v.name and v.name.endswith(('面料','薄绡'))]
    setmap(shoulder,organza,.84)
    setmap([91,93],rose,.83,.47);setmap([158,160],rose,.83,.42)
    setmap([159,161],rose,.83,.37);setmap([162,163],rose,.83,.48)
    setmap([118,119],cream,.81)
    # Keep the large flared cuff opaque enough to show the ivory face, with
    # the peach reverse and free gauze retaining their own transmission.
    for j in [118,119]:m.materials[j].diffuse=[1,1,1,.91]
    # Reduce any straight cut line on a loose sleeve tip by tapering its depth
    # around the terminal fold. Mirror both sides of the same pattern.
    from restore_body import faces_by_material
    from scipy.spatial import cKDTree
    from wardrobe_patterns import normalize
    groups=faces_by_material(m);xyz=np.array([v.co for v in m.vertices]);old=xyz.copy()
    for j in [154,155,156,157,158,159,160,161]:
        ids=np.unique(groups[j]).reshape(54,35);p=xyz[ids];tt=np.linspace(0,1,len(ids))
        end=1-.97*smooth((tt-.85)/.15)
        if j in (154,155,156,157):
            # Each sleeve tail twists toward its point, pooling along one hem.
            p=p.mean(1,keepdims=True)+(p-p.mean(1,keepdims=True))*end[:,None,None]
        else:
            p[:,-1,2]+=.025*np.sin(np.pi*tt)
        xyz[ids]=p
        basename=m.materials[j].name.split('·')[0]
        for k,mat in enumerate(m.materials):
            if mat.name!=basename+'·金线':continue
            target=np.unique(groups[k]);distance,nearest=cKDTree(old[ids].reshape(-1,3)).query(old[target])
            xyz[target]+=((xyz[ids]-old[ids]).reshape(-1,3))[nearest]
    for i in np.flatnonzero(np.abs(xyz-old).max(1)>1e-8):m.vertices[i].co=xyz[i].tolist()
    cfgfile.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    pmx.save(str(fn),m)
    with ZipFile(output/'苏貔貅-立体裁衣-PMX.zip','w',ZIP_DEFLATED,compresslevel=3) as archive:
        for file in sorted(runtime.rglob('*')):
            if file.is_file():archive.write(file,file.relative_to(runtime))
    print('Applied calibrated silk dyes and separate embroidery, sleeve tips and woven border.',flush=True)

if __name__=='__main__':
    import sys
    finish(*(Path(v).resolve() for v in sys.argv[1:4]))
