import numpy as np

def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def inset(points):
    x, y, z = points.T
    rear = ease((-.46-z)/.48)
    low = ease((21.20-y)/.90)
    weight = rear * low
    return np.stack((-.13*(x-.015)*weight, .025*weight, -.20*(z+.4)*weight), axis=-1)




def backing(xyz):
    """Inset undercoat between the solid scalp and the separate nape hairs."""
    clumps=np.array_split(xyz,73)
    sheet=np.stack([c.mean(0) for c in clumps],axis=1)
    u=np.linspace(0,1,len(clumps))
    phi=(2*u-1)*1.49
    sheet[:,:,0]-=.018*np.sin(phi)
    sheet[:,:,2]+=.018*np.cos(phi)
    t=np.linspace(0,1,sheet.shape[0])
    uv=np.stack(np.broadcast_arrays(u[None,:],t[:,None]),axis=-1)
    normals=np.cross(np.gradient(sheet,axis=1),np.gradient(sheet,axis=0))
    normals/=np.maximum(1e-12,np.linalg.norm(normals,axis=-1,keepdims=True))
    index=np.arange(len(u)*len(t)).reshape(len(t),len(u))
    faces=np.stack([index[:-1,:-1],index[:-1,1:],index[1:,1:],index[:-1,:-1],index[1:,1:],index[1:,:-1]],axis=-1)
    return sheet.reshape(-1,3),normals.reshape(-1,3),uv.reshape(-1,2),faces.reshape(-1,3)
