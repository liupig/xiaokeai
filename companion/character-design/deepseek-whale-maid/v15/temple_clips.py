"""Sew the two ear bows onto the fan-shaped fins shown in the front/profile views."""
import bpy
import numpy as np

def material(name,rgb,rough,metal):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=rough;shader.inputs['Metallic'].default_value=metal
    return mat,shader

def make_clips(group,cap):
    for ob in bpy.context.scene.objects:
        if ob.name.startswith(('18_Fin_ribbon','宝蓝耳结')):
            ob['着装可见']=ob['试衣可见']=False
            ob.hide_render=True;ob.hide_set(True)
    m=np.array(cap.matrix_world)
    # Gather only the ends of the old headband behind each new clasp.
    for name in ('前倾褶边发箍','发箍缎面包边'):
        ob=bpy.data.objects[name];mw=np.array(ob.matrix_world)
        q=np.array([v.co[:] for v in ob.data.vertices])@mw[:3,:3].T+mw[:3,3]
        f=np.clip((1.725-q[:,2])/.031,0,1);f=f*f*(3-2*f)
        q[:,0]+=f*(np.sign(q[:,0])*.089-q[:,0])*.86
        q[:,1]+=f*(.040-q[:,1])*.75
        q[:,2]+=.004*f
        ob.data.vertices.foreach_set('co',((q-mw[:3,3])@np.linalg.inv(mw[:3,:3]).T).astype('f').ravel())
        ob.data.update()
    def grid(name,xyz,mat,uv=None):
        h,w=xyz.shape[:2];ids=np.arange(h*w).reshape(h,w)
        faces=np.stack((ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]),-1).reshape(-1,4)
        local=(xyz.reshape(-1,3)-m[:3,3])@np.linalg.inv(m[:3,:3]).T
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(local.tolist(),[],faces.tolist())
        mesh.materials.append(mat)
        if uv is not None:mesh.uv_layers.new().data.foreach_set('uv',uv.reshape(-1,2)[faces].astype('f').ravel())
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool));mesh.update()
        o=bpy.data.objects.new(name,mesh);group.objects.link(o)
        o.parent=cap.parent;o.parent_type=cap.parent_type;o.parent_bone=cap.parent_bone
        o.matrix_parent_inverse=cap.matrix_parent_inverse.copy()
        o['着装可见']=o['试衣可见']=True
    fin,sh=material('耳鳍 · 冰蓝鳍膜',(.17,.33,.68),.30,.055)
    h,w=256,512
    along,across=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')
    rim=np.clip((along-.43)/.57,0,1)**1.35
    root=np.array([51,65,161]);tip=np.array([129,197,253])
    color=root+(tip-root)*rim[...,None]
    veins=across*5+.09*np.sin(along*4+across*3)
    ribs=np.exp(-(np.sin(np.pi*veins)/.16)**2)*(.16+.48*along)
    fiber=(.5+.5*np.cos(2*np.pi*(across*76+along*.53)))**5
    color+=ribs[...,None]*np.array([39,41,38])+fiber[...,None]*np.array([12,16,19])
    color+=16*np.exp(-((along-.98)/.047)**2)[...,None]
    pixels=np.ones((h,w,4),'f');pixels[:,:,:3]=np.clip(color/255.,0,1)
    im=bpy.data.images.new('耳鳍 · 放射状鳍纹',w,h,alpha=True)
    im.pixels.foreach_set(pixels.ravel());im.update();im.pack()
    tex=fin.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im
    fin.node_tree.links.new(tex.outputs['Color'],sh.inputs['Base Color'])
    satin,_=material('耳结 · 湖蓝缎带',(.024,.23,.55),.31,.10)
    knot,_=material('耳结 · 收束结心',(.38,.30,.23),.28,.48)
    for side in (-1,1):
        label='左' if side<0 else '右'
        anchor=np.array([side*.099,.036,1.690+.0006*side])
        # Each ray runs from the fastening to a hand-traced point on the edge.
        stops=[(0,96,212,191),(.12,109,220,207),(.23,119,235,217),
               (.27,122,238,211),(.43,132,256,223),(.48,136,260,217),
               (.65,149,279,226),(.70,155,283,220),(.85,172,307,224),(1,190,338,228)]
        s,t=np.meshgrid(np.linspace(0,1,25),np.linspace(0,1,97),indexing='ij')
        v=np.asarray(stops)
        coords=np.stack([np.interp(t,v[:,0],col) for col in v.T[1:]],-1)
        ends=np.stack([side*(coords[...,0]*.000903+.0025*(1-t)),-.024+(coords[...,1]-143)*.00073,
                       1.658-(coords[...,2]-193)*.000815],-1)
        fan=anchor+(ends-anchor)*(.018+.982*s[...,None])
        camber=np.sin(np.pi*s)
        fan[...,0]+=side*camber*(.009+.0016*np.cos(t*9*np.pi)*s)
        fan[...,1]-=.0025*camber
        fan[...,2]+=camber*(.0028+.003*t+.0013*np.cos(t*9*np.pi))
        grid('鬓侧鲸鳍 · '+label,fan,fin,np.stack((t,s),-1))
        axis=np.array([side*.49,.868,.075]);up=np.array([-side*.035,-.065,.997])
        normal=np.cross(axis,up)*side
        for sign in (-1,1):
            s,vv=np.meshgrid(np.linspace(0,1,41),np.linspace(-1,1,17),indexing='ij')
            r=(1-np.cos(2*np.pi*s))*.5
            width=.0020+.0082*r**.85
            along=sign*(.0016+r*(.0233-.0012*vv**2))
            rise=vv*width+r*(.0016+.0011*sign)
            fold=.001+.0051*np.sin(2*np.pi*s)+.0032*np.cos(np.pi*vv*1.55+.45*sign)*np.sin(r*np.pi*.84)
            xyz=anchor+axis*along[...,None]+up*rise[...,None]+normal*fold[...,None]
            grid('鬓侧缎带 · '+label+str(sign),xyz,satin)
        la,lo=np.meshgrid(np.linspace(-np.pi/2,np.pi/2,13),np.linspace(0,2*np.pi,27),indexing='ij')
        button=anchor+normal*.003+axis*(.0031*np.cos(la)*np.sin(lo))[...,None]+up*(.0038*np.sin(la))[...,None]+normal*(.0030*np.cos(la)*np.cos(lo))[...,None]
        grid('鬓侧结心 · '+label,button,knot)
