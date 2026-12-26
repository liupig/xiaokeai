"""Screen an entire silent frame for competing bodies BEFORE the solo crop."""
from pathlib import Path
import sys,numpy as np,json,cv2,subprocess,hashlib
HERE=Path(__file__).resolve().parent
out=HERE.parent/'out'
sys.path.insert(0,str(out/'v14/deps'))
import mediapipe as mp
v=mp.tasks.vision
def evaluate(det,src,lo,hi,i):
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','json',str(src)]))['streams']
    if streams!=[{'codec_type':'video'}]:raise ValueError('Expected one silent video stream')
    cap=cv2.VideoCapture(str(src))
    found=[];thumbs=[]
    try:
        for sec in np.linspace(lo+.25,hi-.25,24):
            cap.set(cv2.CAP_PROP_POS_MSEC,sec*1000)
            ok,frame=cap.read()
            if not ok:raise ValueError((src,sec))
            h,w=frame.shape[:2];fac=min(152/w,94/h)
            small=cv2.resize(frame,(int(w*fac),int(h*fac)),interpolation=cv2.INTER_AREA)
            tile=np.zeros((96,154,3),np.uint8)
            x=(154-small.shape[1])//2;tile[:small.shape[0],x:x+small.shape[1]]=small
            thumbs.append(tile)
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
    indices=[0,4,9,14,19,23]+sorted(set(range(24))-{0,4,9,14,19,23},key=lambda k:-found[k][1])[:2]
    row=cv2.hconcat([thumbs[k] for k in indices])
    cv2.putText(row,str(i),(4,19),0,.55,(0,255,255),2)
    cv2.imwrite(str(out/'v25'/f'film{i}.jpg'),row)
    return dict(width=w,height=h,sha=hashlib.sha256(src.read_bytes()).hexdigest(),samples=found,competing=sum(k>1 for _,k in found),single=sum(k==1 for _,k in found))
def main():
    opt=v.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(out/'v14/pose.task')),running_mode=v.RunningMode.IMAGE,num_poses=6,min_pose_detection_confidence=.30,min_pose_presence_confidence=.43)
    records={}
    with v.PoseLandmarker.create_from_options(opt) as det:
        cc=json.loads((HERE.parents[1]/'artifacts/舞蹈关节精修-22/审片素材/片单.json').read_bytes())
        for c in cc[:24]:
            i=c['id']
            try:
                row=evaluate(det,out/c['video'],c['offset'],c['offset']+c['frames']/30,i)
                records[str(i)]=row
                print(i,c['title'],row['competing'],row['single'],flush=True)
                (out/'v25/screen.json').write_text(json.dumps(records,indent=1),'utf8')
            except Exception as e: print(i,e,flush=True)
    for j in (1,9,17):
        rows=[cv2.imread(str(out/'v25'/f'film{i}.jpg')) for i in range(j,j+8)]
        cv2.imwrite(str(out/'v25'/f'films{j}.jpg'),cv2.vconcat([a for a in rows if a is not None]))
if __name__=='__main__':main()
