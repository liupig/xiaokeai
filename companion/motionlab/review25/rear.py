"""Follow both wrists around the waist during the sliding step in take 23."""
from bodice import *
from audit import gap
from escape import fix
def basis(a,b):
    x=unit(a);z=unit(np.cross(x,b));return R.from_matrix(np.stack([x,np.cross(z,x),z],axis=2))
def pose(q,p,c,s):
    t=np.arange(len(p))/30+c['offset'];z,w=frames(q,p)
    sign=1 if s=='左' else -1
    b=w['上半身2'];up=w[s+'腕'];fore=w[s+'ひじ'];parent=w[parents[s+'腕']]
    anchors=[(29.84,30.57,32.52,33.19)]
    wt=np.maximum.reduce([ease((t-l)/(a-l))*ease((r-t)/(r-end)) for l,a,end,r in anchors])
    reach=ease((t-30.24)/.57)*ease((32.85-t)/.47)
    shoulder=b.inv().apply(z[s+'腕']-z['上半身2'])
    A=up.inv().apply(z[s+'ひじ']-z[s+'腕'])
    B=fore.inv().apply(z[s+'手首']-z[s+'ひじ'])
    # Move out past the flank on entry/exit. No point travels through the ribs.
    wrist=np.column_stack([sign*(.249-.16*reach+.008*np.sin((t-30)*4)), -.161+.053*reach+.025*sign+.008*np.sin(t*4),-.073-.117*reach+.014*sign])
    dst=wrist-shoulder
    axis=unit(q[s+'ひじ'].as_rotvec())
    m,n=norm(A),norm(B)
    ang=np.arccos(np.clip((dot(dst,dst)-m*m-n*n)/(2*m*n),-.88,.999))
    rest=np.arctan2(dot(np.cross(A,B),axis),dot(A,B))
    delta=R.from_rotvec(axis*(ang-rest)[:,None])
    newB=delta.apply(B)
    pole=np.tile([sign,-.44,-.67],(len(p),1))
    target=basis(dst,pole)*basis(A+newB,A).inv()
    shoulderRot=parent.inv()*b*target
    q[s+'腕']=mix(q[s+'腕'],shoulderRot,wt)
    q[s+'ひじ']=mix(q[s+'ひじ'],delta,wt)
    # The hand lies across the lower back, fingers flowing on from the wrist.
    q[s+'手捩']=mix(q[s+'手捩'],R.from_rotvec(unit(B)*(sign*(-.48+.09*np.sin(t*2.3)))[:,None]),wt)
    q[s+'手首']=mix(q[s+'手首'],R.from_rotvec(axis*(-.03+.055*np.cos(t*2.4))[:,None]),wt)
    for key in keys:
        name=s+key
        path=q[name]
        soft=rot(smooth(aligned(path),3.6))
        q[name]=mix(path,soft,wt)
    return wt

def run(refresh=False):
    i=23;c=select(i);j=i
    path=DIR25/'clips'/f'{j}.vmd'
    orig=DIR25/'raw'/'before-back.vmd'
    if refresh or not orig.exists():shutil.copyfile(path,orig)
    q,p,info=decode(j,orig);src=orig.read_bytes()
    for side in sides:wt=pose(q,p,c,side)
    active=[side+k for side in sides for k in ['腕','ひじ','手首','手捩']+keys]
    for _ in range(2):
        relax(q,q,False)
        for side in sides:route(q,p,c,side,rounds=8,pad=.010)
        separate(q,p)
    relax(q,q,False)
    tmp=path.with_name('waist.vmd')
    save(j,q,p,info,tmp);tmp.write_bytes(channel_merge(src,tmp.read_bytes(),active))
    q,p,_=decode(j,tmp);z,w=frames(q,p)
    for side in sides:
        cl,r=points(z,w,side)
        active=(np.arange(len(z['腰']))/30>=30.67)&(np.arange(len(z['腰']))/30<=32.49)
        print('back',side,cl[active,6].min(0).round(3),cl[active,6].max(0).round(3))
        assert (cl[active,6,2]<-.10).all()
    t=measure(q,p);d=stats(t);print(d,'other hand mm',gap(z).min()*1000)
    speed={k:round(float(turn_speed(q[k]).max()),2) for k in ['右腕','右ひじ','左腕','左ひじ','左手首','左手捩','右手首','右手捩']}
    print(speed,flush=True)
    assert gap(z).min()>.007 and max(speed.values())<16.4
    tmp.replace(path)
    file=DIR25/'qa'/'gaps23.npy'
    np.save(file,np.stack([np.load(file)[0],t]))
    f=DIR25/'qa'/'space23.json';data=json.loads(f.read_bytes())
    data.update(sha=sha(path),after=d,speed=speed)
    f.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    if d['contactFrames']:fix(i)
    audit(j)
if __name__=='__main__':run()
