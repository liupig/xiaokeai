"""Package the four reloaded GLBs. No character, animation tracks, or app state."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
work = HERE.parent / 'out/v30'
target = HERE.parents[1] / 'artifacts/日常道具精修-30'
titles = {'chair': '绗缝软座', 'phone': '海月手机', 'watch': '星月腕表', 'cup': '潮汐瓷杯'}

def release():
    report = json.loads((work / 'verify.json').read_bytes())
    assert set(report) == set(titles)
    assert len({v for r in report.values() for v in r['actions']}) == 21
    target.mkdir(exist_ok=True,parents=True)
    desc = """日常道具精修 V30

四件 GLB 均以米为单位，使用 Y 轴向上。颜色贴图嵌在模型里。
使用小可爱舞台时，道具跟随原有动作自动出现，无需手动导入这四个文件。
这些模型可以单独导入其他 3D 软件。角色、动作与运行时逻辑不包含在 GLB 中。

chair.glb　绗缝软座
原点在椅面中心，脚座下沿为 -0.498 米，中央软垫高出原点 9 毫米。保留无靠背结构给裙摆和尾巴让位。
phone.glb　海月手机
原点在机身中心。屏幕朝向 -Z，双镜头和浪纹背面朝向 +Z。
watch.glb　星月腕表
原点在表带环中心。+Y 指向手肘，表面朝向 +Z。指针为固定造型。
cup.glb　潮汐瓷杯
原点在杯身中心。Tea 是独立的茶面，在小可爱舞台会根据喝水动作调整倾角。单独的 GLB 使用静止茶面。
"""
    (target / '说明.txt').write_text(desc, encoding='utf-8-sig')
    for name,r in report.items():
        path = work / (name + '.glb')
        data = path.read_bytes()
        assert data[:4] == b'glTF' and len(data)==int.from_bytes(data[8:12],'little')
        chunks = json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
        assert r['maps'] == len(chunks['images']) and all('bufferView' in i for i in chunks['images'])
        assert 'animations' not in chunks and 'skins' not in chunks
        r['sha256'] = hashlib.sha256(data).hexdigest()
        shutil.copyfile(path,target / path.name)
    (target / '模型检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    (target / '启动试镜.cmd').write_bytes(
        b'@echo off\r\ncd /d "%~dp0..\\.."\r\nnode "motionlab\\review30\\serve.cjs"\r\n')
    archive = target / '日常道具模型-30.zip'
    with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in [n+'.glb' for n in titles]+['说明.txt']:
            z.write(target / f,f)
    archive.with_suffix('.tmp').replace(archive)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for n in titles:
            assert hashlib.sha256(z.read(n+'.glb')).hexdigest()==report[n]['sha256']
    print(archive,archive.stat().st_size)

if __name__=='__main__':
    release()
