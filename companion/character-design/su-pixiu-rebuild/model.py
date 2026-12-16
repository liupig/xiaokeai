"""Su Pixiu. All pattern coordinates use the 187 front plate at 1024 px high.

Positive x is the model's left, y runs down the plate, z runs towards the back.
Geometry is authored in this coordinate system, then skinned in PMX bind space.
"""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import argparse
import importlib.util
import json
import shutil
import zipfile

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "deepseek-whale-maid/v37/runtime"
PARSER = HERE.parents[1] / "tools/mmd_tools/core/pmx/__init__.py"
spec = importlib.util.spec_from_file_location("pmx", PARSER)
pmx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pmx)
UNIT = .02825


def native(points):
    return (np.asarray(points) - [0, 950, 0]) * [UNIT, -UNIT, UNIT]


def pixels(points):
    return np.asarray(points) / [UNIT, -UNIT, UNIT] + [0, 950, 0]


def curve(points, t):
    return PchipInterpolator(np.linspace(0, 1, len(points)), points, axis=0)(t)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def param(rows, cols):
    return np.meshgrid(np.linspace(0, 1, cols), np.linspace(0, 1, rows))[::-1]


def mix(a, b, t):
    return a * (1-t) + b * t


def bdef(bones, weights):
    w = pmx.BoneWeight()
    if len(bones) == 1:
        w.bones = list(bones)
    elif len(bones) == 2:
        w.type, w.bones, w.weights = 1, list(bones), [float(weights[0])]
    else:
        w.type = 2
        w.bones = list(bones) + [0] * (4-len(bones))
        w.weights = list(weights) + [0.] * (4-len(bones))
    return w


class Studio:
    def __init__(self, refs, runtime):
        self.out = runtime
        self.tex = runtime / "textures"
        self.tex.mkdir(parents=True, exist_ok=True)
        self.refs = {int(f.stem.split("_")[-2]): f for f in refs.glob("*.png")}
        self.model = pmx.Model()
        self.model.name, self.model.name_e = "苏貔貅", "Su Pixiu"
        self.model.comment = "苏貔貅 · 银狐绛绡。以大肥鱼 V37 为底模。底模来源：鸣潮／白泽，小可爱改造：liupig。使用说明见包内文件。"
        self.model.comment_e = "Silver fox, crimson silk. Whale Maid V37 fitting base."
        self.mats, self.faces, self.textures, self.bones = {}, defaultdict(list), {}, {}
        self.read_base()

    def texture(self, filename):
        if filename not in self.textures:
            tex = pmx.Texture()
            tex.path = str(self.tex / filename)
            self.textures[filename] = len(self.model.textures)
            self.model.textures.append(tex)
        return self.textures[filename]

    def material(self, name, texture=None, color=(1,1,1), alpha=1., gloss=0.04):
        mat = pmx.Material()
        mat.name = mat.name_e = name
        mat.diffuse = [*color, alpha]
        mat.specular, mat.ambient = [gloss]*3, [.012,.009,.012]
        mat.edge_color, mat.shininess = [0,0,0,0], 36
        if texture:
            mat.texture = self.texture(texture)
        self.mats[name] = mat
        return name

    def ref(self, index, size):
        return Image.open(self.refs[index]).convert("RGB").resize(size, Image.LANCZOS)

    def bone(self, name, parent, pos, end):
        b = pmx.Bone()
        b.name = b.name_e = name
        b.parent, b.location = self.bones[parent], native(pos).tolist()
        b.displayConnection = (native(end)-native(pos)).tolist()
        b.isMovable = False
        self.bones[name] = len(self.model.bones)
        self.model.bones.append(b)
        return name

    def read_base(self):
        from textures import retouch_base
        base = pmx.load(str(next(BASE.glob("*.pmx"))))
        # Retain the humanoid rig, including IK and twist/append parents.
        cutoff = next(i for i,b in enumerate(base.bones) if b.name == "Tail.0")
        self.model.bones = deepcopy(base.bones[:cutoff])
        self.bones = {b.name:i for i,b in enumerate(self.model.bones)}
        remap, body_vids = {}, []
        offset = 0
        for i,m in enumerate(base.materials[:19]):
            faces = np.asarray(base.faces[offset:offset+m.vertex_count//3])
            offset += len(faces)
            mat = deepcopy(m)
            texpath = None
            if mat.texture >= 0:
                texpath = Path(base.textures[mat.texture].path)
            ids = np.unique(faces)
            texname = retouch_base(self, i, texpath, base, ids)
            if i in (13,17):
                # Ease the concealed chest seam into the lining. The original
                # articulation, neckline, shoulders and visible skin stay fitted.
                for old in ids:
                    vertex=base.vertices[old]
                    x,y,z=pixels(vertex.co)
                    factor=(np.clip((y-299)/9,0,1)*np.clip((349-y)/10,0,1)*
                            np.clip((55-abs(x))/7,0,1)*np.clip((5-z)/12,0,1))
                    vertex.co=(np.asarray(vertex.co)+[0,0,22*UNIT*factor]).tolist()
            mat.texture = self.texture(texname) if texname else -1
            mat.sphere_texture, mat.sphere_texture_mode = -1, 0
            mat.ambient, mat.specular = [.012,.009,.012], [.035]*3
            if i in (0,1,13,14,15,16,17,18):
                mat.diffuse = [1.,1.,1.,mat.diffuse[3]]
            self.mats[mat.name] = mat
            for old in ids:
                if old not in remap:
                    remap[old] = len(self.model.vertices)
                    self.model.vertices.append(base.vertices[old])
            self.faces[mat.name].append(np.array([[remap[j] for j in f] for f in faces]))
            if i in (13,15,17):
                body_vids.extend(remap[j] for j in ids)
        for morph in base.morphs[:13]:
            new = deepcopy(morph)
            new.offsets = [o for o in new.offsets if o.index in remap]
            for o in new.offsets:
                o.index = remap[o.index]
            if new.offsets:
                self.model.morphs.append(new)
        self.body_ids = np.array(body_vids)
        self.body = pixels([self.model.vertices[i].co for i in self.body_ids])
        self.tree = cKDTree(self.body)
        self.model.display[0].data = [(0,self.bones["全ての親"])]
        self.model.display[1].data = [(1,i) for i in range(len(self.model.morphs))]
        self.original_vertices = len(self.model.vertices)

    def blend(self, a, b, t):
        return bdef([self.bones[a],self.bones[b]], [1-t,t])

    def chain(self, names, t):
        v = np.clip(t,0,1)*(len(names)-1)
        i = min(int(v),len(names)-2)
        return self.blend(names[i],names[i+1],v-i)

    def grid(self, mat, p, uv, weights, outward=None, flip=False):
        rows,cols = p.shape[:2]
        idx=np.arange(rows*cols).reshape(rows,cols)
        a,b,c,d = [i.ravel() for i in (idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1])]
        fs=np.concatenate((np.stack((a,b,c),1),np.stack((a,c,d),1)))
        coords=native(p).reshape(-1,3)
        geom=coords[fs]
        n=np.cross(geom[:,1]-geom[:,0],geom[:,2]-geom[:,0])
        if outward is not None:
            want=(np.broadcast_to(outward,p.shape)*[1,-1,1]).reshape(-1,3)
            flip=np.sum(n*want[fs[:,0]])>0
        if flip:
            fs=fs[:,::-1]
            n=-n
        normals=np.zeros_like(coords)
        for corner in range(3):
            np.add.at(normals,fs[:,corner],-n)
        normals=unit(normals)
        if np.allclose(p[:,0],p[:,-1],atol=1e-4):
            v=normals.reshape(rows,cols,3)
            v[:,0]=v[:,-1]=unit(v[:,0]+v[:,-1])
        base=len(self.model.vertices)
        if isinstance(weights,str):
            ws=[bdef([self.bones[weights]],[])]*len(coords)
        elif weights is None:
            _,nearest=self.tree.query(p.reshape(-1,3))
            ws=[self.model.vertices[self.body_ids[i]].weight for i in nearest]
        else:
            ws=weights
        for co,no,tc,w in zip(coords.tolist(),normals.tolist(),uv.reshape(-1,2).tolist(),ws):
            vert=pmx.Vertex()
            vert.co,vert.normal,vert.uv,vert.weight,vert.edge_scale=co,no,tc,w,0.
            self.model.vertices.append(vert)
        self.faces[mat].append(fs+base)
        return base

    def tube(self, mat, path, radius, weight, sides=8, width_axis=None, aspect=1):
        path=np.asarray(path)
        tangent=unit(np.gradient(path,axis=0))
        seed=np.array([0.,0.,1.]) if width_axis is None else np.array(width_axis)
        axis=unit(np.cross(tangent,seed))
        depth=unit(np.cross(axis,tangent))
        t,u=param(len(path),sides+1)
        r=np.broadcast_to(radius,(len(path),))[:,None,None]
        offset=r*(axis[:,None]*np.cos(2*np.pi*u)[:,:,None]+aspect*depth[:,None]*np.sin(2*np.pi*u)[:,:,None])
        ws=weight if isinstance(weight,str) or weight is None else [w for w in weight for _ in range(sides+1)]
        return self.grid(mat,path[:,None]+offset,np.stack((u,t),2),ws,offset)

    def save(self):
        for name,mat in self.mats.items():
            groups=self.faces[name]
            if not groups: continue
            faces=np.concatenate(groups)
            mat.vertex_count=3*len(faces)
            self.model.materials.append(mat)
            self.model.faces.extend(faces.tolist())
        used=sorted({m.texture for m in self.model.materials if m.texture>=0})
        remap={old:new for new,old in enumerate(used)}
        self.model.textures=[self.model.textures[i] for i in used]
        for m in self.model.materials:
            if m.texture>=0:m.texture=remap[m.texture]
        frame=pmx.Display()
        frame.name=frame.name_e="狐耳、狐尾与衣摆"
        frame.data=[(0,i) for n,i in self.bones.items() if n.startswith(("尾","耳","裾","鬓","披"))]
        self.model.display.append(frame)
        pmx.save(str(self.out/"苏貔貅.pmx"),self.model)
        finishes=[]
        for material in self.model.materials:
            n=material.name
            if n.startswith(("Face","Eye")) and n not in ("Face_","Face_Eyewhite","Eye_"):continue
            metal="鎏线" in n
            skin=n.startswith("肌肤") or n in ("Face_","Up_Skin","Down_Skin","QingyiTorso","肌肤 · 锁骨与肩颈")
            rough=.27 if metal else .66 if skin or '霜绒' in n else .43
            finishes.append(dict(materials=[n],map="",tint=([.68,.60,.59] if n=="Face_Eyewhite" else [.79,.72,.73] if skin else [.82,.78,.83]) if material.texture>=0 else [1.,1.,1.],fill=.30 if "后裙" in n or "背腰" in n else .19 if "霜绒" in n else .12 if "透纱" in n else .035,
                                 roughness=rough,metalness=.61 if metal else 0.,bump=0,
                                 anisotropy=.25 if '银' in n or '缎' in n else 0.,
                                 sheen=.17 if not skin else .035,sheenTint='#edcfdf',
                                 sheenRough=.55,coat=.04,coatRough=.46,
                                 specular=.40,env=.39,film=0))
        (self.out/"xiaokeai-pbr.json").write_text(json.dumps({"version":1,"finishes":finishes,"skinZones":{}},ensure_ascii=False),encoding="utf8")
        shutil.copyfile(BASE/"Readme.txt",self.out/"底模原说明.txt")
        (self.out/"角色说明.txt").write_text(self.model.comment+"\n参考：yuhu 181–200。用于本地小可爱舞台。使用底模请遵循原随包说明。",encoding="utf-8-sig")
        print(f"Base {self.original_vertices} vertices. Built {len(self.model.vertices)} vertices, {len(self.model.faces)} faces.",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("references",type=Path)
    parser.add_argument("runtime",type=Path)
    args=parser.parse_args()
    from couture import dress
    from fox import fox
    st=Studio(args.references,args.runtime.resolve())
    from fitting import fit_figure
    fit_figure(st)
    from portrait import portrait
    portrait(st)
    from complexion import legs
    legs(st)
    dress(st)
    fox(st)
    st.save()
    with zipfile.ZipFile(HERE/"苏貔貅-PMX.zip","w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(args.runtime.rglob("*")):
            if file.is_file() and (file.parent!=st.tex or file.name in {Path(t.path).name for t in st.model.textures}): z.write(file,file.relative_to(args.runtime))
