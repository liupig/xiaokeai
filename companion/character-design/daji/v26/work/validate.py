"""Check the installed PMX input, matching motions, unchanged parts and joint regressions."""
from sections import section, source, info, rev, out, root, np, json, pickle, load
import hashlib

def read(tag):
    return json.loads((rev / (tag+'.json')).read_text('utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(tag, **data):
    (rev / (tag+'.json')).write_text(json.dumps(dict(modelSHA256=digest, **data),indent=2,ensure_ascii=False),'utf8')

digest=sha(out/'Daji.pmx')
old,new=info('v25'),info('v26')
assert old['clips']==new['clips'] and old['names']==new['names']
previous=root.parent/'v25'/'runtime'
assert old['hash']==sha(previous/'Daji.pmx')
runtime=read('check-runtime')
assert new['hash']==digest==runtime['modelSHA256']==read('physics')['modelSHA256']==read('pmx-lips')['modelSHA256']==read('source-match')['PMXSHA256']
assert runtime['installedMatches'] and not read('audit')['missing'] and not runtime['invalidVertices']
assert runtime['archiveSHA256']==sha(root/'Daji-PMX.zip')
assert all(0<s['peakMM']<36 and s['lastSecondPeakMM']<1.5 for s in read('physics')['stats'].values())
assert not any(read('pmx-lips')['maxGapByShape'].values())
for blend,record in read('check-blender').items():
    assert (root/(blend+'.blend')).exists() and not record['missing'] and not record['unbound']
    assert (record['vertices'],record['triangles'],record['rig'])==(runtime['vertices'],runtime['faces'],runtime['bones'])
A,B=source('v25')
C,D=source('v26')
assert len(A)==len(C) and pickle.dumps(B)==pickle.dumps(D)
assert all(pickle.dumps(v)==pickle.dumps(u) for u,v in zip(A[1:],C[1:]))
for version,part in [('v25',A[0]),('v26',C[0])]:
    cached,rig=load('temp/'+version+'.dat')
    assert pickle.dumps(cached[0])==pickle.dumps(part) and pickle.dumps(rig)==pickle.dumps(B)
p,f,w,uv,n=A[0][2:7]
q,F,W,U,N=C[0][2:7]
assert np.array_equal(f,F) and np.array_equal(p[p[:,1]<12.97],q[p[:,1]<12.97])
assert all(1<=len(row)<=4 and abs(1-sum(v for _,v in row))<1.e-5 and min(v for _,v in row)>=0 for row in W)
textures=[path.name for path in (out/'textures').glob('*.png') if sha(path)!=sha(previous/'textures'/path.name)]
assert textures==['Skin.png'], textures
frames={k:len(v['frames']) for k,v in new['clips'].items()}
assert sum(frames.values())==756
before,now=read('v25-arms'),read('v26-arms')
assert now['wrist']['n']==before['wrist']['n']==19038
for k in ['cap','elbow','forearm','wrist']:
    assert now[k]['triangles']==before[k]['triangles'] and now[k]['n']==before[k]['n']
    assert now[k]['opposingFaces']==0
    if k!='forearm':
        assert now[k]['peakRatio']<before[k]['peakRatio'] and before[k]['opposingFaces']>0
    else:
        assert now[k]['peakRatio']<1.4
width={tag:section(tag,full=True) for tag in ['v25','v26']}
assert width['v26']['-2.45'][0]>width['v25']['-2.45'][0] and width['v26']['0'][0]<width['v25']['0'][0]
write('arms',file=new['clips']['raise']['file'],frame=28,sections=width,unit='PMX; distance from elbow along arm, transverse and depth widths',previousHash=old['hash'])
stats=dict(frames=frames,frameCount=sum(frames.values()),editedPositions=int((p!=q).any(1).sum()),weights=sum(a!=b for a,b in zip(w,W)),unchangedParts=len(A)-1,editedTextures=textures)
write('joints',passed=True,**stats,previousHash=old['hash'],before=before,after=now,method='Opposing faces are sampled triangle normals pointing away from their mean skinned vertex normal. Not a collision test. Edge ratios measure posed length / bind length.')
print(stats)
print('Raised elbow width:',width['v25']['0'],width['v26']['0'])
