from audit import *
import subprocess
def photo(i):
    c=items[i];r=json.loads((RUN/'qa'/f'{i}.json').read_bytes())
    shots={}
    for j,(f,label,focus,kind) in enumerate(r['cues']):
        bone={'right':'右中指１','left':'左中指１','feet':'右足首'}.get(focus)
        if focus=='feet':
            data=np.fromfile(RUN/'tracks'/f"{c['key']}.bin",dtype='<i2').reshape(-1,56)
            center=float(((data[f,6]+data[f,9])/2)/1000)
            # Track an actual foot on asymmetric crossings.
            bone='右足首' if abs(data[f,6])<abs(data[f,9]) else '左足首'
        lens=[.89 if kind=='side' else 0,1.045,5.32,.019,0,bone,0,1.04 if not bone else 2.17 if focus=='feet' else 5.96]
        shots.setdefault(str(f),{})['p'+str(j)]=lens
    return dict(id=i,sample=i,tag='v'+str(i),at=.003,lead=0,settle=20,shots=shots,lite=True,stop=c['frames'],audit=True,all=False,points=names)
def run(ids):
    jobs=[photo(i) for i in ids]
    subprocess.run(['node',str(DIR/'capture.cjs')],input=json.dumps(jobs).encode(),check=True)
    for i in ids:
        meta=json.loads((RUN/'renders'/f'v{i}/facts.json').read_bytes())
        report=json.loads((RUN/'qa'/f'{i}.json').read_bytes())
        assert meta['hash']==report['hash'],i
        cues=report['cues']
        actual=np.array(meta['trace'])
        planned=np.fromfile(RUN/'tracks'/f'{i:03}.bin',dtype='<i2').reshape(-1,56)[:,:48]/1000
        d=norm((actual-planned).reshape(len(actual),-1,3))
        print(i,'PMX vs FK (mm)',stamp(np.percentile(d,[50,95,100])*1000))
if __name__=='__main__':run(list(map(int,sys.argv[1:])) or list(items))
