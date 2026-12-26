from source_motion import *
import studio as st
import subprocess
import cv2
def sheet(times,name,span=1.4,count=10,size=144):
    raw,conf,scale=ref()
    if not (DIR27/'steps.mp4').exists():
        # Silent working crop, exactly one sample per frame of this VMD.
        ref_clip=DIR27.parent/st.catalog[21]['video']
        start=round(C['offset']*30)
        filters=f"trim=start_frame={start}:end_frame={start+len(raw)},setpts=PTS-STARTPTS,scale=432:768:flags=area,crop=432:432:0:336"
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(ref_clip),'-an','-vf',filters,
                        '-c:v','libx264','-crf','16',str(DIR27/'steps.mp4')],check=True)
    cap=cv2.VideoCapture(str(DIR27/'steps.mp4'))
    rows=[]
    for sec in times:
        fs=np.clip(np.rint(30*np.linspace(sec-span/2,sec+span/2,count)),0,len(raw)-1).astype(int)
        mid=int(np.mean(fs))
        top0=raw[fs,:,0,1].min();bottom0=raw[fs,:,3:,1].max()
        centerx=int(768*np.median(raw[fs,:,0,0]));centery=int(768*(top0+bottom0)*.5)-336
        side=max(120,round((bottom0-top0)*768*1.25))
        side=max(side,round(scale[mid]*1.35*768))
        side=min(432,side)
        x=int(np.clip(centerx-side//2,0,432-side));y=int(np.clip(centery-side//2,0,432-side))
        cells=[]
        cap.set(cv2.CAP_PROP_POS_FRAMES,int(fs[0]));ix=int(fs[0])-1
        for k in fs:
            while ix<k:ok,im=cap.read();ix+=1
            tile=cv2.resize(im[y:y+side,x:x+side],(size,size))
            cv2.putText(tile,f'{k/30:.2f}',(3,16),0,.44,(0,0,0),3)
            cv2.putText(tile,f'{k/30:.2f}',(3,16),0,.44,(95,255,255),1)
            cells.append(tile)
        rows.append(cv2.hconcat(cells))
    cv2.imwrite(str(DIR27/(name+'.jpg')),cv2.vconcat(rows),[cv2.IMWRITE_JPEG_QUALITY,94]);cap.release()
if __name__=='__main__':sheet([float(s) for s in sys.argv[2:]],sys.argv[1])
