from studio import *
def inspect(i):
 c=select(i)
 q,p,info=state.decode_take(c,True)
 z,w=state.fk(q,p,['右足首','左足首'])
 v=state.clearance(z,w).min(1)
 seg=np.where(np.diff(np.r_[0,v>.036,0]))[0].reshape(-1,2)
 print(i,len(v),int((v>.036).sum()),int(v.max()*1000),'mm','runs',[[round(l/30+c['offset'],2),r-l,round(v[l:r].max()*1000)] for l,r in seg if r-l>=3][:22],flush=True)
 print('root jump, accel, turn',np.percentile(np.linalg.norm(np.diff(p,axis=0),axis=-1)*state.scale*state.units*1e3,[90,99,100]).round(1),np.percentile(np.linalg.norm(np.diff(p,n=2,axis=0),axis=-1)*state.scale*state.units*1e3,[90,99,100]).round(1),np.percentile(np.rad2deg((q['センター'][:-1].inv()*q['センター'][1:]).magnitude()),[90,99,100]).round(1))
if __name__=='__main__':
 for x in (list(map(int,sys.argv[1:])) or range(1,8)):
    if (DIR23/'qa'/f'{x+27}.json').exists():inspect(x)
