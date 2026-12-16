"""Cut the shoulder fans and the bias hems in the fitted view of plate 200."""
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

from fitting import DressedPose
from model import UNIT, pmx
from restore_body import faces_by_material
from wardrobe_patterns import normalize
from tailor_volume import smooth


def fit(runtime):
    path = next(runtime.glob('*.pmx'))
    m = pmx.load(str(path))
    groups = faces_by_material(m)
    index = [np.unique(f) for f in groups]
    names = {mat.name: j for j, mat in enumerate(m.materials)}
    rig = DressedPose(type('Figure', (), {'model': m})())
    rig.pose = json.loads((runtime / 'preview-pose.json').read_text('utf8'))
    bones = np.array([rig.skin(i)[:3] for i in range(len(m.bones))])
    xyz = np.array([v.co for v in m.vertices])
    oldnorm = np.array([v.normal for v in m.vertices])
    touched = set()
    old = {}
    new = {}
    mirror = np.array([-1, 1, 1])
    scale = np.array([1., -1., 1.]) * .852 / UNIT
    origin = np.array([267., 765., 0.])

    def matrices(ids):
        matrices = []
        for i in ids:
            w = m.vertices[i].weight
            values = [1.] if w.type == 0 else ([w.weights[0], 1-w.weights[0]] if len(w.bones) == 2 else w.weights)
            matrices.append(np.einsum('w,wij->ij', values, bones[w.bones]))
        return np.array(matrices)

    def sheet(slot):
        if slot not in old:
            ids = index[slot]
            mat = matrices(ids)
            old[slot] = (np.einsum('nij,nj->ni', mat[:, :, :3], xyz[ids]) + mat[:, :, 3])*scale + origin
        return old[slot]

    def store(slot, q):
        sheet(slot)
        new[slot] = q.reshape(-1, 3)
        touched.add(slot)

    def chart(slot, cols):
        p = sheet(slot).reshape(-1, cols, 3)
        t, u = np.meshgrid(np.linspace(0, 1, len(p)), np.linspace(0, 1, cols), indexing='ij')
        return p.copy(), t, u

    def reverse(q):
        return (q-origin)*mirror + origin

    def rail(t, points, times=None):
        if times is None:
            times = np.linspace(0, 1, len(points))
        return PchipInterpolator(times, points, axis=0)(t)

    def follow(slot, support):
        p = sheet(slot)
        d, near = cKDTree(sheet(support)).query(p, k=4)
        w = (d*d+.11)**-2
        w /= w.sum(1, keepdims=True)
        delta = new[support]-old[support]
        store(slot, p + np.einsum('nk,nkj->nj', w, delta[near]))
        for vi,vj in zip(index[slot],index[support][near[:,0]]):
            m.vertices[vi].weight=m.vertices[vj].weight

    def tube(slot, curves, sources, radii):
        target = []
        anchors=[]
        for line, source, sectors, radius in zip(curves,sources,[8 if len(curves)==1 else 7]*len(curves),radii):
            tangent = normalize(np.gradient(line, axis=0))
            e = normalize(np.cross(tangent, [.1, .74, .66]))
            f = normalize(np.cross(tangent, e))
            a = np.linspace(0, 2*np.pi, sectors)
            target.append((line[:, None] + radius*(e[:, None]*np.cos(a)[None,:,None] +
                                                  f[:, None]*np.sin(a)[None,:,None])).reshape(-1,3))
            anchors.extend(np.repeat(source,sectors))
        q=np.concatenate(target)
        assert len(q)==len(index[slot]), (slot,len(q),len(index[slot]))
        store(slot,q)
        for vi,vj in zip(index[slot],anchors):m.vertices[vi].weight=m.vertices[vj].weight

    # The full-length drawing shows four oblique leaves pinched at the strap.
    # Only the outer selvedge of a leaf crosses the previous one at the arm.
    start = [237,202,-19]
    tips = [[163,292,5],[169,301,9],[180,307,13],[196,310,17]]
    crests = [[192,222,8],[185,248,9],[180,267,11],[178,286,15]]
    for side in ('右','左'):
        for lvl, ch in enumerate('一二三四'):
            pieces = []
            for back in (False,True):
                label = side + ('后' if back else '前') + '肩纱' + ch
                slot = next(j for n,j in names.items() if n.startswith(label+'·') and n.endswith(('薄绡','面料')))
                _, s, u = chart(slot,21)
                level = lvl/3
                if not back:
                    top = [start,[225,207+6*lvl,-21+1.5*lvl],[209-3*lvl,214+15*lvl,-13+lvl],crests[lvl]]
                    bot = [[223-3*lvl,225+21*lvl,-24+lvl],
                           [211-4*lvl,249+16*lvl,-24+lvl],
                           [189-3*lvl,272+10*lvl,-17+lvl],tips[lvl]]
                else:
                    top = [crests[lvl],[198-2*lvl,220+17*lvl,25],
                           [213,213+12*lvl,34],[232,207+8*lvl,29]]
                    bot = [tips[lvl],[180+3*lvl,285+4*lvl,28],
                           [199+2*lvl,262+8*lvl,33],[223-4*lvl,234+20*lvl,27]]
                a, b = rail(s[:,0],top)[:,None], rail(s[:,0],bot)[:,None]
                q = a*(1-u[:,:,None]) + b*u[:,:,None]
                # Crown the rolled grain across the arm; let the free silk flare,
                # curl back in depth and then meet the back at a shared seam.
                crown=np.sin(np.pi*s)
                bias=np.sin(np.pi*u)
                q[:,:,0] -= (3.4+2*level)*bias*(.5+.5*crown)
                q[:,:,1] += (6 if back else 4.1)*np.sin(1.25*np.pi*u)*crown
                q[:,:,2] += (1 if back else -1)*(6.8*bias*crown +
                              3.7*np.sin(2*np.pi*(u-.24*s))*np.sin(np.pi*s)*bias)
                if side=='左': q=reverse(q)
                store(slot,q)
                support=index[slot].reshape(q.shape[:2])
                tube(names[label+'·金线'],[q[:,-1]],[support[:,-1]],[.34 if lvl<2 else .25])
                if not back:
                    tube(names[label+'·卷边'],[q[-1],np.vstack((q[::-1,0],q[0,1:]))],
                         [support[-1],np.r_[support[::-1,0],support[0,1:]]],[.22,.20])
                pieces.append((slot,q))
            first,second=pieces
            np.testing.assert_allclose(first[1][-1],second[1][0],atol=1e-5)

    for k in range(2):
        slot=118+k
        q,t,u=chart(slot,55)
        center=q.mean(1,keepdims=True)
        radial=normalize((q-center)*[1,.32,1])
        period=2*np.pi*(u-.5)
        fold=(2.8*np.cos(4*period-1.5*t) + 1.4*np.cos(7*period+.8*t))
        q+=radial*(np.sin(np.pi*t**.82)*fold)[:,:,None]
        # Add a turned lip with a small divergent reflection; keep the outer
        # edge oval and its two chart edges welded all round the arm.
        curl=smooth((t-.76)/.24)
        q+=radial*((1.3+.6*np.cos(3*period))*curl)[:,:,None]
        q[:,:,1]-=curl*(1.4+1.3*np.sin(2*period))
        q[:,0]=q[:,-1]=(q[:,0]+q[:,-1])*.5
        store(slot,q)
        cuffs=index[slot].reshape(-1,55)
        for vi,vj in zip(cuffs[:,-1],cuffs[:,0]):
            m.vertices[vi].weight=m.vertices[vj].weight
        face=107+2*k
        rows=[47,46,45,43,40,37,33,29]
        ring=q[rows]
        p=ring + normalize(ring.mean(1,keepdims=True)-ring)*np.linspace(.4,2.8,8)[:,None,None]
        store(face,p)
        for vi,vj in zip(index[face],index[slot].reshape(-1,55)[rows].ravel()):
            m.vertices[vi].weight=m.vertices[vj].weight
        # The original facing and rolled trim already share arm weights.
        for hem in ([25,69,182] if k==0 else [37,70,188]): follow(hem,slot)
        # The back and front wrist falls turn away at different depths. Their
        # pointed ends must taper in all three dimensions in a profile view.
        for piece,trim,cols in ((99+6*k,35+12*k,19),(108+2*k,34+12*k,19),
                                (154+2*k,56+2*k,35),(155+2*k,57+2*k,35)):
            fall,ft,fu=chart(piece,cols)
            span=fall-fall.mean(1,keepdims=True)
            fade=np.sin(np.pi*ft)**.8
            fall[:,:,0]+=(-1 if k==0 else 1)*fade*(2.6*np.sin(2*np.pi*(fu+.4*ft))+1.7)
            fall[:,:,2]+=fade*(5.5*np.sin(np.pi*(2*fu+1.3*ft))+4*np.sin(2*np.pi*ft))
            end=smooth((ft-.81)/.19)
            fall[:,:,2]-=span[:,:,2]*end*.985
            store(piece,fall)
            follow(trim,piece)

    # Two joined, bias-cut silk lengths form the waist stoles. The wide veil
    # turns into profile and rolls back toward the dress at the knee.
    for k,row in [(0,41),(1,44)]:
        main,tip=158+2*k,159+2*k
        q,t,u=chart(main,35)
        sign=1 if k==0 else -1
        hanging=smooth((t-.39)/.27)
        bell=np.sin(np.pi*t)**.85
        q[:,:,0]+=(q[:,:,0]-q.mean(1,keepdims=True)[:,:,0])*(.32*np.sin(np.pi*t)**2)
        q[:,:,0]-=sign*6.2*bell*hanging
        q[:,:,2]+=hanging*(42+6*np.sin(t*5.2)+bell*(8*np.sin(2*np.pi*u+.9*t)))
        q[:,:,1]+=bell*hanging*4.3*np.sin(np.pi*(u+.7*t))
        store(main,q)
        v,tt,uu=chart(tip,35)
        original=sheet(main).reshape(-1,35,3)[row]
        anchor=q[row]
        if np.linalg.norm(original[::-1]-v[0])<np.linalg.norm(original-v[0]):
            anchor=anchor[::-1]
        shift=anchor-v[0]
        v+=shift[None]*(1-smooth(tt/.78))[:,:,None]
        v[:,:,2]+=smooth(tt/.54)*(9*np.sin(3.3*tt)+8*np.sin(np.pi*uu)*np.sin(np.pi*tt))
        v[:,:,0]+=(v[:,:,0]-v.mean(1,keepdims=True)[:,:,0])*.20*np.sin(np.pi*tt)
        v[:,:,2]-=(v[:,:,2]-v.mean(1,keepdims=True)[:,:,2])*smooth((tt-.83)/.17)
        v[0]=anchor
        store(tip,v)
        follow(60+2*k,main); follow(61+2*k,tip)

    # Full-circumference side gores. The forward slit remains high while the
    # outer hem kicks out, turns up, then laps the rear embroidered panel.
    hemx=[200,180,151,122,117,124,146,177,205,231,247]
    hemy=[654,651,650,657,663,674,676,669,660,659,664]
    hemz=[-39,-43,-36,-20,5,23,48,70,88,96,95]
    for k in range(2):
        slot=89+k
        q,t,u=chart(slot,41)
        if k:q=reverse(q)
        hem=rail(u[-1],np.stack((hemx,hemy,hemz),axis=1))
        # Preserve the fitted high thigh. Ease the extra width in below the knee.
        blend=smooth((t-.43)/.57)
        q+=(hem-q[-1])[None]*blend[:,:,None]
        wave=2*np.pi*(3.1*u+.16*np.sin(2.9*t)+.15*t)
        flutes=np.cos(wave)+.32*np.cos(2*wave+.8)
        strength=smooth((t-.12)/.78)*np.sin(np.pi*u)**.7
        q[:,:,0]-=3.6*strength*flutes
        q[:,:,2]+=(5.2*np.sin(wave)-3*np.cos(1.6*wave+.3))*strength
        q[:,:,1]+=2.8*np.sin(wave-.6)*smooth((t-.6)/.4)
        if k:q=reverse(q)
        store(slot,q)
        ret=77+k
        _, tr, ur=chart(ret,41)
        # Form a broad bias facing. Its rolled apex drops slightly below the
        # visible fabric, then rises and turns inward to reveal the dark reverse.
        edge=q[-1:]
        inside=normalize(q[-4:-3]-edge)
        radial=normalize((edge-[267,edge[0,:,1].mean(),28])*[1,0,1])
        span=4+9*np.sin(np.pi*ur)
        lining=edge + inside*(span*tr*tr)[:,:,None] - radial*(2*tr+2*np.sin(np.pi*tr))[:,:,None]
        lining[:,:,1]+=3.3*np.sin(np.pi*tr)
        store(ret,lining)
        support=index[slot].reshape(-1,41)
        for row, ids in enumerate(index[ret].reshape(-1,41)):
            for vi,vj in zip(ids,support[-1-min(2,row//3)]):m.vertices[vi].weight=m.vertices[vj].weight

    # Keep the layer behind each leg clear of the red overdress and give its
    # own lower edge a gentle catenary instead of a second competing flat skirt.
    q,t,u=chart(84,87)
    radial=normalize((q-[267,600,25])*[1,0,1])
    a=2*np.pi*u
    gain=smooth((t-.38)/.62)
    q+=radial*((4.4*np.sin(8*a+.85*t)+1.8*np.cos(13*a-1.3*t))*gain)[:,:,None]
    q[:,:,1]+=gain*(-14+6*np.sin(5*a+.2)+2*np.cos(8*a-.4))
    store(84,q)

    # Separate cut lengths for the overtrain, wine undertrain and two lighter
    # returns. The anisotropic silk flattens and fans out at the floor.
    times=[0,.26,.51,.66,.78,.88,.955,1]
    outside=[[233,306,6],[209,427,20],[189,551,31],[167,636,36],
             [145,688,49],[101,720,58],[48,722,67],[9,744,82]]
    inside=[[250,310,22],[233,432,39],[220,556,55],[207,647,64],
            [185,716,88],[156,753,98],[108,761,114],[60,763,136]]
    for slot,cols,k,layer in [(111,28,0,0),(112,28,1,0),(85,41,0,1),(86,41,1,1),
                              (92,41,0,2),(94,41,1,2),(163,30,0,3),(162,30,1,3)]:
        q,t,u=chart(slot,cols)
        if k:q=reverse(q)
        a=rail(t[:,0],outside,times)[:,None]
        b=rail(t[:,0],inside,times)[:,None]
        cut=a*(1-u[:,:,None])+b*u[:,:,None]
        free=smooth((t-.44)/.53)
        floor=smooth((t-.72)/.24)
        phase=2*np.pi*(1.30*u+.13*np.sin(5*t)+.12*layer+.08*k)
        gain=np.sin(np.pi*u)
        cut[:,:,0]+=(6*np.sin(phase+2*t)*gain + [0,13,27,38][layer])*free
        cut[:,:,1]+=free*(4.5*np.cos(phase-3*t)*gain + [0,1.4,-1.8,-4][layer])
        cut[:,:,2]+=(6.5*np.sin(phase-2*t)*gain+[0,3.8,-5.5,7][layer])*smooth(t/.46)
        cut[:,:,1]-=floor*(7.7+2.5*layer)*gain*(.35+.65*np.cos(phase-.9))**2
        # Pin the physical silhouette tip and spread a curved inner edge across
        # the back of the train. The last row retains width instead of collapsing.
        cut[:,:,0]-=floor*9*np.sin(2*np.pi*u)
        cut[:,:,1]=np.minimum(cut[:,:,1],762-layer*.5)
        w=smooth((t-.12)/.31)[:,:,None]
        q=(1-w)*q+w*cut
        if k:q=reverse(q)
        store(slot,q)

    for j in touched:
        ids=index[j]
        mat=matrices(ids)
        p=(new[j]-origin)/scale
        xyz[ids]=np.linalg.solve(mat[:,:,:3],(p-mat[:,:,3])[:,:,None])[:,:,0]
    for j in touched:
        ids=index[j]; f=groups[j]; tri=xyz[f]
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        total=np.zeros((len(ids),3))
        for col in np.searchsorted(ids,f).T:np.add.at(total,col,n)
        n=normalize(total)
        if np.sum(n*oldnorm[ids])<0:n=-n
        for vi,co,no in zip(ids,xyz[ids],n):
            m.vertices[vi].co=co.tolist()
            if np.linalg.norm(no)>.1:m.vertices[vi].normal=no.tolist()
    pmx.save(str(path),m)
    print('Refitted',len(touched),'cloth and binding surfaces.',flush=True)


if __name__=='__main__':
    import sys
    fit(Path(sys.argv[1]).resolve())
