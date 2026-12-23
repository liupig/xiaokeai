from common import *
import json,zipfile,shutil
from collections import defaultdict
exec((work/'shade.py').read_text('utf8'))
parts,bones=load('look.dat');m=load('finalrig.pkl')
m.name='妲己 · 月汐 V25';m.name_e='Daji V25';m.comment='本地建模研究 | v37 liupig | 底模 鸣潮/白泽 | 请参阅来源限制';m.comment_e='Local Daji design study | V37 / liupig | See Readme'
for i,(name,parent,pos) in enumerate(bones):
 assert name==m.bones[i].name
 m.bones[i].location=list(pos)
m.morphs.append(pmx.VertexMorph('口閉じ','Lip seal',3))
m.materials=[];m.textures=[];m.vertices=[];m.faces=[]
m.display=m.display[:2];m.display[0].data=[(0,1)];m.display[1].data=[(1,i) for i in range(len(m.morphs))]
for label,ids in [('Body',[2,4,7,12,17,19,20,21,22,23,37,40,42,47,52,76,78,83,88,112,113,114,117,118,119]),('Daji',range(215,len(bones)))]:
 d=pmx.Display();d.name=d.name_e=label;d.data=[(0,i) for i in ids];m.display.append(d)
morphs={mo.name:mo for mo in m.morphs}
for mo in m.morphs:mo.offsets=[]
groups=defaultdict(list)
for entry in parts:groups[entry[1]].append(entry)
profile=dict(version=1,vmdArmBasis=json.loads((work/"arm-basis.json").read_text("utf8")),skinZones={},finishes=[],tailMotion=dict(bones=['雪尾-'+str(j) for j in range(1,6)]))
for k in sorted(groups,key=lambda z:z=='Chiffon'):
 color,rough,metal=palette.get(k,('ffffff',.409,.065));rgb=np.array(list(bytes.fromhex(color)))/255
 mat=pmx.Material();mat.name=mat.name_e='Moon_MagnoliaSatin' if k=='Satin' else k;mat.edge_color=[0,0,0,1];mat.edge_size=0
 mat.diffuse=[*(rgb**2.17),.386 if k=='Chiffon' else 1.];mat.ambient=(rgb**2*.21).tolist();mat.specular=[.14+metal*.4]*3;mat.shininess=20
 path=out/'textures'/(k+'.png')
 if path.exists():t=pmx.Texture();t.path=str(path);mat.texture=len(m.textures);m.textures.append(t)
 silk=k in ['MoonSilk','Hair','Silver','Fur','Tip','Satin','Indigo','Chiffon','Porcelain','Plisse','Lapis','Pelagic']
 profile['finishes'].append(dict(materials=[mat.name],map='',tint=([.735,.644,.67] if k in ['Skin','EarSkin','Face'] else [.52,.576,.745] if k in ['Silver','Tip','Fur','Hair','Silk'] else [.714,.737,.859] if k=='Moon_MagnoliaSatin' or k=='Satin' else [.985,.90,.842] if k=='Gold' else [1,1,1]),fill={'Face':.075,'Skin':.045,'EarSkin':.045,'Crest':.21,'Iris':.415,'Liner':.17,'Lash':.09,'White':.28,'Jade':.41,'Topaz':.191,'Mouth':.094,'Lip':.07}.get(k,.065),roughness=rough,metalness=metal,bump=0,anisotropy=.2 if silk else 0,sheen=.19 if silk else 0,sheenTint='#c6c6ec',sheenRough=.54,coat=.21 if k in ['Pearl','Topaz','Jade','Gold'] else .12 if k=='Face' else .035,coatRough=.28,specular=.036 if k=="Liner" else .185 if k in ("Iris","Mink","Teeth","Lip","Lash") else .49,env=.54,film=0,layeredGauze=k=='Chiffon'))
 if k in ('Porcelain','Plisse','Lapis','Pelagic'):
  pearl=k in ('Porcelain','Plisse')
  profile['finishes'][-1].update(tint=[.831,.854,.964] if pearl else [.874,.905,.938],fill=.066 if pearl else .028,anisotropy=.36,sheen=.183 if pearl else .053,specular=.395 if pearl else .285,env=.445)
 if k in ('FrostMantle','IrisDown','OpalFleece'):
  profile['finishes'][-1].update(tint=[.626,.652,.805] if k!='IrisDown' else [.681,.601,.717],fill=.045 if k!='OpalFleece' else .094,roughness=.541,anisotropy=.418,sheen=.104,specular=.253,env=.474)
 if k=='MoonSilk':profile['finishes'][-1].update(tint=[.61,.625,.782],fill=.076,roughness=.356,anisotropy=.48,sheen=.139,specular=.36)
 if k=='Hair':profile['finishes'][-1].update(tint=[.567,.624,.797],fill=.088,roughness=.373,anisotropy=.34,sheen=.167,specular=.387)
 if k in ('Face','Skin','EarSkin'):
  recipe=profile['finishes'][-1]
  recipe.update(tint=[.779,.638,.653],fill=.102,coat=.042,coatRough=.414,specular=.342,env=.50)
  if k=='Skin':recipe.update(roughness=.56,coat=.008,coatRough=.59,specular=.23,env=.47)
  if k=='Face':recipe.update(map='daji-face',skinScatter=True,roughness=.533)
 for name,_,p,f,W,uv,n,K in groups[k]:
  start=len(m.vertices)
  assert np.isfinite(p).all() and np.isfinite(n).all(),name
  for co,normal,tex,row in zip(p.tolist(),n.tolist(),uv.tolist(),W):
   v=pmx.Vertex();v.co=co;v.normal=normal;v.uv=tex;v.edge_scale=0
   a=[(i,j) for i,j in row if j>.000001];assert a and max(i for i,_ in a)<len(bones)
   bw=pmx.BoneWeight();bw.type=0 if len(a)==1 else 1 if len(a)==2 else 2
   if bw.type==2:a+=[(0,0.)]*(4-len(a))
   bw.bones=[int(i) for i,w in a];tot=sum(w for i,w in a);bw.weights=[float(w/tot) for i,w in a]
   v.weight=bw;m.vertices.append(v)
  m.faces.extend((f[:,::-1]+start).tolist());mat.vertex_count+=len(f)*3
  for key,(ids,deltas) in K.items():
   for i,delta in zip(ids,deltas):
    q=pmx.VertexMorphOffset();q.index=int(i+start);q.offset=delta.tolist();morphs[key].offsets.append(q)
 m.materials.append(mat)
pmx.save(str(out/'Daji.pmx'),m)
(out/'xiaokeai-pbr.json').write_text(json.dumps(profile,ensure_ascii=False,indent=2),'utf8')
shutil.copyfile(root.parent.parent/'deepseek-whale-maid/v37/runtime/Readme.txt',out/'Readme.txt')
with zipfile.ZipFile(root/'Daji-PMX.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for file in out.rglob('*'):
  if file.is_file():z.write(file,file.relative_to(out))
print(len(m.vertices),len(m.faces),len(m.bones),len(m.rigids),len(m.joints),len(m.morphs))
