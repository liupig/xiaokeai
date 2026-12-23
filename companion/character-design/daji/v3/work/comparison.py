# Reference crops, previous approved work and the new camera. Native screenshot boundaries are unchanged.
from widths import spans
import json
def sizebox(b,f):
 return tuple(round(k*f) for k in b)
def three_views(n,title,box,note):
 b2=sizebox(box,1.5)
 plate(n,title,[('夕照原画',0,box),('第二版 · 三维渲染','v2-sunset',b2),('第三版 · 三维渲染','Daji-sunset',b2)],note,826,725)
three_views(41,'面容与神态',(389,81,690,368),'比较内外眼角、金瞳、嘴角、颧骨和下颌。眼睛与嘴角已调整，鼻唇的明暗和视线方向仍有差别。')
three_views(42,'发髻与刘海',(286,0,761,481),'检查偏分、额发末端、发髻及耳坠。头顶收束和外侧碎发的弧度仍有差别。')
three_views(43,'发尾与肩颈',(65,146,711,799),'同一取景范围对比肩前卷发、后发分组和过渡色。发束的数量、弧线及曝光仍不同。')
three_views(44,'肩腰胯和重心',(220,320,859,1155),'重点对照肩颈连接、肋缘、腰线、髋部和膝盖走向。真实网格在抬臂和转身后会改变轮廓。')
three_views(45,'双臂与手势',(177,147,883,1211),'检查手指与耳朵距离、肩肘转折和手持纱角位置。垂手手指的抓握轮廓仍不完全一致。')
plate(46,'全身灰模修形',[('站姿设定',1,(69,0,568,1024)),('第二版','v2-body',(25,0,524,1024)),('第三版','clay-front',(25,0,524,1024))],'三张均保留原图高度。原画衣料和腰纱覆盖处不能直接量出皮肤边界。',1196,636)
plate(47,'头脸正侧面修形',[('头部设计',4,(0,0,548,643)),('第二版 · 正面','v2-face'),('第三版 · 正面','detail-face'),('第三版 · 侧面','detail-profile')],'同一组正交相机对照眼睑、鼻尖、耳侧留白和碎发，额前留白与设计稿还有差别。',656,625)
plate(48,'腿型与足部',[('站姿设定',1,(179,469,452,997)),('第二版','v2-body',(138,469,411,997)),('第三版','clay-front',(138,469,411,997)),('第三版 · 侧面','clay-side',(138,469,411,997))],'比较大腿内侧、膝距、腓肠肌到踝部的收束。侧后轮廓依据三视图推定。',792,451)
q0=np.array(take('v2-body'));q1=np.array(take('clay-front'))
def width(q,y,key):
 groups=spans(q,y)
 if key=='full':return max(v[2] for v in groups)
 if key=='left':return groups[0][2]
 if key=='space':return groups[-1][0]-groups[0][1]
rows=[]
for n,y,k in [('肩臂外宽',229,'full'),('腰宽',345,'full'),('髋宽',475,'full'),('单侧大腿宽',536,'left'),('膝间距',675,'space'),('单侧小腿宽',742,'left'),('单侧脚掌宽',972,'left')]:
 rows.append(dict(section=n,scanline=y,v2=width(q0,y,k),v3=width(q1,y,k)))
(rev/'contours.json').write_text(json.dumps(dict(height=1024,alphaThreshold=127,definition='灰模正面图同高度水平扫描。数值均为像素，不代表模型尺寸或与原画的相似度。',samples=rows),ensure_ascii=False,indent=2),'utf8')
page([take(0,(333,0,743,437)),take('v2-sunset',sizebox((333,0,743,437),1.5)),take('Daji-sunset',sizebox((333,0,743,437),1.5))],640,'Daji-face-match')
page([take(1,(81,0,551,1024)),take('v2-body',(40,0,510,1024)),take('clay-front',(40,0,510,1024))],997,'Daji-body-match')

plate(49,'下颌与颈部连接',[('本轮试制 · 补面前','jaw-before'),('补面后 · 正侧面','clay-profile'),('张口 · 正侧面','clay-speech'),('张口 · 斜侧面','clay-turn')],'沿下颌后缘增加随下巴运动的连接面。检查颈部、耳后接缝以及张口时的形状。',650,601)
from scipy.ndimage import label
def enclosed(n):
 a=np.array(take(n))[:,:,3]
 g,count=label(a<100)
 outer=set(np.r_[g[0],g[-1],g[:,0],g[:,-1],0])
 return [int(np.sum(g==k)) for k in range(1,count+1) if k not in outer]
checks=dict(before=enclosed('eye-before'),after=enclosed('clay-profile'),source='clay-profile 656x736',criterion='Alpha < 100; 4-connected enclosed transparent regions, areas in pixels')
assert checks['after']==[],checks
(rev/'orbit.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),'utf8')
plate(50,'眼角与眼睑闭合',[('补面前 · 眼角','eye-before',(84,355,301,549)),('补面后 · 眼角','clay-profile',(84,355,301,549)),('眼睑 · 静止','clay-face',(96,377,567,565)),('眼睑 · 闭眼','clay-blink',(60,363,519,579))],'同一侧面机位检测透明区域，眼角孔隙从 %d 像素降至 %d 像素。此项只检查当前投影。'%(sum(checks['before']),sum(checks['after'])),503,568)
