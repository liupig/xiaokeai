"""Fit continuous MMD contact shapes to this character's guides and dress (PMX units)."""
import math
import numpy as np


def fit_hair_contacts(P, model):
    names = {b.name: i for i,b in enumerate(model.bones)}
    def capsule(r, a, b, radius):
        a,b = np.array(a),np.array(b)
        v = b-a
        length = np.linalg.norm(v)
        v /= length
        if v[1] < 0:
            v = -v
        r.type = 2
        r.location = ((a+b)*.5).tolist()
        r.rotation = [math.atan2(v[2],v[1]),0.,-math.asin(np.clip(v[0],-1,1))]
        r.size = [float(radius),float(length),0.]
    def guard(name,bone,a,b,radius):
        r=P.Rigid()
        r.name=r.name_e='WH_contact_'+name
        r.bone=names[bone]
        capsule(r,a,b,radius)
        r.mode,r.mass,r.friction,r.bounce=0,0.,.24,0.
        r.collision_group_number,r.collision_group_mask=14,1<<15
        r.velocity_attenuation=r.rotation_attenuation=0.
        model.rigids.append(r)
    for r in model.rigids:
        if r.mode == 1 and r.name.startswith('WH_'):
            bone=model.bones[r.bone]
            a=np.array(bone.location)
            v=np.array(bone.displayConnection)
            j=int(r.name[-1])
            slim='_neck_' in r.name
            radius=(.095 if slim else .19)*(1.-.13*j)
            # Span the space between the old beads, including the wispy last segment.
            capsule(r,a+.12*v,a+(1.16 if j==3 else .91)*v,radius)
            r.friction=.17
            r.velocity_attenuation=.69
            r.rotation_attenuation=.84
        elif r.name in ('左ひじ','右ひじ','左腕','右腕'):
            r.size=list(r.size)
            r.size[0]=.64 if 'ひじ' in r.name else .60
        elif r.name=='胸':
            capsule(r,[-.55,17.55,.0],[.55,17.55,.0],1.03)
    for side,sign in [('左',1),('右',-1)]:
        wrist=np.array(model.bones[names[side+'手首']].location)
        knuckle=np.array(model.bones[names[side+'中指１']].location)
        guard('palm'+str(sign),side+'手首',wrist,knuckle+(knuckle-wrist)*.24,.34)
        guard('bust'+str(sign),'上半身2',[sign*.48,17.42,-.73],[sign*.54,17.95,-.61],.67)
    guard('upperBack','上半身2',[-.74,18.48,.70],[.74,18.48,.70],.65)
    guard('midBack','上半身2',[-.56,16.92,.64],[.56,16.92,.64],.67)
    guard('sash','上半身',[-.48,15.37,.48],[.48,15.37,.48],.77)
    # Graduated transverse capsules follow the back panel from waistband to flounce.
    for n,(y,z,half,radius) in enumerate([(14.35,.76,.83,.88),(13.40,.96,1.16,1.08),
                                          (12.55,1.22,1.45,1.27),(11.84,1.45,1.56,1.42)]):
        guard('skirt'+str(n),'下半身',[-half,y,z],[half,y,z],radius)
