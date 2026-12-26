from samples import *
from scipy.spatial import ConvexHull
def extract_sole():
    rig_data=json.loads((WORK/'rig.json').read_bytes())
    q,p,_=decode(4,WORK/'clips/20.vmd')
    rest,_=fk({k:R.identity(1) for k in q},np.zeros((1,3)))
    raw=np.vstack([np.asarray(rig_data['skins'][k]) for k in ['右足首D','右足先EX']])*scale
    shoe=raw-rest['右足首'][0]
    shoe=shoe[shoe[:,1]<.002]
    cloud=shoe[ConvexHull(shoe).vertices]
    np.save(WORK/'sole.npy',cloud)
    return cloud
def lowest(rot,side):
    shoe=np.load(WORK/'sole.npy')
    if side=='左':shoe[:,0]*=-1
    mat=rot.as_matrix()[:,1]
    return np.concatenate([(m@shoe.T).min(axis=1) for m in np.array_split(mat,12)])
def clearance(pos,world):
    return np.stack([pos[s+'足首'][:,1]+lowest(world[s+'足首'],s) for s in sides],axis=1)
if __name__=='__main__':
    v=extract_sole();print('hull',v.shape, v.min(0),v.max(0))
    for name in sys.argv[1:] or ['default','v20','v21']:
        a,q,w,_=load(name)
        d=clearance(a,w)
        print(name,'under',(d<-.002).sum(),'percentiles mm',np.percentile(d*1000,[0,1,5,50,95]).round(2),'frame',np.unravel_index(d.argmin(),d.shape))
