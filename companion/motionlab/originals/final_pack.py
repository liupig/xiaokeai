"""Check the installed masters, optionally export or register them without old review folders."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / 'assets/motions/xiaokeai-original'
DANCE = PACK.parent / 'xiaokeai-dance'
ANNOTATIONS = ROOT / 'motionlab/annotations'
V05_DIGEST = '64145d270f32a758f65fa9305671a8d2b0770afd6ca309413f96cdd06871dc7e'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def reference05():
    """For the historical compiler only. No archived or installed V05 files are needed."""
    from build import compile_reference
    data = compile_reference()
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    require(sha256(raw).hexdigest() == V05_DIGEST, 'V05 compiler output changed')
    return data


def verify(directory, manifest):
    pack = manifest['pack']
    require(pack in (PACK.name, DANCE.name) and manifest['fps'] == 30, 'Unknown pack or fps')
    daily = pack == PACK.name
    total = 264 if daily else 34
    rows = manifest['motions']
    require(len(rows) == len({m['sha256'] for m in rows}) == total, 'Missing or duplicate takes')
    require({m['id'] for m in rows} == set(range(1, total + 1)), 'Unexpected motion IDs')
    names = {m['file'] for m in rows}
    require(len(names) == total and {p.name for p in directory.iterdir()} == names | {'manifest.json'},
            f'Unexpected files in {directory}')
    index = directory / 'manifest.json'
    require(not index.is_symlink() and json.loads(index.read_bytes()) == manifest, 'Unexpected manifest')
    if daily:
        require(manifest['version'] == 32, 'Expected V32')
        require({m['id'] for m in rows if m['edition'] == 29} == {124, 264}, 'Missing V29 floor sits')
        for path in ANNOTATIONS.glob('*-??.json'):
            if path.stem[-2:] not in ('06', '07', '08', '09', '10', '28', '29'):
                continue
            for key, record in json.loads(path.read_bytes())['entries'].items():
                if key.isdigit() and record.get('flagged'):
                    require(record.get('hash') and record['hash'] not in {m['sha256'] for m in rows},
                            f'Flagged take from {path.name} #{key}')
    for row in rows:
        name = row['file']
        p = directory / name
        require(Path(name).name == name and p.suffix == '.vmd' and p.is_file() and
                not p.is_symlink() and p.resolve().parent == directory.resolve(), str(p))
        data = p.read_bytes()
        require(data.startswith(b'Vocaloid Motion Data 0002') and sha256(data).hexdigest() == row['sha256'], name)
        header = data[30:50].split(b'\0')[0]
        if daily:
            require(header == (b'Xiaokeai LowerFK' if row['lowerFK'] else b'Xiaokeai UpperBody'), name)
        else:
            require(row['category'] == 'dance' and header == b'Xiaokeai LowerFK' and
                    row['edition'] == (27 if row['id'] == 22 else 26), name)


def checked(source):
    require(source in (PACK, DANCE) and source.resolve() == source, 'Unexpected asset root')
    manifest = json.loads((source / 'manifest.json').read_bytes())
    require(manifest['pack'] == source.name, 'Incorrect pack location')
    verify(source, manifest)
    return manifest


def build(out, source=PACK):
    """Copy just one verified release into a new or empty export directory."""
    manifest = checked(source)
    require(not out.resolve().is_relative_to(PACK.parent.resolve()), 'Export outside the live library')
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), 'Use an empty export directory')
    for name in ['manifest.json', *(m['file'] for m in manifest['motions'])]:
        shutil.copyfile(source / name, out / name)
    verify(out, manifest)
    return manifest


def install(source=PACK):
    """Register missing assets in the local catalog. Never rewrite files, approvals or IDs."""
    manifest = checked(source)
    sys.path.insert(0, str(ROOT / 'backend'))
    from app.paths import DB_PATH, MOTIONS_DIR
    require(DB_PATH.resolve() == ROOT / 'backend/data/app.db' and DB_PATH.is_file()
            and MOTIONS_DIR.resolve() == PACK.parent, 'Expected the local development library')
    from sqlmodel import Session
    from app.db import engine
    from app.services.catalog import register_motion

    with Session(engine) as session:
        for m in manifest['motions']:
            file = source / m['file']
            meta = dict(category=m['category'], review_status='pending', edition=m['edition'], group=m['group'])
            label = f"原创·{m['id']:02d} {m['title']}" if source == PACK else file.stem
            asset = register_motion(session, file, meta=meta, label=label)
            require(asset and asset.path == f'motions/{source.name}/{file.name}' and
                    asset.size == file.stat().st_size, f'Catalog conflict: {file.name}')
        session.commit()


def main(source=PACK):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true', help='register missing files in the local database')
    parser.add_argument('--archive', type=Path, help='write a new portable ZIP outside the motion library')
    args = parser.parse_args()
    manifest = checked(source)
    if args.archive:
        archive = args.archive
        require(not archive.resolve().is_relative_to(PACK.parent.resolve()) and archive.suffix.lower() == '.zip',
                'Choose a new ZIP outside the live library')
        archive.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive, 'x', compression=ZIP_DEFLATED) as z:
            for name in ['manifest.json', *(m['file'] for m in manifest['motions'])]:
                z.write(source / name, f'{source.name}/{name}')
        with ZipFile(archive) as z:
            require(z.testzip() is None, 'Invalid ZIP')
    if args.install:
        install(source)
    print(f"{source.name}: {len(manifest['motions'])} verified")


if __name__ == '__main__':
    main()
