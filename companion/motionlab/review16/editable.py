"""Independently reproduce each of the eight new VMDs, without any reference media."""
from video import WD,HERE,LIB
import json,zipfile,shutil,subprocess as sp,numpy as np,sys,hashlib,tempfile
from pathlib import Path

def editable():
    orig=HERE.parent/'originals'
    read=lambda p:p.read_text(encoding='utf8')
    pkg=LIB/'动作工程-16.zip'
    with tempfile.TemporaryDirectory(dir=WD) as folder:
        work=Path(folder)
        def write(name,s):(work/name).write_text(s,encoding='utf8')
        write('motion.py',read(HERE/'motion.py').replace("HERE.parent/'out/v16'/str(ID)","HERE/'data'/str(ID)").replace("sys.path[:0]=[str(HERE.parent/'originals'),str(HERE.parent/'originals/revision13')]",""))
        write('rig.py',read(orig/'rig.py').replace('from lower import lower_body','').replace('leg_solver=lower_body','leg_solver=None'))
        write('dance.py',read(orig/'revision13/dance.py').split('def compile_dance(')[0])
        for name in ['takes.json','arms.py']:shutil.copyfile(HERE/name,work/name)
        for k in range(8,16):
            src=WD/str(k)
            dest=work/'data'/str(k);dest.mkdir(parents=True)
            for name in ['rt','mp','fit0','fit1','corrections']:
                a=np.load(src/(name+'.npy'))
                if name=='rt':a[:,23:91]=0
                if name=='mp':a[:,:,1:4]=0
                np.save(dest/(name+'.npy'),a)
            shutil.copyfile(src/'config.json',dest/'config.json')
        write('重建说明.txt','''小可爱翻跳 16　动作工程
用 Python 3.12 安装 numpy、scipy。解压后，在工程目录运行 python arms.py 8 重新生成第一支舞。
将编号改为 9 至 15 可以重建其他舞目，输出写入 data/clips。舞目顺序和实际视频署名见来源与适配。
motion.py 控制重心、腿与转身，arms.py 控制手臂和手指。takes.json 记录转身时点和遮挡修复区间。
包含姿态测量、拟合与修正参数。未附原始人像、视频、模型、音乐或训练权重。
''')
        shutil.copyfile(LIB/'来源与适配.txt',work/'来源与适配.txt')
        with zipfile.ZipFile(pkg,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for f in sorted(work.rglob('*')):
                if f.is_file():z.write(f,f.relative_to(work).as_posix())
        with zipfile.ZipFile(pkg) as z:assert z.testzip() is None
        for k in range(8,16):
            sp.run([sys.executable,'-X','utf8','arms.py',str(k)],cwd=work,stdout=sp.DEVNULL,check=True)
            assert (work/'data/clips'/f'{k}.vmd').read_bytes()==(WD/'clips'/f'{k}.vmd').read_bytes()
            print(k,'exact',flush=True)
if __name__=='__main__':editable()
