# Camera-only twilight sea backdrop, packed linear image. Character reflections come from area lights.
def sky():
 nt=sc.world.node_tree;link=nt.links.new;add=nt.nodes.new
 out=nt.nodes.get('World Output')
 w,h=1080,1570;y,x=np.mgrid[0:h,0:w].astype('f');x/=w;y/=h
 a=np.random.default_rng(107)
 def grad(y,stops):
  v,c=zip(*stops);return np.stack([np.interp(y,v,k) for k in zip(*c)],-1)
 c=grad(y,[(0,(.014,.316,.391)),(.246,(.011,.139,.231)),(.503,(.174,.23,.42)),(.505,(2.02,.919,.537)),(.59,(1.441,.62,.501)),(.739,(.354,.293,.565)),(1,(.021,.07,.22))])
 def noise(n,m):
  q=a.normal(size=(n,m));i=x*(m-1);j=y*(n-1);k=i.astype(int);l=j.astype(int);u=i-k;v=j-l
  return (q[l,k]*(1-u)+q[l,k+1]*u)*(1-v)+(q[l+1,k]*(1-u)+q[l+1,k+1]*u)*v
 def glow(f,col):
  nonlocal c
  c+=f[:,:,None]*np.array(col)
 d=np.hypot((x-.861)*.689,y-.566)
 glow(np.exp(-d*8.45),(1.76,.618,.132));glow(np.exp(-(d/.042)**2),(2.56,1.27,.523))
 glow(np.clip((.0165-d)*1450,0,1),(15,10,4))
 cloud=noise(36,6)*.55+.25*noise(78,13)+.136*noise(164,36)
 glow(np.maximum(0,cloud-.2)*(y>.51)*np.exp(-abs(y-.645)*7),(1.28,.614,.361))
 for i in range(3):
  height=.487-.036*i+.036*(np.sin(14*x+i*3.7)+.4*np.cos(51*x-i*5.1)+.14*np.cos(121*x+i))*(np.minimum(1,abs(x-.861)*6))
  m=(y<height)&(y>.441-.035*i)
  c[m]=np.array([.173,.193,.331])*(1-i*.19)+np.exp(-abs(x[m]-.861)*8.4)[:,None]*[.585,.263,.136]
 wv=(noise(327,18)+noise(726,41)*.72+noise(161,19)*.44)
 water=y<.366
 glow(np.maximum(wv,0)*water*(.18+.73*(.366-y)),(.162,.617,.642))
 glow(np.exp(-((x-.86+.037*wv)/(.051+.195*(.513-y)))**2)*(y<.505)*np.maximum(wv+.17,0)**2,(1.56,.869,.316))
 for i in range(210):
  u=a.uniform();v=a.uniform(0,.403);r=a.uniform(.0005,.006)
  x0=max(0,int(u*w)-21);x1=min(w,int(u*w)+21);y0=max(0,int(v*h)-10);y1=min(h,int(v*h)+10);idx=np.s_[y0:y1,x0:x1]
  glowpt=np.exp(-((x[idx]-u)/r)**2-((y[idx]-v)/(.55*r))**2)
  c[idx]+=glowpt[:,:,None]*[1.9,2.4,2.32]
 im=bpy.data.images.new('Dusk • studio panorama',width=w,height=h,float_buffer=True,alpha=True)
 im.pixels.foreach_set(np.ascontiguousarray(np.dstack([c,np.ones_like(y)]),'f').ravel());im.pack()
 camnode=add('ShaderNodeTexCoord');camnode.location=(-950,-350)
 tex=add('ShaderNodeTexImage');tex.image=im;tex.location=(-705,-310);link(camnode.outputs['Window'],tex.inputs[0])
 plate=add('ShaderNodeBackground');plate.location=(-335,-265);link(tex.outputs[0],plate.inputs[0]);plate.inputs[1].default_value=.743
 a=add('ShaderNodeLightPath');a.location=(-361,446);m=add('ShaderNodeMixShader');m.location=(19,87);out.location=(320,120)
 link(a.outputs[0],m.inputs[0]);link(bg.outputs[0],m.inputs[1]);link(plate.outputs[0],m.inputs[2]);link(m.outputs[0],out.inputs[0]);sc.render.film_transparent=False
