import os,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
import hashlib
run_hash=hashlib.sha256((root/'Daji-PMX.zip').read_bytes()).hexdigest()[:16]
test=root/'work/isolated'/run_hash;test.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root.parents[2]/'backend'))
for k,v in [('ROOT','app'),('DATA','data'),('CONTENT','content')]:
 p=test/v;p.mkdir(exist_ok=True);os.environ['COMPANION_'+k]=str(p)
from app import paths
print(paths.DB_PATH,paths.MODELS_DIR)
for p in (paths.DB_PATH,paths.MODELS_DIR):assert test in p.parents
from app.db import init_db,engine,Session
from app.services.importer import import_archive
from app import models
init_db()
with Session(engine) as db:
 ids=[]
 for _ in range(2):
  assets=import_archive(db,root/'Daji-PMX.zip')
  db.commit();ids.append([a.id for a in assets]);print(ids[-1])
 assert ids[0]==ids[1] and len(ids[0])==1
import hashlib
for p in paths.MODELS_DIR.rglob('*.pmx'):
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 if h==hashlib.sha256((root/'runtime/Daji.pmx').read_bytes()).hexdigest():
  print('matched',h);(root/'work/asset.txt').write_text(str(p),'utf8');break
else:raise ValueError('mismatch')
