"""Build a fresh VMD without writing into a project or replacing an existing take."""
from datetime import datetime
from pathlib import Path
import argparse
import json
import shutil
from compiler import build

root=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser()
parser.add_argument('--only',type=int,choices=range(1,9))
parser.add_argument('--mirror',action='store_true')
parser.add_argument('--tempo',type=float,default=1.)
parser.add_argument('--hold',type=int,default=0)
parser.add_argument('--recipe',type=Path,default=root/'动作参数.json')
args=parser.parse_args()
config=json.loads(args.recipe.read_bytes())
dest=root/'新建动作'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
build(config,dest,args.only,args.mirror,args.tempo,args.hold)
shutil.copyfile(args.recipe,dest/'动作参数.json')
print(dest)
