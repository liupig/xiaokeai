from studio29 import *
from PIL import Image,ImageDraw
def grid(views,frames,name,width=164,focus=None):
 im=Image.new('RGB',(width*len(frames),width*len(views)),'#dde6ed')
 for row,(idx,a) in enumerate(views):
  for j,t in enumerate(frames):
   p=WORK/f'renders/v{idx}/a{a}f{t}.jpg'
   if not p.exists():continue
   tile=Image.open(p)
   if focus:tile=tile.crop(focus)
   tile=tile.resize((width,width),Image.Resampling.LANCZOS)
   ImageDraw.Draw(tile).text((3,2),f'{idx} / {t}',fill='#152039')
   im.paste(tile,(width*j,width*row))
 im.save(WORK/(name+'.jpg'),quality=95)
