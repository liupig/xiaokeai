"""Final contact pass on the decoded PMX for the seven silent V23 performances."""
from studio import select,DIR23,sha
from common import *
from finish import channel_merge
from audit import audit
from polish import solve
from scipy.interpolate import PchipInterpolator
import shutil
def opening(q,p):
    # The first scene is a two-knee sit, rise, then a right step with the
    # LEFT knee down. The wide skirt in the reference hides both shins.
    total=378
    t=3.1+np.arange(total)/30
    sl=slice(0,total)
    z,w=fk(q,p)
    def curve(knots):return PchipInterpolator(*np.array(knots).T)(t.clip(knots[0][0],knots[-1][0]))
    release=ease((t-13.71)/1.59)
    def interp(a,b):return a+(b-a)*release[:,None]
    def rot(a,b,w):return a*R.from_rotvec((a.inv()*b).as_rotvec()*w[:,None])
    root=w['センター'][sl]
    center=(z['右足'][sl]+z['左足'][sl])*.5
    right=z['右足'][sl]-center;left=z['左足'][sl]-center
    # A slight rise before sweeping the free leg around to a planted heel.
    cx=curve([(3.1,.018),(6.1,.012),(7.7,.019),(8.48,.048),(9.66,-.008),(10.73,-.022),(11.66,.008),(12.72,-.024),(13.58,-.08),(14.21,-.117),(15.3,-.04)])
    cz=curve([(3.1,-.164),(6.33,-.163),(7.05,-.107),(7.95,-.01),(8.45,.035),(9.3,-.057),(11.2,-.061),(12.6,-.062),(13.53,.043),(14.2,.11),(15.3,-.02)])
    cx+=.085*(center[:,0]-smooth(center[:,0],18))
    # Hold knee contact with exact lengths instead of driving the hip through
    # the floor. Keep the trailing ankle anchored behind the kneecap.
    lead=ease((t-7.53)/.70)
    length=norm(offsets['左ひざ'])*scale
    kneeZ=.17
    def height(off,sign):
        return .064+np.sqrt(np.maximum(.041,length**2-(kneeZ-cz-off[:,2])**2-(.128*sign-cx-off[:,0])**2))
    ly=height(left,1);ry=height(right,-1)
    cy=ly+(1-lead)*np.maximum(0,ry-ly)
    cy=smooth(cy,1.27)
    pelvis=np.column_stack([cx,cy,cz])
    p[sl]+=(interp(pelvis,center)-center)/(scale*units)
    for s,off,d in [('左',left,1),('右',right,-1)]:
        a,b=offsets[s+'ひざ'],offsets[s+'足首']
        x=t*0+d*.13;pitch=t*0+112;turn=t*0+d*5;lift=t*0
        if s=='右':
            pitch=curve([(7.85,112),(8.43,86),(8.91,29),(9.45,-9),(12.56,-7),(13.44,0)])
            turn=curve([(7.85,-5),(8.63,-35),(9.35,-24),(12.64,-24),(13.5,-16)])
            lift=curve([(7.92,0),(8.44,.048),(8.85,.046),(9.47,0)])
            x=curve([(7.87,-.13),(8.5,-.34),(8.98,-.442),(9.55,-.405),(12.61,-.405),(13.46,-.299)])
        foot=R.from_euler('y',turn,degrees=True)*R.from_euler('x',pitch,degrees=True)
        y=-lowest(foot,s)+.0017+lift
        back=kneeZ-np.sqrt((norm(b)*scale)**2-(.064-y)**2)
        depth=back if s=='左' else curve([(7.94,back[0]),(8.4,-.217),(8.94,.233),(9.49,.508),(12.61,.508),(13.5,.421)])
        dest=np.column_stack([x,y,depth])-pelvis-off
        v=bounded(root.inv().apply(dest)/scale,norm(a)+norm(b)-.002)
        pole=np.column_stack([x*.26,np.full(total,-.22),np.ones(total)])
        hip,bend=solve(a,b,v,root.inv().apply(pole))
        hip=rot(hip,q[s+'足'][sl],release)
        bend=rot(bend,q[s+'ひざ'][sl],release)
        q[s+'足'][sl]=hip;q[s+'ひざ'][sl]=bend
        q[s+'足首'][sl]=(root*hip*bend).inv()*rot(foot,w[s+'足首'][sl],release)
    # Lower the whole body during the blended rise, preserving foot pitch.
    tip=clearance(*fk(q,p,['右足首','左足首'])).min(1)
    p[sl,1]+=(.0015-tip[sl])*(1-ease((t-15.22)/.40))/(scale*units)
    z,w=fk(q,p)
    for s in sides:
        print(s,'knee mm',np.round(np.percentile(z[s+'ひざ'][sl][t<13.65,1]*1000,[0,10,50,100]),1),
               'ankle deg',np.round(np.percentile(q[s+'足首'][sl].magnitude()*180/np.pi,[25,90,100]),1))
def ground(i):
    c=select(i);j=c['id']
    top=DIR23/'clips'/f'{j}.vmd'
    tmp=DIR23/'clips'/f'temp{j}.vmd'
    draft=DIR23/'pass1'/top.name;draft.parent.mkdir(exist_ok=True)
    if not draft.exists():shutil.copyfile(top,draft)
    q,p,info=decode(j,draft)
    keep=['センター']
    if i==1:
        opening(q,p)
        keep.extend([s+k for s in sides for k in ['足','ひざ','足首']])
    # A crop / a moving camera can raise both shoes although the performer
    # is still in support. Preserve ballistic lift on an observed jump and
    # only remove simultaneous lift without corresponding body elevation.
    y=clearance(*fk(q,p,['右足首','左足首'])).min(1)
    a=np.load(DIR23/str(i)/'tracked.npy')
    up=a[:,5:7,1].mean(1)*.34+a[:,11:13,1].mean(1)*.66
    height=np.maximum(.05,a[:,11:13,1].mean(1)-a[:,5:7,1].mean(1))
    rise=(smooth(up,7.4)-smooth(up,1.3))/smooth(height,9.)
    cropped=a[:,15:17,1].max(1)>.965
    jump=ease((rise-.036)/.068)*(~cropped)
    jump=smooth(maximum_filter1d(jump,5),2.2)
    # Keep a jump only if knees and torso both move up on an uncropped frame.
    if i==7:jump[(c['offset']+np.arange(len(p))/30)>89]=0
    if i==1:jump[:375]=0
    amount=np.maximum(0,y-.0022)
    offset=smooth(amount*(1.-jump),1.38)
    p[:,1]-=np.minimum(offset,np.maximum(0,y-.0010))/(scale*units)
    raw=draft.read_bytes()
    for _ in range(6):
        save(j,q,p,info,tmp)
        tmp.write_bytes(channel_merge(raw,tmp.read_bytes(),keep))
        actual,center,_=decode(j,tmp)
        shoe=clearance(*fk(actual,center,['右足首','左足首'])).min(1)
        if shoe.min()>=.00010:break
        p[:,1]+=maximum_filter1d(np.maximum(.00056-shoe,0),3)/(scale*units)
    assert np.all(np.isfinite(shoe)) and shoe.min()>=0
    print(i,'over 36mm before/after',int((y>.036).sum()),int((shoe>.036).sum()),flush=True)
    tmp.replace(top)
    audit(j)
if __name__=='__main__':
    for i in (list(map(int,sys.argv[1:])) or range(1,8)):ground(i)
