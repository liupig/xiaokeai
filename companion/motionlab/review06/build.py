"""Build the local review page from the exported 06 package and MP4 previews only."""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

SRC = Path(__file__).resolve().parent
OUT = SRC.parents[1] / "artifacts" / "原创日常动作库-06"
RENDER = SRC.parent / "out" / "v6"
CACHE = RENDER / "review-thumbs"
PAGE = "动作审片.html"


def archived(file, name):
    with ZipFile(OUT / file) as z:
        return json.loads(z.read(name))


def seat_clip(row, path):
    frames = RENDER / "seatTakes/latest/B" / str(row["id"])
    if path.exists():
        return
    info = json.loads((frames / "info.json").read_bytes())
    assert info["hash"] == row["sha256"]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp.mp4")
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y", "-framerate", "15", "-start_number", "0",
        "-i", str(frames / "jpg%d.jpg"), "-frames:v", str(row["lastFrame"] // 2),
        "-an", "-filter_threads", "1", "-pix_fmt", "yuv420p", "-c:v", "libx264",
        "-threads", "2", "-preset", "veryfast", "-crf", "15", "-movflags", "+faststart", str(temp)
    ], check=True)
    temp.replace(path)


def entry(pair):
    row, seat = pair
    i, title = row["id"], row["title"]
    group = "坐姿备选" if seat else ("对话" if row["usage"] == "chat" else "闲置")
    prefix = "S" if seat else ""
    code = f"{prefix}{i:03}"
    path = OUT / ("审片素材" if seat else "逐段试播") / group / f"{i:03} {title}.mp4"
    if seat:
        seat_clip(seat, path)
    assert path.is_file() and path.stat().st_size
    source = seat or row
    frames = source["lastFrame"]
    peak = seat["wave"] if seat else row["previewFrame"]
    if not seat and i == 1:
        peak = 26  # Use the open-eyed frame just before the blink in the greeting.
    stamp = sha256(path.read_bytes()).hexdigest()
    thumb = CACHE / f"{stamp}-{peak}.jpg"
    if not thumb.exists():
        count = int(subprocess.check_output([
            "ffprobe", "-loglevel", "error", "-select_streams", "v:0",
            "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(path)]))
        assert count == frames // 2, (i, count, frames)
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "1",
            "-ss", f"{peak / 30:.6f}", "-i", str(path), "-frames:v", "1",
            "-filter_threads", "1", "-vf", "scale=132:132:flags=lanczos", "-q:v", "4", str(thumb)
        ], check=True)
    return dict(key=code, id=i, title=title, group=group, family=row["family"],
                heart=row["heart"], action="坐姿回应" if seat else row["action"],
                titleHint=("坐着挥手后再起身" if seat else row["note"]),
                src=path.relative_to(OUT).as_posix(), frames=frames, peak=peak,
                hash=source["sha256"], poster="data:image/jpeg;base64," + base64.b64encode(thumb.read_bytes()).decode())


def prepare():
    CACHE.mkdir(parents=True, exist_ok=True)
    pack = archived("xiaokeai-original-06.zip", "xiaokeai-original/manifest.json")
    seats = archived("坐姿挥手-19个备选.zip", "seated-reply/index.json")
    report = json.loads((OUT / "复核记录.json").read_bytes())["motions"]
    assert pack["version"] == 6 and len(seats) == 19 and len(pack["motions"]) == len(report) == 264
    rows = pack["motions"]
    for n, (row, review) in enumerate(zip(rows, report), 1):
        assert row["id"] == review["id"] == n and row["sha256"] == review["sha256"]
        row.update(heart=n in pack["collections"]["比心合集"], action=review["action"], note=review["note"])
    pairs = [(r, None) for r in rows] + [(rows[s["id"] - 1], s) for s in seats]
    with ThreadPoolExecutor(max_workers=5) as pool:
        clips = list(pool.map(entry, pairs))
    assert len(set(m["key"] for m in clips)) == len(clips)
    (CACHE / "clips.json").write_text(json.dumps(clips, ensure_ascii=False), encoding="utf8")
    print("Prepared", len(clips), "clips", sum(c["frames"] for c in clips) / 30, "seconds")


def assemble():
    catalog = (CACHE / "clips.json").read_text(encoding="utf8")
    clips = json.loads(catalog)
    html = (SRC / "index.html").read_text(encoding="utf8")
    for token, value in [("/*APP_STYLE*/", (SRC / "style.css").read_text(encoding="utf8")),
                         ("/*APP_SCRIPT*/", (SRC / "review.js").read_text(encoding="utf8")),
                         ("__CLIPS__", catalog.replace("<", "\\u003c"))]:
        assert html.count(token) == 1, token
        html = html.replace(token, value)
    (OUT / PAGE).write_text(html, encoding="utf8")
    catalog_out = OUT / "审片素材" / "片单.json"
    catalog_out.parent.mkdir(exist_ok=True)
    catalog_out.write_text(json.dumps([{k: v for k, v in x.items() if k != "poster"} for x in clips],
                                      ensure_ascii=False, indent=2), encoding="utf8")
    cmd = '@echo off\nsetlocal\nset "base=%~dp0..\\.."\nset "app=%base%\\motionlab\\review06\\serve.py"\n' \
          'if not exist "%base%\\backend\\.venv\\Scripts\\pythonw.exe" goto portable\n' \
          'if not exist "%app%" goto portable\n' \
          'start "" "%base%\\backend\\.venv\\Scripts\\pythonw.exe" "%app%"\nexit /b\n' \
          ':portable\nfor %%F in ("%~dp0*.html") do start "" "%%~fF"\n'
    (OUT / "启动审片.cmd").write_text(cmd, encoding="ascii")
    print(OUT / PAGE)


def portable():
    # Only the page and its MP4 files. Exclude all session data, scripts and models.
    index = json.loads((OUT / "审片素材/片单.json").read_bytes())
    output = OUT / "便携审片-06.zip"
    with ZipFile(output, "w") as package:
        package.write(OUT / PAGE, PAGE)
        for row in index:
            media = (OUT / row["src"]).resolve()
            if media.suffix != ".mp4" or not media.is_relative_to(OUT.resolve()):
                raise ValueError("Unexpected path")
            package.write(media, row["src"])
        package.writestr("打开说明.txt", (
            "请先完整解压，再用浏览器打开“动作审片.html”。请保留两个视频子目录。\n"
            "点“从头连播”可播放当前列表。按 F 标记问题，按空格继续。\n"
            "离线版将标记保存在当前浏览器中，与本地服务分开。可在右上角导出标记，"
            "也可以备份全部进度，再到另一台机器或审片入口导入。\n"
        ).encode("utf-8-sig"))
    with ZipFile(output) as package:
        assert len(package.namelist()) == len(index) + 2 and package.testzip() is None
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--page-only", action="store_true")
    parser.add_argument("--portable", action="store_true")
    args = parser.parse_args()
    if not args.page_only:
        prepare()
    if not args.prepare_only:
        assemble()
        if args.portable:
            portable()
