"""Tailored overlays for the linked body's fitted pose; dimensions are in Blender metres."""
import bpy, math
import numpy as np
from mathutils import Vector,Matrix
from math import pi

def tailor(collection,rig,torso,feet):
    def paint(name,col,metal=0,rough=.45):
        m=bpy.data.materials.new(name);m.use_nodes=True
        p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1)
        p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
        return m
    navy=paint('墨蓝缎面',(.031,.028,.133),.14,.28)
    shoe=paint('海蓝漆皮',(.029,.025,.104),.48,.21)
    pearl=paint('暖白蕾丝',(.76,.70,.82),.04,.44)
    gold=paint('淡金扣',(.76,.45,.17),.72,.24)
    blue=paint('蓝晶石',(.025,.26,.72),.54,.17)
    sole=paint('深色鞋底',(.023,.017,.039),.10,.37)
    hair=paint('蓝发 · 刘海与发梢',(.065,.09,.34),.13,.37)
    def attach(ob,bone):
        # Inverse bind in the approved standing pose.
        rest=rig.pose.bones[bone].matrix.copy()
        ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone
        tail=Matrix.Translation((0,rig.data.bones[bone].length,0))
        ob.matrix_parent_inverse=(rest@tail).inverted()
    def surface(name,X,Y,Z,mat,bone,uvpaint=False):
        X,Y,Z=np.broadcast_arrays(X,Y,Z);h,w=X.shape
        xyz=np.stack([X,Y,Z],-1).reshape(-1,3)
        idx=np.arange(h*w).reshape(h,w)
        faces=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
        me=bpy.data.meshes.new(name);me.from_pydata(xyz.tolist(),[],faces.tolist());me.update()
        ob=bpy.data.objects.new(name,me);collection.objects.link(ob);me.materials.append(mat)
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
        if uvpaint:
            uv=me.uv_layers.new();v,u=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')
            uv.data.foreach_set('uv',np.stack([u,v],-1).reshape(-1,2)[faces.ravel()].ravel().astype('f'))
        attach(ob,bone);return ob
    def bead(name,at,scale,mat,bone):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=at)
        ob=bpy.context.object;ob.name=name;ob.scale=scale;ob.data.materials.append(mat)
        for c in list(ob.users_collection):c.objects.unlink(ob)
        collection.objects.link(ob);attach(ob,bone)
        for p in ob.data.polygons:p.use_smooth=True
    t,a=np.meshgrid(np.linspace(0,1,42),np.linspace(0,2*pi,37),indexing='ij')
    def bow(name,center,width,height,mat,bone):
        x,y,z=center
        for s in [-1,1]:
            r=(.15+.85*np.sin(pi*t*.63)**.75)*(1-.22*t)
            surface(name+str(s),x+s*width*t,y+.003*t-height*.36*r*np.cos(a),
                    z+height*(.17*t+r*np.sin(a)),mat,bone)
        bead(name+' · 结',(x,y-.001,z),(width*.17,height*.49,height*.55),mat,bone)
    # Hair ribbon UVs carry a narrow strand highlight curving down each lock.
    tex=hair.node_tree.nodes.new('ShaderNodeTexImage')
    ny,nx=160,192
    vv,uu=np.meshgrid(np.linspace(0,1,ny),np.linspace(0,1,nx),indexing='ij')
    shine=(.5+.5*np.cos(2*pi*(uu+.12*np.sin(vv*4.4))))**5
    detail=.024*np.cos(pi*uu*80+.4*np.sin(vv*9))+.014*np.sin(uu*133)
    value=np.clip(.10+.68*shine+.15*vv+detail*1.8,0,1)
    cols=np.stack([.235+.32*value,.27+.37*value,.53+.42*value,np.ones_like(value)],-1)
    im=bpy.data.images.new('蓝发丝束色阶',width=nx,height=ny);im.pixels.foreach_set(cols.astype('f').ravel());im.pack()
    tex.image=im;hair.node_tree.links.new(tex.outputs[0],hair.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    def lock(name,guide,width,mat):
        path=np.array(guide);T=np.linspace(0,1,86);g=np.linspace(0,1,len(path))
        pos=np.column_stack([np.interp(T,g,path[:,i]) for i in range(3)])
        # cosine smoothing of the guide tangents without changing the anchors
        for _ in range(5):pos[1:-1]=.25*pos[:-2]+.5*pos[1:-1]+.25*pos[2:]
        u=np.linspace(0,2*pi,33)[None,:];t=T[:,None]
        width=width*(.34+.66*np.sin(pi*t)**.65)*(1-.94*t**4)
        dx=np.gradient(pos[:,0]);dz=np.gradient(pos[:,2]);norm=np.maximum(.00001,np.hypot(dx,dz))
        surface(name,pos[:,0,None]+width*np.cos(u)*(-dz/norm)[:,None],
                pos[:,1,None]+width*.24*np.sin(u),pos[:,2,None]+width*np.cos(u)*(dx/norm)[:,None],mat,'頭',True)
    for i,(start,end,length) in enumerate([(-.043,-.062,1.664),(-.029,-.038,1.681),(-.018,-.018,1.667),
                            (-.003,.001,1.657),(.011,.016,1.671),(.022,.038,1.682),(.036,.057,1.663)]):
        lock('海蓝层叠刘海 '+str(i),[(start*.45,.012,1.798),(start*.71,-.013,1.780),
             (start,-.039,1.746),(end*.89,-.055,1.709),(end-.005,-.056,length+.012),(end,-.053,length)],
             .016 if i in (2,3,4) else .012,hair)
    for s in [-1,1]:
        lock('鬓边垂发 '+str(s),[(s*.045,-.010,1.763),(s*.059,-.040,1.725),(s*.067,-.043,1.681),
             (s*.069,-.043,1.622),(s*.053,-.048,1.594),(s*.053,-.035,1.553),(s*.085,-.025,1.509)],.011,hair)
    # Paired elevations guide real twisting sections. The broad crest, reverse curl
    # and thin return tip are continuous at oblique and rear views.
    routes=[
      [(36,1020,94),(53,1045,150),(75,1068,186),(120,1094,212),(153,1142,238),(160,1159,262),(144,1140,283),(114,1113,295),(100,1090,319),(118,1110,339),(158,1150,352),(181,1178,373),(176,1168,394),(158,1147,409)],
      [(40,1010,109),(63,1040,155),(96,1095,198),(149,1135,216),(176,1151,245),(180,1148,267),(157,1125,292),(151,1132,312),(178,1165,332),(204,1191,350),(204,1189,371),(181,1163,392),(184,1158,410),(197,1168,414)],
      [(39,1015,101),(48,1037,157),(75,1077,189),(115,1111,222),(135,1137,255),(120,1124,278),(139,1144,300),(169,1172,318),(180,1185,345),(159,1168,365),(151,1144,393),(166,1163,416)],
      [(40,1005,126),(66,1044,165),(111,1093,199),(149,1118,208),(159,1144,234),(154,1148,254),(134,1130,270),(99,1105,284),(97,1098,305),(119,1126,320),(139,1150,341),(131,1143,369)],
      [(38,1027,108),(55,1054,166),(86,1098,215),(99,1130,250),(82,1124,271),(90,1137,299),(123,1161,333),(142,1171,360),(127,1146,394),(144,1145,426)]]
    T=np.linspace(0,1,155);A=np.linspace(0,2*pi,26)[None,:]
    for s in [-1,1]:
        for j,route in enumerate(routes):
            for layer in range(2):
                q=np.array(route,float);tt=np.linspace(0,1,len(q));phase=j*.72+s*.45
                q[:,0]+=np.sin(tt*8+phase)*(3.5+layer*4)+layer*4
                q[:,1]+=np.sin(tt*5+phase)*6-layer*8;q[:,2]+=np.sin(tt*7+phase)*4+layer*3
                q=np.column_stack([s*q[:,0]*.0018,(q[:,1]-964)*.00185-.028+.083*np.clip((q[:,2]-110)/95,0,1),(978-q[:,2])*.00191])
                seg=np.minimum((T*(len(q)-1)).astype(int),len(q)-2);f=(T*(len(q)-1)-seg)[:,None]
                q0,q1,q2,q3=q[np.maximum(0,seg-1)],q[seg],q[seg+1],q[np.minimum(len(q)-1,seg+2)]
                p=.5*(2*q1+(-q0+q2)*f+(2*q0-5*q1+4*q2-q3)*f*f+(-q0+3*q1-3*q2+q3)*f**3)
                tan=np.gradient(p,axis=0);tan/=np.linalg.norm(tan,axis=1)[:,None]
                axis=np.cross(tan,[0,1,0]);axis/=np.maximum(.0001,np.linalg.norm(axis,axis=1)[:,None])
                other=np.cross(tan,axis)
                twist=(.65*np.sin(T*10+phase)+s*.42)[:,None]
                broad=axis*np.cos(twist)+other*np.sin(twist);narrow=np.cross(tan,broad)
                width=.0018*(8.8-3.3*layer)*(.27+.73*np.sin(pi*T)**.66)*(1-.97*T**6)
                points=p[:,None,:]+width[:,None,None]*(broad[:,None,:]*np.cos(A)[:,:,None]+narrow[:,None,:]*np.sin(A)[:,:,None]*.17)
                surface('深海波浪发束 '+str((s,j,layer)),*np.moveaxis(points,-1,0),hair,'頭',True)
    theta,v=np.meshgrid(np.linspace(-pi*.49,pi*.49,146),np.linspace(0,1,22),indexing='ij')
    folds=np.cos(theta*39)
    radius=.081+.004*v+.003*v*folds
    surface('立体荷叶边发箍',radius*np.sin(theta),.031+.020*np.sin(theta)**2+.026*(v-.5)+.002*folds,
            1.68+(.130+.015*v+.004*v*folds)*np.cos(theta),pearl,'頭')
    for s in [-1,1]:
        bow('宝蓝耳结',(s*.086,.038,1.695),.018,.009,blue,'頭')
    theta,v=np.meshgrid(np.linspace(0,2*pi,90),np.linspace(0,1,10),indexing='ij')
    surface('白色立领',(.041+.006*(1-v))*np.sin(theta),.050-(.035+.016*(1-v))*np.cos(theta),
            1.542+.031*v-.008*np.maximum(0,np.cos(theta))*(1-v),pearl,'首')
    bow('胸前缎结',(0,-.012,1.538),.044,.016,navy,'上半身2')
    bead('领结蓝宝石',(0,-.018,1.539),(.006,.004,.008),blue,'上半身2')
    dress=next(ob for ob in collection.objects if ob.name.startswith('03_'))
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromPolygons([v.co for v in dress.data.vertices],[p.vertices[:] for p in dress.data.polygons])
    for xx,zz in [(0,1.51),(0,1.476),(0,1.440),(0,1.404),(-.035,1.313),(.035,1.313),(-.035,1.281),(.035,1.281)]:
        loc,_,_,_=tree.ray_cast(Vector((xx,-1,zz)),Vector((0,1,0)))
        if loc:
            r=.004 if xx==0 else .0072
            bead('缝制金纽',(xx,loc.y-.002,zz),(r,.0028,r),gold,'上半身2' if zz>1.32 else '上半身')
    from mathutils.kdtree import KDTree
    cloud=torso[(torso[:,0]>.04)&(torso[:,2]>1.46)]
    kd=KDTree(len(cloud))
    for i,p in enumerate(cloud):kd.insert((p[0],p[1],0),i)
    kd.balance()
    t,v=np.meshgrid(np.linspace(0,1,88),np.linspace(0,1,17),indexing='ij')
    for s in [-1,1]:
        X=.071+.021*np.sin(t*pi)+.022*v;Y=-.088+.193*t+.002*v*np.sin(t*76)
        Z=np.array([max(cloud[i,2] for _,i,_ in kd.find_n((x,y,0),8)) for x,y in zip(X.ravel(),Y.ravel())]).reshape(X.shape)
        for _ in range(4):Z[1:-1]=.25*Z[:-2]+.50*Z[1:-1]+.25*Z[2:]
        Z+=.004+v*(.004+.004*np.sin(73*t))
        surface('肩带双层抽褶 '+str(s),s*X,Y,Z,pearl,'上半身2')
    for s in [-1,1]:
        lr='左' if s==1 else '右';bone=lr+'足首'
        cx=.097*s
        theta,u=np.meshgrid(np.linspace(0,2*pi,98),np.linspace(0,1,12),indexing='ij')
        surface('一字踝带 '+lr,cx+.025*np.cos(theta),.082+.035*np.sin(theta),.124+.013*u,shoe,bone)
        bead('金色踝扣 '+lr,(cx+s*.025,.075,.13),(.0025,.007,.006),gold,bone)
        # A shoe last wraps the original posed foot, leaving the instep open.
        t,a=np.meshgrid(np.linspace(0,1,100),np.linspace(-pi,pi,65),indexing='ij')
        y=-.065+t*.202-.023*(1-t)**2;w=np.interp(t,[0,.025,.09,.19,.38,.59,.77,.9,1],
                [.001,.019,.033,.039,.038,.033,.028,.025,.002])
        bottom=np.interp(t,[0,.2,.42,.66,.84,1],[.001,-.003,-.003,.016,.043,.055])
        rim=np.interp(t,[0,.1,.22,.38,.53,.68,.83,.95,1],[.012,.022,.031,.033,.031,.044,.073,.103,.105])
        front_cover=np.clip((.48-t)/.17,0,1)
        angle=a*(.54+.46*front_cover)
        X=cx+w*np.sin(angle);Z=bottom+(rim-bottom)*(1-np.cos(angle))/(1-np.cos((.54+.46*front_cover)*pi))
        surface('圆头玛丽珍鞋面 '+lr,X,y,Z,shoe,bone)
        surface('深蓝薄鞋底 '+lr,cx+w*np.cos(a),y,bottom-.004+.005*np.sin(a),sole,bone)
        bow('鞋尖蝴蝶结 '+lr,(cx,-.029,.035),.022,.008,navy,bone)
        bead('鞋尖金扣 '+lr,(cx,-.030,.036),(.004,.004,.005),gold,bone)
