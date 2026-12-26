"""Verify the actual PMX player in one browser run, with 9-frame strips and joint angle traces."""
from studio import *
from audit import names
import subprocess
from PIL import Image,ImageDraw
def run(ids):
    jobs=[]
    for i in ids:
        c=select(i)
        jobs.append(dict(id=i,sample=i,tag=f'v{i}',at=.003,lead=0,settle=20,shots={},lite=True,stop=c['frames'],audit=True,all=False,points=names,
            joints=[s+k for s in state.sides for k in ('肩','腕','ひじ','手捩','手首')]))
    subprocess.run(['node',str(Path(__file__).with_name('capture.cjs'))],input=json.dumps(jobs).encode(),check=True)
def sheet(ids,fname):
    sz=148
    im=Image.new('RGB',(sz*9,len(ids)*sz),'#c6d0de')
    draw=ImageDraw.Draw(im)
    for j,i in enumerate(ids):
        folder=DIR26/f'renders/v{i}'
        row=read(DIR26/f'qa/arm{i}.json')
        for k in range(9):
            im.paste(Image.open(folder/f'seq{k}.jpg').resize((sz-1,sz-1),Image.Resampling.LANCZOS),(sz*k,sz*j))
        draw.rectangle((0,sz*j,95,sz*j+15),fill='#223854')
        draw.text((5,sz*j+1),f"{i:02}  {row['shots'][0][0]/30:.2f}s",fill='white')
    im.save(DIR26/fname,quality=94)
if __name__=='__main__':
    ids=list(map(int,sys.argv[1:])) or list(range(1,35))
    run(ids)
