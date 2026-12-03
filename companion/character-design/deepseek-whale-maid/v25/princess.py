"""Cut gathered flounces on the actual posed V24 garment seams."""
from pathlib import Path
import json
import bpy
import numpy as np

here = Path(__file__).resolve().parent
scene = bpy.context.scene
rig = bpy.data.objects['小可爱 · 原始骨架']
proxy = {b.name: c.subtarget for b in bpy.data.objects['衣装跟随骨架'].pose.bones
         for c in b.constraints if getattr(c, 'subtarget', '')}
fit = json.loads(scene['动态裙摆'])

def unit(v):
    return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))

def satin(name, color, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Sheen Weight'].default_value = .21
    return m

pearl = satin('珍珠白 · 抽纱绉绸', (.76,.65,.74), .59)
lilac = satin('月白 · 里层软纱', (.56,.47,.62), .67)
hem_pearl = pearl.copy()
hem_pearl.name = '裙摆 · 珍珠白抽纱'
hem_lilac = lilac.copy()
hem_lilac.name = '裙摆 · 雾紫衬纱'
fit['materials'] += [hem_pearl.name, hem_lilac.name]

def cut(name, width, cycles, amplitude, kind, transpose=False, second=True):
    old = bpy.data.objects[name]
    ev = old.evaluated_get(bpy.context.evaluated_depsgraph_get())
    p = np.array([ev.matrix_world @ v.co for v in ev.data.vertices]).reshape(-1,width,3)
    groups = [proxy.get(g.name,g.name) for g in old.vertex_groups]
    weights = np.zeros((len(old.data.vertices),len(groups)))
    for v in old.data.vertices:
        for g in v.groups:
            weights[v.index,g.group] = g.weight
    weights = weights.reshape(*p.shape[:2],-1)
    if transpose:
        p, weights = p.swapaxes(0,1), weights.swapaxes(0,1)
    closed = kind != 'shoulder'
    def smooth(line, spread):
        n = len(line)
        indices = np.arange(n)
        wave = np.exp(-.5*(np.arange(-spread,spread+1)/(spread*.44))**2)
        return sum(k*line[(indices+j)%(n-1) if closed else np.clip(indices+j,0,n-1)]
                   for j,k in zip(range(-spread,spread+1),wave))/sum(wave)
    steps = max(cycles*12,len(p))
    u = np.linspace(0,1,steps)
    def interp(line):
        return np.stack([np.interp(u,np.linspace(0,1,len(line)),col) for col in line.T],-1)
    root = interp(p[:,0])
    outer = interp(smooth(p[:,-1],max(3,len(p)//(cycles if kind=='hem' else cycles//2))))
    direction = outer-root
    tangent = unit(np.gradient(root,axis=0))
    if closed:
        tangent[[0,-1]] = unit(root[1]-root[-2])
    normal = unit(np.cross(tangent,direction))
    # Set the same outward normal on both mirrored openings.
    if kind=='hem':
        if np.mean(normal[:,2])<0: normal *= -1
    elif normal[steps//2,2]<0: normal *= -1
    matrices = np.array([rig.matrix_world @ rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() for n in groups])
    w = np.linspace(0,1,13)[None,:]
    for layer in range(2 if second else 1):
        angle = 2*np.pi*u[:,None]
        phase = cycles*angle + .48*np.sin(3*angle+.5)+.27*np.sin(7*angle)+.42*w+.35*np.sin(2*angle)*w+layer*1.55
        fold = np.cos(phase)+.20*np.cos(2*phase+.45)
        fullness = 1+.12*np.sin(5*angle-.6)
        span = (.98 if layer==0 else (.78 if kind=='hem' else .66))*w
        if kind=='shoulder':
            fullness = fullness*(.18+.82*np.sin(u[:,None]*np.pi)**.5)
        lift = amplitude*fullness*w**1.35*fold*(.78 if layer else 1.)
        P = root[:,None,:]+direction[:,None,:]*span[:,:,None]+normal[:,None,:]*lift[:,:,None]
        P += tangent[:,None,:]*(amplitude*.44*w**1.6*np.sin(phase))[:,:,None]
        # Rolled selvedge and a second staggered tier sharing the same stitch line.
        P += normal[:,None,:]*(amplitude*.20*np.exp(-((w-.91)/.10)**2))[:,:,None]
        if layer:
            P[:,:,2] -= (.026 if kind=='hem' else .005 if kind=='shoulder' else .009)*w
        W = interp(weights[:,0])[:,None,:]*(1-w[:,:,None])+interp(weights[:,-1])[:,None,:]*w[:,:,None]
        W /= W.sum(-1,keepdims=True)
        skin = np.einsum('twg,gij->twij',W,matrices)
        rest = np.linalg.solve(skin[:,:,:3,:3],(P-skin[:,:,:3,3])[...,None])[...,0]
        ids = np.arange(steps*13).reshape(steps,13)
        faces = np.stack([ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]],-1).reshape(-1,4)
        me = bpy.data.meshes.new(name+' 抽褶')
        me.from_pydata(rest.reshape(-1,3).tolist(),[],faces.tolist())
        me.update()
        obj = bpy.data.objects.new(name+(' · 里褶' if layer else ' · 面褶'),me)
        old.users_collection[0].objects.link(obj)
        mat = ((hem_pearl,hem_lilac) if kind=='hem' else (pearl,lilac))[layer]
        me.materials.append(mat)
        # Diffuse interreflection in the valleys and a narrow pearl selvedge.
        # Render the fine cloth relief on both native PMX and the PBR stage.
        valley=(.5-.5*np.cos(phase-.36))**1.8
        shade=.95-.19*valley*(.35+.65*w)-.11*(1-w)**3
        shade+=.035*np.sin(phase-.8)*w+.055*np.exp(-((w-.88)/.055)**2)
        shade-=.042*np.exp(-((w-.78)/.045)**2)
        shade+=.015*np.cos(phase*3+.7)*w
        color=np.array((.79,.68,.77) if not layer else (.61,.51,.66))
        rgb=color*shade[...,None]
        rgb[:,:,0]-=.023*valley;rgb[:,:,1]-=.025*valley
        rgba=np.concatenate([rgb,np.ones((steps,13,1))],axis=-1).astype('f')
        colors=me.color_attributes.new(name='面料明暗',type='FLOAT_COLOR',domain='POINT')
        colors.data.foreach_set('color',rgba.ravel())
        me.polygons.foreach_set('use_smooth',[True]*len(faces))
        obj['经向导出步幅'] = 1
        for i,n in enumerate(groups):
            g = obj.vertex_groups.new(name=n)
            for j,value in enumerate(W[:,:,i].ravel()):
                if value>1e-8: g.add([j],value,'REPLACE')
        obj.modifiers.new('衣装随动','ARMATURE').object=rig
    old.hide_render=True
    old.hide_set(True)

cut('03_褶衬裙',241,44,.015,'hem',True)
for side in (-1,1):
    cut(f'肩顶 · 扇褶 {side}',25,17,.007,'shoulder')
for side in 'LR':
    cut('露肩 · 密褶缘 '+side,231,21,.0042,'sleeve',True)
    cut('翻腕荷叶 '+side+'True',170,18,.0058,'cuff',True)
for ob in scene.objects:
    if ob.name.startswith(('肩荷叶细卷边','袖山 · 粉白细滚边')) or (ob.name.startswith('腕褶细边') and ob.name.endswith('True')):
        ob.hide_render=True
        ob.hide_set(True)
scene['动态裙摆'] = json.dumps(fit,ensure_ascii=False)
scene['卷发导链'] = True
scene['眉眼版本'] = 'V25 · 卷发碰撞与公主褶'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·公主褶.blend'),compress=True)
