"""Audit a single PMX release ZIP, including declared Xiaokeai maps and strand data."""
import argparse
import json
import posixpath
import re
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path


class Reader:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def take(self, size):
        end = self.pos + size
        if size < 0 or end > len(self.data):
            raise ValueError("Invalid PMX length or truncated file")
        part = self.data[self.pos:end]
        self.pos = end
        return part

    def byte(self):
        return self.take(1)[0]

    def count(self):
        value, = struct.unpack("<i", self.take(4))
        if value < 0:
            raise ValueError("Negative PMX count")
        return value

    def string(self):
        return self.take(self.count()).tobytes().decode(self.encoding)


def read_materials(data):
    r = Reader(data)
    if r.take(4) != b"PMX ":
        raise ValueError("Invalid PMX signature")
    version, = struct.unpack("<f", r.take(4))
    params = r.take(r.byte())
    if round(version, 2) not in (2.0,2.1) or len(params) < 8:
        raise ValueError("Expected a PMX 2.0 or 2.1 header")
    charset, extra_uv, vertex_index, texture_index, _, bone_index, _, _ = params[:8]
    if charset > 1 or extra_uv > 4 or any(n not in (1,2,4) for n in params[2:8]):
        raise ValueError("Unsupported PMX encoding or index dimensions")
    r.encoding = ("utf-16-le","utf-8")[charset]
    name, _, _, _ = [r.string() for _ in range(4)]
    sizes = (bone_index, 2*bone_index+4, 4*bone_index+16, 2*bone_index+40, 4*bone_index+16)
    for _ in range(r.count()):
        r.take(32+extra_uv*16)
        weight = r.byte()
        if weight >= len(sizes):
            raise ValueError("Unknown PMX vertex weight type")
        r.take(sizes[weight]+4)
    index_count = r.count()
    r.take(index_count*vertex_index)
    textures = [r.string() for _ in range(r.count())]
    slots = []
    total = 0
    for _ in range(r.count()):
        slot = r.string()
        r.string()
        r.take(65)  # diffuse, specular, exponent, ambient, flags, edge RGBA and width
        def texture_ref():
            idx = int.from_bytes(r.take(texture_index),"little",signed=True)
            if idx < -1 or idx >= len(textures):
                raise ValueError(f"Out-of-range texture index in {slot}")
            return textures[idx] if idx >= 0 else None
        base, sphere = texture_ref(), texture_ref()
        r.byte()
        shared = r.byte()
        if shared not in (0,1):
            raise ValueError(f"Invalid toon flag in {slot}")
        toon = None
        if shared:
            r.byte()
        else:
            toon = texture_ref()
        r.string()
        count = r.count()
        if count % 3:
            raise ValueError(f"Incomplete triangle in {slot}")
        total += count
        slots.append(dict(slot=slot,triangles=count//3,textures=[t for t in (base,sphere,toon) if t]))
    if total != index_count:
        raise ValueError("Material index counts do not match mesh")
    # At minimum there are counts for bones, morphs, display frames, rigids and joints.
    # The actual contents of these sections are tested by the target importer.
    if len(r.data) - r.pos < 20:
        raise ValueError("PMX ends before the required sections following materials")
    return name,textures,slots


def inspect_groom(archive, member):
    # Match the XHS1 / XHS2 layout accepted by the stage. CRC is checked on the full ZIP.
    with archive.open(member) as stream:
        header = stream.read(44)
    if len(header) != 44:
        raise ValueError(f"Truncated strand header: {member.filename}")
    magic, count, rows, crown = struct.unpack_from("<4sIII", header)
    stride = {b"XHS1": 8, b"XHS2": 12}.get(magic)
    points = count * rows
    if (not stride or not count or not 2 <= rows <= 256 or crown > count
            or points > 4194304 or member.file_size != 44 + points * stride):
        raise ValueError(f"Invalid strand data: {member.filename}")
    return dict(path=member.filename, strands=count, points_per_strand=rows)


def normalized(path):
    path = path.replace("\\","/")
    result = posixpath.normpath(path)
    if path.startswith("/") or re.match(r"^[A-Za-z]:",path) or result in (".","..") or result.startswith("../"):
        raise ValueError(f"Path outside the archive: {path}")
    return result


def audit(path):
    with zipfile.ZipFile(path) as z:
        members = [f for f in z.infolist() if not f.is_dir()]
        names = [normalized(f.filename) for f in members]
        if any(count>1 for count in Counter(n.casefold() for n in names).values()):
            raise ValueError("Duplicate or case-colliding archive paths")
        files = dict(zip(names,members))
        models = [p for p in files if p.lower().endswith(".pmx")]
        if len(models)!=1:
            raise ValueError(f"Expected one final PMX, found {len(models)}")
        corrupt = z.testzip()
        if corrupt:
            raise ValueError(f"CRC failure in {corrupt}")
        pmx, = models
        name,textures,slots = read_materials(z.read(files[pmx]))
        active = [row for row in slots if row["triangles"]]
        folder = posixpath.dirname(pmx)
        def relative(p):
            if not isinstance(p,str) or not p or re.match(r"^([/\\]|[A-Za-z]:)",p):
                raise ValueError(f"Invalid relative resource: {p!r}")
            return normalized(posixpath.join(folder,p))
        texture_table = {relative(t) for t in textures if t}
        profile_files = set()
        sidecar = relative("xiaokeai-pbr.json")
        slot_names = {row["slot"] for row in slots}
        mapped = {}
        unmatched_slots = set()
        groom = None
        if sidecar in files:
            profile = json.loads(z.read(files[sidecar]))
            if not isinstance(profile,dict) or profile.get("version")!=1:
                raise ValueError("Unsupported xiaokeai-pbr.json")
            # The stage selects the last matching recipe per slot before loading maps.
            recipes = {}
            for recipe in profile["finishes"]:
                unmatched_slots.update(set(recipe["materials"]) - slot_names)
                for slot in slot_names.intersection(recipe["materials"]):
                    recipes[slot] = recipe
            def add_map(label):
                if not isinstance(label, str) or not re.fullmatch("[a-z0-9-]+", label):
                    raise ValueError(f"Invalid Xiaokeai material map name: {label!r}")
                profile_files.add(relative("textures/yuexiao-"+label+"-finish.png"))
            for slot, recipe in recipes.items():
                label = recipe.get("map")
                if label:
                    add_map(label)
                mapped[slot] = "skin" if label and recipe.get("skinScatter") else "physical"
            for slot,mask in profile.get("skinZones",{"Face_":"skin-zones"}).items():
                if slot in slot_names:
                    mapped[slot] = "skin"
                    add_map(mask)
            hair_file = profile.get("strandGroom")
            if hair_file:
                if not isinstance(hair_file, str) or not re.fullmatch(r"hair-[a-f0-9]{16}\.bin", hair_file):
                    raise ValueError(f"Invalid Xiaokeai strand path: {hair_file!r}")
                hair_path = relative(hair_file)
                profile_files.add(hair_path)
                if hair_path in files:
                    groom = inspect_groom(z, files[hair_path])
        for row in active:
            row["finish"] = mapped.get(row["slot"],"native")
        missing = (texture_table | profile_files) - files.keys()
        used_textures = {relative(t) for slot in slots for t in slot["textures"]}
        return dict(model=name,pmx=pmx,members=len(files),packed_bytes=path.stat().st_size,
                    has_xiaokeai_pbr=sidecar in files,strand_groom=groom,
                    coverage=dict(Counter(row["finish"] for row in active)),
                    missing=sorted(missing), missing_table_only=sorted(missing - used_textures - profile_files),
                    unmatched_finish_slots=sorted(unmatched_slots),materials=active,
                    largest=[dict(path=f.filename,packed_bytes=f.compress_size)
                             for f in sorted(members,key=lambda f:f.compress_size,reverse=True)[:5]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--require-strands", action="store_true",
                        help="Require a Xiaokeai profile with a readable strand groom.")
    args = parser.parse_args()
    try:
        report = audit(args.archive)
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,RuntimeError) as error:
        print(f"Audit failed: {error}",file=sys.stderr)
        return 2
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if args.require_strands and report["strand_groom"] is None:
        print("Expected Xiaokeai strand data, but no usable groom was found.", file=sys.stderr)
        return 1
    return 1 if report["missing"] else 0


if __name__=="__main__":
    sys.exit(main())
