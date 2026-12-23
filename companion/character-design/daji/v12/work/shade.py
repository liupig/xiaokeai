palette={'Liner':('ffffff',.78,0),'Mink':('854331',.624,0),'Crest':('ffffff',.42,.05),'Silver':('ffffff',.33,.045),'Hair':('ffffff',.352,.036),'Skin':('f7cdc3',.413,0),'Nail':('f6b8ae',.245,.055),'Face':('ffffff',.417,0),'Iris':('ffffff',.3,.02),'White':('fff3fb',.5,0),'Teeth':('fff7ee',.3,0),'Brow':('876366',.62,0),'Lash':('301317',.55,0),'Lip':('a14c48',.48,0),'Line':('b56a5e',.6,0),'Mouth':('803742',.62,0),'Scalp':('c5c9e8',.55,0),'Silk':('f7f5ff',.33,.08),'Gold':('ffe0a0',.221,.792),'Jade':('0bc5f1',.234,.24),'Azure':('607fc8',.306,.25),'Pearl':('fff5fc',.202,.21),'Satin':('fbfaff',.318,.138),'Indigo':('172e70',.288,.195),'Chiffon':('7bbbf9',.392,.083),'Thread':('ffe1a1',.3,.38),'Rose':('cd6b78',.49,0)}
palette['EarSkin']=palette['Skin']
def shade(k,mat,nt,bs,inp):
 col,r,metal=palette.get(k,('ffffff',.409,.065));rgb=[(c/255)**2.2 for c in bytes.fromhex(col)]
 inp['Base Color'].default_value=(*rgb,1);inp['Metallic'].default_value=metal;inp['Roughness'].default_value=r
 path=root/'runtime/textures'/(k+'.png')
 if path.exists():
  im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(path));im.location=(-560,200);nt.links.new(im.outputs['Color'],inp['Base Color'])
  if k=='Skin':
   mult=nt.nodes.new('ShaderNodeMixRGB');mult.location=(-290,320);mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1.
   mult.inputs[1].default_value=(*rgb,1)
   nt.links.new(im.outputs['Color'],mult.inputs[2]);nt.links.new(mult.outputs[0],inp['Base Color'])
 if k in ('Skin','EarSkin','Face','White','Iris','Crest','Jade','Pearl','Satin','Silver','Hair','Fur','Tip','Gold','Indigo'):
  if path.exists():nt.links.new(mult.outputs[0] if k=='Skin' else im.outputs['Color'],inp['Emission Color'])
  else:inp['Emission Color'].default_value=(*rgb,1)
  inp['Emission Strength'].default_value={'Face':.091,'Skin':.023,'EarSkin':.023,'Iris':.54,'Crest':.17,'Jade':.48,'White':.259,'Gold':.042}.get(k,.055)
 if k in ('Silver','Hair','Fur','Tip','Satin','Indigo','Chiffon'):
  inp['Sheen Weight'].default_value=.16;inp['Anisotropic'].default_value=.32
 if k in ('Pearl','Jade','Gold'):
  inp['Coat Weight'].default_value=.335
 if k in ('Crest','Iris','Liner','Mink','Lash','Teeth','Lip'):inp['Specular IOR Level'].default_value=.168
 if k in ('Skin','EarSkin','Face'):
  inp['Coat Weight'].default_value=.185;inp['Coat Roughness'].default_value=.292
 if k in ('Mouth','Lip'):
  # Soft bounce inside the mouth in the same range as the stage fill.
  inp['Emission Color'].default_value=(*rgb,1)
  inp['Emission Strength'].default_value=.094 if k=='Mouth' else .07
 if k=='Liner':
  inp['Specular IOR Level'].default_value=.025;nt.links.new(im.outputs['Color'],inp['Emission Color']);inp['Emission Strength'].default_value=.194
 if k=='Chiffon':inp['Alpha'].default_value=.48;inp['Roughness'].default_value=.481;inp['Specular IOR Level'].default_value=.246
 if k in ('Satin','Indigo','Chiffon','Skin','EarSkin','Face'):
  t=nt.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=398;t.inputs['Detail'].default_value=2;t.location=(-615,-154)
  d=nt.nodes.new('ShaderNodeBump');d.inputs['Strength'].default_value=.169;d.inputs['Distance'].default_value=.00011 if k in ('Face','Skin','EarSkin') else .00024;d.location=(-302,-173)
  nt.links.new(t.outputs[0],d.inputs['Height']);nt.links.new(d.outputs[0],inp['Normal'])
