from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys
root=Path(__file__).resolve().parents[1];rev=root/'review'
def page(files,size,out):
 ims=[]
 for name in files:
  im=Image.open(rev/(name+'.png')).convert('RGBA') if isinstance(name,str) else name.convert('RGBA')
  im=im.resize((round(im.width*size/im.height),size),Image.LANCZOS);ims.append(im)
 a=Image.new('RGB',(sum(i.width for i in ims),size),(227,231,241));x=0
 for i in ims:a.paste(i,(x,0),i);x+=i.width
 a.save(rev/(out+'.jpg'),quality=95)
if __name__=='__main__':page(sys.argv[2:],int(sys.argv[1]),'quick')
