def breeze():
 # local shape keys leave the neutral version in the studio file untouched
 for o in list(sc.objects):
  if o.type!='MESH':continue
  isHair=o.name.startswith(('03 Hair·Cascade','03 Hair·Nape wave','03 Hair·Temple','03 Hair·Down curl'))
  isSilk=o.name.startswith(('07 Veil·Fall','07 Veil·Edge','07 Veil·Hem','07 Veil·Filigree','07 Veil·Vine','07 Veil·Embroidery'))
  if not (isHair or isSilk):continue
  v=np.empty(len(o.data.vertices)*3,dtype='f');o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)/.08
  x,z,y=v.T;X=x.copy();Y=y.copy()
  if isHair:
   t=np.clip((20.15-y)/5.14,0,1.17)
   x+=(-1.97*t**1.54+np.sin(1.94*t+z*1.367)*t*.892)+np.tanh(X*2)*t*1.095
   y+=t**1.98*(.882+.365*np.sin(X*4.3+z*2.7))
   z+=t**1.62*.325
   if o.name.startswith(('03 Hair·Temple','03 Hair·Down curl')):
    t=np.clip((20.18-Y)/2.295,0,1)
    z[:]=np.minimum(z,-.735-.902*t**1.67)
    x[:]=X+np.sign(X)*.236*t-.218*t*t
    y[:]=Y+.127*t
  if isSilk:
   t=np.clip((13.18-y)/9.86,0,1.13);f=np.where(X>0,1.,.281)
   x+=f*t**1.32*(5.452+.444*np.cos(Y*1.48))
   y+=f*t*t*3.128
   z+=t*.844*np.sin(Y*1.37)+.518*t
  o.shape_key_add(name='Basis');q=o.shape_key_add(name='Sea breeze');q.data.foreach_set('co',np.ascontiguousarray(v*.08,'f').ravel());q.value=1.
 morph('まばたき',.115)
