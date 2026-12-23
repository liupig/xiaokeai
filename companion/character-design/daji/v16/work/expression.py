from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
poses=[
 ('rest',0,{}),('soft',0,{'まばたき':.52}),('closed',0,{'まばたき':1}),('smile',0,{'にこり':1}),
 ('happy',0,{'笑い':1,'にこり':.65}),('closed45',43,{'まばたき':1}),('closed90',90,{'まばたき':1}),
 ('wink',0,{'ウィンク':1,'にこり':.34}),('speech',34,{'あ':.42,'にこり':.20}),('grin',45,{'にこり':1}),
 ('raised',-22,{'びっくり':.5}),('leftwink',-12,{'ウィンク右':1}),('soft45',47,{'まばたき':.6}),('seal',0,{'口閉じ':1}),('seal45',45,{'口閉じ':1}),('sleep',0,{'まばたき':1,'口閉じ':1}),('laugh',32,{'笑い':1,'にこり':.8,'あ':.35})]
if mode=='short':poses=poses[:6]+[poses[8],poses[13],poses[14]]
if mode=='clay':poses=poses[:5]+[poses[5]]
for name,angle,shape in poses:
 for morph in ['まばたき','笑い','にこり','ウィンク','ウィンク右','あ','びっくり','口閉じ']:key(morph,shape.get(morph,0))
 bpy.context.view_layer.update()
 take(('gray-' if mode=='clay' else 'mood-')+name,angle,261/130,792,676,20.46-46.5/130,-(86 if angle==90 else 55 if angle else 0)/130,count=9)
