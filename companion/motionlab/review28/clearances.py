from floor28 import *
def distances(key):
 q,p,_=readmotion(key);z,w=positions(q,p);n=len(p)
 def segment(a,b,steps=12):
  t=np.linspace(0,1,steps)[None,:,None]
  return a[:,None]*(1-t)+b[:,None]*t
 def diff(x,y):return norm(x[:,:,None]-y[:,None]).min((1,2))
 m={}
 for s in sides:
  o=z[s+'足首'];r=w[s+'足首']
  m[s+'鞋']=np.stack([o+r.apply(t) for t in [[0,-.07,-.03],[0,-.09,.03],[0,-.095,.09],[0,-.1,.144]]],1)
  m[s+'手']=np.stack([z[s+k] for k in ('手首','人指１','人指先','小指１','小指先','中指１','中指先')],1)
  m[s+'前臂']=segment(z[s+'ひじ'],z[s+'手首'])
  m[s+'小腿']=segment(z[s+'ひざ'],o)
  m[s+'大腿']=segment(z[s+'足'],z[s+'ひざ'])
 tests=[('右鞋','左鞋'),('右鞋','左小腿'),('左鞋','右小腿'),('右小腿','左小腿'),('右手','左手')]
 for s in sides:
  for k in sides:
   tests.extend((s+'手',k+label) for label in ('小腿','大腿'))
   tests.append((s+'前臂',k+'大腿'))
 for a,b in tests:
  d=diff(m[a],m[b])*1000
  if d.min()<130:print(a,b,round(d.min(),1),d.argmin(),round(d[112],1))
if __name__=='__main__':
 for k in ('124','264'):print(k);distances(k)
