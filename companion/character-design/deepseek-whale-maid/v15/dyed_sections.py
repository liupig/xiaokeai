"""Author the two local indigo dyes in the source groom and its PMX card atlases."""
import bpy
import numpy as np
from pathlib import Path

def split_dyes(group,obj,root):
    data=obj.data
    n=len(data.curves)
    positions=np.empty((n,58,3),'f');radii=np.empty((n,58),'f')
    data.position_data.foreach_get('vector',positions.ravel())
    data.attributes['radius'].data.foreach_get('value',radii.ravel())
    base=data.materials[0]
    atlas=bpy.data.images.load(str(root.parent/'v14/runtime/textures/indigo-fibers.png'),check_existing=False)
    w,h=atlas.size
    colors=np.empty((h,w,4),'f');atlas.pixels.foreach_get(colors.ravel())
    linear=np.where(colors[:,:,:3]<=.04045,colors[:,:,:3]/12.92,((colors[:,:,:3]+.055)/1.055)**2.4)
    t=np.clip((np.linspace(1,0,h)-.12)/.65,0,1)
    strength=(.18+.82*t*t*(3-2*t))[:,None,None]
    def dye(name,tag,gain):
        mat=base.copy();mat.name=name
        mat['strand_tint']=list(gain);mat['strand_dye']=tag
        tree=mat.node_tree
        hair=next(n for n in tree.nodes if n.type=='BSDF_HAIR_PRINCIPLED')
        original=hair.inputs['Color'].links[0].from_socket
        ramp=tree.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='EASE'
        ramp.color_ramp.elements[0].position=.12;ramp.color_ramp.elements[0].color=(.18,.18,.18,1)
        ramp.color_ramp.elements[1].position=.77
        tree.links.new(next(n for n in tree.nodes if n.type=='HAIR_INFO').outputs['Intercept'],ramp.inputs[0])
        mult=tree.nodes.new('ShaderNodeVectorMath');mult.operation='MULTIPLY'
        tree.links.new(original,mult.inputs[0]);mult.inputs[1].default_value=gain
        mix=tree.nodes.new('ShaderNodeMixRGB')
        tree.links.new(ramp.outputs[0],mix.inputs[0]);tree.links.new(original,mix.inputs[1]);tree.links.new(mult.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],hair.inputs['Color'])
        rgb=linear*(1+strength*(np.array(gain)-1))
        rgba=colors.copy();rgba[:,:,:3]=np.clip(np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055),0,1)
        bitmap=bpy.data.images.new(name+' · 发片',w,h,alpha=True)
        bitmap.pixels.foreach_set(rgba.ravel());bitmap.update();bitmap.pack()
        mat['strand_card_image']=bitmap
        return mat
    ident=np.arange(n)%1980
    for name,pick,mat,cards in [
        ('鬓角 · 01 颈侧湖蓝',ident<540,dye('湖蓝 · 颈侧丝光','neck',(1.37,2.52,3.55)),68),
        ('鬓角 · 02 耳前鸢蓝',ident>=930,dye('鸢蓝 · 短层丝光','cheek',(1.40,1.50,1.72)),84),
        (obj.name,(ident>=540)&(ident<930),base,42)]:
        geo=bpy.data.hair_curves.new(name)
        geo.add_curves([58]*int(pick.sum()))
        geo.position_data.foreach_set('vector',positions[pick].ravel())
        geo.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radii[pick].ravel())
        geo.materials.append(mat)
        dest=obj if mat==base else obj.copy()
        dest.name=name;dest.data=geo;dest['pmx_card_count']=cards
        if dest!=obj:group.objects.link(dest)
    bpy.data.images.remove(atlas)
