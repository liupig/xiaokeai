"""Restore the left hand on the back of the waist in the solo Guanghan take."""
from bodice import *
from audit import gap
from escape import fix
def basis(a,b):
    x=unit(a);z=unit(np.cross(x,b));return R.from_matrix(np.stack([x,np.cross(z,x),z],axis=2))
def pose(q,p,c):
    t=np.arange(len(p))/30+c['offset'];z,w=frames(q,p)
    s='左';b=w['上半身2'];up=w[s+'腕'];fore=w[s+'ひじ'];parent=w[parents[s+'腕']]
    anchors=[(-1,0,6.42,7.38),(47.34,48.05,49.84,50.85),(98.35,99.28,105,106)]
    wt=np.maximum.reduce([ease((t-l)/(a-l))*ease((r-t)/(r-end)) for l,a,end,r in anchors])
    reach=np.maximum.reduce([ease((t-l)/(a-l))*ease((r-t)/(r-end)) for l,a,end,r in [(-1,0,6.1,7.06),(47.50,48.2,49.56,50.5),(98.52,99.55,105,106)]])
    shoulder=b.inv().apply(z[s+'腕']-z['上半身2'])
    A=up.inv().apply(z[s+'ひじ']-z[s+'腕'])
    B=fore.inv().apply(z[s+'手首']-z[s+'ひじ'])
    # Move out past the flank on entry/exit. No point travels through the ribs.
    ph=np.clip((t-1.)/5.5,0,1)
    wrist=np.column_stack([.232-.158*reach+.008*np.sin(t*2.8),-.095+.05*reach+.009*np.sin(t*1.8),-.126-.048*reach])
    dst=wrist-shoulder
    axis=unit(q[s+'ひじ'].as_rotvec())
    m,n=norm(A),norm(B)
    ang=np.arccos(np.clip((dot(dst,dst)-m*m-n*n)/(2*m*n),-.88,.999))
    rest=np.arctan2(dot(np.cross(A,B),axis),dot(A,B))
    delta=R.from_rotvec(axis*(ang-rest)[:,None])
    newB=delta.apply(B)
    pole=np.tile([1.,-.29,-.50],(len(p),1))
    target=basis(dst,pole)*basis(A+newB,A).inv()
    shoulderRot=parent.inv()*b*target
    q[s+'腕']=mix(q[s+'腕'],shoulderRot,wt)
    q[s+'ひじ']=mix(q[s+'ひじ'],delta,wt)
    # The hand lies across the lower back, fingers flowing on from the wrist.
    q[s+'手捩']=mix(q[s+'手捩'],R.from_rotvec(unit(B)*(-.55+.09*np.sin(t*2.3))[:,None]),wt)
    q[s+'手首']=mix(q[s+'手首'],R.from_rotvec(axis*(-.03+.055*np.cos(t*2.4))[:,None]),wt)
    for key in keys:
        name=s+key
        path=q[name]
        soft=rot(smooth(aligned(path),3.6))
        q[name]=mix(path,soft,wt)
    return wt

def run():
    i=5;c=select(i);j=27+i
    path=DIR24/'clips'/f'{j}.vmd'
    orig=DIR24/'raw'/'before-back.vmd'
    if not orig.exists():shutil.copyfile(path,orig)
    q,p,info=decode(j,orig);src=orig.read_bytes()
    wt=pose(q,p,c)
    active=['左'+k for k in ['腕','ひじ','手首','手捩']+keys]
    for _ in range(2):
        relax(q,q,False)
        route(q,p,c,'左',rounds=8,pad=.010)
    relax(q,q,False)
    tmp=path.with_name('waist.vmd')
    save(j,q,p,info,tmp);tmp.write_bytes(channel_merge(src,tmp.read_bytes(),active))
    q,p,_=decode(j,tmp);z,w=frames(q,p)
    cl,r=points(z,w,'左')
    print('back hand wrist+tips',np.round(cl[wt>.98][:,[6,8,16,23,30,37,44],2].max(axis=0),3),np.round(cl[wt>.98][:,[6,8,16,23,30,37,44],2].min(axis=0),3))
    t=measure(q,p);d=stats(t);print(d,'other hand mm',gap(z).min()*1000)
    speed={k:round(float(turn_speed(q[k]).max()),2) for k in ['右腕','右ひじ','左腕','左ひじ','左手首','左手捩']}
    print(speed,flush=True)
    assert (cl[wt>.98,6,2]<-.10).all() and gap(z).min()>.007 and max(speed.values())<16.4
    tmp.replace(path)
    file=DIR24/'qa'/'gaps5.npy'
    np.save(file,np.stack([np.load(file)[0],t]))
    f=DIR24/'qa'/'space5.json';data=json.loads(f.read_bytes())
    data.update(sha=sha(path),after=d,speed=speed)
    f.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    if d['contactFrames']:fix(i)
    else:audit(j)
if __name__=='__main__':run()