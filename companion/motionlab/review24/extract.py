"""Measure body, feet and fingers from local video-only dance references."""
from pathlib import Path
import json,sys,time,subprocess as sp
import cv2, numpy as np
root=Path(__file__).resolve().parents[1]/'out'
wd=root/'v24'
lib=root/'v14'
mode=sys.argv[1]
if mode=='rt':
 sys.path.insert(0,str(lib/'ortgpu'))
 import onnxruntime as ort
 opt=ort.SessionOptions();opt.enable_mem_pattern=False;opt.intra_op_num_threads=2;opt.log_severity_level=3
 net=ort.InferenceSession(str(lib/'net.onnx'),sess_options=opt,providers=['DmlExecutionProvider','CPUExecutionProvider'])
 name=net.get_inputs()[0].name
 _,_,H,W=net.get_inputs()[0].shape
elif mode=='mp':
 sys.path.insert(0,str(lib/'deps'))
 import mediapipe as mp
 v=mp.tasks.vision
 opt=v.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(lib/'pose.task')),running_mode=v.RunningMode.VIDEO,min_pose_detection_confidence=.34,min_pose_presence_confidence=.34,min_tracking_confidence=.38)
cv2.setNumThreads(1)
def read(n):
 cfg=json.loads(Path(__file__).with_name('sources.json').read_bytes())[n]
 (wd/n).mkdir(exist_ok=True,parents=True)
 (wd/n/'config.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
 src=root/('v'+str(cfg.get('pool',20)))/'ref'/(cfg['bv']+'.mp4')
 if not cfg.get('solo'):raise ValueError('Only screened solo takes are allowed')
 if cfg.get('follow') or cfg.get('bottom'):raise ValueError('No group or mirror crop')
 assert json.loads(src.with_suffix('.json').read_bytes())['page']==cfg.get('page',1)
 from guard import confirm
 confirm(cfg,src,wd/'screen.json',n)
 st=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,duration,codec_type','-of','json',str(src)]))['streams']
 assert len(st)==1 and st[0]['codec_type']=='video'
 w=st[0]['width'];h=st[0]['height']
 sy=800; sx=2*round(w/h*sy/2)
 dh=min(cfg.get('end',float(st[0]['duration'])),float(st[0]['duration']))
 count=int(np.floor(dh*15))
 opts=['ffmpeg','-loglevel','fatal','-threads','4','-i',str(src),'-an','-vf',f'fps=15,scale={sx}:{sy}','-pix_fmt','bgr24','-f','rawvideo','-frames:v',str(count),'pipe:1']
 out=[];t=time.time()
 if mode=='mp':det=v.PoseLandmarker.create_from_options(opt)
 # First isolate the chosen person, then follow the midpoint between the hips and the shoulders.
 l,r=cfg.get('span',[0.,1.])
 guided=mode=='mp' and cfg.get('follow',False)
 if guided and (wd/n/'rt.npy').exists():guide=np.load(wd/n/'rt.npy')
 elif guided:guide=None
 start=round(l*sx);end=round(r*sx)
 center=cfg['x']*sy-start
 span=cfg['size']*sy
 near=cfg['y']*sy
 with sp.Popen(opts,stdout=sp.PIPE,bufsize=2**22) as pipe:
  for k in range(count):
   raw=pipe.stdout.read(sx*sy*3)
   if len(raw)!=sx*sy*3:break
   if k < int(cfg.get('skip',0)*15):
    out.append(np.zeros((133,3)) if mode=='rt' else np.full((33,7),np.nan))
    continue
   if cfg.get('zoom'):
    span=sy*np.interp(k/15,*zip(*cfg['zoom']))
   if cfg.get('vertical'):
    near=sy*np.interp(k/15,*zip(*cfg['vertical']))
   im=np.frombuffer(raw,np.uint8).reshape(sy,sx,3)[:,start:end]
   if cfg.get("top"):
    im=im.copy()
    im[:round(cfg["top"]*sy)]=108
   if cfg.get('bottom'):
    im=im.copy();im[round(cfg['bottom']*sy):]=108
   if mode=='rt':
    if 'guide' in cfg:
     center=sy*np.interp(k/15,*zip(*cfg['guide']))-start
    scale=H/span
    M=np.array([[scale,0,W/2-scale*center],[0,scale,H/2-scale*near]])
    small=cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(108,108,108))
    inp=(small[:,:,::-1].astype(np.float32)-np.float32([123.675,116.28,103.53]))/np.float32([58.395,57.12,57.375])
    u,vv=net.run(None,{name:np.ascontiguousarray(inp.transpose(2,0,1)[None])})
    xx=(u[0].argmax(axis=-1)*W/u.shape[-1]-W/2)/scale+center
    yy=(vv[0].argmax(axis=-1)*H/vv.shape[-1]-H/2)/scale+near
    score=np.minimum(u[0].max(axis=-1),vv[0].max(axis=-1))
    out.append(np.c_[(xx+start)/sy,yy/sy,score])
    if np.mean(score[[5,6,11,12]])>2.4:
     center+=np.clip(.38*(xx[[5,6,11,12]].mean()-center),-span*.04,span*.04)
    bound=cfg.get('pad',2)
    center=np.clip(center,sy*(cfg['x']-bound)-start,sy*(cfg['x']+bound)-start)
   elif mode=='mp':
    if guided:
     cx=round(np.mean(guide[min(k,len(guide)-1),11:13,0])*sy) if guide is not None else round(sy*cfg['x'])
     cx=round(np.clip(cx,(cfg['x']-cfg['pad'])*sy,(cfg['x']+cfg['pad'])*sy))
     half=round((cfg['early_width'] if k<105 and 'early_width' in cfg else cfg['width'])*sy*.5)
     if cfg.get('width_keys'):
      half=round(.5*sy*np.interp(k/15,*zip(*cfg['width_keys'])))
      cx=round(np.clip(cx,half,sx-half))
     start=cx-half;end=cx+half
     im=np.frombuffer(raw,np.uint8).reshape(sy,sx,3)[:,start:end].copy()
     if cfg.get('bottom'):im[round(cfg['bottom']*sy):]=108
    sm=cv2.resize(im,(round(im.shape[1]*.68),544))
    result=det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(sm,cv2.COLOR_BGR2RGB)),round(k*1000/15))
    if result.pose_landmarks:
     out.append([[p.x*(end-start)/sy+start/sy,p.y,p.z,p.visibility,z.x,z.y,z.z] for p,z in zip(result.pose_landmarks[0],result.pose_world_landmarks[0])])
    else:out.append(np.full((33,7),np.nan))
   if k%500==0:print(mode,n,k,count,round(time.time()-t,2),flush=True)
 if mode=='mp':det.close()
 a=np.array(out)
 print('done',n,len(a),round(time.time()-t,2),np.isnan(a[:,0,0]).sum(),flush=True)
 assert len(a)>=count-1
 np.save(wd/n/(mode+'.npy'),a)
for number in sys.argv[2:]:read(number)
