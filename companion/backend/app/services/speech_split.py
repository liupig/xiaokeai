"""本地 TTS 分句：先按标点切，只有中间还很长、没有符号时才用结巴。

例：「小哥哥怎么突然撒娇呀？（指尖轻点你的额头）小心我告诉阿姨你乱要辈分哦。」
→ 小哥哥怎么突然撒娇呀？
→ （指尖轻点你的额头）
→ 小心我告诉阿姨你乱要辈分哦。
"""
from __future__ import annotations

import logging
import re
from typing import List, Tuple

HARD_END = re.compile(r"[。！？!?；;\n]|…{1,3}|\.{3,}")
SOFT_END = re.compile(r"[，、：:～~）\)」』】]")
# 切开后符号留在前一段
PUNCT_KEEP = re.compile(r"(?<=[。！？!?；;，、：:～~…）\)」』】])")
PUNCT_ANY = re.compile(r"[。！？!?；;，、：:～~…）\)」』】\n]")
PUNCT_ONLY = re.compile(r"^[。！？!?；;，、：:～~…）\)」』】\s]+$")
STICKY = set("的了着过呢吗吧啊呀哦噢嘛啦喽呵哈")
CLOSE_END = re.compile(r"[）\)」』】]")

TARGET_MAX = 20
LOOKAHEAD = 6
MIN_SOFT = 8
# 未完成的逗号从句不要单独送 TTS：Qwen 会把半句话接着含糊往下编。
SENTENCE_MAX = 36
# 两句加起来不超过这么长就并成一段。
MERGE_MAX = 15

_jieba_ok: bool | None = None


# ---------------------------------------------------------------------------
# TTS 输入归一化：省略号在合成里会被念成怪声，统一改成逗号/句号。
# 只改送去合成的文本，聊天记录原文不动。
# ---------------------------------------------------------------------------

_ELLIPSIS_ZH = re.compile(r"…+")
_ELLIPSIS_ASCII = re.compile(r"(?<!\d)\.{2,}(?!\d)")
_LEADING_ELLIPSIS = re.compile(r"^\s*(?:…+|(?<!\d)\.{2,}(?!\d))\s*")
_MULTI_COMMA = re.compile(r"，{2,}")
_COMMA_BEFORE_END = re.compile(r"，([。！？!?])")
_END_BEFORE_COMMA = re.compile(r"([。！？!?])，")


def sanitize_tts_text(text: str) -> str:
    """省略号处理：句首的直接删（只是分句停顿标记），句中改逗号，句尾改句号。
    在分句出口调用：先按省略号切句，再清掉每段里的省略号。"""
    if not text:
        return text
    s = _LEADING_ELLIPSIS.sub("", text)
    s = _ELLIPSIS_ZH.sub("，", s)
    s = _ELLIPSIS_ASCII.sub("，", s)
    s = _MULTI_COMMA.sub("，", s)
    s = _COMMA_BEFORE_END.sub(r"\1", s)
    s = _END_BEFORE_COMMA.sub(r"\1", s)
    if s.endswith("，"):
        s = s[:-1] + "。"
    return s.strip()


def _ensure_jieba() -> bool:
    global _jieba_ok
    if _jieba_ok is not None:
        return _jieba_ok
    try:
        import jieba
        jieba.setLogLevel(logging.WARNING)
        jieba.initialize()
        _jieba_ok = True
    except Exception as e:
        print(f"[speech_split] jieba 不可用，退回标点分句：{e}")
        _jieba_ok = False
    return _jieba_ok


def _words(text: str) -> List[str]:
    if _ensure_jieba():
        import jieba
        raw = [w for w in jieba.lcut(text, cut_all=False, HMM=True) if w]
    else:
        raw = re.findall(r"[A-Za-z0-9]+|[。！？!?；;，、：:～~…）\)」』】]+|[^\s]", text or "")
    out: List[str] = []
    for w in raw:
        if not w:
            continue
        if out and (PUNCT_ONLY.match(w) or w in STICKY):
            out[-1] += w
        else:
            out.append(w)
    return out


# 长句在已有词界中选停顿，优先把后面的复合名词留在一起。
_ZH_BREAK = re.compile(r"(?:[，。！？、：,!?]|一起|聊聊|聊一聊|介绍一下|关于|准备|讨论|一些|[在去把和到是])$")


def pack_words(words: List[str], max_len: int = TARGET_MAX) -> List[str]:
    chunks: List[str] = []
    cur = ""
    pause = 0
    for word in words:
        if cur and len(cur) + len(word) > max_len:
            cut = pause if pause and len(cur) - pause + len(word) <= max_len else len(cur)
            chunks.append(cur[:cut])
            cur = cur[cut:]
            pause = 0
        cur += word
        if len(cur) >= max(5, max_len * 2 // 5) and _ZH_BREAK.search(cur):
            pause = len(cur)
    if cur:
        chunks.append(cur)
    return chunks


# 归一化后的战绩、日期、时间、电话等应尽量在同一个解码窗口内。
_NUM = r"[零幺一二两三四五六七八九十百千万亿]+"
# 片假名、英文标识和小数在聊天截断和本地合成时都要保护。
_SCRIPT_RUN = re.compile(r"[ァ-ヺーｦ-ﾟ]+|[A-Za-z0-9０-９]+(?:[.．][A-Za-z0-9０-９]+)*")
_SPOKEN_TOKEN = re.compile(
    rf"{_NUM}年{_NUM}月{_NUM}[日号]|{_NUM}点{_NUM}分(?:{_NUM}秒)?|"
    rf"[vV]?{_NUM}(?:(?:杠|比|点|分之){_NUM})+|[零幺一二三四五六七八九]{{4,}}|"
    rf"{_SCRIPT_RUN.pattern}"
)


def _spoken_words(text: str, limit: int) -> List[str]:
    words = []
    start = 0
    for match in _SPOKEN_TOKEN.finditer(text):
        if len(match[0]) > limit:
            continue
        words.extend(_words(text[start:match.start()]))
        words.append(match[0])
        start = match.end()
    for word in _words(text[start:]):
        if words and PUNCT_ONLY.fullmatch(word) and len(words[-1] + word) <= limit:
            words[-1] += word
        else:
            words.append(word)
    return words


def pack_chinese(text: str, limit: int) -> List[str]:
    """按词装入合成窗口，尽量避免末段只剩一两个字。"""
    if len(text) <= limit:
        return [text] if text else []
    words = _spoken_words(text, limit)
    chunks = pack_words(words, limit)
    if len(chunks) >= 2 and len(chunks[-1]) < 5:
        left, right = chunks[-2:]
        skip = len(right)
        for word in reversed(words):
            if skip:
                skip -= len(word)
                continue
            if len(left) - len(word) < 5 or len(right) + len(word) > limit:
                break
            left, right = left[:-len(word)], word + right
            if len(right) >= 5:
                break
        chunks[-2:] = left, right
    return chunks


def split_punct(text: str) -> List[str]:
    """按符号切开，符号跟前一段。没有符号就整段返回。"""
    s = (text or "").strip()
    if not s:
        return []
    parts = [p.strip() for p in PUNCT_KEEP.split(s) if p.strip()]
    return parts or [s]


def glue_parts(parts: List[str]) -> List[str]:
    """逗号切开的碎段并回去：能装进 TARGET_MAX 就并；更长的句子才切开。"""
    out: List[str] = []
    buf = ""
    for p in parts:
        p = (p or "").strip()
        if not p:
            continue
        if not buf:
            buf = p
            continue
        n = len(buf) + len(p)
        if n <= TARGET_MAX:
            buf += p
            continue
        out.append(buf)
        buf = p
    if buf:
        out.append(buf)
    return out


def _numeric_parts(text: str) -> List[str]:
    """给合成端保留数字前后的语境。超长句仅在数字表达式外切开。"""
    parts = []
    while len(text) > 64:
        cut = offset = 0
        for word in _words(text[:64]):
            offset += len(word)
            if offset > 48:
                break
            if not re.search(r"[0-9０-９]", text[max(0, offset - 8):offset + 8]):
                cut = offset
        if not cut:
            break
        parts.append(text[:cut])
        text = text[cut:]
    return parts + [text]


def pack_complete(text: str) -> List[str]:
    """按标点切开再并回约 20 字。有句号也不整段放行。"""
    s = (text or "").strip()
    if not s:
        return []
    if re.search(r"[0-9０-９]", s):
        return _numeric_parts(s)
    glued = glue_parts(split_punct(s))
    out: List[str] = []
    for part in glued:
        if len(part) <= TARGET_MAX:
            out.append(part)
        else:
            out.extend(c for c in pack_chinese(part, TARGET_MAX) if c.strip())
    return [c for c in out if c.strip()]


def pack_stream(text: str) -> Tuple[List[str], str]:
    """多等几个字确认词尾，只发出已装满的段，保留原文后缀。"""
    s = text or ""
    if len(s) < TARGET_MAX + LOOKAHEAD or PUNCT_ANY.search(s) or not _ensure_jieba():
        return [], s
    if re.search(r"[0-9０-９]", s):
        parts = _numeric_parts(s)
        return parts[:-1], parts[-1]
    chunks = pack_words(_words(s))
    if len(chunks) < 2 or len(chunks[0]) > len(s) - LOOKAHEAD:
        return [], s
    return chunks[:1], s[len(chunks[0]):]


_JA_END = re.compile(r"[。！？!?]+")
# 流式块末尾的点可能是小数点。等空白或下一个韩文音节，结束时由 flush 收尾。
_KO_END = re.compile(r"""[。！？!?]+|(?<!\.)\.+["'”’」』)]*(?=\s)|(?<=[가-힣])\.(?=[가-힣])""")


# 无空格时只在窗口附近找自然停顿。长词没有可用边界时仍受合成窗口约束。
_KO_BREAK = re.compile(
    r"습니다|구나|네요|니까|는데|지만|어서|아서|다가|다면|면서|어요|아요|해요|세요|거든|을게|할게|거야|[，,]"
)
_KO_PARTICLE = re.compile(r"[고은는을를와과]")
_JA_RUN = re.compile(r"[\u4e00-\u9fff々]+|" + _SCRIPT_RUN.pattern)
_JA_BREAK = re.compile(r"について|から|まで|[はがをもとへや、，,]|に(?!ついて)|で(?!す|し)")


def _clause_cut(text: str, target: int, pattern: re.Pattern) -> int:
    # 只在窗口后半段找停顿，并给尾段至少留四个字符。
    stop = min(target, len(text) - 4)
    return max(
        (m.end() for m in pattern.finditer(text, 0, target + 4) if target // 2 <= m.end() <= stop),
        default=0,
    )


def japanese_cut(text: str, target: int) -> int:
    """优先在助词后停顿，连续汉字和片假名尽量整段保留。"""
    return _clause_cut(text, target, _JA_BREAK) or _script_cut(text, target, _JA_RUN)


def _script_cut(text: str, target: int, pattern: re.Pattern = _SCRIPT_RUN) -> int:
    """硬切点落在连续片假名、英文或数字内部时，把整个词留给下一段。"""
    # 再看两个字符，切点正好在小数点前时也能识别点后的数字。
    cut = min(target, max(1, len(text) - 4))
    for match in pattern.finditer(text, 0, target + 2):
        if match.start() < cut < match.end():
            if match.start():
                return match.start()
            return min(target, match.end())
    return cut


def split_korean(text: str, target: int, limit: int) -> Tuple[List[str], str]:
    """按空白分段，返回已切好的段和待续的尾段。单词超过窗口才硬切。"""
    if not 4 <= target <= limit:
        raise ValueError("Expected 4 <= target <= limit")
    parts = []
    text = text.lstrip()
    while len(text) > limit:
        # 优先取目标位置之前的最后一个词界，否则向后找至窗口上限。
        cut = next((i for i in range(target, 0, -1) if text[i].isspace()), None)
        if cut is None:
            cut = next((i for i in range(target + 1, limit + 1) if text[i].isspace()), None)
        if cut is None:
            cut = (
                _clause_cut(text, target, _KO_BREAK)
                or _clause_cut(text, target, _KO_PARTICLE)
                or _script_cut(text, target)
            )
        parts.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    return parts, text


class SentenceSplitter:
    def __init__(self, lang: str = "zh-CN", *, quick_first: bool = False, preserve_text: bool = False) -> None:
        # 聊天分句同时用于字幕；读法和标点清洗推迟到合成入口。
        self._sanitize = str.strip if preserve_text else sanitize_tts_text
        self._hard_end = re.compile(r"[。！？!?；;\n]") if preserve_text else HARD_END
        self.buf = ""
        self.lang = (lang or "zh-CN").split("-")[0]
        self.quick_first = quick_first and self.lang == "zh"

    def feed(self, delta: str) -> List[str]:
        if not delta:
            return []
        self.buf += delta
        if self.lang in ("en", "ru"):
            return self._drain_en(flush=False)
        if self.lang in ("ja", "ko"):
            return self._drain_mark(flush=False)
        out: List[str] = []
        if self.quick_first:
            first = re.search(r"[，、。！？!?\n]", self.buf)
            if first and first.group() in "，、" and 8 <= first.end() <= SENTENCE_MAX:
                phrase = self._sanitize(self.buf[:first.end()])
                if phrase:
                    self.buf = self.buf[first.end():]
                    self.quick_first = False
                    out.append(phrase)
        out.extend(self._drain_hard())
        out.extend(self._drain_soft())
        out.extend(self._drain_jieba())
        cleaned = [self._sanitize(s) for s in out]
        if any(cleaned):
            self.quick_first = False
        return [s for s in cleaned if s]

    def flush(self) -> List[str]:
        if self.lang in ("en", "ru"):
            return self._drain_en(flush=True)
        if self.lang in ("ja", "ko"):
            return self._drain_mark(flush=True)
        left = self.buf
        self.buf = ""
        cleaned = [self._sanitize(s) for s in pack_complete(left)]
        return [s for s in cleaned if s]

    def _pack_words(self, text: str, limit: int) -> List[str]:
        words = [w for w in (text or "").split() if w]
        if not words:
            return []
        if len(words) <= limit:
            return [" ".join(words)]
        out: List[str] = []
        cur: List[str] = []
        for w in words:
            cur.append(w)
            if len(cur) >= limit:
                out.append(" ".join(cur))
                cur = []
        if cur:
            out.append(" ".join(cur))
        return out

    def _drain_en(self, flush: bool) -> List[str]:
        out: List[str] = []
        # 块尾的点还可能属于小数、版本号或域名。流结束由 flush 收尾。
        end = re.compile(r"[.!?]+(?=\s)|[!?]+$")
        while self.buf:
            m = end.search(self.buf)
            if not m:
                break
            piece = self.buf[:m.end()]
            self.buf = self.buf[m.end():]
            out.extend(self._pack_words(piece, 16))
        if flush:
            out.extend(self._pack_words(self.buf, 16))
            self.buf = ""
        elif len(self.buf.split()) > 22:
            # 保留剩余原文的尾部空白，否则下一块的首词会粘上来。
            words = self.buf.split(None, 16)
            out.append(" ".join(words[:16]))
            self.buf = words[16]
        return [s for s in out if s.strip()]

    def _drain_mark(self, flush: bool) -> List[str]:
        """日文 / 韩文：按句号切开，不按 20 个汉字硬切。"""
        out: List[str] = []
        end = _KO_END if self.lang == "ko" else _JA_END
        while self.buf:
            m = end.search(self.buf)
            if not m:
                break
            piece = self.buf[:m.end()]
            self.buf = self.buf[m.end():]
            if piece.strip():
                out.append(piece.strip())
        if flush:
            if self.buf.strip():
                out.append(self.buf.strip())
            self.buf = ""
        elif self.lang == "ko":
            parts, self.buf = split_korean(self.buf, target=40, limit=48)
            out.extend(parts)
        elif len(self.buf) > 48:
            cut = japanese_cut(self.buf, 40)
            out.append(self.buf[:cut])
            self.buf = self.buf[cut:]
        return [s for s in out if s.strip()]

    def _drain_hard(self) -> List[str]:
        out: List[str] = []
        while self.buf:
            m = self._hard_end.search(self.buf)
            if not m:
                break
            piece = self.buf[: m.end()]
            self.buf = self.buf[m.end():]
            if piece.strip():
                out.extend(pack_complete(piece))
        return out

    def _drain_soft(self) -> List[str]:
        """括号可以切；逗号要等整句（。！？）或已经超过 SENTENCE_MAX。"""
        out: List[str] = []
        while self.buf:
            m = SOFT_END.search(self.buf)
            if not m:
                break
            end = m.end()
            piece = self.buf[:end]
            if m.group() in ":：" and re.search(r"[0-9０-９]", piece):
                break
            is_close = bool(CLOSE_END.match(m.group()))
            if not is_close and len(piece) < SENTENCE_MAX:
                break
            out.extend(pack_complete(piece))
            nxt = self.buf[end:]
            if nxt == self.buf:
                break
            self.buf = nxt
        return out

    def _drain_jieba(self) -> List[str]:
        """缓冲里已经没有任何可切符号，还是太长，才结巴。"""
        out: List[str] = []
        while len(self.buf) >= TARGET_MAX and not PUNCT_ANY.search(self.buf):
            if self.buf.count("（") + self.buf.count("(") > self.buf.count("）") + self.buf.count(")"):
                break
            before = self.buf
            chunks, rest = pack_stream(self.buf)
            if not chunks:
                break
            out.extend(chunks)
            self.buf = rest
            if self.buf == before:
                break
        return out
