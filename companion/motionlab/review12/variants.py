"""Compile alternate hand and timing choices into a separate preview area."""
from prepare import *
from build12 import build, HERE as CONTROL_DIR

if __name__=='__main__':
    recipe=load(CONTROL_DIR/'motifs.json')
    for k,(flip,speed,extra) in enumerate([(True,1.,0),(False,.88,12)],1):
        dest=WORK/f'variant{k}'
        rows=build(recipe,dest,mirror=flip,tempo=speed,hold=extra)
        for r in rows:shutil.copyfile(dest/f"{r['id']}.vmd", SRC/f"{10*k+r['id']}.vmd")
