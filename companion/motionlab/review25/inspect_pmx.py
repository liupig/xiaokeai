"""Measure the actual PMX player and render both camera angles at problem times."""
from studio import *
from PIL import Image, ImageDraw
from pathlib import Path
photo=visual.photo
def samples(i):
    ar=np.load(DIR25/'qa'/f'gaps{i}.npy')
    before=ar[0]
    c=state.items[i]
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
    # Check the closest back-of-waist pose and the fastest correction.
    orig,_,_=state.decode_take(c)
    step=np.maximum.reduce([state.turn_speed(q[s+'腕']) for s in state.sides])
    delta=np.maximum.reduce([(q[s+'腕']*orig[s+'腕'].inv()).magnitude() for s in state.sides])
    wrist=np.stack([w['上半身2'].inv().apply(z[s+'手首']-z['上半身2']) for s in state.sides],1)
    behind=-(wrist[:,:,2]+.48*abs(wrist[:,:,0])+.39*abs(wrist[:,:,1]+.11)).min(1)
    for title,metric in [('背侧检查',behind),('转臂检查',step),('幅度检查',delta)]:
        d=metric.copy()
        for prev,_,_ in points:d[max(0,prev-24):prev+25]=-10
        k=int(d.argmax())
        if i==23 and len(points)==3:k=round(31.45*30)
        points.append([k,title,round(float(angle[k]),3)])
    return points
def extended(j):
    i=j;task=photo(j)
    frames=samples(i)
    (DIR25/'qa'/f'shots{i}.json').write_text(json.dumps(frames,ensure_ascii=False),'utf8')
    for k,(f,title,a) in enumerate(frames):
        shots=task['shots'].setdefault(str(f),{})
        shots[f'a{k}']=[0,1.045,4.73,.019,0,0,0,1.03]
        shots[f'b{k}']=[(a+2.62 if k==3 else a+(.94 if k%2==0 else -.95)),1.045,5.32,.019,0,'上半身2',.057,3.28]
    return task
def grid(i):
    p=DIR25/'renders'/f'v{i}';sz=184
    im=Image.new('RGB',(6*sz,2*sz),'#d4d4ea');draw=ImageDraw.Draw(im)
    for ix,(f,_,_) in enumerate(json.loads((DIR25/'qa'/f'shots{i}.json').read_bytes())):
        for j,key in enumerate('ab'):
            pos=(ix*sz,j*sz)
            im.paste(Image.open(p/f'{key}{ix}.jpg').resize((sz-1,sz-1),Image.Resampling.LANCZOS),pos)
            draw.text((pos[0]+5,pos[1]+4),str(round(f/30,2)),fill='#30405a')
    im.save(DIR25/f'inspect{i}.jpg',quality=91)
if __name__=='__main__':
    ids=list(map(int,sys.argv[1:])) or list(range(1,28))
    for i in ids:select(i)
    visual.photo=extended
    visual.run([i for i in ids])
    for i in ids:grid(i)
