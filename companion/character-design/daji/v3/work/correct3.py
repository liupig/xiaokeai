for name,k,p,f,W,uv,n,K in parts:
 if name=='Torso':
  x,y,z=p.T
  z+=.078*np.exp(-(x/.075)**2-((y-14.25)/.128)**2)*sm(.2,-.71,z)
