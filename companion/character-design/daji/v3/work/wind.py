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
   x+=-3.07*t**1.161+np.sin(6.85*t+Z*.66+X*.388)*t*.614+np.tanh(X*1.6)*t*.55
   y+=t**1.81*(1.308+.311*np.sin(X*.77+z*.816))
   z+=t**1.62*.397
   if o.name.startswith(('03 Hair·Temple','03 Hair·Down curl')):
    t=np.clip((20.29-Y)/2.287,0,1.02)
    z[:]=.511*Z-.436-1.113*t**1.237
    x[:]=X+.146*np.sin(t*4.5)-.19*t**2+.25*t*(X<0)+.074*t*(X>0)
    x[:]+=np.sign(X)*.077*np.exp(-((Y-19.81)/.427)**2)
    y[:]=Y+.259*t-.492*t*(X<0)
   if o.name.startswith('03 Hair·Flyaway'):x[:]=X+np.sign(X)*.217
  if fabric:
   t=np.clip((13.21-y)/9.81,0,1.31);u=(X>0)
   x+=np.where(u,7.58*t**1.031+.854*t*np.sin(Y*1.99),-.836*t-.843*np.sin(t*4.12))
   y+=np.where(u,4.493*t**1.396+.443*t*np.cos(Y*2.2),.667*t*t)
   z+=t*1.106*np.sin(Y*1.311+Z)+np.where(u,-2.75*t,-2.101*t)
  o.shape_key_add(name='Basis');q=o.shape_key_add(name='Sea breeze');q.data.foreach_set('co',np.ascontiguousarray(v*.08,'f').ravel());q.value=1.
