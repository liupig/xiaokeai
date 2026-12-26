"""Screen an entire silent frame for competing bodies BEFORE the solo crop."""
from pathlib import Path
import sys,numpy as np,json,cv2,subprocess,hashlib
HERE=Path(__file__).resolve().parent
out=HERE.parent/'out'
sys.path.insert(0,str(out/'v14/deps'))
import mediapipe as mp
v=mp.tasks.vision
def evaluate(det,src,lo,hi):
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','json',str(src)]))['streams']
    if streams!=[{'codec_type':'video'}]:raise ValueError('Expected one silent video stream')
    cap=cv2.VideoCapture(str(src))
    found=[]
    try:
        for sec in np.linspace(lo+.25,hi-.25,24):
            cap.set(cv2.CAP_PROP_POS_MSEC,sec*1000)
            ok,frame=cap.read()
            if not ok:raise ValueError((src,sec))
            im=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
            people=det.detect(im).pose_landmarks
            centers=[]
            for person in people:
                torso=np.array([(person[j].x,person[j].y,person[j].visibility) for j in [11,12,23,24]])
                x,y=torso[:,:2].mean(0);span=np.linalg.norm(torso[2:,:2].mean(0)-torso[:2,:2].mean(0))
                if torso[:,2].mean()<.48 or span<.046 or not (0<x<1 and -.05<y<1.08):continue
                if any(np.hypot(x-px,y-py)<.032 for px,py in centers):continue
                centers.append((x,y))
            found.append([round(float(sec),2),len(centers)])
    finally:cap.release()
    return dict(sha=hashlib.sha256(src.read_bytes()).hexdigest(),samples=found,competing=sum(k>1 for _,k in found),single=sum(k==1 for _,k in found))
from guard import check
def main():
    opt=v.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(out/'v14/pose.task')),running_mode=v.RunningMode.IMAGE,num_poses=6,min_pose_detection_confidence=.30,min_pose_presence_confidence=.43)
    records={}
    with v.PoseLandmarker.create_from_options(opt) as det:
        for ver in [24,23]:
            config=json.loads((HERE.parent/f'review{ver}/sources.json').read_bytes())
            takes=json.loads((HERE.parent/f'review{ver}/takes.json').read_bytes())
            for k,c in config.items():
                if ver==23 and int(k) not in (2,3,5,7):continue
                src=out/f"v{c.get('pool',20)}/ref"/(c['bv']+'.mp4')
                row=evaluate(det,src,takes[k]['start'],takes[k]['last'])
                records[f'{ver}-{k}']=row
                print(ver,k,c['title'],row['competing'],row['single'],flush=True)
    (out/'v24/screen.json').write_text(json.dumps(records,ensure_ascii=False,indent=1),'utf8')
    for k,c in json.loads((HERE/'sources.json').read_bytes()).items():check(c,records['24-'+k])
if __name__=='__main__':main()