"""Derive a colourway from the released face, keeping the donor rig in its native proportions."""
from pathlib import Path
import bpy,sys,numpy as np
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root))
from original import restore,study,body,scene,rig,show
src=restore()
for i in range(13):
    scene['发布原脸'+str(i)]=src.material_slots[i].material
    scene['原脸微调'+str(i)]=src.material_slots[i].material

def grade_slot(i,name,saturation,tint):
    m=src.material_slots[i].material.copy();m.name=name
    n=m.node_tree.nodes;link=m.node_tree.links.new
    source=n['mmd_base_tex'].outputs['Color']
    targets=[e.to_socket for e in source.links]
    hsv=n.new('ShaderNodeHueSaturation');hsv.label='保留原纹理 · 彩度'
    hsv.inputs['Saturation'].default_value=saturation;link(source,hsv.inputs['Color'])
    mult=n.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1
    mult.inputs[2].default_value=(*tint,1);link(hsv.outputs['Color'],mult.inputs[1])
    for socket in targets:link(mult.outputs[0],socket)
    scene['原脸微调'+str(i)]=m
    return m

# The original face is lit twice in this studio by its toon response and
# specular skin finish. Preserve both original nodes and pull only the plate
# exposure into the range of the neck. Alpha masks and UVs remain native.
grade_slot(0,'原脸 · 自然肤光',.87,(.791,.727,.684))
grade_slot(3,'原眉 · 柔栗',.66,(.86,.91,.96))
grade_slot(4,'原眼线 · 栗紫',.74,(.85,.93,.99))
grade_slot(8,'原唇线 · 豆沙',.85,(.92,.91,.92))
grade_slot(1,'原面颊 · 薄红',.81,(.89,.88,.91))

def srgb(l):
    return np.where(l<=.0031308,12.92*l,1.055*np.maximum(0,l)**(1/2.4)-.055)
def linear(s):
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)

# The PMX iris and its backing share a chart. Regrade the elliptical iris
# only, keeping the white and tear-duct swatches outside the painted disk.
orig=src.material_slots[10].material.node_tree.nodes['mmd_base_tex'].image
w,h=orig.size;pixels=np.empty((h,w,4),'f');orig.pixels.foreach_get(pixels.ravel())
rgb=srgb(pixels[:,:,:3]);u,v=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
r=np.hypot((u-.5)/.422,(v-.5)/.46)
coverage=np.clip((1.09-r)/.095,0,1)
luma=rgb@np.array([.26,.59,.15])
stops=[0,.10,.21,.32,.43,.55,.70,.86,1.]
tones=np.array([[19,16,27],[28,25,41],[43,41,68],[56,60,99],[74,86,139],[99,124,175],[135,166,199],[186,202,218],[227,229,230]])/255
blue=np.stack([np.interp(luma,stops,tones[:,j]) for j in range(3)],-1)
warm=.32*np.exp(-((r-.37)/.14)**2)
blue=blue*(1-warm[:,:,None])+rgb*warm[:,:,None]
rgb=rgb*(1-coverage[:,:,None])+blue*coverage[:,:,None]
pixels[:,:,:3]=linear(rgb)
im=bpy.data.images.new('小可爱原虹膜 · 灰蓝琥珀内圈',w,h,alpha=True)
im.pixels.foreach_set(pixels.ravel());im.pack()
for i in (10,11):
    m=src.material_slots[i].material.copy();m.name='原虹膜 · 灰蓝 '+str(i)
    m.node_tree.nodes['mmd_base_tex'].image=im;scene['原脸微调'+str(i)]=m

from soften import soften_skin
soften_skin(scene)
from portrait import choose_face
choose_face(False);show('base')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·小可爱原脸微调.blend'),compress=True)
show('dressed')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·原脸着装.blend'),compress=True,copy=True)
