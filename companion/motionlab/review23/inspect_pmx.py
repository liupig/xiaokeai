"""Render the model on the actual player and verify the written VMD traces."""
from studio import *
from PIL import Image,ImageDraw
shots={
 1:[.8,3.8,4.9,5.35,5.9,6.4,8.7,10.7,11.3,11.82,12.3,13.2,16.8,48.7,96.8,137.1],
 2:[9.85,37.53,51.2,64.2,80.4,96.7,117.2,155.2],
 3:[11.72,19.94,26.52,38.50,40.9,71.4,172,220.84],
 4:[8.3,22.6,35.07,64,95.6,143,165.3,195.8],
 5:[1.05,9.4,26.1,49.7,57.68,88.45,94.1,102.2],
 6:[2.3,7.35,23.23,33.85,38.7,48.88,53.31,58.16],
 7:[1.1,5.35,31.91,33.25,45.44,53.5,62.74,68.32]
}
photo=visual.photo
def extended(j):
    task=photo(j);i=j-27
    for a,t in enumerate(shots[i]):
        f=str(round(t*30))
        side=(i==1 and a<12 and a not in (0,3,6,10)) or (i!=1 and a in (3,7))
        lens=[.99 if side else 0,.921 if i==1 and t<11 else 1.045,4.73,.019,0,0,0,1.03]
        task['shots'].setdefault(f,{})['x'+str(a)]=lens
    return task
def grid(i):
    p=DIR23/'renders'/f'v{27+i}'
    sz=195
    im=Image.new('RGB',(4*sz,len(shots[i])//4*sz),'#d4d4ea')
    draw=ImageDraw.Draw(im)
    for ix,t in enumerate(shots[i]):
        pos=(ix%4*sz,ix//4*sz)
        im.paste(Image.open(p/f'x{ix}.jpg').resize((sz-1,sz-1),Image.Resampling.LANCZOS),pos)
        draw.text((pos[0]+5,pos[1]+4),str(t),fill='#30405a')
    im.save(DIR23/f'inspect{i}.jpg',quality=91)
if __name__=='__main__':
    ids=list(map(int,sys.argv[1:])) or list(range(1,8))
    for i in ids:select(i)
    visual.photo=extended
    visual.run([i+27 for i in ids])
    for i in ids:grid(i)
