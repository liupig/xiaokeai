from pathlib import Path
root=Path(__file__).resolve().parents[1]
items=sorted((root/'验收对照').glob('*.jpg'))
assert len(items)==50
rows=['# 妲己 · 分部验收索引','','[夕照原图与渲染](review/Daji-match.jpg)　 [三视图](review/Daji-turnaround.jpg)　 [修改前后](review/Daji-progress.jpg)　 [工程说明](README.md)','','## 建模和材质','','[![灰模和部件](review/contact-1.jpg)](review/contact-1.jpg)','']
groups={1:'灰模与三视图',7:'头脸与发饰',13:'泳装与配饰',18:'腰纱与尾毛',21:'实机舞台',24:'姿势、饰件和灯光返修',29:'原画同区域对照',41:'本轮头脸、头发与身体返修',49:'颌颈连接与眼角复查'}
for i,file in enumerate(items,1):
 if i==21:rows+=['','## 舞台和夕照实渲','','[![舞台与原画对照](review/contact-2.jpg)](review/contact-2.jpg)','']
 if i==41:rows+=['','## 第三版修形','','[![脸和身体逐项比较](review/contact-3.jpg)](review/contact-3.jpg)','']
 if i in groups:rows+=['','### '+groups[i],'']
 rows.append('- ['+file.stem.replace('-','　',1)+'](验收对照/'+file.name+')')
(root/'验收索引.md').write_text('\n'.join(rows)+'\n','utf8')
