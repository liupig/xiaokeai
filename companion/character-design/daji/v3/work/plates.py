from proof import *
import numpy as np
D=root/'验收对照';D.mkdir(exist_ok=True)
def font(size,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
def take(n,box=None):
 if isinstance(n,int):im=Image.open(next(root.glob('%02d-*.png'%n)))
 else:im=Image.open(rev/(n+'.png'))
 if box:im=im.crop(box)
 return im.convert('RGBA')
def plate(i,title,items,note,h=750,w=682):
 width=52+(w+16)*len(items)+36
 img=Image.new('RGB',(width,h+232),'#f7f8fc');d=ImageDraw.Draw(img)
 d.rectangle((0,0,width,102),fill='#172840');d.text((44,24),'DAJI    /    %02d'%i,font=font(33,True),fill='#f5cb89');d.text((313,20),title,font=font(38,True),fill='#ffffff')
 for j,(label,n,*args) in enumerate(items):
  x=44+(w+16)*j;im=take(n,*args);r=min(w/im.width,h/im.height)
  im=im.resize((round(im.width*r),round(im.height*r)),Image.LANCZOS)
  d.text((x+6,116),label,font=font(23,True),fill='#3b536f')
  d.rectangle((x,161,x+w,161+h),fill='#e5e9f4')
  img.paste(im,(x+(w-im.width)//2,161+(h-im.height)//2),im)
 d.text((46,178+h),note,font=font(21),fill='#324969')
 img.save(D/('%02d-%s.jpg'%(i,title)),quality=96,subsampling=0)
def has(n):return (rev/(n+'.png')).exists()
front=(5,0,558,1024);side=(505,0,1049,1024);back=(1018,0,1536,1024)
plate(1,'灰模体型',[('设定 · 正面',1,front),('灰模 · 正面','clay-front'),('设定 · 侧面',1,side),('灰模 · 侧面','clay-side'),('灰模 · 背面','clay-back')],'以地面、眼线、肩、髋、膝与踝为对齐依据。灰模保留人耳，狐耳、发髻、尾巴和衣饰均单独制作。',998,544)
plate(2,'面部与表情',[('头部设定',4,(0,0,543,642)),('灰模 · 正面','clay-face'),('灰模 · 侧面','clay-profile'),('闭眼与张口','clay-blink')],'沿用 v37 的面部拓扑及眼口形态键，调整下颌、眼尾、鼻唇与头部比例。',635,552)
plate(3,'关节返修',[('第二版 · 弯肘及屈膝','v2-bend'),('修订后 · 同姿势','clay-bend'),('第二版 · 抬手','v2-sunset'),('修订后 · 抬手','Daji-sunset')],'左侧检查灰模弯肘与膝部。右侧对照抬手时指尖与脸颊的交叠、腰胯、泳装下缘和发丝。',882,574)
if has('final-quarter'):
 for j,(label,ref,shot,clay) in enumerate([('正面',front,'front','front'),('侧面',side,'side','side'),('背面',back,'back','back')]):
  plate(4+j,label+'轮廓',[('角色设定',1,ref),('灰模','clay-'+clay),('成衣 · Blender','final-'+shot)],['重点看肩腰比例、左右饰件和腰纱长度。模型手臂更靠近躯干，腰纱较垂直。','侧面检查胸背厚度、足弓与尾巴外伸。尾尖位置与毛束密度和设定有差别。','后发长度以全身设定为准。发束较规整，尾根、背扣及隐藏结构为补充设计。'][j],1230,731)
 page(['final-front','final-side','final-back','final-quarter'],1392,'Daji-turnaround')
rows=[
 ('头脸与狐耳',4,(0,0,546,645),'face','对照金瞳、左颊青纹、耳尖与下颌。上眼睑、鼻翼和下颌已重塑，唇形与侧脸骨相仍有差别。'),
 ('头部侧面',4,(548,0,1059,640),'profile','核对鼻梁、唇线、耳饰位置与发髻深度。'),
 ('发髻与后发',5,(0,0,322,484),'hair','发梢保留冰蓝渐变，背后发束分组比设定更整齐。'),
 ('眼妆与面纹',4,(0,670,564,1009),'iris','青色纹样为单独网格，虹膜按原眼球 UV 重新绘制。'),
 ('发簪与流苏',3,(9,10,470,250),'pin','金色花簪和三组垂珠。花瓣数量与拆解设定存在差异。'),
 ('颈饰与耳坠',4,(64,374,505,627),'choker','检查金边、颈带、耳坠与鬓发遮挡。'),
 ('泳装上衣',2,(890,2,1146,253),'bodice','白色缎面、深蓝拼片和金色包边分材质处理。上衣下缘轮廓与设定不同。'),
 ('月牙扣与水滴',3,(6,470,180,650),'moon','模型使用弧形金属镶边、珠粒和蓝色坠饰，细雕花纹为简化结构。'),
 ('花扣与珍珠链',3,(692,661,1024,853),'hip','腰扣固定在角色右髋，珠链向侧后方垂落。'),
 ('手腕饰件',3,(8,655,255,851),'cuff','左腕金属手环采用白色嵌带和花饰，未逐条复刻雕花。'),
 ('脚踝与足弓',1,(312,837,406,993),'ankle','赤足落地，脚链固定于角色左踝。'),
 ('腰纱层次',1,(167,378,456,926),'veil','检查前后交叠、双层垂片和金边。纱片褶形、刺绣密度与原画不同。'),
 ('狐尾轮廓',5,(0,479,482,1024),'tail','单尾采用中心体积、渐变毛束和细丝，尾根接在骨盆后方。'),
 ('尾尖与珍珠',5,(1049,511,1303,1018),'fur','尾尖的金环和水滴珠随尾端骨骼运动。')]
for i,(title,n,b,shot,note) in enumerate(rows,7):
 if has('detail-'+shot):plate(i,title,[('设计参考',n,b),('Blender · 实际网格','detail-'+shot)],note,740,764)
plate(21,'舞台材质开关',[('原生材质','stage-toon'),('增强材质','stage-front'),('增强材质 · 近景','stage-face')],'小可爱 Stage 在隔离测试页加载 PMX，固定全身镜头切换材质。实时光照不同于 Blender 摄影棚。',873,689)
plate(22,'舞台表情与动作',[('闭眼与张口','stage-blink'),('待机','stage-idle'),('点头','stage-nod'),('摇头','stage-shake'),('挥手动作采样','stage-wave')],'使用项目 Stage 及动作资源。固定视角记录动作中的单帧，未覆盖每个动作的全部时刻。',672,532)
plate(23,'舞台物理与复载',[('固定姿势 · 关闭物理','stage-pose'),('同姿势 · 开启物理','stage-physics'),('复位后等待 1.75 秒','stage-settled'),('重新加载','stage-reload')],'后发与垂纱使用 PMX 物理链，尾巴由舞台驱动。大幅跨步与极端扭转仍有穿插风险。',738,584)
if has('Daji-sunset'):
 plate(24,'夕照原画与实渲',[('角色原画',0),('Blender Cycles · 抬手造型','Daji-sunset')],'右侧由三维工程直接渲染。比较眉眼、肩臂、泳装和轮廓光。海景为另行生成的无人背景层。手指、发丝、剪裁与明暗仍有差异。',1272,896)
plate(25,'两版造型对照',[('设定',0),('第二版 · 夕照','v2-sunset'),('第三版 · 夕照','Daji-sunset')],'依次核对头部倾角、指尖位置、腰髋重心、尾尖高度、轮廓光和披纱走向。',1072,746)
plate(26,'耳钩及簪链返修',[('侧脸 · 返修前','profile-before'),('侧脸 · 返修后','detail-profile'),('簪链 · 返修前','pin-before'),('簪链 · 返修后','detail-pin')],'耳钩移至耳垂，正面会被鬓发遮住一部分。流苏和坠珠按整组移动。',600,604)
plate(27,'月牙扣接缝返修',[('原设计',3,(6,470,180,650)),('返修前','moon-before'),('返修后','detail-moon')],'沿月牙两侧检查包边和内侧白缎，增加月牙至蓝坠之间的连接环。',663,684)
if has('light-clay'):
 plate(28,'同机位材质与布光',[('灰材质 · 全灯','light-clay'),('材质 · 主光与补光','light-soft'),('材质 · 轮廓光组','light-rim'),('材质 · 全灯','light-full')],'四图均取自保存后的同一份夕照工程，关闭相机背景。各分组保留世界环境和材质本身的发光。',970,648)
# All reference-to-render plates use matching normalized image bounds. There is no warping or retouching.
regions=[
 ('狐耳与发髻',(283,0,733,250),'看耳尖高度、内耳毛簇与发髻体积。原画的耳尖更高，发髻碎发更多。'),
 ('金瞳与唇形',(424,139,650,337),'眼尾、唇峰和脸颊纹样按原画定位。眼妆和唇线仍比画稿偏深。'),
 ('耳侧手势',(553,132,769,387),'指尖移到耳侧。拇指接触与腕部旋转仍有差别，耳饰受头发遮挡。'),
 ('风中银发',(79,215,508,705),'重点比较银蓝过渡和肩前发梢。额外的曲线与薄片在夕照工程内单独成组。'),
 ('白缎和金边',(450,367,822,655),'高光来自场景灯和织物着色器。肩带间距、内层蓝色拼片和褶皱走向仍有差别。'),
 ('月牙挂坠',(564,502,751,680),'月牙和蓝滴为独立几何。对照金属高光及背面的连接结构。'),
 ('腰腹转折',(387,589,795,869),'比较肋缘、腰线和髋部重心。手绘腹部的明暗过渡更丰富。'),
 ('花扣和流苏',(317,752,594,990),'检查花扣大小、珍珠串的弧线、蓝滴和垂片。垂片长度与原画不同。'),
 ('垂手与纱角',(170,922,461,1372),'手侧有独立薄纱。握持由摆姿形成，未做手指和纱片之间的动力学约束。'),
 ('飘纱与透光',(519,766,1024,1260),'对比多层透光与海面反射。纱褶、金线花纹和末端波形有差别。'),
 ('狐尾与毛尖',(0,635,349,1436),'核对大轮廓、蓝色渐变与尾珠。三维毛束偏整齐，亮边和尾珠位置有差别。'),
 ('全身光比',(0,0,1024,1536),'原画与三维图按相同画幅并排。对照面部曝光、明暗交界、头发边光和海面亮度。')]
for i,(name,box,note) in enumerate(regions,29):
 bounds=tuple(round(v*1.5) for v in box)
 plate(i,name,[('原画 · 对应区域',0,box),('第三版 · Cycles 同区域','Daji-sunset',bounds)],note,813 if i!=40 else 1280,846)
page([take(0),take('Daji-sunset')],1230,'Daji-match')
page([take(0),take('v2-sunset'),take('Daji-sunset')],940,'Daji-progress')
exec((root/'work/comparison.py').read_text('utf-8-sig'))
print('plates',len(list(D.glob('*.jpg'))))
