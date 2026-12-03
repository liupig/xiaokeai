"""资产编目：扫描 assets/ 目录，把模型与动作登记进数据库。"""
import json
import re
from pathlib import Path
from typing import List, Optional

from sqlmodel import Session, select

from ..models import Asset, Character
from ..paths import ASSETS_DIR, AUDIO_DIR, CAMERAS_DIR, MODELS_DIR, MOTIONS_DIR, MUSIC_DIR
from ..personas import GENERIC_PERSONA, QINGXIAO_GREETING, QINGXIAO_PERSONA
from .live2d_assets import normalize_live2d_model

# 动作类别：用于面板分组和 LLM 选动作
CATEGORY_LABELS = {
    "idle": "待机",
    "greet": "打招呼",
    "interact": "互动",
    "dance": "舞蹈",
}
VALID_CATEGORIES = tuple(CATEGORY_LABELS.keys())
_LABEL_PREFIX_RE = re.compile(r"^\[(?:待机|打招呼|互动|舞蹈|特写|环绕|推拉|定镜|电影)\]\s*")

_CATEGORY_KEYWORDS = {
    "idle": ("待机", "待機", "闲置", "站立待机", "站姿", "idle pose", "breath", "姿势 pose", "艾尔海森姿势"),
    "greet": ("打招呼", "挥手", "招手", "问好", "问候", "挨拶", "wave", "waving", "hello",
              "再见", "手を振る", "挥手再见", "摆手", "举手"),
    "interact": ("互动", "比心", "飞吻", "害羞", "思考", "托腮", "叉腰", "点头",
                 "摇头", "鼓掌", "指向", "歪头", "伸懒腰", "坐下", "坐姿", "说话",
                 "聊天", "拥抱", "邀请", "卖萌", "撩人", "偷看", "鞠躬", "お辞儀",
                 "ポーズ", "手势", "比耶", "wink", "亲吻", "来这边",
                 "摸摸", "回头", "转身", "蹲坐", "抱膝", "摊手", "拒绝", "郁闷",
                 "格挡", "捂胸", "前倾", "眨眼", "轻拍", "病娇", "插腰", "走路", "walk",
                 "叽里呱啦"),
}


def classify_motion(text: str) -> str:
    """根据文件名/作品名判断动作类别；对不上的默认舞蹈（兼容旧资源）。"""
    if not text:
        return "dance"
    # (G)I-DLE 歌名容易误伤 idle
    blob = re.sub(r"(?i)g[- ]?idle|\(g\)-?idle", " ", text)
    lower = blob.lower()
    for cat, kws in _CATEGORY_KEYWORDS.items():
        for kw in kws:
            if kw.lower() in lower or kw in blob:
                return cat
    return "dance"


def strip_category_prefix(label: str) -> str:
    return _LABEL_PREFIX_RE.sub("", label or "").strip()


def apply_category(asset: Asset, category: str) -> None:
    """写入 meta.category，并给标签加上 [待机] 这类前缀。"""
    if category not in CATEGORY_LABELS:
        category = "dance"
    meta = {}
    try:
        meta = json.loads(asset.meta or "{}")
    except json.JSONDecodeError:
        meta = {}
    meta["category"] = category
    asset.meta = json.dumps(meta, ensure_ascii=False)
    base = strip_category_prefix(asset.label or asset.name)
    cn = CATEGORY_LABELS[category]
    asset.label = f"[{cn}] {base}" if cn not in base else base


def manifest_category(file: Path) -> str:
    manifest = file.parent / "manifest.json"
    if not manifest.is_file():
        return ""
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for motion in data.get("motions", []):
            if motion.get("file") == file.name:
                category = motion.get("category") or ""
                return category if category in CATEGORY_LABELS else ""
    except (OSError, json.JSONDecodeError, TypeError):
        pass
    return ""


def recategorize_all(session: Session) -> int:
    """优先按动作包清单分类，没有清单时按文件名/标签归纳。"""
    n = 0
    for asset in session.exec(select(Asset).where(Asset.kind == "motion")).all():
        file = ASSETS_DIR / (asset.path or "")
        cat = manifest_category(file) or classify_motion(f"{strip_category_prefix(asset.label)} {asset.name}")
        old = ""
        try:
            old = json.loads(asset.meta or "{}").get("category") or ""
        except json.JSONDecodeError:
            old = ""
        if old != cat or not asset.label.startswith("["):
            apply_category(asset, cat)
            session.add(asset)
            n += 1
    if n:
        session.commit()
    return n


def unbind_nondance_bgm(session: Session) -> int:
    """待机 / 打招呼 / 互动动作去掉配乐，只留舞蹈的 BGM。"""
    n = 0
    for asset in session.exec(select(Asset).where(Asset.kind == "motion")).all():
        try:
            meta = json.loads(asset.meta or "{}")
        except json.JSONDecodeError:
            continue
        if not meta.get("bgm"):
            continue
        cat = meta.get("category") or classify_motion(
            f"{strip_category_prefix(asset.label)} {asset.name}")
        if cat == "dance":
            continue
        meta.pop("bgm", None)
        asset.meta = json.dumps(meta, ensure_ascii=False)
        session.add(asset)
        n += 1
    if n:
        session.commit()
    return n


def _dance_bgm_names(session: Session) -> set:
    """当前仍被舞蹈动作引用的音频文件名（小写）。"""
    used: set = set()
    for asset in session.exec(select(Asset).where(Asset.kind == "motion")).all():
        try:
            meta = json.loads(asset.meta or "{}")
        except json.JSONDecodeError:
            continue
        if (meta.get("category") or "") != "dance":
            continue
        bgm = meta.get("bgm")
        if isinstance(bgm, str) and bgm.strip():
            used.add(Path(bgm).name.lower())
    return used


MUSIC_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".opus", ".mp4", ".webm"}


def list_music_library() -> List[dict]:
    """舞蹈兜底曲库：assets/music/ 里的音频（及带音轨的短视频）。"""
    if not MUSIC_DIR.exists():
        return []
    items: List[dict] = []
    for f in sorted(MUSIC_DIR.iterdir(), key=lambda p: p.name.lower()):
        if not f.is_file() or f.name.startswith("."):
            continue
        if f.suffix.lower() not in MUSIC_EXTS:
            continue
        rel = f.relative_to(ASSETS_DIR).as_posix()
        items.append({"name": f.stem, "path": rel})
    return items


def purge_unreferenced_audio(session: Session) -> int:
    """删除没有舞蹈动作引用的音频文件（非舞蹈动作包留下的配乐）。"""
    used = _dance_bgm_names(session)
    if not used:
        # 空库 / 打包漏了绑定：不要把配乐目录清掉
        return 0
    if not AUDIO_DIR.exists():
        return 0
    n = 0
    skip = {".gitkeep", "readme.txt", "放什么.txt"}
    for f in AUDIO_DIR.iterdir():
        if not f.is_file():
            continue
        if f.name.lower() in skip or f.name.startswith("."):
            continue
        if f.name.lower() in used:
            continue
        f.unlink(missing_ok=True)
        n += 1
    return n


CAMERA_LABELS = {
    "close": "特写",
    "orbit": "环绕",
    "dolly": "推拉",
    "cut": "定镜",
    "cinematic": "电影",
    "dance": "舞蹈",
}
VALID_CAMERA_CATEGORIES = tuple(CAMERA_LABELS.keys())

_CAMERA_KEYWORDS = {
    "close": ("特写", "近景", "close", "顔", "アップ"),
    "orbit": ("环绕", "回转", "周转", "orbit", "周回", "回転"),
    "dolly": ("推拉", "推进", "拉远", "dolly", "ズーム"),
    "cinematic": ("电影", "运镜", "ドラマ", "映画", "cinematic", "crane", "螺旋"),
    "dance": ("舞蹈镜头", "舞蹈运镜", "カメラモーション"),
}


def classify_camera(text: str) -> str:
    blob = text or ""
    lower = blob.lower()
    for cat, kws in _CAMERA_KEYWORDS.items():
        for kw in kws:
            if kw.lower() in lower or kw in blob:
                return cat
    if any(k in blob for k in ("全身", "半身", "定镜", "仰拍", "俯拍")):
        return "cut"
    return "cinematic"


def apply_camera_category(asset: Asset, category: str) -> None:
    if category not in CAMERA_LABELS:
        category = "cinematic"
    meta = {}
    try:
        meta = json.loads(asset.meta or "{}")
    except json.JSONDecodeError:
        meta = {}
    meta["category"] = category
    asset.meta = json.dumps(meta, ensure_ascii=False)
    base = strip_category_prefix(asset.label or asset.name)
    cn = CAMERA_LABELS[category]
    asset.label = f"[{cn}] {base}"


# 内置动作的中文标签（迁移自旧 motions.json）
MOTION_LABELS = {
    "gokuraku-jodo.vmd": "极乐净土",
    "gokuraku-jodo-2p.vmd": "极乐净土（2P位）",
    "maomao-yao.vmd": "左右猫猫摇（抖音热门）",
    "q-bing-yao.vmd": "q冰摇（抖音热门）",
    "taitui-dance.vmd": "抬腿舞（抖音热门）",
    "longxu-yao.vmd": "扭胯龙须摇（抖音热门）",
    "niukua-dance.vmd": "轻奢扭胯舞3.0（抖音热门）",
    "world-is-mine.vmd": "World is Mine",
    "electric-angel.vmd": "电气天使 Electric Angel",
    "freely-tomorrow.vmd": "Freely Tomorrow",
    "odds-and-ends.vmd": "Odds & Ends",
    "sharing-the-world.vmd": "Sharing The World",
    "dance.vmd": "示例舞蹈",
    "walk.vmd": "走路",
    "idle-breathing.fbx": "呼吸待机（Mixamo）",
    "wave.fbx": "挥手（Mixamo）",
    "nod-yes.fbx": "点头（Mixamo）",
    "clap-standing.fbx": "站立鼓掌（Mixamo）",
    "walk-unarmed-forward.fbx": "向前走（Mixamo）",
    "idle-breathing.xkmotion": "呼吸待机（Mixamo）",
    "wave.xkmotion": "挥手（Mixamo）",
    "nod-yes.xkmotion": "点头（Mixamo）",
    "clap-standing.xkmotion": "站立鼓掌（Mixamo）",
    "walk-unarmed-forward.xkmotion": "向前走（Mixamo）",
    "Breathing_Idle.vmd": "呼吸待机",
    "Happy_Idle.vmd": "开心待机",
    "Sad_Idle.vmd": "低落待机",
    "Sitting_Idle_3.vmd": "坐姿呼吸待机",
    "Standing_Idle_02.vmd": "站立张望待机",
    "Clapping.vmd": "站立鼓掌",
    "Standing_Greeting.vmd": "站立问好",
    "Thankful.vmd": "感谢",
    "Thinking.vmd": "思考",
    "Talking_2.vmd": "交谈手势",
    "Agreeing_2.vmd": "赞同点头",
    "Shaking_Head_No.vmd": "摇头否定",
    "Happy_Hand_Gesture.vmd": "开心招手",
    "Laughing.vmd": "开心大笑",
    "Yawn.vmd": "打哈欠",
    "Blow_A_Kiss.vmd": "飞吻",
    "Look_Around_2.vmd": "好奇张望",
    "Listening_To_Music.vmd": "听音乐",
    "Macarena_Dance.vmd": "Macarena",
    "Gangnam_Style.vmd": "江南 Style",
    "Chicken_Dance.vmd": "小鸡舞",
    "Salsa_Dancing_5.vmd": "Salsa 双人步",
}

MODEL_LABELS = {
    "qingxiao": "清宵（国风御姐）",
}

MODEL_EXTS = {".pmx", ".vrm", ".glb", ".model3.json"}


def is_live2d_model(file: Path) -> bool:
    return file.name.lower().endswith(".model3.json")


def _rel(p: Path) -> str:
    return p.relative_to(ASSETS_DIR).as_posix()


def repair_missing_paths(session: Session) -> int:
    """纠正库里对不上磁盘的相对路径（motion/ vs motions/、反斜杠等）。"""
    n = 0
    for asset in session.exec(select(Asset)).all():
        raw = (asset.path or "").replace("\\", "/")
        if not raw:
            continue
        target = ASSETS_DIR / raw
        if target.is_file():
            if asset.path != raw:
                asset.path = raw
                session.add(asset)
                n += 1
            continue
        name = Path(raw).name
        cand: Optional[Path] = None
        if asset.kind == "motion":
            hit = MOTIONS_DIR / name
            cand = hit if hit.is_file() else None
        elif asset.kind == "camera":
            hit = CAMERAS_DIR / name
            cand = hit if hit.is_file() else None
        elif asset.kind == "model":
            for p in MODELS_DIR.rglob(name):
                if p.is_file():
                    cand = p
                    break
        if cand is None:
            print(f"[catalog] missing file id={asset.id} {asset.kind} {raw}")
            continue
        asset.path = _rel(cand)
        session.add(asset)
        n += 1
    if n:
        session.commit()
    return n


def _get_by_name(session: Session, kind: str, name: str) -> Optional[Asset]:
    return session.exec(
        select(Asset).where(Asset.kind == kind, Asset.name == name)
    ).first()


def register_model(session: Session, file: Path, source: str = "local",
                   source_url: str = "", label: str = "") -> Optional[Asset]:
    """登记一个模型主文件。PMX / Live2D 以目录名为资产名，VRM/GLB 以文件名。"""
    live2d = is_live2d_model(file)
    if live2d:
        report = normalize_live2d_model(file)
        if any(report.values()):
            print(f"[live2d] normalized: {report}")
    ext = ".model3.json" if live2d else file.suffix.lower()
    if ext not in MODEL_EXTS:
        return None
    if ext in (".pmx", ".model3.json"):
        name = file.parent.name if file.parent != MODELS_DIR else file.stem
    else:
        name = file.stem
    rel = _rel(file)
    if ext == ".pmx":
        existing = session.exec(select(Asset).where(Asset.kind == "model", Asset.path == rel)).first()
        original_name = name
        suffix = 1
        while existing is None and (other := _get_by_name(session, "model", name)) is not None:
            if (ASSETS_DIR / other.path) == file or not (ASSETS_DIR / other.path).is_file():
                other.path = rel
                session.add(other)
                existing = other
                break
            # Wrapped ZIPs can use the same inner folder name for different models.
            suffix += 1
            name = f"{original_name}_{suffix}"
    else:
        existing = _get_by_name(session, "model", name)
    if existing:
        size = file.stat().st_size
        if existing.size != size:
            existing.size = size
            session.add(existing)
        return existing
    asset = Asset(
        kind="model", name=name,
        label=label or MODEL_LABELS.get(name, name),
        path=rel, fmt="model3" if live2d else ext.lstrip("."),
        size=file.stat().st_size, source=source, source_url=source_url,
    )
    session.add(asset)
    return asset


def register_motion(session: Session, file: Path, source: str = "local",
                    source_url: str = "", label: str = "",
                    meta: Optional[dict] = None) -> Optional[Asset]:
    ext = file.suffix.lower()
    if ext not in (".vmd", ".fbx", ".xkmotion"):
        return None
    name = file.name
    existing = _get_by_name(session, "motion", name)
    if existing:
        return existing
    meta = dict(meta or {})
    if "category" not in meta or meta.get("category") not in CATEGORY_LABELS:
        meta["category"] = classify_motion(f"{label} {file.stem}")
    display = label or MOTION_LABELS.get(name, file.stem)
    cat_cn = CATEGORY_LABELS.get(meta.get("category") or "", "")
    if cat_cn and cat_cn not in display:
        display = f"[{cat_cn}] {display}"
    asset = Asset(
        kind="motion", name=name,
        label=display,
        path=_rel(file), fmt=ext.lstrip("."),
        size=file.stat().st_size, source=source, source_url=source_url,
        meta=json.dumps(meta, ensure_ascii=False),
    )
    session.add(asset)
    return asset


def register_camera(session: Session, file: Path, source: str = "local",
                    source_url: str = "", label: str = "",
                    meta: Optional[dict] = None) -> Optional[Asset]:
    if file.suffix.lower() != ".vmd":
        return None
    name = file.name
    existing = _get_by_name(session, "camera", name)
    if existing:
        return existing
    meta = dict(meta or {})
    if meta.get("category") not in CAMERA_LABELS:
        meta["category"] = classify_camera(f"{label} {file.stem}")
    display = label or file.stem
    cat_cn = CAMERA_LABELS.get(meta.get("category") or "", "")
    if cat_cn and not display.startswith(f"[{cat_cn}]"):
        display = f"[{cat_cn}] {display}"
    asset = Asset(
        kind="camera", name=name,
        label=display,
        path=_rel(file), fmt="vmd",
        size=file.stat().st_size, source=source, source_url=source_url,
        meta=json.dumps(meta, ensure_ascii=False),
    )
    session.add(asset)
    return asset


def ensure_builtin_cameras(session: Session) -> List[Asset]:
    """生成并登记内置运镜 VMD；顺带清掉已退役的绑景别镜头。"""
    from .vmd_camera import (
        RETIRED_BUILTIN_FILES,
        all_builtin_specs,
        builtin_meta,
        prune_retired_builtin_files,
        write_builtin_cameras,
    )
    prune_retired_builtin_files(CAMERAS_DIR)
    for name in RETIRED_BUILTIN_FILES:
        row = _get_by_name(session, "camera", name)
        if row:
            session.delete(row)
    write_builtin_cameras(CAMERAS_DIR, overwrite=True)
    created: List[Asset] = []
    for spec in all_builtin_specs():
        f = CAMERAS_DIR / str(spec["file"])
        if not f.is_file():
            continue
        info = builtin_meta(f.name)
        label = info.get("label") or f.stem
        cat = info.get("category") or "cinematic"
        existing = _get_by_name(session, "camera", f.name)
        if existing:
            existing.label = label
            apply_camera_category(existing, cat)
            session.add(existing)
            continue
        a = register_camera(
            session, f, source="seed",
            label=label,
            meta={"category": cat},
        )
        if a and a.id is None:
            created.append(a)
    return created


def scan_all(session: Session) -> List[Asset]:
    """全量扫描 assets/ 目录，登记新资产（不删除数据库中已有记录）。"""
    created: List[Asset] = []
    # 模型：一级目录里找 pmx / model3.json；根目录里的 vrm/glb
    for sub in MODELS_DIR.iterdir():
        if sub.is_dir():
            pmx_files = sorted(sub.rglob("*.pmx"), key=lambda p: p.stat().st_size, reverse=True)
            live2d_files = sorted(
                (p for p in sub.rglob("*.model3.json") if p.is_file()),
                key=lambda p: (len(p.parts), str(p)),
            )
            model_file = pmx_files[0] if pmx_files else (live2d_files[0] if live2d_files else None)
            if model_file:
                a = register_model(session, model_file)
                if a and a.id is None:
                    created.append(a)
        elif sub.suffix.lower() in MODEL_EXTS:
            a = register_model(session, sub)
            if a and a.id is None:
                created.append(a)
    # 动作
    for pattern in ("*.vmd", "*.fbx", "*.xkmotion"):
        for f in MOTIONS_DIR.rglob(pattern):
            category = manifest_category(f)
            a = register_motion(session, f, meta={"category": category} if category else None)
            if a and a.id is None:
                created.append(a)
    created.extend(ensure_builtin_cameras(session))
    for f in CAMERAS_DIR.glob("*.vmd"):
        a = register_camera(session, f)
        if a and a.id is None:
            created.append(a)
    session.commit()
    recategorize_all(session)
    fixed = repair_missing_paths(session)
    if fixed:
        print(f"[catalog] repaired {fixed} asset paths")
    return created


def character_name_for_model(asset: Asset) -> str:
    if (asset.name or "") == "qingxiao":
        return "清宵"
    label = (asset.label or asset.name or "").strip()
    if "_by_" in label:
        label = label.split("_by_")[0]
    return label.strip(" _") or (asset.name or "角色")


def _model_file_ok(asset: Asset) -> bool:
    raw = (asset.path or "").replace("\\", "/")
    return bool(raw) and (ASSETS_DIR / raw).is_file()


def is_default_character_model(asset: Asset) -> bool:
    """可默认建卡的模型：本地 PMX（导入的角色），不含根目录试玩用 VRM/GLB。"""
    if (asset.kind or "") != "model":
        return False
    if (asset.fmt or "").lower() != "pmx":
        return False
    return _model_file_ok(asset)


def ensure_default_characters(session: Session) -> int:
    """角色表为空时，给每个可默认添加的 PMX 建一张卡。已有角色不补、不覆盖。"""
    if session.exec(select(Character)).first():
        return 0
    n = 0
    for model in session.exec(select(Asset).where(Asset.kind == "model")).all():
        if not is_default_character_model(model):
            continue
        qx = (model.name or "") == "qingxiao"
        name = character_name_for_model(model)
        session.add(Character(
            name=name,
            model_asset_id=model.id or 0,
            persona=QINGXIAO_PERSONA if qx else GENERIC_PERSONA.format(name=name),
            greeting=QINGXIAO_GREETING if qx else "",
            voice="",
        ))
        n += 1
    if n:
        session.commit()
    return n
