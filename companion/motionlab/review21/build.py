from hands import arms
from feet import legs
from style import *
from shoe import clearance,extract_sole
import sys
def perform(sample):
    ref,teacher,world,sha=load('default')
    source=WORK/'clips/20.vmd'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==load('v20')[3]
    assert sha==hashlib.sha256((HERE.parents[1]/'assets/motions/gokuraku-jodo.vmd').read_bytes()).hexdigest()
    q,p,info=decode(4,source)
    assert len(p)==len(ref['腰'])==6543
    extract_sole()
    p=legs(q,p,ref,world)
    arms(q,p,ref,teacher,world,read_style())
    output=WORK/'clips'/f'{sample}.vmd'
    sha=save(4,q,p,info,output)
    # Check the actual interpolated odd frames, after packing the VMD. A
    # fractional rise at the neighbouring keys prevents a foot arc from
    # passing through the stage between two legal ground contacts.
    a,r,_=decode(4,output)
    measured,orient=fk(a,r)
    support=clearance(measured,orient).min(1)
    deficit=np.maximum(.00049-support,0)
    rise=maximum_filter1d(deficit,3)
    p[:,1]+=np.maximum(rise,smooth(rise,1.1))/(scale*units)
    sha=save(4,q,p,info,output)
    print(sample,len(p),sha)
    q,p,_=decode(4,output)
    z,w=fk(q,p,list(ref))
    for k in ('手首','足首','つま先','ひざ','人指先'):
        e=np.concatenate([norm(z[s+k]-z['腰']-ref[s+k]+ref['腰']) for s in sides])
        sep=norm(z['右'+k]-z['左'+k])
        print(k,round(e.mean()*100,2),round(100*sep.min(),2),round(sep.argmin()/30,2),round(100*min(z[s+k][:,1].min() for s in sides),2))
if __name__=='__main__':perform(int(sys.argv[1]) if len(sys.argv)>1 else 23)
