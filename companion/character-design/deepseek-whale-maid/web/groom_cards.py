"""Fit tapered, alpha-textured realtime ribbons to the saved Blender strand paths."""
import numpy as np

COUNTS={'冠发':220,'刘海':130,'鬓角':145,'长发':430,'外层':105,'鬓边':330,'鲸须':9}

def card_count(ob):
    kind=ob.name.split(' ·')[0]
    return ob.get('pmx_card_count') or next(v for key,v in COUNTS.items() if kind.startswith(key))


class PaintedCards:
    """Bake the same longitudinal colors onto ordinary textured PMX ribbons."""
    def __init__(self, objects):
        tile_count=sum(card_count(o) for o in objects)
        self.columns=32
        self.tile_width=32
        self.tile_height=60
        self.image=np.zeros(((tile_count+31)//32*60,32*32,4),dtype=np.uint8)
        self.index=0

    def insert(self, number, original, pigment, u, v):
        h,w=original.shape[:2]
        # Inside each tile retain the fine alpha pattern from the original atlas.
        xs=np.rint((number%8+np.linspace(.02,.98,32))/8*(w-1)).astype(int)
        ys=np.rint(np.linspace(0,h-1,58)).astype(int)
        base=original[ys[:,None],xs]
        shade=base[:,:,:3].mean(axis=-1,keepdims=True)
        shade=np.clip(shade/np.maximum(shade.mean(axis=1,keepdims=True),.003),.45,1.65)
        weight=pigment[:,None,3:4]
        rgb=base[:,:,:3]*(1-weight)+pigment[:,None,:3]*(.86+.14*shade)*weight
        rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
        tile=np.concatenate((rgb,base[:,:,3:4]),axis=-1)
        x=self.index%self.columns*self.tile_width
        y=self.index//self.columns*self.tile_height
        self.index+=1
        self.image[y:y+60,x:x+32]=np.uint8(np.clip(tile[np.clip(np.arange(60)-1,0,57)],0,1)*255+.5)
        return (x+1.5+29*u)/self.image.shape[1],(y+1.5+57*v)/self.image.shape[0]


def ribbons(ob, painted=None, original=None):
    curves=ob.data
    data=np.empty(len(curves.points)*3,'f')
    curves.position_data.foreach_get('vector',data)
    paths=data.reshape(len(curves.curves),-1,3)
    kind=ob.name.split(' ·')[0]
    count=card_count(ob)
    colors=None
    if painted is not None:
        colors=np.zeros((*paths.shape[:2],4),'f')
        attr=curves.attributes.get('ReferenceFiber')
        if attr is not None:attr.data.foreach_get('color',colors.ravel())
    feat=paths[:,[10,26,42,55]].reshape(len(paths),-1)
    rng=np.random.default_rng(513)
    centers=feat[rng.choice(len(feat),count,replace=False)].copy()
    # Batch the distance matrix to keep the large rear layer inexpensive.
    for _ in range(7):
        labels=np.concatenate([np.argmin(((x[:,None]-centers)**2).sum(-1),axis=1)
                               for x in np.array_split(feat,max(1,len(feat)//300))])
        sums=np.zeros_like(centers);np.add.at(sums,labels,feat)
        n=np.bincount(labels,minlength=count)
        centers[n>0]=sums[n>0]/n[n>0,None]
    steps=46 if kind.startswith(('长发','外层','鬓边')) else 25
    rows=np.rint(np.linspace(0,paths.shape[1]-1,steps)).astype(int)
    verts=[];uv=[];faces=[];wind=[]
    matrix=np.array(ob.matrix_world)
    for i in range(count):
        cluster=paths[labels==i][:,rows]
        if not len(cluster):continue
        spine=cluster.mean(0)
        delta=cluster-spine
        # The principal spread projected onto the cross section gives the changing
        # orientation of the ribbon, even where it turns edge-on in front.
        tg=np.gradient(spine,axis=0);tg/=np.maximum(1e-8,np.linalg.norm(tg,axis=1,keepdims=True))
        delta=delta-(delta*tg).sum(-1,keepdims=True)*tg
        cov=np.einsum('nki,nkj->kij',delta,delta)/len(cluster)
        _,vec=np.linalg.eigh(cov)
        wide=vec[:,:,-1]
        for j in range(1,len(wide)):
            if wide[j]@wide[j-1]<0:wide[j]*=-1
        for _ in range(2):
            wide[1:-1]=(wide[:-2]+2*wide[1:-1]+wide[2:])*.25
        wide-=tg*(wide*tg).sum(-1,keepdims=True)
        wide/=np.maximum(1.e-8,np.linalg.norm(wide,axis=1,keepdims=True))
        across=(delta*wide).sum(-1)
        lo,hi=np.quantile(across,[.035,.965],axis=0)
        lo-=.00042;hi+=.00042
        taper=1-.95*np.clip((np.linspace(0,1,steps)-.79)/.21,0,1)**1.25
        lo*=taper;hi*=taper
        # Camber softens the line of the longitudinal highlights.
        normal=np.cross(wide,tg)
        off=np.linspace(0,1,3)
        q=spine[:,None]+wide[:,None]*(lo[:,None]+(hi-lo)[:,None]*off)[...,None]
        q+=normal[:,None]*np.sin(np.pi*off)[None,:,None]*(hi-lo)[:,None,None]*.11
        start=len(verts)*steps*3
        strip=np.arange(steps*3).reshape(steps,3)+start
        tris=np.stack([strip[:-1,:-1],strip[1:,:-1],strip[1:,1:],strip[:-1,:-1],strip[1:,1:],strip[:-1,1:]],-1).reshape(-1,3)
        faces.append(tris)
        # Choose one of eight painted fiber clusters in the atlas.
        v=np.broadcast_to(np.linspace(0,1,steps)[:,None],(steps,3))
        u=np.broadcast_to((i%8+.02+off*.96)/8,v.shape)
        if painted is not None:
            u,v=painted.insert(i,original,colors[labels==i].mean(0),np.broadcast_to(off,v.shape),v)
        uv.append(np.stack([u,v],-1).reshape(-1,2))
        verts.append(q.reshape(-1,3))
        wind.append(np.repeat(np.linspace(0,1,steps),3))
    local=np.concatenate(verts)
    world=local@matrix[:3,:3].T+matrix[:3,3]
    faces=np.concatenate(faces)
    tri=world[faces];fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ns=np.zeros_like(world)
    for j in range(3):np.add.at(ns,faces[:,j],fn)
    ns/=np.maximum(1e-12,np.linalg.norm(ns,axis=1,keepdims=True))
    along=np.concatenate(wind);fraction=np.clip((1.68-local[:,2])/.58,0,1)
    amp=along**2*(.0038+.0332*fraction**2*(3-2*fraction))
    if kind.startswith('冠发'):amp*=.55
    lag=-3.1*along+local[:,0]*7.2+local[:,1]*3.8
    def offset(frame):
        phase=frame*2*np.pi/72
        def swing(s,k):return np.sin(k*phase+lag*k+s)-np.sin(lag*k+s)
        delta=amp[:,None]*np.column_stack([.76*swing(.3,1)+.24*swing(.4,2),.47*swing(1.7,1),.31*swing(-.9,1)])
        return delta@matrix[:3,:3].T
    return world,ns,np.concatenate(uv),faces,[offset(24),offset(48)]
