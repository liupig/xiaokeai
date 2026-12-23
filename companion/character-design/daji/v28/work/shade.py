palette={'Liner':('ffffff',.78,0),'Mink':('854331',.624,0),'Crest':('ffffff',.42,.05),'Silver':('ffffff',.33,.045),'Hair':('ffffff',.352,.036),'Skin':('f7cdc3',.413,0),'Nail':('f6b8ae',.245,.055),'Face':('ffffff',.417,0),'Iris':('ffffff',.3,.02),'White':('fff3fb',.5,0),'Teeth':('fff7ee',.3,0),'Brow':('876366',.62,0),'Lash':('301317',.55,0),'Lip':('a14c48',.48,0),'Line':('b56a5e',.6,0),'Mouth':('803742',.62,0),'Scalp':('c5c9e8',.55,0),'Silk':('f7f5ff',.33,.08),'Gold':('ffe0a0',.221,.792),'Jade':('0bc5f1',.234,.24),'Azure':('607fc8',.306,.25),'Pearl':('fff5fc',.202,.21),'Satin':('fbfaff',.318,.138),'Indigo':('172e70',.288,.195),'Chiffon':('7bbbf9',.392,.083),'Thread':('ffe1a1',.3,.38),'Rose':('cd6b78',.49,0)}
palette['EarSkin']=('ffffff',.477,0)
palette['Skin']=('ffffff',.56,0)
palette['Face']=('ffffff',.533,0)
palette.update({'Topaz':('ffffff',.144,.29),'Satin':('ffffff',.28,.129),'Indigo':('ffffff',.321,.172),'Chiffon':('ffffff',.416,.064),'Pearl':('ffffff',.206,.225),'Gold':('ffffff',.223,.739),'Thread':('ffdaa0',.317,.511)})
palette.update({'Porcelain':('ffffff',.342,.097),'Plisse':('ffffff',.341,.082),'Lapis':('ffffff',.325,.148),'Pelagic':('ffffff',.392,.11)})
palette['MoonSilk']=('ffffff',.351,.031)
for mat in ('FrostMantle','IrisDown','OpalFleece'):palette[mat]=('ffffff',.541,.015)
def shade(k,mat,nt,bs,inp):
 col,r,metal=palette.get(k,('ffffff',.409,.065));rgb=[(c/255)**2.2 for c in bytes.fromhex(col)]
 inp['Base Color'].default_value=(*rgb,1);inp['Metallic'].default_value=metal;inp['Roughness'].default_value=r
 path=root/'runtime/textures'/(k+'.png')
 if path.exists():
  im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(path));im.location=(-560,200);nt.links.new(im.outputs['Color'],inp['Base Color'])
 if k in ('FrostMantle','IrisDown','OpalFleece','MoonSilk','Skin','EarSkin','Face','White','Iris','Crest','Jade','Topaz','Pearl','Porcelain','Plisse','Lapis','Pelagic','Satin','Silver','Hair','Fur','Tip','Gold','Indigo'):
  if path.exists():nt.links.new(im.outputs['Color'],inp['Emission Color'])
  else:inp['Emission Color'].default_value=(*rgb,1)
  inp['Emission Strength'].default_value={'Face':.235,'Skin':.023,'EarSkin':.128,'Iris':.54,'Crest':.27,'Topaz':.191,'Jade':.48,'White':.259,'Gold':.042}.get(k,.055)
 if k in ('FrostMantle','IrisDown','OpalFleece','MoonSilk','Silver','Hair','Fur','Tip','Satin','Indigo','Chiffon','Porcelain','Plisse','Lapis','Pelagic'):
  inp['Sheen Weight'].default_value=.16;inp['Anisotropic'].default_value=.32
 if k in ('Porcelain','Plisse','Lapis','Pelagic'):
  inp['Sheen Weight'].default_value=.065 if k in ('Pelagic','Lapis') else .216
  inp['Specular IOR Level'].default_value=.271 if k=='Pelagic' else .41
  inp['Anisotropic'].default_value=.414
 if k in ('FrostMantle','IrisDown','OpalFleece'):
  inp['Specular IOR Level'].default_value=.253;inp['Sheen Weight'].default_value=.104;inp['Anisotropic'].default_value=.418;inp['Emission Strength'].default_value=.048 if k!='OpalFleece' else .091
 if k=='MoonSilk':
  inp['Roughness'].default_value=.356;inp['Anisotropic'].default_value=.48;inp['Specular IOR Level'].default_value=.36;inp['Sheen Weight'].default_value=.139;inp['Emission Strength'].default_value=.066
 if k=='Hair':
  inp['Roughness'].default_value=.373;inp['Anisotropic'].default_value=.34;inp['Specular IOR Level'].default_value=.387;inp['Emission Strength'].default_value=.088
 if k in ('Pearl','Topaz','Jade','Gold'):
  inp['Coat Weight'].default_value=.335
 if k in ('Crest','Iris','Liner','Mink','Lash','Teeth','Lip'):inp['Specular IOR Level'].default_value=.168
 if k in ('Skin','EarSkin','Face'):
  inp['Coat Weight'].default_value=.047;inp['Coat Roughness'].default_value=.39;inp['Specular IOR Level'].default_value=.307
 if k=='EarSkin':
  inp['Roughness'].default_value=.424;inp['Coat Weight'].default_value=.086;inp['Specular IOR Level'].default_value=.324;inp['Emission Strength'].default_value=.084
 if k=='Skin':inp['Coat Weight'].default_value=.008;inp['Coat Roughness'].default_value=.59;inp['Specular IOR Level'].default_value=.21
 if k in ('Mouth','Lip'):
  # Soft bounce inside the mouth in the same range as the stage fill.
  inp['Emission Color'].default_value=(*rgb,1)
  inp['Emission Strength'].default_value=.094 if k=='Mouth' else .07
 if k=='Liner':
  inp['Specular IOR Level'].default_value=.025;nt.links.new(im.outputs['Color'],inp['Emission Color']);inp['Emission Strength'].default_value=.194
 if k=='Chiffon':inp['Alpha'].default_value=.386;inp['Roughness'].default_value=.481;inp['Specular IOR Level'].default_value=.246
 if k in ('Satin','Indigo','Chiffon','Porcelain','Plisse','Lapis','Pelagic','EarSkin','Face'):
  t=nt.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=398;t.inputs['Detail'].default_value=2;t.location=(-615,-154)
  d=nt.nodes.new('ShaderNodeBump');d.inputs['Strength'].default_value=.05 if k in ('Skin','EarSkin','Face') else .169;d.inputs['Distance'].default_value=.00011 if k in ('Face','Skin','EarSkin') else .00024;d.location=(-302,-173)
  nt.links.new(t.outputs[0],d.inputs['Height']);nt.links.new(d.outputs[0],inp['Normal'])




 if k in ('Skin','Face'):
  def make(ty,x,y,name):
   s=nt.nodes.new('ShaderNode'+ty);s.location=(x,y);s.label=name;return s
  def fmath(op,a,b,x,y):
   s=make('Math',x,y,op);s.operation=op
   for i,v in enumerate([a,b]):
    if isinstance(v,bpy.types.NodeSocket):nt.links.new(v,s.inputs[i])
    else:s.inputs[i].default_value=v
   return s.outputs[0]
  # Soft rosy bounce follows the pigment, so the lashes and lip corners stay dark.
  im.location=(-1110,430)
  bounce=make('MixRGB',-465,530,'Rose bounce');bounce.blend_type='MULTIPLY'
  bounce.inputs[0].default_value=1;bounce.inputs[2].default_value=(1.16,.877,.874,1)
  nt.links.new(im.outputs[0],bounce.inputs[1]);nt.links.new(bounce.outputs[0],inp['Emission Color'])
  if k=='Face':
   mask=make('TexImage',-1090,-542,'Scatter / roughness / highlights')
   mask.image=bpy.data.images.load(str(root/'runtime/textures/yuexiao-daji-face-finish.png'))
   mask.image.colorspace_settings.name='Non-Color'
   rgbnode=make('SeparateColor',-760,-524,'Skin detail')
   nt.links.new(mask.outputs[0],rgbnode.inputs[0])
   nt.links.new(fmath('MULTIPLY',rgbnode.outputs[1],.533,-344,-514),inp['Roughness'])
   gloss=fmath('MULTIPLY',rgbnode.outputs[2],.34,-573,-720)
   nt.links.new(fmath('ADD',gloss,.293,-346,-725),inp['Specular IOR Level'])
   fres=make('LayerWeight',-1090,847,'Silhouette');fres.inputs['Blend'].default_value=.36
   rim=fmath('POWER',fres.outputs['Facing'],2.25,-855,843)
   edge=fmath('MULTIPLY',rim,.59,-601,839)
   strength=fmath('ADD',edge,.247,-360,849)
   # The upper lip bow, nose tip and lip glints retain their own pearly highlights.
   lum=make('SeparateColor',-836,275,'Pearl mask')
   nt.links.new(im.outputs[0],lum.inputs[0])
   hi=make('MapRange',-600,261,'Painted highlights')
   hi.interpolation_type='SMOOTHERSTEP'
   nt.links.new(lum.outputs[1],hi.inputs[0])
   for j,v in enumerate([.846,.996,0.,.498]):hi.inputs[j+1].default_value=v
   pulse=fmath('ADD',strength,hi.outputs[0],-197,694)
   nt.links.new(pulse,inp['Emission Strength'])
  else:
   sep=make('SeparateXYZ',-817,861,'UV · throat')
   nt.links.new(make('TexCoord',-1103,865,'Skin coordinates').outputs['UV'],sep.inputs[0])
   b=make('MapRange',-564,852,'Throat / collarbone');b.interpolation_type='SMOOTHERSTEP'
   nt.links.new(sep.outputs[1],b.inputs[0])
   for j,v in enumerate([.857,.919,.023,.235]):b.inputs[j+1].default_value=v
   nt.links.new(b.outputs[0],inp['Emission Strength'])
