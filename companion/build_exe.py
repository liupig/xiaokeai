#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xiaoke.ai 打包：A 程序包 + B 资源包，以及完全在线包。

用法（在 companion 目录，用后端 venv 的 Python）：
    python build_exe.py              # 只打 A（代码 + 运行时，日常迭代）
    python build_exe.py --content    # 只打 B（模型 / 动作 / 歌曲 / 语音权重）
    python build_exe.py --all        # A 和 B 都打
    python build_exe.py --online     # 完全在线包：动作资产 + 云端语音/向量，无离线模型
    python build_exe.py --skip-7z    # 只出目录，不打 7z

产物不进仓库：A 为 xiaoke-ai-agent-A-时间戳/，B 为 xiaoke-ai-agent-B-同一时间戳/。
一体包（旧）：python build_exe.py --full  → xiaoke-ai-时间戳/（代码+资源打一起）。
在线包：python build_exe.py --online → xiaoke-ai-online-时间戳/。
"""
from __future__ import annotations

import compileall
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

COMPANION = Path(__file__).resolve().parent
BACKEND = COMPANION / "backend"
FRONTEND = COMPANION / "frontend"
DESKTOP = COMPANION / "desktop"
VENV_PY = BACKEND / ".venv" / "Scripts" / "python.exe"

# 国内拉 Electron/Chromium 预编译包（不装 Chrome，内核打进发行目录）
ELECTRON_MIRROR = "https://npmmirror.com/mirrors/electron/"

# games 仓库根；产物默认放到它的上一级（与 games 同级），避免撑爆仓库。
# 盘空间不够时：set XIAOKE_OUT=H:\xiaoke-ai-packs
GAMES_ROOT = COMPANION.parent
OUT_ROOT = Path(os.environ.get("XIAOKE_OUT") or GAMES_ROOT.parent)
WORK_DIR = OUT_ROOT / "_xiaoke-ai_work"
EXE_NAME = "xiaoke-ai.exe"

SEVEN_ZIP_CANDIDATES = (
    Path(r"D:\BingSoft\7-Zip\7z.exe"),
    Path(r"C:\Program Files\7-Zip\7z.exe"),
    Path(r"C:\Program Files (x86)\7-Zip\7z.exe"),
)

SPEECH_KEEP = (
    "sensevoice",
    "gigaam-v3",
    "qwen3-tts-0.6b-customvoice",
    "qwen3-tts-1.7b-customvoice",
    "qwen3-tts-tokenizer",
)


def run(cmd, cwd=None, check=True, env=None):
    print(f"\n>> {' '.join(str(c) for c in cmd)}")
    r = subprocess.run(cmd, cwd=cwd or COMPANION, env=env)
    if check and r.returncode != 0:
        raise SystemExit(f"命令失败（{r.returncode}）：{cmd[0]}")
    return r


def robocopy(src: Path, dst: Path, extra_xd=None, force: bool = False) -> None:
    if not src.exists():
        print(f"  skip（不存在）{src}")
        return
    dst.mkdir(parents=True, exist_ok=True)
    xd = ["__pycache__", ".git", ".venv", "conda-meta", "pkgs", "conda-meta"]
    if extra_xd:
        xd.extend(extra_xd)
    cmd = [
        "robocopy", str(src), str(dst),
        "/E", "/COPY:DAT", "/R:1", "/W:1",
        "/NFL", "/NDL", "/NJH", "/NJS", "/nc", "/ns", "/np",
        "/XF", "*.pyc",
    ]
    for name in xd:
        cmd.extend(["/XD", name])
    if force:
        # Donor online packs can contain newer files than the pinned offline
        # environment. Robocopy normally keeps those newer files, producing a
        # mixture of Python source and binary dependency versions.
        cmd.append("/IS")
    r = subprocess.run(cmd)
    if r.returncode >= 8:
        raise SystemExit(f"robocopy 失败 {r.returncode}: {src} -> {dst}")
    print(f"  ok {src} -> {dst}")


def venv_python() -> Path:
    if VENV_PY.is_file():
        return VENV_PY
    return Path(sys.executable)


def base_prefix(py: Path) -> Path:
    out = subprocess.check_output(
        [str(py), "-c", "import sys; print(sys.base_prefix)"],
        text=True,
    ).strip()
    return Path(out)


def find_7z() -> Path:
    for p in SEVEN_ZIP_CANDIDATES:
        if p.is_file():
            return p
    w = shutil.which("7z") or shutil.which("7z.exe")
    if w:
        return Path(w)
    raise SystemExit(
        "找不到 7z.exe。请安装 7-Zip，或把它放到 D:\\BingSoft\\7-Zip\\7z.exe"
    )


def latest_pack_dir(exclude: Path | None = None) -> Path | None:
    cands = []
    for pat in ("xiaoke-ai-A-*", "xiaoke-ai-*", "xiaoke_ai_*"):
        for p in OUT_ROOT.glob(pat):
            if not p.is_dir():
                continue
            if p.name.startswith("xiaoke-ai-B"):
                continue
            if exclude and p.resolve() == exclude.resolve():
                continue
            if (p / "runtime" / "python.exe").is_file():
                cands.append(p)
    if not cands:
        return None
    return max(cands, key=lambda p: p.name)


def step_frontend(py: Path, version: str) -> None:
    print("\n[1/8] 构建前端（压缩混淆）")
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("找不到 npm，请先安装 Node.js")
    if not (FRONTEND / "node_modules").is_dir():
        run([npm, "install", "--legacy-peer-deps"], cwd=FRONTEND)
    else:
        run([npm, "install", "--legacy-peer-deps", "terser@^5.31.0"], cwd=FRONTEND)
    build_env = os.environ.copy()
    # 版本号必须和整合包目录名保持一致，前端启动时用它和线上发布版本比较。
    build_env["VITE_XIAOKEAI_VERSION"] = version
    run([npm, "run", "build"], cwd=FRONTEND, env=build_env)
    dist = FRONTEND / "dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("前端构建失败：没有 dist/index.html")


def npm_env() -> dict:
    env = os.environ.copy()
    env.setdefault("ELECTRON_MIRROR", ELECTRON_MIRROR)
    return env


def step_electron(dist_dir: Path) -> None:
    print("\n[2/8] 嵌入 Chromium 内核（Electron，不依赖本机 Chrome）")
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("找不到 npm，请先安装 Node.js（打包机用来下载 Electron 内核）")
    if not (DESKTOP / "main.js").is_file() or not (DESKTOP / "package.json").is_file():
        raise SystemExit(f"缺少桌面壳：{DESKTOP / 'main.js'}")
    run([npm, "install"], cwd=DESKTOP, env=npm_env())
    src = DESKTOP / "node_modules" / "electron" / "dist"
    if not (src / "electron.exe").is_file():
        raise SystemExit(f"Electron 内核下载失败：没有 {src / 'electron.exe'}")
    dest = dist_dir / "electron"
    if dest.exists():
        shutil.rmtree(dest)
    robocopy(src, dest)
    app_dir = dest / "resources" / "app"
    if app_dir.exists():
        shutil.rmtree(app_dir)
    app_dir.mkdir(parents=True, exist_ok=True)
    required = ("main.js", "preload.js", "petScreen.js", "trayMenu.js", "branding.js", "package.json")
    for name in required:
        src_file = DESKTOP / name
        if src_file.is_file():
            shutil.copy2(src_file, app_dir / name)
        elif name in required:
            raise SystemExit(f"缺少桌面壳文件：{src_file}")
    shutil.copytree(FRONTEND / "public" / "branding", app_dir / "branding")
    if not (dest / "electron.exe").is_file():
        raise SystemExit("electron/electron.exe 缺失")
    print(f"  ok {dest / 'electron.exe'}")


def _dist_name(info: Path) -> str:
    meta = info / "METADATA"
    try:
        for line in meta.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Name:"):
                return line.split(":", 1)[1].strip().lower()
            if line == "":
                break
    except OSError:
        return ""
    return ""


def drop_stale_dist_info(src_sp: Path, dest_sp: Path) -> None:
    """上一版 runtime 留下的旧 dist-info 会让 importlib 读到旧版本号。"""
    if not src_sp.is_dir() or not dest_sp.is_dir():
        return
    wanted: dict[str, str] = {}
    for info in src_sp.glob("*.dist-info"):
        name = _dist_name(info)
        if name:
            wanted[name] = info.name
    removed = 0
    for info in list(dest_sp.glob("*.dist-info")):
        name = _dist_name(info)
        keep = wanted.get(name)
        if keep and info.name != keep:
            shutil.rmtree(info, ignore_errors=True)
            removed += 1
            print(f"  去掉过期 {info.name}")
    if removed:
        print(f"  去掉 {removed} 个过期 dist-info")


def step_copy_runtime(dist_dir: Path, py: Path) -> None:
    print("\n[3/8] 复制 Python 运行时")
    runtime = dist_dir / "runtime"

    def overlay_base_site_packages() -> None:
        # Some venvs have include-system-site-packages=true. Their own
        # site-packages only contains overrides; FastAPI, torch and other
        # runtime dependencies still live in base_prefix.
        base_sp = base_prefix(py) / "Lib" / "site-packages"
        if base_sp.is_dir():
            dest_sp = runtime / "Lib" / "site-packages"
            # Never merge donor and offline dependencies. Newer donor packages
            # can leave compiled modules that do not exist in the pinned older
            # release and cannot be removed by an overwrite.
            if dest_sp.exists():
                shutil.rmtree(dest_sp)
            robocopy(base_sp, runtime / "Lib" / "site-packages", force=True)
            drop_stale_dist_info(base_sp, runtime / "Lib" / "site-packages")

    def overlay_venv_site_packages() -> None:
        venv_sp = BACKEND / ".venv" / "Lib" / "site-packages"
        if not venv_sp.is_dir():
            return
        dest_sp = runtime / "Lib" / "site-packages"
        for src in venv_sp.iterdir():
            dest = dest_sp / src.name
            if dest.is_dir():
                shutil.rmtree(dest)
            elif dest.exists():
                dest.unlink()
        robocopy(venv_sp, dest_sp, force=True)
        drop_stale_dist_info(venv_sp, dest_sp)

    if (runtime / "python.exe").is_file():
        print(f"  已有 runtime，跳过重拷（{runtime}）")
        overlay_base_site_packages()
        overlay_venv_site_packages()
        return
    prev = latest_pack_dir(exclude=dist_dir)
    if prev is not None:
        print(f"  从上一版拷 runtime：{prev}")
        robocopy(prev / "runtime", runtime)
        overlay_base_site_packages()
        overlay_venv_site_packages()
        if (runtime / "python.exe").is_file():
            return
        print("  上一版 runtime 不完整，改从当前 Python 环境拷")
    src = base_prefix(py)
    print(f"  base_prefix = {src}")
    robocopy(
        src,
        runtime,
        extra_xd=[
            "Doc", "docs", "include", "man", "tcl", "conda-meta", "pkgs", "etc",
            "vllm", "ray", "IPython", "jupyter", "notebook", "nbconvert",
            "gradio", "opencv", "scipy", "sklearn", "pandas", "matplotlib",
        ],
    )
    overlay_base_site_packages()
    if (BACKEND / ".venv" / "Lib" / "site-packages").is_dir():
        print("  叠加 venv site-packages")
    overlay_venv_site_packages()
    if not (runtime / "python.exe").is_file():
        raise SystemExit("runtime/python.exe 缺失")


def step_copy_online_runtime(dist_dir: Path, py: Path) -> None:
    """在线包从标准库和在线依赖新建运行时，不继承开发环境或旧发行包。"""
    print("\n[3/8] 新建纯在线 Python 运行时")
    runtime = dist_dir / "runtime"
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True)
    src = base_prefix(py)
    print(f"  base_prefix = {src}（只拷标准库，不拷 site-packages）")
    for item in src.iterdir():
        if item.is_file() and item.suffix.lower() in {".exe", ".dll", ".zip", ".pth"}:
            shutil.copy2(item, runtime / item.name)
    for name in ("DLLs", "Lib", "libs"):
        if (src / name).is_dir():
            robocopy(src / name, runtime / name, extra_xd=["site-packages"])
    conda_bin = src / "Library" / "bin"
    if conda_bin.is_dir():
        robocopy(conda_bin, runtime / "Library" / "bin")
    if not (runtime / "python.exe").is_file():
        raise SystemExit("在线包 runtime/python.exe 缺失")
    requirements = BACKEND / "requirements-online.txt"
    if not requirements.is_file():
        raise SystemExit(f"缺少在线依赖清单：{requirements}")
    site_packages = runtime / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    run([
        str(py), "-m", "pip", "install",
        "--disable-pip-version-check", "--no-compile", "--upgrade",
        "--target", str(site_packages), "-r", str(requirements),
    ])
    slim_online_runtime(dist_dir)


def step_encrypt_app(dist_dir: Path, py: Path) -> None:
    print("\n[4/8] 加密后端源码（编译为 .pyc，删除 .py）")
    check = subprocess.run(
        [str(venv_python()), "-c", "from app.services.coin_new import coins_box; assert callable(getattr(coins_box, 'purchase', None)); assert callable(getattr(coins_box, 'grant_reward', None))"],
        cwd=str(BACKEND), capture_output=True, text=True,
    )
    if check.returncode:
        raise SystemExit("金币账本扩展缺少消费或奖励接口，请关闭占用该扩展的程序后运行 backend/native/setup_box.py 重新编译，再打包。")
    dest = dist_dir / "app"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(
        BACKEND / "app",
        dest,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    ok = compileall.compile_dir(str(dest), force=True, legacy=True, quiet=1)
    if not ok:
        raise SystemExit("compileall 失败")
    n = 0
    for p in dest.rglob("*.py"):
        p.unlink()
        n += 1
    print(f"  已删除 {n} 个 .py，仅保留字节码")


if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
from app.personas import GENERIC_PERSONA, QINGXIAO_GREETING, QINGXIAO_PERSONA

PACK_KEEP_TABLES = ("cam_review", "character", "asset")
# 发行包只带这三个人。名字和开发库 character.name 一致。
PACK_CHARACTERS = ("清宵", "kelu", "chun")
PACK_MODEL_DIR_FALLBACK = ("qingxiao", "_可露凯速度之星", "椿_魔化")


def _character_kept(name: str) -> bool:
    raw = (name or "").strip()
    if raw == "清宵":
        return True
    return raw.lower() in {"kelu", "chun"}


def _model_path_kept(path: str) -> bool:
    norm = (path or "").replace("\\", "/").lstrip("/")
    return any(norm.startswith(f"models/{folder}/") for folder in PACK_MODEL_DIR_FALLBACK)


def _pack_asset_ok(path_str: str) -> bool:
    raw = (path_str or "").replace("\\", "/")
    return bool(raw) and (COMPANION / "assets" / raw).is_file()


def _pack_character_name(name: str, label: str) -> str:
    if name == "qingxiao":
        return "清宵"
    text = (label or name or "").strip()
    if "_by_" in text:
        text = text.split("_by_")[0]
    return text.strip(" _") or name or "角色"


def export_pack_db(src: Path, dst: Path) -> dict:
    """镜头审查 + 默认可选角色 + 资产表（含舞蹈配乐绑定）。不含密钥、聊天、记忆。"""
    import sqlite3
    from datetime import datetime, timezone

    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    src_conn = sqlite3.connect(str(src))
    dst_conn = sqlite3.connect(str(dst))
    try:
        src_conn.backup(dst_conn)
    finally:
        src_conn.close()
    tables = [
        r[0]
        for r in dst_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    for name in tables:
        if name not in PACK_KEEP_TABLES:
            dst_conn.execute(f'DELETE FROM "{name}"')
    if "asset" in tables:
        # Ownership is explicit for future upgrades.  This migration still
        # replaces the whole catalog; later ones can retain source=user rows.
        dst_conn.execute("UPDATE asset SET source = 'package'")
        gone = [
            row[0]
            for row in dst_conn.execute("SELECT id, path FROM asset")
            if not _pack_asset_ok(row[1])
        ]
        if gone:
            dst_conn.executemany("DELETE FROM asset WHERE id = ?", [(i,) for i in gone])
    keep_model_ids: set[int] = set()
    if "character" in tables:
        for name, aid in dst_conn.execute("SELECT name, model_asset_id FROM character"):
            if _character_kept(name) and aid is not None:
                keep_model_ids.add(int(aid))
        dropped_chars = [
            row[0]
            for row in dst_conn.execute("SELECT id, name FROM character")
            if not _character_kept(row[1])
        ]
        if dropped_chars:
            dst_conn.executemany(
                "DELETE FROM character WHERE id = ?",
                [(i,) for i in dropped_chars],
            )
    if "asset" in tables and not keep_model_ids:
        for aid, path in dst_conn.execute("SELECT id, path FROM asset WHERE kind = 'model'"):
            if _model_path_kept(path):
                keep_model_ids.add(int(aid))
    if "asset" in tables:
        extra_models = [
            row[0]
            for row in dst_conn.execute("SELECT id FROM asset WHERE kind = 'model'")
            if int(row[0]) not in keep_model_ids
        ]
        if extra_models:
            dst_conn.executemany(
                "DELETE FROM asset WHERE id = ?",
                [(i,) for i in extra_models],
            )
    if "character" in tables:
        dst_conn.execute(
            "DELETE FROM character WHERE model_asset_id NOT IN "
            "(SELECT id FROM asset WHERE kind = 'model')"
        )
        used = {
            int(r[0])
            for r in dst_conn.execute("SELECT model_asset_id FROM character")
            if r[0] is not None
        }
        now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(sep=" ")
        for row in dst_conn.execute(
            "SELECT id, name, label, path, fmt FROM asset WHERE kind = 'model'"
        ):
            aid, name, label, path, fmt = row
            if (fmt or "").lower() != "pmx" or not _pack_asset_ok(path):
                continue
            if int(aid) not in keep_model_ids:
                continue
            if int(aid) in used:
                continue
            qx = name == "qingxiao"
            char_name = _pack_character_name(name, label)
            dst_conn.execute(
                "INSERT INTO character "
                "(name, model_asset_id, persona, greeting, voice, emotion_map, "
                "idle_motion, created_at) VALUES (?, ?, ?, ?, '', '{}', '', ?)",
                (
                    char_name,
                    aid,
                    QINGXIAO_PERSONA if qx else GENERIC_PERSONA.format(name=char_name),
                    QINGXIAO_GREETING if qx else "",
                    now,
                ),
            )
    dst_conn.commit()
    counts = {
        "cam_review": 0,
        "character": 0,
        "asset": 0,
    }
    for key in counts:
        if key in tables:
            counts[key] = int(
                dst_conn.execute(f'SELECT COUNT(*) FROM "{key}"').fetchone()[0]
            )
    dst_conn.execute("VACUUM")
    dst_conn.close()
    return counts


def pack_model_dirs() -> list[Path]:
    """发行包里的角色目录：清宵、kelu、chun。优先按开发库里的模型路径。"""
    import sqlite3

    found: list[Path] = []
    db = BACKEND / "data" / "app.db"
    if db.is_file():
        conn = sqlite3.connect(str(db))
        try:
            rows = conn.execute(
                "SELECT c.name, a.path FROM character c "
                "JOIN asset a ON a.id = c.model_asset_id "
                "WHERE a.kind = 'model'"
            ).fetchall()
        except sqlite3.Error:
            rows = []
        finally:
            conn.close()
        for name, path in rows:
            if not _character_kept(str(name or "")):
                continue
            parts = Path(str(path or "").replace("\\", "/")).parts
            if len(parts) < 2 or parts[0] != "models":
                continue
            folder = COMPANION / "assets" / "models" / parts[1]
            if folder.is_dir() and folder not in found:
                found.append(folder)
    if found:
        return found
    root = COMPANION / "assets" / "models"
    return [root / name for name in PACK_MODEL_DIR_FALLBACK if (root / name).is_dir()]


def copy_content_assets(dist_dir: Path) -> None:
    """动作、镜头、歌曲整目录拷。角色模型只拷清宵、kelu、chun。"""
    for name in CONTENT_ASSET_DIRS:
        if name == "models":
            dest = dist_dir / "assets" / "models"
            folders = pack_model_dirs()
            if not folders:
                print("  skip assets/models（没有清宵 / kelu / chun）")
                continue
            for folder in folders:
                print(f"  角色模型 {folder.name} …")
                robocopy(folder, dest / folder.name)
            continue
        src = COMPANION / "assets" / name
        if src.exists():
            robocopy(src, dist_dir / "assets" / name)
        else:
            print(f"  skip assets/{name}")


CONTENT_ASSET_DIRS = ("models", "motions", "cameras", "audio", "music")

# 本地 Qwen TTS 要的 CUDA / PyTorch，放进 B，A 只留瘦 Python。
ML_DIR_NAMES = {
    "torch", "torchaudio", "torchvision", "torchgen", "triton", "functorch", "nvidia", "torio",
}
ML_NAME_PREFIXES = ("torch-", "torchaudio-", "torchvision-", "triton", "nvidia-", "torio-")


def _is_ml_name(name: str) -> bool:
    n = name.lower()
    if n in ML_DIR_NAMES:
        return True
    return n.startswith(ML_NAME_PREFIXES)


def ml_entries(site_packages: Path) -> list[Path]:
    if not site_packages.is_dir():
        return []
    return [p for p in site_packages.iterdir() if _is_ml_name(p.name)]


def strip_build_junk(root: Path) -> int:
    """运行时不需要 .lib / .pdb（torch 里 dnnl.lib 就有 2GB）。"""
    n = 0
    if not root.is_dir():
        return 0
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".lib", ".pdb", ".a"}:
            try:
                p.unlink()
                n += 1
            except OSError:
                pass
    return n


def copy_ml_runtime(src_sp: Path, dest_sp: Path) -> int:
    entries = ml_entries(src_sp)
    if not entries:
        print("  skip ML runtime（源里没有 torch）")
        return 0
    dest_sp.mkdir(parents=True, exist_ok=True)
    n = 0
    for src in entries:
        dst = dest_sp / src.name
        if src.is_dir():
            robocopy(src, dst)
        else:
            shutil.copy2(src, dst)
        n += 1
        print(f"  ok ML {src.name}")
    junk = strip_build_junk(dest_sp)
    print(f"  推理库 → {dest_sp}（{n} 项，去掉 {junk} 个编译文件）")
    return n


def remove_ml_runtime(site_packages: Path) -> int:
    n = 0
    for p in ml_entries(site_packages):
        name = p.name
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.is_file():
            p.unlink(missing_ok=True)
        n += 1
        print(f"  已从 A 去掉 {name}")
    return n


def find_ml_source(*prefer: Path) -> Path | None:
    cands: list[Path] = []
    cands.extend(p for p in prefer if p is not None)
    prev = latest_pack_dir()
    if prev is not None:
        cands.append(prev / "runtime" / "Lib" / "site-packages")
    cands.append(OUT_ROOT / "xiaoke-ai-B" / "runtime" / "Lib" / "site-packages")
    cands.append(BACKEND / ".venv" / "Lib" / "site-packages")
    try:
        cands.append(base_prefix(venv_python()) / "Lib" / "site-packages")
    except Exception:
        pass
    seen: set[str] = set()
    for sp in cands:
        key = str(sp.resolve()) if sp.exists() else str(sp)
        if key in seen:
            continue
        seen.add(key)
        if (sp / "torch").is_dir():
            return sp
    return None


# 开发机 conda/venv 里有、发行版用不到的库（产品代码未 import）。
# 不要删 scipy：qwen-tts → librosa 启动就要它，上次精简后打包版 TTS 直接加载失败。
# 不要删 deepseek_harness / deepseek_harness_runtime：dsh 可执行文件在这个包的 runtime 目录里，A 包要带走。
RUNTIME_DROP_NAMES = {
    "gradio", "gradio_client", "safehttpx",
    "cv2", "opencv_python", "opencv_contrib_python",
    "sklearn", "pandas", "matplotlib", "mpl_toolkits",
    "contourpy", "cycler", "kiwisolver", "fonttools", "fontTools",
    "mistral_common", "openai_harmony", "outlines", "outlines_core",
    "timm", "pythonwin",
    "IPython", "jupyter", "jupyter_client", "jupyter_core",
    "notebook", "nbconvert", "nbformat", "nbclient",
    "vllm", "ray",
}
RUNTIME_DROP_PREFIXES = (
    "gradio", "opencv", "scikit_learn", "scikit-learn",
    "sklearn", "pandas", "matplotlib",
    "mistral_common", "openai_harmony", "outlines", "timm",
    "jupyter", "ipython", "notebook", "nbconvert",
    "vllm", "ray",
)


def _is_drop_name(name: str) -> bool:
    n = name.lower()
    if n.startswith("~"):
        return True
    if n in {x.lower() for x in RUNTIME_DROP_NAMES}:
        return True
    for pfx in RUNTIME_DROP_PREFIXES:
        if n == pfx or n.startswith(pfx + "-") or n.startswith(pfx + "_"):
            return True
    return False


# 在线包不跑本地 ASR / TTS / 向量。这些库留着会多出数 GB，开机也可能去找本地权重。
ONLINE_DROP_NAMES = {
    "torch", "torchaudio", "torchvision", "torchgen", "triton", "functorch", "nvidia",
    "qwen_tts", "qwen3_tts", "qwen3_tts_streaming",
    "transformers", "tokenizers", "huggingface_hub", "safetensors", "accelerate",
    "sherpa_onnx", "sherpa_onnx_core",
    "fastembed", "onnxruntime", "onnxruntime_gpu",
    "scipy", "scipy.libs", "numba", "llvmlite", "librosa", "soundfile",
    "audioread", "pooch", "soxr", "resampy", "lazy_loader",
    "sentence_transformers", "einops", "rapidocr", "modelscope",
}
ONLINE_DROP_PREFIXES = (
    "torch-", "torchaudio-", "torchvision-", "triton-", "nvidia",
    "qwen_tts-", "qwen-tts-", "qwen3_tts", "qwen3-tts",
    "transformers-", "tokenizers-", "huggingface_hub-", "safetensors-", "accelerate-",
    "sherpa_onnx", "sherpa-onnx",
    "fastembed-", "onnxruntime",
    "scipy-", "numba-", "llvmlite-", "librosa-", "soundfile-",
    "audioread-", "pooch-", "soxr-", "resampy-", "lazy_loader-",
    "sentence_transformers-", "sentence-transformers-", "einops-",
    "rapidocr-", "modelscope-",
)


def _is_online_drop(name: str) -> bool:
    n = name.lower()
    if n in ONLINE_DROP_NAMES:
        return True
    for pfx in ONLINE_DROP_PREFIXES:
        if n == pfx or n.startswith(pfx):
            return True
    return False


def strip_online_excluded(site_packages: Path) -> int:
    """删掉只给离线语音 / 向量用的库。edge-tts、dashscope、mem0 留下。"""
    if not site_packages.is_dir():
        return 0
    n = 0
    freed = 0
    for p in list(site_packages.iterdir()):
        if not _is_online_drop(p.name):
            continue
        try:
            if p.is_dir():
                for f in p.rglob("*"):
                    if f.is_file():
                        freed += f.stat().st_size
                shutil.rmtree(p, ignore_errors=True)
            elif p.is_file():
                freed += p.stat().st_size
                p.unlink(missing_ok=True)
            n += 1
            print(f"  去掉离线库 {p.name}")
        except OSError as exc:
            print(f"  skip {p.name}（{exc}）")
    print(f"  共去掉 {n} 项离线库（约 {freed / (1024 ** 3):.2f} GB）")
    return n


def strip_unused_site_packages(site_packages: Path) -> int:
    """删掉开发环境残留（gradio / opencv / sklearn 等），产品跑起来不需要。"""
    if not site_packages.is_dir():
        return 0
    n = 0
    freed = 0
    for p in list(site_packages.iterdir()):
        if not _is_drop_name(p.name):
            continue
        try:
            if p.is_dir():
                for f in p.rglob("*"):
                    if f.is_file():
                        freed += f.stat().st_size
                shutil.rmtree(p, ignore_errors=True)
            elif p.is_file():
                freed += p.stat().st_size
                p.unlink(missing_ok=True)
            n += 1
            print(f"  去掉无关库 {p.name}")
        except OSError as exc:
            print(f"  skip {p.name}（{exc}）")
    print(f"  共去掉 {n} 项无关库（约 {freed / (1024 ** 2):.0f} MB）")
    return n


# qwen-tts → librosa 必依赖。开发机常靠 Anaconda 带一份，venv 里没有；
# 在线包会把这些库删掉，A 若从在线包拷 runtime，不补上就会 ModuleNotFoundError。
TTS_KEEP_PACKAGES = (
    "wetext", "kaldifst", "contractions", "textsearch", "anyascii", "ahocorasick.cp312-win_amd64.pyd",
    "scipy", "scipy.libs", "numba", "llvmlite", "llvmlite.libs",
    "librosa", "audioread", "joblib", "lazy_loader", "msgpack", "pooch", "soxr", "einops", "num2words", "docopt.py",
    "decorator.py", "platformdirs", "packaging", "soundfile.py", "_soundfile.py", "_soundfile_data",
    "cffi", "_cffi_backend.cp312-win_amd64.pyd",
    # huggingface_hub / transformers are not dependencies of the online
    # runtime, so their small HTTP and serialization dependencies need an
    # explicit place in A as well.
    "requests", "urllib3", "certifi", "charset_normalizer", "idna",
    "yaml", "filelock", "fsspec", "tqdm", "typing_extensions.py",
    # Pure-Python torch dependencies stay in A when torch itself moves to B.
    "sympy", "mpmath", "networkx", "PIL",
)


def ensure_tts_python_deps(dest_sp: Path) -> None:
    print("  检查 TTS Python 依赖")
    cands: list[Path] = [BACKEND / ".venv" / "Lib" / "site-packages"]
    try:
        cands.append(base_prefix(venv_python()) / "Lib" / "site-packages")
    except Exception:
        pass
    prev = latest_pack_dir()
    if prev is not None:
        cands.append(prev / "runtime" / "Lib" / "site-packages")
    # A may inherit NumPy from an older online runtime. That runtime has no
    # numba, so a newer NumPy can otherwise survive the copy and break TTS.
    # Always use the NumPy from the backend environment whose requirements
    # constrain it to the numba-compatible range.
    # This venv may expose its base environment through system site-packages.
    numpy_sp = next(
        (sp for sp in cands if (sp / "numpy").is_dir() and (sp / "numba").is_dir()),
        None,
    )
    if numpy_sp is not None:
        for name in ("numpy", "numpy.libs"):
            dest = dest_sp / name
            if dest.is_dir():
                shutil.rmtree(dest)
            elif dest.exists():
                dest.unlink()
            robocopy(numpy_sp / name, dest)
        for info in dest_sp.glob("numpy-*.dist-info"):
            shutil.rmtree(info)
        for info in numpy_sp.glob("numpy-*.dist-info"):
            robocopy(info, dest_sp / info.name)
        print(f"  ok NumPy ← {numpy_sp}（与 numba / Qwen TTS 兼容）")
    for name in TTS_KEEP_PACKAGES:
        dest = dest_sp / name
        if dest.exists():
            src_root = next((sp for sp in cands if (sp / name).exists()), None)
            if src_root is not None:
                stem = {"yaml": "pyyaml", "PIL": "pillow"}.get(name, Path(name).stem.lstrip("_"))
                for info in src_root.glob(f"{stem}-*.dist-info"):
                    if info.is_dir() and not (dest_sp / info.name).exists():
                        robocopy(info, dest_sp / info.name)
            print(f"  ok {name}")
            continue
        src_root = next((sp for sp in cands if (sp / name).exists()), None)
        if src_root is None:
            stem = Path(name).stem.lstrip("_")
            raise SystemExit(
                f"A 运行时缺少 {name}，Qwen TTS 无法加载。"
                f"请先执行：backend\\.venv\\Scripts\\pip install {stem}"
            )
        src = src_root / name
        if src.is_dir():
            robocopy(src, dest)
        else:
            shutil.copy2(src, dest)
        stem = {"yaml": "pyyaml", "PIL": "pillow"}.get(name, Path(name).stem.lstrip("_"))
        for info in src_root.glob(f"{stem}-*.dist-info"):
            if info.is_dir() and not (dest_sp / info.name).exists():
                robocopy(info, dest_sp / info.name)
        print(f"  补上 {name} ← {src_root}")
        if not dest.exists():
            raise SystemExit(f"没能把 {name} 拷进 A 运行时")


def smoke_packed_tts_import(dist_dir: Path) -> None:
    """打包机上用 A 的独立 Python + B 的 torch 试 import，缺库当场失败。"""
    py = dist_dir / "runtime" / "python.exe"
    b_sp = OUT_ROOT / "xiaoke-ai-B" / "runtime" / "Lib" / "site-packages"
    if not py.is_file():
        print("  skip TTS import 冒烟（还没有 runtime python）")
        return
    code = (
        "import os, sys\n"
        f"sp = r'{b_sp}'\n"
        f"a_sp = r'{dist_dir / 'runtime' / 'Lib' / 'site-packages'}'\n"
        "sys.path.insert(0, sp)\n"
        "lib = os.path.join(sp, 'torch', 'lib')\n"
        "if os.path.isdir(lib) and hasattr(os, 'add_dll_directory'):\n"
        "    os.add_dll_directory(lib)\n"
        "from pathlib import Path\n"
        "from librosa.filters import mel\n"
        "import numpy, torch, transformers, qwen_tts\n"
        "from qwen_tts import Qwen3TTSModel\n"
        "assert Path(torch.__file__).is_relative_to(Path(sp)), torch.__file__\n"
        "assert Path(numpy.__file__).is_relative_to(Path(a_sp)), numpy.__file__\n"
        "assert Path(transformers.__file__).is_relative_to(Path(a_sp)), transformers.__file__\n"
        "print('TTS_IMPORT_OK', torch.__version__, numpy.__version__, transformers.__version__)\n"
    )
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    print("  TTS import 冒烟…")
    r = subprocess.run([str(py), "-c", code], env=env, capture_output=True)
    out = (r.stdout or b"").decode("utf-8", "replace") + "\n" + (r.stderr or b"").decode("utf-8", "replace")
    if r.returncode != 0 or "TTS_IMPORT_OK" not in out:
        raise SystemExit(f"打包后 TTS 无法 import：\n{out[-2400:]}")
    print("  ok TTS import 冒烟")


def slim_a_runtime(dist_dir: Path) -> None:
    """A 去掉 torch / CUDA（放到 B），再删开发残留和编译垃圾。"""
    print("\n[3b/8] 精简 A 运行时")
    src_sp = dist_dir / "runtime" / "Lib" / "site-packages"
    if (src_sp / "torch").is_dir():
        staged = WORK_DIR / "ml" / "Lib" / "site-packages"
        copy_ml_runtime(src_sp, staged)
        b_sp = OUT_ROOT / "xiaoke-ai-B" / "runtime" / "Lib" / "site-packages"
        copy_ml_runtime(src_sp, b_sp)
        marker = OUT_ROOT / "xiaoke-ai-B" / "xiaoke-content.json"
        if not marker.is_file():
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(
                json.dumps({"name": "xiaoke-ai-B", "kind": "content", "version": 1}, ensure_ascii=False, indent=2)
                + "\n",
                encoding="utf-8",
            )
        remove_ml_runtime(src_sp)
    else:
        print("  A 里没有 torch（已在 B 或不需要）")
    strip_unused_site_packages(src_sp)
    ensure_tts_python_deps(src_sp)
    smoke_packed_tts_import(dist_dir)
    junk = strip_build_junk(dist_dir / "runtime")
    print(f"  A runtime 去掉编译文件 {junk} 个")


def smoke_online_deps(dist_dir: Path) -> None:
    """离线库必须不在，在线语音和记忆的依赖必须还在。"""
    py = dist_dir / "runtime" / "python.exe"
    if not py.is_file():
        raise SystemExit("在线包没有 runtime/python.exe")
    code = (
        "import importlib.util\n"
        "banned = (\n"
        "    'torch', 'torchaudio', 'torchvision', 'qwen_tts', 'qwen3_tts_streaming',\n"
        "    'sherpa_onnx', 'fastembed', 'onnxruntime', 'transformers', 'tokenizers',\n"
        "    'accelerate', 'scipy', 'librosa', 'soundfile', 'sentence_transformers',\n"
        "    'rapidocr', 'cv2', 'modelscope',\n"
        ")\n"
        "for name in banned:\n"
        "    if importlib.util.find_spec(name) is not None:\n"
        "        raise SystemExit('offline/vision package still present: ' + name)\n"
        "import edge_tts, dashscope, fastapi, mem0, numpy, httpx, websockets, PIL, jieba\n"
        "print('ONLINE_DEPS_OK')\n"
    )
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env.pop("PYTHONPATH", None)
    print("  在线依赖冒烟…")
    r = subprocess.run([str(py), "-c", code], env=env, capture_output=True, text=True)
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    if r.returncode != 0 or "ONLINE_DEPS_OK" not in out:
        raise SystemExit(f"在线包运行时不完整：\n{out[-2400:]}")
    print("  ok 在线依赖冒烟")


def slim_online_runtime(dist_dir: Path) -> None:
    """在线包去掉 torch / CUDA 和离线 ASR、TTS、向量库。不写进 B。"""
    print("\n[3b/8] 在线包精简运行时（去掉本地 ASR / TTS / 向量 / PyTorch）")
    src_sp = dist_dir / "runtime" / "Lib" / "site-packages"
    remove_ml_runtime(src_sp)
    strip_unused_site_packages(src_sp)
    strip_online_excluded(src_sp)
    junk = strip_build_junk(dist_dir / "runtime")
    print(f"  在线包 runtime 去掉编译文件 {junk} 个")
    smoke_online_deps(dist_dir)


def _copy_tools_7z(dist_dir: Path) -> None:
    tools = dist_dir / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    seven_src = None
    for cand in (
        Path(r"D:\BingSoft\7-Zip"),
        Path(r"C:\Program Files\7-Zip"),
        Path(r"C:\Program Files (x86)\7-Zip"),
    ):
        if (cand / "7z.exe").is_file():
            seven_src = cand
            break
    if seven_src:
        for name in ("7z.exe", "7z.dll"):
            src = seven_src / name
            if src.is_file():
                shutil.copy2(src, tools / name)
        print(f"  ok tools/7z.exe ← {seven_src}")
    else:
        print("  skip 7z（没找到 7-Zip，rar 解压可能失败）")


def copy_vehicle_photos(dist_dir: Path) -> None:
    """车企官网图片单独核对再发行许可，未收录的车型继续使用内置插画。"""
    src = COMPANION / "assets" / "vehicle-photos"
    manifest = src / "sources.json"
    dest = dist_dir / "assets" / "vehicle-photos"
    sources = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
    approved = {name: row for name, row in sources.items() if row.get("redistribution_approved") is True}
    if dest.is_dir() and any(p.name not in approved for p in dest.glob("*.webp")):
        raise ValueError(f"Build contains stale vehicle photos: {dest}")
    for name, entry in approved.items():
        if Path(name).name != name or not name.endswith(".webp"):
            raise ValueError(f"Invalid vehicle photo name: {name}")
        photo = src / name
        if hashlib.sha256(photo.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Vehicle photo changed since review: {name}")
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(photo, dest / name)


def step_copy_payload(dist_dir: Path) -> None:
    """A 包：前端、塔罗牌面、空数据目录。大资源去 B。"""
    print("\n[5/8] 复制前端与轻量资源（不含模型 / 语音权重）")
    web = dist_dir / "web"
    if web.exists():
        shutil.rmtree(web)
    shutil.copytree(FRONTEND / "dist", web)
    print("  ok web/")

    tarot = COMPANION / "assets" / "tarot"
    if tarot.is_dir():
        robocopy(tarot, dist_dir / "assets" / "tarot")
    else:
        (dist_dir / "assets" / "tarot").mkdir(parents=True, exist_ok=True)

    # 许愿池、金币和道具牌面是小图，跟塔罗一样放在 A。漏掉的话道具只剩纯色块。
    tavern = COMPANION / "assets" / "tavern"
    if tavern.is_dir():
        robocopy(tavern, dist_dir / "assets" / "tavern")
        print("  ok assets/tavern")
    else:
        print("  skip assets/tavern（没有魅影酒馆牌面）")

    wish = COMPANION / "assets" / "wish"
    if wish.is_dir():
        robocopy(wish, dist_dir / "assets" / "wish")
        print("  ok assets/wish")
    else:
        print("  skip assets/wish（没有许愿贴图）")

    life = COMPANION / "assets" / "life"
    if life.is_dir():
        robocopy(life, dist_dir / "assets" / "life")
        print("  ok assets/life")
    copy_vehicle_photos(dist_dir)

    journey = COMPANION / "assets" / "journey"
    if journey.is_dir():
        robocopy(journey, dist_dir / "assets" / "journey")
        print("  ok assets/journey")

    # The launcher points COMPANION_ROOT at pack A's exe directory. Spoken
    # commands (tarot, cut, put the cards away) read locales from there. Without
    # this pack, the pet hears "tarot" as ordinary chat.
    loc = COMPANION / "locales"
    dest_loc = dist_dir / "locales"
    if dest_loc.exists():
        shutil.rmtree(dest_loc)
    if loc.is_dir():
        shutil.copytree(loc, dest_loc)
        print("  ok locales/（口头口令）")
    else:
        print("  skip locales（没有语言包，口头塔罗开不了局）")

    _copy_tools_7z(dist_dir)

    data_dst = dist_dir / "data"
    data_dst.mkdir(parents=True, exist_ok=True)
    db_src = BACKEND / "data" / "app.db"
    if db_src.is_file():
        n = export_pack_db(db_src, data_dst / "app.db")
        print(
            f"  ok data/app.db（审查 {n['cam_review']} / "
            f"角色 {n['character']} / 资产 {n['asset']}，不含密钥/聊天）"
        )
    else:
        print("  skip app.db（开发库不存在）")
    review_src = BACKEND / "data" / "cam_review.json"
    if review_src.is_file():
        shutil.copy2(review_src, data_dst / "cam_review.json")
        print("  ok data/cam_review.json")
    for d in ("tmp", "keepsakes", "mem0", "speech", "embed"):
        (dist_dir / "data" / d).mkdir(parents=True, exist_ok=True)

    for leaked in (dist_dir / ".env", data_dst / ".env", dist_dir / "content.path"):
        if leaked.is_file():
            leaked.unlink()
            print(f"  已删除误带的 {leaked.relative_to(dist_dir)}")
    example = COMPANION / "scripts" / ".env.example"
    if example.is_file():
        shutil.copy2(example, dist_dir / ".env.example")
        print("  ok .env.example（空模板，不含 Key）")


def step_copy_payload_full(dist_dir: Path) -> None:
    """旧一体包：A 的轻量文件 + 全部大资源。"""
    step_copy_payload(dist_dir)
    print("\n[5b/8] 一体包：再拷模型 / 动作 / 语音权重")
    copy_content_assets(dist_dir)
    speech_src = BACKEND / "data" / "speech"
    speech_dst = dist_dir / "data" / "speech"
    speech_dst.mkdir(parents=True, exist_ok=True)
    for name in SPEECH_KEEP:
        src = speech_src / name
        if not src.exists():
            src = COMPANION / "data" / "speech" / name
        if src.exists():
            print(f"  语音模型 {name} …")
            robocopy(src, speech_dst / name)
        else:
            print(f"  skip {name}")
    embed_src = BACKEND / "data" / "embed" / "minilm"
    if embed_src.exists():
        print("  embedding MiniLM …")
        robocopy(embed_src, dist_dir / "data" / "embed" / "minilm")
    else:
        print("  skip MiniLM")
    fastembed_src = BACKEND / "data" / "embed" / "fastembed"
    if fastembed_src.exists():
        print("  embedding fastembed cache …")
        robocopy(fastembed_src, dist_dir / "data" / "embed" / "fastembed")
    else:
        print("  skip fastembed cache")


def step_copy_online_assets(dist_dir: Path) -> None:
    """在线包自带角色、动作、镜头、歌曲，不带任何推理权重或视觉服务。"""
    print("\n[5b/8] 在线包：拷动作资产（不含离线语音 / 向量 / 视觉）")
    copy_content_assets(dist_dir)
    for relative in ("data/speech", "data/embed", "eyes", "models"):
        path = dist_dir / relative
        if path.exists():
            shutil.rmtree(path)
    marker = {
        "name": "xiaoke-ai-online",
        "kind": "online",
        "version": 2,
        "asr": "browser",
        "tts": "edge",
        "embedder": "doubao",
        "vision": False,
    }
    (dist_dir / "xiaoke-online.json").write_text(
        json.dumps(marker, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("  ok xiaoke-online.json")


def seed_online_settings(db: Path) -> None:
    """把识别、合成、向量写成云端默认。自动档看到这些记录就不会改回本地。"""
    import sqlite3

    from app.services.autotune import online_settings_patch

    if not db.is_file():
        print("  skip 在线默认引擎（没有 app.db，第一次打开会按标记写入）")
        return
    conn = sqlite3.connect(str(db))
    try:
        names = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "setting" not in names:
            print("  skip 在线默认引擎（库里没有 setting 表）")
            return
        for key, value in online_settings_patch().items():
            blob = json.dumps(value, ensure_ascii=False)
            conn.execute(
                "INSERT INTO setting (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, blob),
            )
        conn.commit()
    finally:
        conn.close()
    print("  ok 默认引擎：识别=浏览器免费 ASR，合成=edge-tts，向量=豆包 embedding")


def smoke_online_app(dist_dir: Path) -> None:
    """用包里的 Python 导入打包后的后端，确认不依赖离线库也能起来。"""
    py = dist_dir / "runtime" / "python.exe"
    if not (dist_dir / "app").is_dir():
        raise SystemExit("在线包还没有 app，无法做导入冒烟")
    code = (
        "import os, sys\n"
        "sys.path.insert(0, os.environ['COMPANION_ROOT'])\n"
        "import app.main\n"
        "from sqlmodel import SQLModel, Session, create_engine\n"
        "from app.models import ChatMessage\n"
        "engine = create_engine('sqlite:///:memory:')\n"
        "SQLModel.metadata.create_all(engine)\n"
        "with Session(engine) as session:\n"
        "    row = ChatMessage(character_id=1, role='user', content='pack smoke')\n"
        "    session.add(row)\n"
        "    session.commit()\n"
        "    assert row.id is not None\n"
        "print('ONLINE_APP_OK')\n"
    )
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env["COMPANION_ROOT"] = str(dist_dir)
    env["NO_PROXY"] = "*"
    print("  在线包后端导入冒烟…")
    r = subprocess.run([str(py), "-c", code], env=env, capture_output=True, text=True)
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    if r.returncode != 0 or "ONLINE_APP_OK" not in out:
        raise SystemExit(f"在线包后端无法导入：\n{out[-2400:]}")
    print("  ok 后端导入冒烟")


def step_copy_content(dist_dir: Path) -> None:
    """B 包：模型、动作、镜头、歌曲、ASR / TTS / embedding。"""
    print("\n[*] 复制资源包 B")
    marker = {
        "name": dist_dir.name,
        "kind": "content",
        "version": 1,
        "eyes": "MiniCPM-V-4.7-1B",
    }
    (dist_dir / "xiaoke-content.json").write_text(
        json.dumps(marker, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("  ok xiaoke-content.json")
    copy_content_assets(dist_dir)
    speech_src = BACKEND / "data" / "speech"
    speech_dst = dist_dir / "data" / "speech"
    speech_dst.mkdir(parents=True, exist_ok=True)
    for name in SPEECH_KEEP:
        src = speech_src / name
        if not src.exists():
            src = COMPANION / "data" / "speech" / name
        if src.exists():
            print(f"  语音模型 {name} …")
            robocopy(src, speech_dst / name)
        else:
            print(f"  skip {name}")
    embed_src = BACKEND / "data" / "embed" / "minilm"
    if embed_src.exists():
        print("  embedding MiniLM …")
        robocopy(embed_src, dist_dir / "data" / "embed" / "minilm")
    else:
        print("  skip MiniLM")
    fastembed_src = BACKEND / "data" / "embed" / "fastembed"
    if fastembed_src.exists():
        print("  embedding fastembed cache …")
        robocopy(fastembed_src, dist_dir / "data" / "embed" / "fastembed")
    else:
        print("  skip fastembed cache")
    print("  PyTorch / CUDA …")
    src = find_ml_source(WORK_DIR / "ml" / "Lib" / "site-packages")
    if src is not None:
        copy_ml_runtime(src, dist_dir / "runtime" / "Lib" / "site-packages")
    else:
        print("  skip torch（找不到源，打 A 或一体包时会带上）")


def step_pyinstaller(dist_dir: Path, py: Path) -> None:
    print("\n[6/8] 打包启动器 exe（源码进 exe）")
    run([str(py), "-m", "pip", "install", "-q", "pyinstaller"])
    spec = COMPANION / "build_exe.spec"
    work = WORK_DIR / "pyi"
    work.mkdir(parents=True, exist_ok=True)
    branding = FRONTEND / "public" / "branding"
    brand = json.loads((branding / "brand.json").read_text(encoding="utf-8"))
    logo = branding / brand["logos"][brand["defaultLogo"]]["file"]
    # PyInstaller converts the selected PNG to the Windows executable icon.
    # Generate a build-local spec so changing the central default also changes the exe.
    spec_text = spec.read_text(encoding="utf-8")
    name_line = "    name='xiaoke-ai',"
    if name_line not in spec_text:
        raise SystemExit("启动器 spec 缺少 xiaoke-ai EXE 配置")
    spec_text = spec_text.replace("['launcher.py']", repr([str(COMPANION / "launcher.py")]))
    spec_text = spec_text.replace(name_line, name_line + "\n    icon=" + repr(str(logo)) + ",")
    spec = work / "branding.spec"
    spec.write_text(spec_text, encoding="utf-8")
    run([
        str(py), "-m", "PyInstaller",
        "--clean", "--noconfirm",
        "--distpath", str(dist_dir),
        "--workpath", str(work),
        str(spec),
    ])
    exe = dist_dir / EXE_NAME
    for legacy_name in ("Xiaoke.exe", "CompanionStudio.exe"):
        legacy = dist_dir / legacy_name
        if not exe.is_file() and legacy.is_file():
            legacy.rename(exe)
    if not exe.is_file():
        raise SystemExit(f"没有生成 {EXE_NAME}")
    print(f"  ok {exe}")


def write_readme_a(dist_dir: Path) -> None:
    print("\n[7/8] 写使用说明（A）")
    text = """xiaoke.ai 程序包 A
======================

这是可运行的程序（代码 + 瘦 Python + 窗口）。
角色、动作、歌曲、离线语音、记忆向量和 PyTorch/CUDA 在资源包 B。

和本程序同一时间戳的 xiaoke-ai-agent-B 放在旁边时会自动认。
也可以在设置 → 资源包里选 B 的目录（里面有 xiaoke-content.json），
关掉窗口再打开。路径记在本目录的 content.path，换 A 不用重选。

双击 xiaoke-ai.exe 打开自带 Chromium 窗口：

  前端  http://127.0.0.1:5211
  后端  http://127.0.0.1:5201

需要：Windows 10+。本地 Qwen TTS 建议有 NVIDIA 显卡。
聊天 Key 在设置面板填，或自己放 .env（参考 .env.example）。

请勿删除 runtime、app、web、electron。
"""
    (dist_dir / "使用说明.txt").write_text(text, encoding="utf-8")


def write_readme_full(dist_dir: Path) -> None:
    print("\n[7/8] 写使用说明（一体包）")
    text = """xiaoke.ai 本地版（一体包）
======================

双击 xiaoke-ai.exe 会打开自带的 Chromium 窗口（不需要安装 Chrome），
并同时启动前端和后端：

  前端页面  http://127.0.0.1:5211
  后端 API  http://127.0.0.1:5201

本目录已含角色、动作、歌曲和离线语音权重，不用再选资源包。

需要：Windows 10+、较新的 NVIDIA 显卡（本地语音合成）。
聊天 Key 在设置面板填，或自己放 .env（参考 .env.example）。

请勿删除 runtime、app、web、electron、assets、data。
"""
    (dist_dir / "使用说明.txt").write_text(text, encoding="utf-8")


def write_readme_online(dist_dir: Path) -> None:
    print("\n[7/8] 写使用说明（在线包）")
    text = """xiaoke.ai 完全在线包
======================

这个包自带角色、动作、镜头和歌曲，双击就能开。
语音识别、语音合成、记忆向量都走云端，没有 SenseVoice、Qwen TTS、
MiniLM、视觉服务、OCR，也没有 PyTorch。不需要 NVIDIA 显卡，也不用再选资源包 B。

双击 xiaoke-ai.exe 打开自带 Chromium 窗口：

  前端  http://127.0.0.1:5211
  后端  http://127.0.0.1:5201

第一次用只需：设置 → AI 对话，填入火山方舟的 base_url / api_key / model。
对话和记忆向量使用方舟 Key；向量优先用 doubao-embedding-vision-251215。
默认识别是免费的浏览器 Web Speech，合成是免费的 edge-tts，不需要语音 Key。
豆包和小米语音都是可选项，不是必填项：
  豆包 ASR 可用方舟音频理解兜底；豆包 TTS 要 VOLC_SPEECH_API_KEY。
  小米 LLM/TTS 用 XIAOMI_KEY，模型 mimo-v2.6-flash，TTS 引擎选 mimo。
.env.example 是空模板；发行包不含开发机的 Key。

改用阿里百炼时：对话地址改成百炼，识别改「阿里」，合成改 CosyVoice。
改用 OpenAI 或 Gemini 时，识别、合成、向量也改成同一家。
不想配语音 Key 时，识别可改浏览器 Web Speech，合成可改 edge-tts。

设置里资源包一行：角色和动作是勾，语音 / 向量 / PyTorch 是横线，这是正常的。

需要：Windows 10+，能访问对应云服务。
请勿删除 runtime、app、web、electron、assets、xiaoke-online.json。
"""
    (dist_dir / "使用说明.txt").write_text(text, encoding="utf-8")


def write_readme_b(dist_dir: Path) -> None:
    print("\n[*] 写使用说明（B）")
    text = """xiaoke.ai 资源包 B
======================

这是大资源，一般不用重打：

  assets/models     角色模型（清宵、kelu、chun）
  assets/motions    动作
  assets/cameras    镜头
  assets/audio      动作自带音频
  assets/music      舞蹈兜底曲库
  data/speech       SenseVoice + Qwen3-TTS
  data/embed        记忆用 MiniLM / fastembed
  runtime/Lib/.../torch   本地 Qwen TTS 用的 PyTorch / CUDA
  eyes/                 MiniCPM-V 4.7 1B 视觉服务（单独进程，共用上面的 PyTorch）
  models/MiniCPM-V-4.7-1B   视觉模型权重

解压后，和同一时间戳的程序包 A 放在同一层，打开 A 会自动认。
也可以在设置 → 资源包里填本目录路径。
看到 xiaoke-content.json 就说明选对了。
"""
    (dist_dir / "使用说明.txt").write_text(text, encoding="utf-8")


def step_7z(dist_dir: Path) -> Path:
    print("\n[8/8] 打 7z 压缩包")
    logs = dist_dir / "logs"
    if logs.is_dir():
        shutil.rmtree(logs, ignore_errors=True)
    seven = find_7z()
    archive = dist_dir.with_suffix(".7z")
    # 先写到不跟目录同名的临时包。旧的 .7z 成功后再换，避免 7z 多线程
    # 在 Windows 上打不开源文件，或把 xiaoke-ai-B 目录冲掉。
    tmp = dist_dir.parent / f"{dist_dir.name}.part.7z"
    if tmp.exists():
        tmp.unlink()
    run([
        str(seven), "a", "-t7z",
        "-mx=3", "-mmt=1",
        str(tmp),
        str(dist_dir.name),
    ], cwd=dist_dir.parent)
    if not tmp.is_file() or tmp.stat().st_size < 1024:
        raise SystemExit("没有生成 7z")
    if not dist_dir.is_dir():
        raise SystemExit(f"压缩后源目录消失：{dist_dir}")
    if archive.exists():
        archive.unlink()
    tmp.replace(archive)
    size_gb = archive.stat().st_size / (1024 ** 3)
    print(f"  ok {archive}  ({size_gb:.2f} GB)")
    return archive


def cleanup_work() -> None:
    for d in (WORK_DIR, OUT_ROOT / "_xiaoke_ai_work"):
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
    leftover = COMPANION / "build"
    if leftover.exists():
        shutil.rmtree(leftover, ignore_errors=True)


def _archive(dist_dir: Path, skip_7z: bool) -> Path | None:
    if skip_7z:
        print("\n[8/8] 跳过 7z 压缩包")
        logs = dist_dir / "logs"
        if logs.is_dir():
            shutil.rmtree(logs, ignore_errors=True)
        return None
    return step_7z(dist_dir)


def build_a(py: Path, skip_7z: bool, stamp: str) -> Path:
    dist_dir = OUT_ROOT / f"xiaoke-ai-agent-A-{stamp}"
    dist_dir.mkdir(parents=True, exist_ok=True)
    print(f"A 输出: {dist_dir}")
    step_frontend(py, stamp)
    step_electron(dist_dir)
    step_copy_runtime(dist_dir, py)
    slim_a_runtime(dist_dir)
    step_encrypt_app(dist_dir, py)
    step_copy_payload(dist_dir)
    step_pyinstaller(dist_dir, py)
    write_readme_a(dist_dir)
    archive = _archive(dist_dir, skip_7z)
    print(f"  A 目录  {dist_dir / EXE_NAME}")
    if archive is not None:
        print(f"  A 压缩包 {archive}")
    return dist_dir


def build_full(py: Path, skip_7z: bool) -> Path:
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    dist_dir = OUT_ROOT / f"xiaoke-ai-{stamp}"
    dist_dir.mkdir(parents=True, exist_ok=True)
    print(f"一体包输出: {dist_dir}")
    step_frontend(py, stamp)
    step_electron(dist_dir)
    step_copy_runtime(dist_dir, py)
    junk = strip_build_junk(dist_dir / "runtime")
    print(f"  一体包 runtime 去掉编译文件 {junk} 个")
    strip_unused_site_packages(dist_dir / "runtime" / "Lib" / "site-packages")
    ensure_tts_python_deps(dist_dir / "runtime" / "Lib" / "site-packages")
    step_encrypt_app(dist_dir, py)
    step_copy_payload_full(dist_dir)
    step_pyinstaller(dist_dir, py)
    write_readme_full(dist_dir)
    archive = _archive(dist_dir, skip_7z)
    print(f"  一体包目录  {dist_dir / EXE_NAME}")
    if archive is not None:
        print(f"  一体包压缩包 {archive}")
    return dist_dir


def build_online(py: Path, skip_7z: bool, stamp: str | None = None) -> Path:
    stamp = stamp or datetime.now().strftime("%Y%m%d%H%M%S")
    dist_dir = OUT_ROOT / f"xiaoke-ai-online-{stamp}"
    dist_dir.mkdir(parents=True, exist_ok=True)
    print(f"在线包输出: {dist_dir}")
    step_frontend(py, stamp)
    step_electron(dist_dir)
    step_copy_online_runtime(dist_dir, py)
    step_encrypt_app(dist_dir, py)
    step_copy_payload(dist_dir)
    step_copy_online_assets(dist_dir)
    seed_online_settings(dist_dir / "data" / "app.db")
    smoke_online_app(dist_dir)
    step_pyinstaller(dist_dir, py)
    write_readme_online(dist_dir)
    archive = _archive(dist_dir, skip_7z)
    print(f"  在线包目录  {dist_dir / EXE_NAME}")
    if archive is not None:
        print(f"  在线包压缩包 {archive}")
    return dist_dir


EYES_SRC = GAMES_ROOT / "minicpm-o-demo" / "v47"
EYES_MODEL = GAMES_ROOT / "minicpm-o-demo" / "models" / "MiniCPM-V-4.7-1B"


def _donor_runtime(explicit: Path | None) -> Path:
    if explicit and (explicit / "python.exe").is_file():
        return explicit
    prev = latest_pack_dir()
    if prev and (prev / "runtime" / "python.exe").is_file():
        return prev / "runtime"
    raise SystemExit("没有可借用的 Python 运行时，眼睛服务打不进 B")


def _smoke_eyes(py: Path, ml_sp: Path) -> None:
    if not (ml_sp / "torch").is_dir():
        raise SystemExit(f"眼睛要共用的 PyTorch 不在 {ml_sp}")
    runtime = py.parent
    code = (
        "from pathlib import Path\n"
        "import numpy, torch, transformers, fastapi\n"
        "import companion_video, video_stream, observations\n"
        "from transformers import AutoProcessor\n"
        f"ml_sp = Path(r'{ml_sp}')\n"
        f"eyes_sp = Path(r'{runtime / 'Lib' / 'site-packages'}')\n"
        "assert Path(torch.__file__).is_relative_to(ml_sp), torch.__file__\n"
        "assert Path(numpy.__file__).is_relative_to(eyes_sp), numpy.__file__\n"
        "assert Path(transformers.__file__).is_relative_to(eyes_sp), transformers.__file__\n"
        "print('EYES_IMPORT_OK', torch.__version__, numpy.__version__, transformers.__version__)\n"
    )
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(ml_sp), str(runtime.parent)])
    parts = [str(runtime), str(runtime / "Library" / "bin"), str(ml_sp / "torch" / "lib")]
    env["PATH"] = os.pathsep.join(parts + [env.get("PATH", "")])
    r = subprocess.run([str(py), "-c", code], env=env, capture_output=True)
    out = ((r.stdout or b"") + b"\n" + (r.stderr or b"")).decode("utf-8", "replace")
    if r.returncode != 0 or "EYES_IMPORT_OK" not in out:
        raise SystemExit(f"眼睛运行时无法导入：\n{out[-2400:]}")
    print("  ok MiniCPM 运行时（共用 PyTorch）")


def step_copy_eyes(dist_dir: Path, donor_runtime: Path | None) -> None:
    """视觉服务放进 B。PyTorch 用语音那一份，不再拷第二套 CUDA 库。"""
    print("\n[*] 复制 MiniCPM-V 4.7 1B 眼睛")
    if not (EYES_SRC / "app.py").is_file():
        raise SystemExit(f"没有眼睛服务：{EYES_SRC}")
    if not (EYES_MODEL / "config.json").is_file():
        raise SystemExit(f"没有 MiniCPM 权重：{EYES_MODEL}")
    home = dist_dir / "eyes"
    home.mkdir(parents=True, exist_ok=True)
    for name in (
        "app.py", "engine.py", "companion_video.py", "video_stream.py", "observations.py",
        "download.py", "requirements.txt", "README.md",
    ):
        src = EYES_SRC / name
        if src.is_file():
            shutil.copy2(src, home / name)
    if (EYES_SRC / "static").is_dir():
        robocopy(EYES_SRC / "static", home / "static")
    donor = _donor_runtime(donor_runtime)
    runtime = home / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    for src in donor.iterdir():
        if not src.is_file():
            continue
        if src.suffix.lower() in {".exe", ".dll", ".pyd", ".zip"} or src.name.endswith("._pth"):
            shutil.copy2(src, runtime / src.name)
    if (donor / "DLLs").is_dir():
        robocopy(donor / "DLLs", runtime / "DLLs")
    if (donor / "Library").is_dir():
        robocopy(donor / "Library", runtime / "Library")
    robocopy(donor / "Lib", runtime / "Lib", extra_xd=["site-packages"])
    site = EYES_SRC / ".venv" / "Lib" / "site-packages"
    if not site.is_dir():
        raise SystemExit(f"眼睛虚拟环境不存在：{site}")
    print("  眼睛 Python 依赖（不含 PyTorch）…")
    eyes_sp = runtime / "Lib" / "site-packages"
    robocopy(site, eyes_sp, extra_xd=sorted(ML_DIR_NAMES))
    for leftover in ml_entries(eyes_sp):
        if leftover.is_dir():
            shutil.rmtree(leftover, ignore_errors=True)
        else:
            leftover.unlink(missing_ok=True)
        print(f"  眼睛不重复携带 {leftover.name}")
    print("  MiniCPM 权重 …")
    robocopy(EYES_MODEL, dist_dir / "models" / "MiniCPM-V-4.7-1B")
    _smoke_eyes(runtime / "python.exe", dist_dir / "runtime" / "Lib" / "site-packages")


def build_b(skip_7z: bool, stamp: str, donor_runtime: Path | None = None) -> Path:
    dist_dir = OUT_ROOT / f"xiaoke-ai-agent-B-{stamp}"
    dist_dir.mkdir(parents=True, exist_ok=True)
    print(f"B 输出: {dist_dir}")
    step_copy_content(dist_dir)
    step_copy_eyes(dist_dir, donor_runtime)
    write_readme_b(dist_dir)
    archive = _archive(dist_dir, skip_7z)
    print(f"  B 目录  {dist_dir}")
    if archive is not None:
        print(f"  B 压缩包 {archive}")
    return dist_dir


def main() -> None:
    skip_7z = "--skip-7z" in sys.argv
    want_online = "--online" in sys.argv
    want_full = "--full" in sys.argv and not want_online
    only_b = (
        ("--content" in sys.argv or "--b" in sys.argv)
        and "--all" not in sys.argv
        and not want_full
        and not want_online
    )
    want_b = (only_b or "--all" in sys.argv) and not want_online
    want_a = (not only_b and not want_full and not want_online) or (
        "--all" in sys.argv and not want_online
    )
    if want_full or want_online:
        want_a = False
        want_b = False
    if want_online:
        label = "在线包"
    elif want_full:
        label = "一体包"
    elif want_a and want_b:
        label = "A+B"
    elif want_b:
        label = "B"
    else:
        label = "A"
    print("=" * 52)
    print("xiaoke.ai 打包  " + label)
    print("=" * 52)
    py = venv_python()
    print(f"Python: {py}")
    if skip_7z:
        print("本次跳过 7z 压缩包")
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    a_dir = None
    if want_online:
        build_online(py, skip_7z)
    if want_full:
        build_full(py, skip_7z)
    if want_a:
        a_dir = build_a(py, skip_7z, stamp)
    if want_b:
        donor = (a_dir / "runtime") if a_dir is not None else None
        build_b(skip_7z, stamp, donor)
    cleanup_work()
    print("\n" + "=" * 52)
    print("打包完成")
    print("=" * 52)


if __name__ == "__main__":
    os.chdir(COMPANION)
    main()
