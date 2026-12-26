import numpy as np,json,sys
from pathlib import Path
from scipy.ndimage import gaussian_filter1d
base=Path(__file__).resolve().parents[1]/'out/v23'
def runs(x):
 return [[round(a/15,2),round(b/15,2)] for a,b in np.where(np.diff(np.r_[0,x,0]))[0].reshape(-1,2) if b-a>=3]
def show(i):
 f=base/str(i)
 if not (f/'rt.npy').exists():return
 x=np.load(f/'rt.npy');t=np.arange(len(x))/15
 cfg=json.loads((f/'config.json').read_bytes())
 use=(t>=cfg.get('skip',0))
 sh=x[:,5:7,:2];pel=x[:,11:13,:2].mean(1);rise=pel[:,1]-sh[:,:,1].mean(1)
 sc=x[:,5:13,2].mean(1)
 valid=(sc>1.95)&use
 print('take',i,'valid',round(valid.sum()/use.sum(),3),'rise',np.percentile(rise[valid],[2,25,50,90]).round(3),'height',np.percentile((x[:,15:17,1].max(1)-x[:,0,1])[valid],[5,50,90]).round(3))
 print('bad',runs(~valid&use)[:20],'back',runs(gaussian_filter1d((sh[:,0,0]-sh[:,1,0]),1.5)<-.018)[:26])
 print('foot crop',runs((x[:,15:17,1].max(1)>.988)&valid)[:17])
 print('jump',np.where((abs(np.diff(pel[:,0]))>np.median(rise[valid])*.5)&valid[1:]&valid[:-1])[0][:25]/15)
 if (f/'mp.npy').exists():
  y=np.load(f/'mp.npy');ok=np.isfinite(y).all(axis=(1,2))&(abs(y[:,23:25,0].mean(1)-pel[:,0])<.10)&valid
  print('mp',round(ok.sum()/use.sum(),3),'gaps',runs(~ok&use)[:14])
if __name__=='__main__':
 for i in list(map(int,sys.argv[1:])) or range(1,8):show(i)
