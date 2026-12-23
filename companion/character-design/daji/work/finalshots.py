exec((work/'hero.py').read_text('utf8'))
exec((work/'backdrop.py').read_text('utf8'))
sc.render.use_persistent_data=True
sc.cycles.samples=14
camera(0,24.58,(-.93,11.21,0),1000,1640)
sc.render.filepath='//review/Daji-studio.png'
save('Daji')
for az,n,cen in [(0,'front',(-.93,11.21,0)),(90,'side',(0,11.21,1.77)),(180,'back',(.93,11.21,0)),(32,'quarter',(0,11.21,.93))]:
 camera(az,24.58,cen,900,1510);render('final-'+n)
sc.cycles.samples=12
for n,az,h,t,w,height in [
 ('face',0,4.51,(0,21.037,0),892,912),('profile',90,4.51,(0,21.037,0),892,912),('bun',180,4.51,(0,21.037,0),892,912),
 ('iris',4,1.05,(.361,20.301,-1),800,510),('pin',12,2.052,(1.325,21.409,-.8),744,738),('choker',-15,2.22,(0,19.425,0),704,538),
 ('bodice',0,4.001,(0,17.381,0),883,803),('moon',-7,1.67,(0,16.272,-1.98),687,672),
 ('hip',-14,2.742,(-1.479,12.827,-1.04),745,667),('cuff',-17,1.83,(3.491,12.998,-.148),676,654),
 ('ankle',22,2.464,(1.42,1.12,.037),670,766),('veil',0,11.986,(0,8.428,0),718,1060),
 ('tail',-24,9.685,(-3.55,9.205,3.97),864,1008),('fur',-11,2.268,(-4.433,5.556,3.08),727,704),('hair',180,9.98,(0,18.828,0),726,1088)]:
 camera(az,h,t,w,height);render('detail-'+n)
exec((work/'breeze.py').read_text('utf8'))
modelpose();breeze();sunset();sky()
camera(13,16.163,(-.392,15.387,0),1080,1570,.104)
sc.cycles.samples=24;sc.render.filepath='//review/Daji-sunset.png'
save('Daji-sunset');render('Daji-sunset')
