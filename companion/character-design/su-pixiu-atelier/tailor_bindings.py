"""Join the folded-back organza tips and calibrate the sleeve weave under stage lighting."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json,numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from model import pmx,bdef
from restore_body import faces_by_material
from wardrobe_patterns import normalize
from tailor_volume import smooth

def build(runtime,out):
    fn=next(runtime.glob('*.pmx'));m=pmx.load(str(fn));groups=faces_by_material(m);indices=[np.unique(g) for g in groups]
    original=np.array([v.co for v in m.vertices]);p=original.copy()
    orig_norm=np.array([v.normal for v in m.vertices]); touched=set()
    cfgpath=runtime/'xiaokeai-pbr.json';cfg=json.loads(cfgpath.read_text('utf8'))
    def mixweights(a,b,f):
        if f<=0:return a
        if f>=1:return b
        d={}
        for w,scale in [(a,1-f),(b,f)]:
            weights=[1.] if w.type==0 else ([w.weights[0],1-w.weights[0]] if len(w.bones)==2 else w.weights)
            for bone,v in zip(w.bones,weights):d[bone]=d.get(bone,0)+scale*v
        terms=sorted(((k,v) for k,v in d.items() if v>.00001),key=lambda x:-x[1])[:4];ss=sum(v for _,v in terms)
        return bdef([k for k,_ in terms],[v/ss for _,v in terms])
    def seam(slot,anchor):
        ids=indices[slot].reshape(54,35);q=p[ids].copy();line=p[anchor].copy()
        if np.linalg.norm(q[0]-line[::-1])<np.linalg.norm(q[0]-line):anchor=anchor[::-1];line=line[::-1]
        # Carry the sewn offset into the free length with zero slope at the end of the blend.
        t=np.linspace(0,1,len(q));r=1-smooth(t/.67)
        q+=(line-q[0])[None]*r[:,None,None]
        p[ids]=q
        for j in range(35):
            for row,a in enumerate(r):
                if a<1e-6:break
                vi=ids[row,j];m.vertices[vi].weight=mixweights(m.vertices[vi].weight,m.vertices[anchor[j]].weight,float(a))
        assert np.max(abs(p[ids[0]]-p[anchor]))<1.e-6
        touched.add(slot)
    for side in range(2):
        # The folded waist veil turns off its own main scarf at the knee, exactly
        # where the drawn crossover appears. Its free end is still independent.
        panel=indices[158+2*side].reshape(54,35);tip=indices[159+2*side].reshape(54,35)
        centre=p[panel].mean(1);j=int(np.argmin(abs(centre[:,1]-p[tip[0],1].mean())))
        seam(159+2*side,panel[j]);print('Joined waist scarf at row',j,flush=True)
        cuff=indices[118+side].reshape(48,55)
        t,u=np.meshgrid(np.linspace(0,1,48),np.linspace(0,1,55),indexing='ij')
        # The peach facing sits just inside the satin. Keep the complete fold
        # outside its resting surface instead of pressing a trough through it.
        pleat=(.052+.035*np.cos(2*np.pi*(4*u+.31*t))+.013*np.cos(2*np.pi*(7*u-.15*t)))*np.sin(np.pi*t)**1.5
        p[cuff]+=orig_norm[cuff]*pleat[:,:,None]
        touched.add(118+side)
        m.materials[118+side].diffuse=[1,1,1,1]
        # A turned facing starts at the bell lip. Its original 8-row mesh
        # was skinned wholly to the elbow, even where the outer cuff bends
        # with the upper arm. Use corresponding outer rings and their weights.
        facing_slot=107+2*side
        facing=indices[facing_slot].reshape(8,55)
        outer=cuff[[47,45,43,40,37,34,31,28]]
        surface=p[outer]
        inward=normalize(surface.mean(axis=1,keepdims=True)-surface)
        inset=np.linspace(.021,.115,len(facing))[:,None,None]
        p[facing]=surface+inward*inset
        for inside,outside in zip(facing.ravel(),outer.ravel()):
            m.vertices[inside].weight=m.vertices[outside].weight
        touched.add(facing_slot)
    # Bind all fine piping to the same edge stations after moving the cloth.
    for slot in list(touched):
        basename=m.materials[slot].name.split('·')[0];src=indices[slot];tree=cKDTree(original[src])
        for j,mat in enumerate(m.materials):
            if j==slot or not mat.name.startswith(basename+'·') or not mat.name.endswith('金线'):continue
            ids=indices[j];d,n=tree.query(original[ids]);p[ids]+=p[src[n]]-original[src[n]]
            for a,b in zip(ids,src[n]):m.vertices[a].weight=m.vertices[b].weight
            touched.add(j)
    # Plate 182's lilac chip already includes pale backing. Deconvolve that
    # backing once for a translucent pigment rather than applying it twice.
    tex=runtime/'textures';file=tex/'tailored-lilac.jpg';rgb=np.array(Image.open(file)).astype(float)
    rgb=(rgb-.37*np.array([240,235,233]))/.63
    Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(file,quality=96,subsampling=0)
    for mat in m.materials:
        if '肩纱' in mat.name and mat.name.endswith(('薄绡','面料')):
            alpha=.48 if '前肩纱' in mat.name else .35
            mat.diffuse=[1,1,1,alpha]
    # A pearl-satin sleeve has broad fold highlights and two separate gilt rows.
    # Place the second inside the lip; the boundary itself has its own rolled geometry.
    file=tex/'tailored-ivory.jpg';rgb=np.asarray(Image.open(file)).astype(float)
    yy,xx=np.mgrid[:rgb.shape[0],:rgb.shape[1]];t=yy/(rgb.shape[0]-1);u=xx/(rgb.shape[1]-1)
    fold=5.8*np.sin(2*np.pi*(3.7*u+.22*t))*np.sin(np.pi*t)**.8
    rgb=rgb*.92+np.array([4,1,-1])+fold[:,:,None]
    a=.73*np.exp(-.5*((t-.936)/.0045)**2)+.63*np.exp(-.5*((t-.990)/.0030)**2)
    rgb=rgb*(1-a[:,:,None])+np.array([189,150,93])*a[:,:,None]
    Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(file,quality=97,subsampling=0)
    # Actual real-time highlights should reveal the flutes under warm as well as neutral light.
    for f in cfg['finishes']:
        if f.get('map')=='tailored-ivory':f.update(roughness=.83,specular=.36,sheen=.36,fill=.026)
        if f.get('map')=='tailored-lilac':f.update(fill=.032,env=.28,sheen=.27)
    for j in touched:
        ids=indices[j];f=groups[j];tri=p[f];n=-np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        sm=np.zeros((len(ids),3))
        for col in np.searchsorted(ids,f).T:np.add.at(sm,col,n)
        n=normalize(sm)
        for i,val in zip(ids,n):
            m.vertices[i].co=p[i].tolist()
            if np.linalg.norm(val)>.1:m.vertices[i].normal=val.tolist()
    cfgpath.write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    pmx.save(str(fn),m)
    with ZipFile(out/'苏貔貅-立体裁衣-PMX.zip','w',ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(runtime.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(runtime))
    print('Sewn returns, fluted cuffs and calibrated lilac.',flush=True)
if __name__=='__main__':
    import sys
    build(*(Path(v).resolve() for v in sys.argv[1:3]))
