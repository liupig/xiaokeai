from knees import *
def load_pair():
    old=motion();q,p,_=decode_take(C,True);z,w=frames(q,p)
    new={k:np.stack([z[s+k] for s in sides],axis=1) for k in ('足','ひざ','足首','つま先')}
    new['soles']=np.stack([z[s+'足首'][:,None]+sole(w[s+'足首']) for s in sides],axis=1)
    new['clear']=clearance(z,w)
    for tag,ret,quats in [('new',new,q),('old',old,decode_take(C)[0])]:
        for k in ['足','ひざ','足首']:
            rot=[quats[s+k] for s in sides]
            ret[k+'step']=np.stack([np.r_[0,np.degrees((r[1:]*r[:-1].inv()).magnitude())] for r in rot],axis=1)
            ret[k+'rot']=np.stack([np.degrees(r.magnitude()) for r in rot],1)
            ret[k+'acc']=np.stack([np.r_[0,0,np.degrees(norm(np.diff((r[1:]*r[:-1].inv()).as_rotvec(),axis=0)))] for r in rot],1)
    return old,new
def stats(m,fs):
    a=m['足首'][fs];k=m['ひざ'][fs];p=m['soles'][fs]
    return dict(footSpan=round(float(norm(np.ptp(p[:,:,:,::2],axis=0)).max()*1000),2),
        kneeSwing=round(float(np.ptp((k-a)[:,:,0],axis=0).mean()*100),2),
        kneeGap=round(float(np.ptp(np.diff(k[:,:,0],axis=1))*100),2),
        minGap=round(float(np.min(np.diff(k[:,:,0],axis=1))*100),2),
        floor=round(float(m['clear'][fs].min()*1000),2))
def survey():
    o,m=load_pair();t=np.arange(len(m['足']))/30;act=np.load(DIR27/'data/active.npy')
    tests=[]
    for h in holds:
        fs=(t>=h.start)&(t<=h.end)
        ix=(t>=h.start-h.ramp-.2)&(t<=h.end+h.ramp+.2)
        a,b=stats(o,fs),stats(m,fs)
        sample=dict(name=h.title,start=h.start,end=h.end,before=a,after=b)
        for tag,x in [('old',o),('new',m)]:
            sample[tag]=[round(float(x[k+sub][ix].max()),2) for sub in ('step','rot','acc') for k in ('足','ひざ','足首')]
        print('%.2f'%h.start,*(str(a[k])+'>'+str(b[k]) for k in ('footSpan','kneeSwing','kneeGap')),b['minGap'],b['floor'],*(round(v,1) for v in sample['new']))
        tests.append(sample)
    for x in (o,m):
        for flag in (act,np.ones(len(act),bool)):
            print('min',round(x['clear'][flag].min()*1e3,1),'active?',flag.sum(),'peak',[(round(float(x[y][flag].max()),1),round(float(t[(x[y]*flag[:,None]).max(1).argmax()]),2)) for y in ('足step','ひざstep','足首step','足首rot','足首acc')])
    print('outside',max(abs(o[k][~act]-m[k][~act]).max() for k in ('足','ひざ','足首')))
    (DIR27/'qa/stance.json').write_text(json.dumps(tests,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':survey()
