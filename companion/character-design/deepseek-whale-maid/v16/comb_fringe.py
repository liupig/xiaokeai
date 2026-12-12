"""Recomb the five frontal sections and feather the ends of the V15 cheek locks."""
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

folder = Path(__file__).resolve().parent
t = np.linspace(0, 1, 58)
rng = np.random.default_rng(61423)


def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def spline(points, u):
    p = np.asarray(points, dtype=float)
    f = np.clip(u, 0, 1)*(len(p)-1)
    i = np.minimum(f.astype(int), len(p)-2)
    a = (f-i)[..., None]
    left, start, end, right = p[np.maximum(i-1, 0)], p[i], p[i+1], p[np.minimum(i+2, len(p)-1)]
    return .5*(2*start + a*((end-left) + a*((2*left-5*start+4*end-right) + a*(-left+3*start-3*end+right))))


def ranked(values):
    order = np.argsort(values)
    ranks = np.empty(len(order))
    ranks[order] = (np.arange(len(order))+.5)/len(order)
    return ranks[:, None]


def edit_curves(name, operation):
    obj = bpy.data.objects[name]
    groom = obj.data
    q = np.empty((len(groom.curves), len(t), 3), 'f')
    groom.position_data.foreach_get('vector', q.ravel())
    matrix = np.array(obj.matrix_world)
    world = q @ matrix[:3, :3].T + matrix[:3, 3]
    operation(world)
    local = (world-matrix[:3, 3]) @ np.linalg.inv(matrix[:3, :3]).T
    groom.position_data.foreach_set('vector', local.astype('f').ravel())
    groom.update_tag()


# Ordered from the outer brows to the center forelock. Millimetres in the
# posed head. The last three stations define the sweep, taper and part opening.
sections = [
    [(-7,1801,2),(-20,1783,7),(-30,1758,12),(-35,1734,14),(-38,1711,13),(-41,1691,11),(-46,1676,7),(-53,1666,1)],
    [(12,1798,2),(22,1780,7),(28,1755,12),(33,1733,14),(37,1710,13),(40,1691,11),(45,1677,7),(50,1666,1)],
    [(-3,1802,1),(-10,1783,6),(-16,1758,11),(-20,1733,12),(-22,1709,12),(-21,1690,10),(-18,1677,7),(-12,1668,1)],
    [(1,1802,1),(6,1784,6),(12,1762,10),(15,1737,12),(15,1715,11),(11,1695,8),(5,1679,6),(-2,1667,1)],
    [(-4,1799,1),(-8,1780,5),(-10,1756,10),(-9,1732,13),(-7,1709,14),(-5,1689,12),(-3,1673,7),(-3,1661,1)],
]

# Interpolate the frontmost surface of the actual face and forehead extension.
# This keeps thin fringe ends visible through their full taper, including in profile.
body = bpy.data.objects['小可爱 · 原始身体及表情'].evaluated_get(bpy.context.evaluated_depsgraph_get())
filler = bpy.data.objects['刘海下 · 额顶延续面']
def skin_tree(obj, polys):
    return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices], [p.vertices[:] for p in polys])
surfaces = [skin_tree(body, [p for p in body.data.polygons if p.material_index in (0,103)]),
            skin_tree(filler, filler.data.polygons)]
xs = np.arange(-82, 83, 1)*.001
zs = np.arange(1643, 1794, 1)*.001
skin = np.full((len(zs),len(xs)), .04)
for j,z in enumerate(zs):
    for i,x in enumerate(xs):
        for tree in surfaces:
            hit = tree.ray_cast((x,-.21,z), (0,1,0))[0]
            if hit is not None:
                skin[j,i] = min(skin[j,i], hit.y)


def front(x, z):
    u = np.clip((x-xs[0])*1000, 0, len(xs)-1.001)
    v = np.clip((z-zs[0])*1000, 0, len(zs)-1.001)
    i,j = u.astype(int),v.astype(int)
    a,b = u-i,v-j
    return (1-b)*((1-a)*skin[j,i]+a*skin[j,i+1])+b*((1-a)*skin[j+1,i]+a*skin[j+1,i+1])


def inset_core(index, strands):
    """Rebuild the V12 lock's occluding surface inside the new fiber envelope."""
    obj = bpy.data.objects[f'发根内衬 · 分缝刘海 {index+4:02d}']
    verts = []
    rows = np.arange(12,45,2)
    circumference = 16
    phase = np.arange(circumference)*2*np.pi/circumference
    for j,row in enumerate(rows):
        x,y,z = strands[:,row].T
        xmid = np.median(x)
        width = .64*(np.quantile(x,.93)-np.quantile(x,.07))*.5
        inset = np.sin(np.pi*j/(len(rows)-1))**.55
        for theta in phase:
            at = xmid + np.cos(theta)*width*inset
            neighbors = np.argsort(np.abs(x-at))[:90]
            depth = np.quantile(y[neighbors],.88)+.0019+.00055*inset*np.sin(theta)
            verts.append((at,depth,np.median(z[neighbors])))
    m = np.array(obj.matrix_world)
    local = (verts-m[:3,3]) @ np.linalg.inv(m[:3,:3]).T
    faces = [(j*circumference+i,j*circumference+(i+1)%circumference,
              (j+1)*circumference+(i+1)%circumference,(j+1)*circumference+i)
             for j in range(len(rows)-1) for i in range(circumference)]
    mat = obj.data.materials[0]
    mesh = bpy.data.meshes.new(obj.name)
    mesh.from_pydata(local.tolist(),[],faces)
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    mesh.update()
    obj.data = mesh


def fringe(curves):
    assert len(curves) == 690*len(sections)
    for k, stations in enumerate(sections):
        q = curves[k*690:(k+1)*690]
        # Sorting within the existing section keeps the fibers beside their root neighbors.
        across = ranked(q[:,29,0])*2-1
        layer = ranked(q[:,28,1])-.5
        end = ease((t-.53)/.47)
        # Different lengths across a lock, with only a few loose fibers past the hem.
        trim = (.012+.057*(across*.5+.5)+.016*np.cos(4*across+.8*k)
                +.090*rng.beta(1.3,2.4,(len(q),1))-.013)
        ribbon = spline(stations, t - end*trim)*.001
        x,z,width = ribbon.transpose(2,0,1)
        x = x + across*width
        x += .0013*np.sin(3*across+.7*k+3*t)*end
        z += end*(.0018*np.sin(3*across+.8*k) + .002*layer)
        # A few fine strands continue the inner edge over the two wider brow windows.
        if k in (0,1):
            side = -1 if k==0 else 1
            inner = ease((.30-side*across)/1.30)
            x -= side*inner*end*(.004 if k==0 else .005)
            z += inner*end*.004
            # Shorter hairs on the inside of a part sweep over the brow at a
            # shallower angle. Let some of them cross the skin opening before
            # they rejoin the longer curtain at its outside edge.
            inner_edge = -side*across
            slip = np.exp(-((inner_edge-.77)/.19)**2)*(.32+.68*ease((.45-layer)/.70))
            swing = ease((t-.53)/.30)*(1-.28*ease((t-.88)/.12))
            x -= side*slip*swing*(.009 if k==0 else .017)
            z += slip*end*(.008 if k==0 else .010)
        if k==3:
            wisp = np.exp(-((across-.73)/.22)**2)*ease((.46-layer)/.61)
            x += .017*wisp*ease((t-.50)/.44)
            z -= .004*wisp*end
        if k==4:
            # One arcing central forelock, with a light off-center tip.
            x += .0032*np.sin(t*np.pi)-.0065*ease((t-.68)/.32)
        # The unsupported part of each lock bows away from the skull and folds
        # back very gently at the hem. A separate layer of real skin fills the gap below it.
        depth = np.interp(z,[1.645,1.66,1.675,1.690,1.705,1.72,1.733,1.745,1.76,1.775,1.79,1.806],
                           [-.032,-.035,-.040,-.042,-.047,-.052,-.052,-.048,-.043,-.035,-.022,-.007])
        convexity = x*x*(5.2+1.4*ease((z-1.69)/.045))
        lift = (.003+.0009*k)+.0020*(1-across**2)+.0017*layer
        y = depth+convexity-lift
        y = np.minimum(y,front(x,z)-.0035-.0013*(1-across**2)-.0006*layer)
        shaped = np.stack((x,y,z),axis=-1)
        blend = ease((t-.25)/.29)[None,:,None]
        q[:] += (shaped-q)*blend
        inset_core(k,q)


def soften(q):
    side = np.sign(np.median(q[:,-3,0]))
    across = ranked(q[:,42,0]*side)
    depth = ranked(q[:,43,1])-.5
    # Comb the tip around the jaw, allowing outside hairs to fall a little
    # farther down. The inside edge still frames the smile in the frontal view.
    fall = ease((t-.58)/.42)
    q[:,:,0] += side * fall * (.0013+.0044*across+.001*depth)
    q[:,:,2] -= fall * (.001+.0067*across+.0018*depth+.0007*np.sin(4*across))
    q[:,:,1] += fall * (.0025*across+.001*depth)


def cheeks(q):
    for half in np.split(q,2):
        soften(half)


def wisps(q):
    for i in [1785+345,4135+345]:
        soften(q[i:i+220])


if __name__ == '__main__':
    edit_curves('刘海 · 五组碎发',fringe)
    edit_curves('鬓角 · 02 耳前鸢蓝',cheeks)
    edit_curves('鬓角 · 耳前垂丝',cheeks)
    edit_curves('鬓边与外卷 · 风中回梢',wisps)
    bpy.context.scene['眉眼版本']='V16 · 自然斜分刘海'
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'深蓝鲸女仆·自然刘海.blend'),compress=True)
