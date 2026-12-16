"""Pattern pieces for plates 190, 192 and 200, in the full-length fitting view."""
import numpy as np
from scipy.interpolate import CubicSpline
from model import curve
from wardrobe_register import stage_xy


def mirrored(x, y, z, side):
    px, py = stage_xy(x if side < 0 else 534-x, y)
    return np.stack((px, py, z), -1)


def cuff(t, u, side):
    a = 2*np.pi*(u-.5)
    # Start at the back fold. Around the wrist the seam rises on the outer
    # side, rolls over the front of the hand and drops into the inner return.
    lip = CubicSpline(np.linspace(-np.pi, np.pi, 13), [
        (159,473,45),(174,443,38),(190,416,21),(182,397,8),
        (173,376,-11),(165,359,-22),(153,347,-25),(140,341,-20),
        (130,344,-11),(127,352,5),(141,389,21),(157,435,33),
        (159,473,45)], bc_type='periodic')(a)
    s, c = np.sin(a), np.cos(a)
    gathered = np.sin(np.pi*t)
    pleat = np.sin(5*a-1.9*t+.24*np.sin(2*a)) + .38*np.sin(9*a-1.6*t)
    x = (1-t)*(195-15*s)+t*lip[:,:,0] + gathered*(1.15*s*pleat+2*np.cos(a)+7.5*np.maximum(-s,0)**2)
    y = (1-t)*(286-5*s-1.7*c)+t*lip[:,:,1]+2.8*gathered*np.cos(2*a-.6)
    z = (1-t)*(6-20*c)+t*lip[:,:,2] - (1.1+4.0*gathered)*c*pleat
    return mirrored(x,y,z,side)


def shoulder_panel(t, u, side, level, rear):
    if rear:
        # The top chord wraps around the upper arm. Only its raised outer
        # lip and the narrow return behind it show beyond the front tiers.
        left = [(193+level,218+level),(197+level,237),(197+level,257),
                (191+3*level,277),(182+5*level,295+2*level)]
        right = [(236,202+level),(229,222+level),(223,247),
                 (218,271),(209+level,297+2*level)]
    else:
        left = [[(236,202),(221,221),(203,246),(184,268),(163,286),(160,295)],
                [(237,203),(223,225),(210,247),(192,273),(173,290),(168,300)],
                [(237,203),(226,227),(215,255),(201,279),(182,298),(178,307)],
                [(237,205),(233,228),(226,253),(218,274),(208,293),(198,297)]][level]
        right = [[(239,201),(231,220),(219,244),(205,264),(190,281),(176,295)],
                 [(239,202),(232,222),(222,249),(210,270),(198,286),(184,298)],
                 [(239,202),(234,225),(226,250),(218,274),(208,290),(194,300)],
                 [(239,204),(236,226),(232,253),(227,277),(221,296),(215,305)]][level]
    l = curve(left,t[:,0])[:,None];r = curve(right,t[:,0])[:,None]
    xy = l*(1-u[:,:,None])+r*u[:,:,None]
    bow = np.sin(np.pi*u)
    xy[:,:,1] += bow*((3.7+level*.6)*t**3 - (5.4 if rear else 2.4)*(1-t)**2)
    if rear:
        z = (-15*(1-u)+17*u)*(1-t)+t*(12+14*u)+level*2-9*bow
        if level==0:
            # The top hem comes across the near side of the arm before
            # turning back towards the elbow. The neckline end meets the strap.
            z=(-13-28*u-10*bow)*(1-t)+(11+13*u)*t-12*np.sin(np.pi*t)
    else:
        z = -40-2.4*(3-level)+9*t*t-7*bow*np.sin(t*2.5)-2.1*np.sin(u*6.1+t*1.4)*t
    return mirrored(xy[:,:,0],xy[:,:,1],z,side)


def trailing(t,u,side,veil):
    if veil:
        l=[(178,322),(183,359),(183,396),(173,438),(165,466),(150,508),(135,540)]
        r=[(203,303),(199,356),(196,402),(193,431),(182,468),(159,516),(136,539)]
    else:
        l=[(167,326),(142,365),(150,392),(147,414),(139,433),(128,455),(119,473),(117,484)]
        r=[(212,300),(212,342),(207,377),(199,406),(191,434),(176,456),(158,476),(118,485)]
    left=curve(l,t[:,0])[:,None];right=curve(r,t[:,0])[:,None]
    xy=left*(1-u[:,:,None])+right*u[:,:,None]
    wave=np.sin(2*np.pi*(u+.24*t))*(2+3*np.sin(np.pi*t))
    z=(38 if veil else 25)+wave+8*t
    return mirrored(xy[:,:,0],xy[:,:,1],z,side)


def wrist_turn(t,u,side,peach):
    if peach:
        left=[(129,345),(132,360),(142,376),(151,391),(158,408),(160,427),
              (160,443),(156,454),(142,461),(129,468),(120,477),(117,490),
              (119,505),(125,520),(136,540)]
        right=[(157,349),(170,369),(181,389),(187,404),(190,414),(181,421),
               (172,429),(168,444),(170,456),(170,469),(164,483),(155,493),
               (149,507),(145,522),(136,540)]
    else:
        left=[(164,368),(174,385),(187,403),(188,413),(177,422),(168,434),
              (166,450),(170,463),(168,474),(157,486),(144,497),(138,510),(136,526),(134,541)]
        right=[(180,367),(190,385),(199,402),(201,419),(194,437),(187,456),
               (177,477),(168,494),(162,507),(155,518),(147,527),(142,534),(138,538),(134,541)]
    l=curve(left,t[:,0])[:,None];r=curve(right,t[:,0])[:,None]
    xy=l*(1-u[:,:,None])+r*u[:,:,None]
    z=(12 if peach else 29)+6*np.sin(u*4+t*6)+5*np.cos(t*7)+8*t
    result=mirrored(xy[:,:,0],xy[:,:,1],z,side)
    # Stitch the entire head of each fall into the inside of the cuff.
    # An unattached straight head becomes a visible rectangle in reverse view.
    arc=(.735-.24*u) if peach else (.455-.175*u)
    base=cuff(np.full_like(u,.83 if peach else .77),arc,side)
    a=2*np.pi*(arc-.5)
    inward=np.stack((-side*np.sin(a),np.zeros_like(a),np.cos(a)),axis=2)
    base+=inward*(2.4 if peach else 3.6)
    gather=np.clip(1-t/.24,0,1);gather=gather*gather*(3-2*gather)
    return result+(base-result[:1])*gather[:,:,None]
