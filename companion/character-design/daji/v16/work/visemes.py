from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
poses=[('a','あ',.8),('i','い',.8),('u','う',.8),('e','え',.8),('o','お',.8),('worried','困る',.7),('stern','怒り',.7),('startled','びっくり',.7),('recover','まばたき',0)]
for name,k,f in poses:
 key(k,f);bpy.context.view_layer.update()
 take('sound-'+name,0,261/130,620,529,20.46-46.5/130,0,count=7)
 key(k,0)
