from proof import *
for j in range(3):
 ims=sorted((root/'验收对照').glob('*.jpg'))[20*j:20*j+20]
 a=Image.new('RGB',(1512,(5 if j<2 else 3)*207),'#d1d8e1')
 for i,f in enumerate(ims):
  im=Image.open(f);im.thumbnail((374,203));a.paste(im,(378*(i%4),207*(i//4)))
 a.save(rev/('contact-%s.jpg'%(j+1)),quality=92)
