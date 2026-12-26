"""Publish one cover in its own catalog. No media is copied from the reference."""
import base64, hashlib, json, subprocess, argparse, shutil
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d,median_filter

HERE=Path(__file__).resolve().parent
WORK=HERE.parent/'out/v14'
LIB=HERE.parents[1]/'artifacts/热门舞蹈复现-14'
RENDER=WORK/'renders/hd'
def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def site():
    motion=WORK/'clips/1.vmd'
    row,=json.loads((WORK/'clips/index.json').read_bytes())
    assert row['sha256']==hashlib.sha256(motion.read_bytes()).hexdigest()
    assert (row['start'],row['stop'],row['frames'])==(204,2174,1970)
    meta=dict(key='001',title='琵琶曲 · 加强版',group='热门舞蹈翻跳',hash=row['sha256'],
              frames=1970,fps=30,src='审片素材/正面.mp4',alt='审片素材/斜侧面.mp4',
              file='舞蹈VMD/琵琶曲·加强版·翻跳.vmd',source='https://www.bilibili.com/video/BV1m3Yx6iEnQ/',
              sourceFrames=[204,2174],author='-小D-biu',credits=['佳万贯','Lucky叮当','蟹不rou'])
    for folder in ['审片素材','舞蹈VMD']:(LIB/folder).mkdir(parents=True,exist_ok=True)
    shutil.copyfile(motion,LIB/meta['file'])
    write(LIB/'审片素材/片单.json',[meta])
    # Only draw joints. Exclude face landmarks and the final fade to black.
    data=np.load(WORK/'rt.npy')[np.minimum(np.arange(204,2174),2166)-180]
    coords=data[:,[0,*range(5,23),*range(91,133)],:2]
    xy=gaussian_filter1d(median_filter(coords,size=(3,1,1),mode='nearest'),1.05,axis=0,mode='nearest')
    assert xy.shape==(1970,61,2) and np.isfinite(xy).all()
    raw=base64.b64encode(np.rint(xy*2).astype('<i2').tobytes()).decode()
    page=(HERE/'index.html').read_text('utf8').replace('__TRACK__',raw).replace('__CLIP__',json.dumps(meta,ensure_ascii=False))
    (LIB/'动作审片.html').write_text(page,encoding='utf8')
    shutil.copyfile(HERE/'来源说明.txt',LIB/'来源说明.txt')
    return meta
def videos(meta):
    facts=json.loads((RENDER/'facts.json').read_bytes())
    assert facts['hash']==meta['hash'] and len(facts['trace'])==1971
    for view,key in [('frame','src'),('side','alt')]:
        output=LIB/meta[key]
        assert all((RENDER/f'{view}{i}.jpg').is_file() for i in range(1970))
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','30','-i',str(RENDER/(view+'%d.jpg')),
            '-frames:v','1970','-an','-vf','scale=out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast',
            '-crf','15','-threads','8','-g','15','-movflags','+faststart',str(output)],check=True)
        probe=subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(output)])
        video,=json.loads(probe)['streams']
        assert (video['codec_name'],video['width'],video['height'],video['nb_frames'],video['avg_frame_rate'])==('h264',1080,1080,'1970','30/1')
        print(output,video['duration'],output.stat().st_size,flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--html-only',action='store_true')
    args=parser.parse_args()
    meta=site()
    if not args.html_only:videos(meta)
