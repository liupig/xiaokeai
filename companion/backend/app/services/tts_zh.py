"""本地中文朗读文本。保留展示原文，在 Qwen 分配解码窗口前调用。"""
from datetime import date
from functools import lru_cache
import logging
import re

_LOG = logging.getLogger(__name__)
_DIGITS = str.maketrans("0123456789", "零一二三四五六七八九")
_GAME = re.compile(r"战绩|击杀|助攻|人头|阵亡|死亡|超神|这把|这局|上单|打野|中单|辅助|KDA", re.I)
_DATE = re.compile(r"日期|生日|出生|年月日|日历|纪念日|截止|到期|今天是|明天是|那天|这天|当天|生于|预约|开服日|比赛日|日子|定在|发布于|更新于|时间是|年/月/日|月/日/年|日/月/年")
_MATH = re.compile(r"算式|计算|除以|连除|等于|求值|[=＝]")
_SCORE = re.compile(r"比分|比例|比值|对阵|打成|战胜|领先|落后|扳平|获胜")
_POOL = re.compile(r"血量|生命值|法力|蓝量|体力|耐力|能量|弹量|进度|容量|HP|MP", re.I)
_SLASH = re.compile(r"(?<![\d/])\d{1,9}(?:\s*/\s*\d{1,9})+(?![\d/])")
_COLON = re.compile(r"(?<![\d:])\d{1,3}:\d{1,3}(?![\d:])")
_ID = re.compile(r"((?:编号|验证码|房间号|订单号|尾号|工号|学号|邮编|账号|密码|QQ号|UID|ID)\s*(?:是|为|[:：])?\s*)(\d+)", re.I)


@lru_cache(maxsize=1)
def _normalizer():
    try:
        from wetext import Normalizer
        return Normalizer(lang="zh", operator="tn")
    except (ImportError, OSError):
        _LOG.warning("中文读法库加载失败，保留原始数字", exc_info=True)
        return None


def _context(m):
    # 相邻数字各自找提示词，例如“19:30开局比分3:16”。
    boundary = r"[，,。！？!?；;\n\d]"
    left = re.split(boundary, m.string[:m.start()])[-1][-14:]
    right = re.split(boundary, m.string[m.end():])[0][:10]
    if any(rule.search(left) for rule in (_GAME, _DATE, _MATH, _SCORE, _POOL)):
        return left
    if re.match(r"(?:的|是|为|才是|就是|这场的)?(?:比分|比例|比值|对阵)", right):
        return right
    return left + " " + _SCORE.sub("", right)


def _calendar(parts, context):
    # 优先四位年和显式格式。短年份不猜世纪。
    a, b, c = parts
    if len(a) == 4 or "年/月/日" in context or (len(a) == 2 and int(a) > 12 and len(c) < 4 and "日/月/年" not in context):
        year, month, day = a, b, c
    elif "日/月/年" in context or int(a) > 12:
        day, month, year = a, b, c
    else:
        month, day, year = a, b, c
    try:
        date(int(year) + (2000 if len(year) <= 2 else 0), int(month), int(day))
    except ValueError:
        return None
    return f"{year.translate(_DIGITS)}年{int(month)}月{int(day)}日"


def _slash(m):
    parts = re.split(r"\s*/\s*", m[0])
    ctx = _context(m)
    if _GAME.search(ctx) and not _DATE.search(ctx) and len(parts) == 3 and max(map(len, parts)) < 4:
        return "杠".join(parts)
    if len(parts) == 3 and (len(parts[0]) == 4 or len(parts[-1]) == 4 or _DATE.search(ctx)):
        return _calendar(parts, ctx) or "斜杠".join(parts)
    if len(parts) == 2:
        a, b = map(int, parts)
        if 1900 <= a <= 2099 and 1 <= b <= 12 and not _MATH.search(ctx) and not _POOL.search(ctx):
            return f"{parts[0].translate(_DIGITS)}年{b}月"
        has_suffix = m.string[m.end():].startswith(("号", "日"))
        if _DATE.search(ctx) or has_suffix:
            try:
                date(2000, a, b)
            except ValueError:
                return "斜杠".join(parts)
            return f"{a}月{b}" if has_suffix else f"{a}月{b}日"
        if _POOL.search(ctx):
            return f"{a}，上限{b}" if "进度" not in ctx else f"{a}，共{b}"
        if "除以" not in ctx and "连除" not in ctx:
            return f"{'二' if b == 2 else b}分之{a}"
    return ("除以" if _MATH.search(ctx) else "杠").join(parts)


def normalize_zh(text: str) -> str:
    if not re.search(r"[0-9０-９]", text):
        return text
    s = text.translate(str.maketrans("０１２３４５６７８９／：％．", "0123456789/:%."))
    s = re.sub(r"(?<![vV\d.])((?:19|20)\d{2})\.(\d{1,2})\.(\d{1,2})(?![\d.])",
               lambda m: _calendar(m.groups(), "") or m[0], s)
    s = _ID.sub(lambda m: m[1] + m[2].translate(_DIGITS), s)
    s = re.sub(r"(?<![\d.])[vV]?(?:\d+\.){2,}\d+(?![\d.])", lambda m: m[0].replace(".", "点"), s)
    s = _SLASH.sub(_slash, s)
    s = _COLON.sub(lambda m: m[0].replace(":", "比") if _SCORE.search(_context(m)) else m[0], s)
    s = re.sub(r"(?<=[\d])([+=×÷])(?=\d)", lambda m: {"+":"加", "=":"等于", "×":"乘", "÷":"除以"}[m[0]], s)
    s = re.sub(r"(?<=\d)fps(?![a-z])", "帧每秒", s, flags=re.I)
    tn = _normalizer()
    if tn is None:
        return s
    try:
        # 分隔相邻子句，防止金额、范围等规则跨逗号吞掉数字。
        return "".join(tn.normalize(p) if re.search(r"\d", p) else p
                       for p in re.split(r"([，。！？；\n])", s)).replace("月两日", "月二日")
    except Exception:
        _LOG.warning("中文读法转换失败，使用预处理文本", exc_info=True)
        return s
