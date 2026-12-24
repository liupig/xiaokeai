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
HARD_MAX = 22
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


def pack_words(words: List[str], max_len: int = TARGET_MAX) -> List[str]:
    chunks: List[str] = []
    cur = ""
    for w in words:
        if not cur:
            if len(w) <= max_len:
                cur = w
                continue
            for i in range(0, len(w), max_len):
                piece = w[i:i + max_len]
                if i + max_len < len(w):
                    chunks.append(piece)
                else:
                    cur = piece
            continue
        if len(cur) + len(w) <= max_len:
            cur += w
        else:
            chunks.append(cur)
            if len(w) <= max_len:
                cur = w
            else:
                for i in range(0, len(w), max_len):
                    piece = w[i:i + max_len]
                    if i + max_len < len(w):
                        chunks.append(piece)
                    else:
                        cur = piece
    if cur:
        chunks.append(cur)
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


def pack_complete(text: str) -> List[str]:
    """按标点切开再并回约 20 字。有句号也不整段放行。"""
    s = (text or "").strip()
    if not s:
        return []
    glued = glue_parts(split_punct(s))
    out: List[str] = []
    for part in glued:
        if len(part) <= TARGET_MAX:
            out.append(part)
        else:
            out.extend(c for c in pack_words(_words(part)) if c.strip())
    return [c for c in out if c.strip()]


def pack_stream(text: str) -> Tuple[List[str], str]:
    """无标点的长段才结巴；最后一个词先留着，避免截半截。"""
    s = text or ""
    if len(s) < TARGET_MAX or PUNCT_ANY.search(s):
        return [], s
    words = _words(s)
    if len(words) <= 1:
        if len(s) >= HARD_MAX:
            return pack_words(words) or [s[:TARGET_MAX]], s[TARGET_MAX:] if len(s) > TARGET_MAX else ""
        return [], s
    tail = words.pop()
    chunks = [c for c in pack_words(words) if c.strip()]
    return chunks, tail


class SentenceSplitter:
    def __init__(self, lang: str = "zh-CN", *, quick_first: bool = False) -> None:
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
                phrase = sanitize_tts_text(self.buf[:first.end()])
                if phrase:
                    self.buf = self.buf[first.end():]
                    self.quick_first = False
                    out.append(phrase)
        out.extend(self._drain_hard())
        out.extend(self._drain_soft())
        out.extend(self._drain_jieba())
        cleaned = [sanitize_tts_text(s) for s in out]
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
        cleaned = [sanitize_tts_text(s) for s in pack_complete(left)]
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
        end = re.compile(r"[.!?]+(?:\s+|$)")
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
            words = self.buf.split()
            out.append(" ".join(words[:16]))
            self.buf = " ".join(words[16:])
        return [s for s in out if s.strip()]

    def _drain_mark(self, flush: bool) -> List[str]:
        """日文 / 韩文：按句号切开，不按 20 个汉字硬切。"""
        out: List[str] = []
        # 韩文句号是半角「.」，后面跟空白才算句尾，避免切开 3.5 这类数字。
        end = re.compile(r"[。！？!?]+|(?<!\d)\.+(?=\s)")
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
        elif len(self.buf) > 48:
            # 有空格就在空格处切，不把单词切成两半。
            cut = self.buf.rfind(" ", 20, 41)
            if cut < 0:
                cut = 40
            out.append(self.buf[:cut])
            self.buf = self.buf[cut:]
        return [s for s in out if s.strip()]

    def _drain_hard(self) -> List[str]:
        out: List[str] = []
        while self.buf:
            m = HARD_END.search(self.buf)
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
                if len(self.buf) >= HARD_MAX:
                    out.append(self.buf[:TARGET_MAX])
                    self.buf = self.buf[TARGET_MAX:]
                    continue
                break
            out.extend(chunks)
            self.buf = rest
            if self.buf == before:
                break
        return out
