"""Build selected V25 motion IDs from verified read-only V22 inputs."""
from settle import *
import rear
def build(i):
    if not (DIR25/'bodice.npy').exists():
        hull=DIR25.parent/'v24/bodice.npy'
        if not hull.exists():raise FileNotFoundError('Prepare the PMX hull in review24 first')
        shutil.copyfile(hull,DIR25/'bodice.npy')
    apply(i)
    fix(i)
    if i==23:
        rear.run(refresh=True)
    else:
        audit(i)
    finish(i)
    qa=json.loads((DIR25/f'qa/{i}.json').read_bytes())
    space=json.loads((DIR25/f'qa/space{i}.json').read_bytes())
    assert not qa['after']['clip'] and not qa['after']['under'] and not space['after']['contactFrames'],i
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if len(sys.argv)>1 else state.items:build(i)
