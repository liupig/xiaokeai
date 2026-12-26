from escape import *
def finish(i):
    f=DIR25/'qa'/f'space{i}.json'
    old=json.loads(f.read_bytes())
    if old['after']['contactFrames']:
        fix(i,True)
        if old['sha']!=json.loads(f.read_bytes())['sha']:audit(i)
    r=json.loads(f.read_bytes())
    print('SUMMARY',i,r['after']['contactFrames'],max(r['speed'].values()),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):finish(i)
