"""Pair all twenty supplied sheets with their corresponding real model views."""
from io import BytesIO
from pathlib import Path
import argparse
from zipfile import ZipFile,ZIP_STORED
from PIL import Image,ImageDraw,ImageFont


def archive(refs,body,detail,extra,phoenix,output):
    def pic(folder,key):return folder/(key+'-rgb.png')
    def b(key):return pic(body,key)
    def d(key):return pic(detail,key)
    def e(key):return pic(extra,key)
    views={
        181:('角色设定','三种定妆姿态',[(b('front'),'正面'),(b('side'),'侧面'),(b('back'),'背面')]),
        182:('材质设定','按部位查看材质在灯光下的表现',[(d('bodice'),'珠光胸衣'),(d('sash'),'绛缎'),(e('shoulder'),'薄纱'),(phoenix,'金线绣样'),(d('comb'),'银发'),(e('tailPile'),'尾绒与焰尖')]),
        183:('线稿设定','正面、侧面、背面轮廓',[(b('front'),'正面'),(b('side'),'侧面'),(b('back'),'背面')]),
        184:('去尾背面','实模关闭狐尾材质，便于查看后裙、袖口和腰结',[(e('reverseDress'),'背面衣装')]),
        185:('背面全身','背面设定站姿',[(b('back'),'背面')]),
        186:('侧面全身','侧面设定站姿',[(b('side'),'侧面')]),
        187:('正面全身','正面定妆站姿',[(b('front'),'正面')]),
        188:('凤纹绣样','独立绣样按单独设定制成浮雕网格，保存在 Blender 工程',[(phoenix,'Blender 针面渲染')]),
        189:('狐尾与焰尖','实模单独显示尾部材质，取尾腹和尾尖近景',[(e('tailPile'),'狐尾近景')]),
        190:('宽袖','查看袖口、里层和下垂的薄纱',[(e('cuff'),'宽袖近景')]),
        191:('交襟腰封','查看交叠的绛缎和金色回纹',[(d('sash'),'腰封近景')]),
        192:('肩部薄纱','查看肩带、透纱和上臂交叠',[(e('shoulder'),'肩部近景')]),
        193:('珠光胸衣','查看贝缎领缘、褶皱和高光',[(d('bodice'),'胸衣近景')]),
        194:('金饰与绡纱','发簪单独显示，腕部和衣料取自穿戴状态',[(e('fastener'),'凤羽月簪'),(e('wrist'),'腕部佩饰'),(e('shoulder'),'肩部绡纱'),(d('sash'),'织锦')]),
        195:('裙摆与刺绣','查看前裙刺绣及两侧开衩',[(e('lowerDress'),'裙面近景')]),
        196:('发簪侧影','使用收鬓形态，观察发簪穿过发束的位置',[(d('comb'),'收鬓侧影'),(e('fastener'),'月簪')]),
        197:('狐耳','查看黑耳尖、朱砂内耳和耳根分层',[(e('auricle'),'双耳近景')]),
        198:('眼部特写','使用眼部特写表情，观察虹膜、眼白与眼睑',[(d('gaze'),'眼部近景')]),
        199:('头部定妆','原图为独立头像，实模保留与身体衔接的颈肩',[(b('face'),'正面肖像')]),
        200:('全身定妆','同一正面实模与第 200 张设定并列',[(b('front'),'正面')])}
    font=lambda size,bold=False:ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'),size)
    def place(sheet,file,box):
        x,y,w,h=box
        with Image.open(file) as image:
            im=image.convert('RGB');im.thumbnail((w,h),Image.LANCZOS)
            sheet.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
    with ZipFile(output,'w',ZIP_STORED) as z:
        for number,(title,note,shots) in views.items():
            sheet=Image.new('RGB',(2460,1380),'#f8f5f3');draw=ImageDraw.Draw(sheet)
            draw.text((52,28),str(number)+'   /   '+title,font=font(48,True),fill='#30232b')
            draw.text((57,103),note,font=font(27),fill='#6b5a62')
            draw.line((53,169,2407,169),fill='#d1c7c6',width=2)
            draw.text((55,185),'yuhu 原图',font=font(29,True),fill='#624d57')
            draw.text((1257,185),'实模',font=font(29,True),fill='#624d57')
            place(sheet,next(refs.glob('*_'+str(number)+'_*')),(54,250,1142,1060))
            cols=1 if len(shots)==1 else 2 if len(shots) in (2,4) else 3
            rows=(len(shots)+cols-1)//cols;cw=1148//cols;ch=1050//rows
            for j,(f,label) in enumerate(shots):
                x=1257+cw*(j%cols);y=248+ch*(j//cols)
                place(sheet,f,(x,y,cw-12,ch-55))
                draw.text((x+9,y+ch-47),label,font=font(24),fill='#725e67')
            encoded=BytesIO();sheet.save(encoded,format='JPEG',quality=91,subsampling=0,optimize=True)
            z.writestr(str(number)+'-'+title+'.jpg',encoded.getvalue())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for n in ('refs','body','detail','extra','phoenix','output'):parser.add_argument(n,type=Path)
    archive(**vars(parser.parse_args()))
