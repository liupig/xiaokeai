"""Measure the actual PMX player and render both camera angles at problem times."""
from studio import *
from PIL import Image, ImageDraw
from pathlib import Path
photo=visual.photo
def samples(i):
    ar=np.load(DIR24/'qa'/f'gaps{i}.npy')
    before=ar[0]
    c=state.items[27+i]
    q,p,_=state.decode_take(c,True)
    z,w=state.frames(q,p)
    front=w['上半身2'].apply([0,0,1])
    angle=np.arctan2(front[:,0],front[:,2])
    # Sample severe front passes first, followed by independent incidents,
    # and then the preselected rear, turn and low-pose checks.
    points=[]
    for key,title in [(1,'手掌避让'),(2,'指尖避让'),(0,'前臂避让')]:
        d=before[:,:,key].min(1).copy()
        for prev,_,_ in points:d[max(0,prev-75):prev+76]=.99
        d+=np.maximum(.2-front[:,2],0)*.09
        k=int(np.argmin(d))
        points.append([k,title,round(float(angle[k]),3)])
    extra={1:[6.8,105.3,153.07],2:[9.75,38.9,42.03],3:[5.2,145.7,172.5],4:[8.1,83.7,90.77],5:[4.4,48.2,99.6],6:[32.25,39.1,49.85],7:[20.5,57.4,103.0]}
    for sec in extra[i]:
        k=round(sec*30)
        points.append([k,'姿态复核',round(float(angle[k]),3)])
    return points
def extended(j):
    i=j-27;task=photo(j)
    frames=samples(i)
    (DIR24/'qa'/f'shots{i}.json').write_text(json.dumps(frames,ensure_ascii=False),'utf8')
    for k,(f,title,a) in enumerate(frames):
        shots=task['shots'].setdefault(str(f),{})
        shots[f'a{k}']=[0,1.045,4.73,.019,0,0,0,1.03]
        shots[f'b{k}']=[(a+2.62 if i==5 and k>=3 else a+(.94 if k%2==0 else -.95)),1.045,5.32,.019,0,'上半身2',.057,3.28]
    return task
def grid(i):
    p=DIR24/'renders'/f'v{27+i}';sz=184
    im=Image.new('RGB',(6*sz,2*sz),'#d4d4ea');draw=ImageDraw.Draw(im)
    for ix,(f,_,_) in enumerate(json.loads((DIR24/'qa'/f'shots{i}.json').read_bytes())):
        for j,key in enumerate('ab'):
            pos=(ix*sz,j*sz)
            im.paste(Image.open(p/f'{key}{ix}.jpg').resize((sz-1,sz-1),Image.Resampling.LANCZOS),pos)
            draw.text((pos[0]+5,pos[1]+4),str(round(f/30,2)),fill='#30405a')
    im.save(DIR24/f'inspect{i}.jpg',quality=91)
if __name__=='__main__':
    ids=list(map(int,sys.argv[1:])) or list(range(1,8))
    for i in ids:select(i)
    visual.photo=extended
    visual.run([i+27 for i in ids])
    for i in ids:grid(i)