def wind():
 for o in list(sc.objects):
  if o.type!='MESH':continue
  locks=o.name.startswith(('03 Hair·Cascade','03 Hair·Nape wave','03 Hair·Temple','03 Hair·Down curl','03 Hair·Flyaway'))
  fabric=o.name.startswith(('07 Veil·Fall','07 Veil·Edge','07 Veil·Hem','07 Veil·Filigree','07 Veil·Vine','07 Veil·Embroidery'))
  if not (locks or fabric):continue
  v=np.empty(len(o.data.vertices)*3,dtype='f');o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)/.08
  x,z,y=v.T;X=x.copy();Y=y.copy();Z=z.copy()
  if locks:
   t=np.clip((20.6-y)/5.27,0,1.36)
   x+=-4.25*t**1.35+np.sin(7*t+Z*.7+X*.38)*t*.51+np.tanh(X*2)*t*.82
   y+=t**1.81*(.94+.3*np.sin(X*1.4+z*1.2))
   z+=t**1.62*.397
   if o.name.startswith(('03 Hair·Temple','03 Hair·Down curl')):
    t=np.clip((20.29-Y)/2.287,0,1.02)
    z[:]=np.minimum(Z,-.995-1.645*t**1.414)
    x[:]=X+.18*t**2+.264*np.sin(t*5.4)+.21*t*(X<0)-.1*t*(X>0)
    x[:]+=np.sign(X)*.286*np.exp(-((Y-19.81)/.427)**2)
    y[:]=Y+.072*t
   if o.name.startswith('03 Hair·Flyaway'):x[:]=X+np.sign(X)*.217
  if fabric:
   t=np.clip((13.21-y)/9.81,0,1.31);u=(X>0)
   x+=np.where(u,7.58*t**1.031+.854*t*np.sin(Y*1.99),-.836*t-.843*np.sin(t*4.12))
   y+=np.where(u,4.493*t**1.396+.443*t*np.cos(Y*2.2),.667*t*t)
   z+=t*1.106*np.sin(Y*1.311+Z)+np.where(u,-2.75*t,-2.101*t)
  o.shape_key_add(name='Basis');q=o.shape_key_add(name='Sea breeze');q.data.foreach_set('co',np.ascontiguousarray(v*.08,'f').ravel());q.value=1.
