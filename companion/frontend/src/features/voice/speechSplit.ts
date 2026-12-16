/// <reference lib="es2022.intl" />
/** 与后端 speech_split.py 同一套：中文先标点，英文按句号和词数。前端无结巴。 */

import { replyLang } from '../../i18n';

const HARD_END = /[。！？!?；;\n]/;
const SOFT_END = /[，、：:～~）)」』】]/;
const PUNCT_KEEP = /(?<=[。！？!?；;，、：:～~…）)」』】])/;
const PUNCT_ANY = /[。！？!?；;，、：:～~…）)」』】\n]/;
const CLOSE_END = /[）)」』】]/;
const STICKY = new Set('的了着过呢吗吧啊呀哦噢嘛啦喽呵哈'.split(''));
const TARGET_MAX = 20;
const LOOKAHEAD = 6;
const segmenter = typeof Intl.Segmenter === 'function'
  ? new Intl.Segmenter('zh', { granularity: 'word' }) : null;
const MIN_SOFT = 8;
const SENTENCE_MAX = 36;
const MERGE_MAX = 15;

function packEnglish(text: string, limit = 16): string[] {
  const words = (text || '').split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  if (words.length <= limit) return [words.join(' ')];
  const out: string[] = [];
  for (let i = 0; i < words.length; i += limit) out.push(words.slice(i, i + limit).join(' '));
  return out;
}

function charLen(s: string) {
  return Array.from(s).length;
}

function tokens(text: string): string[] {
  if (!segmenter) return [text];
  const raw = Array.from(segmenter.segment(text), item => item.segment);
  const out: string[] = [];
  for (const w of raw) {
    if (!w) continue;
    const punct = /^[。！？!?；;，、：:～~…）)」』】\s]+$/.test(w);
    if (out.length && (punct || STICKY.has(w))) out[out.length - 1] += w;
    else out.push(w);
  }
  return out;
}

function packWords(words: string[], maxLen = TARGET_MAX): string[] {
  const chunks: string[] = [];
  let cur = '';
  for (const w of words) {
    if (cur && charLen(cur + w) > maxLen) {
      chunks.push(cur);
      cur = '';
    }
    cur += w;
  }
  if (cur) chunks.push(cur);
  return chunks;
}

function splitPunct(text: string): string[] {
  const s = text.trim();
  if (!s) return [];
  const parts = s.split(PUNCT_KEEP).map((p) => p.trim()).filter(Boolean);
  return parts.length ? parts : [s];
}

function glueParts(parts: string[]): string[] {
  const out: string[] = [];
  let buf = '';
  for (const raw of parts) {
    const p = raw.trim();
    if (!p) continue;
    if (!buf) {
      buf = p;
      continue;
    }
    const n = charLen(buf) + charLen(p);
    if (n <= TARGET_MAX) {
      buf += p;
      continue;
    }
    out.push(buf);
    buf = p;
  }
  if (buf) out.push(buf);
  return out;
}

// 在合成端判断日期、战绩等读法前，保留数字附近的上下文。
function numericParts(text: string): string[] {
  const chars = Array.from(text);
  const parts: string[] = [];
  while (chars.length > 64) {
    let cut = 0, offset = 0;
    for (const word of tokens(chars.slice(0, 64).join(''))) {
      offset += charLen(word);
      if (offset > 48) break;
      if (!/[0-9０-９]/.test(chars.slice(Math.max(0, offset - 8), offset + 8).join(''))) cut = offset;
    }
    if (!cut) break;
    parts.push(chars.splice(0, cut).join(''));
  }
  return [...parts, chars.join('')];
}

function packComplete(text: string): string[] {
  const s = text.trim();
  if (!s) return [];
  const out: string[] = [];
  if (/[0-9０-９]/.test(s)) return numericParts(s);
  for (const part of glueParts(splitPunct(s))) {
    if (charLen(part) <= TARGET_MAX) out.push(part);
    else out.push(...packWords(tokens(part)).filter((c) => c.trim()));
  }
  return out.filter((c) => c.trim());
}

export class SpeechSplitter {
  private buf = '';

  reset() {
    this.buf = '';
  }

  feed(delta: string): string[] {
    if (!delta) return [];
    this.buf += delta;
    if ((replyLang() === 'en' || replyLang() === 'ru')) return this.drainEn(false);
    const out: string[] = [];
    out.push(...this.drainHard());
    out.push(...this.drainSoft());
    out.push(...this.drainWords());
    return out.filter((s) => s.trim());
  }

  flush(): string[] {
    if ((replyLang() === 'en' || replyLang() === 'ru')) return this.drainEn(true);
    const left = this.buf;
    this.buf = '';
    return packComplete(left);
  }

  private drainEn(flush: boolean): string[] {
    const out: string[] = [];
    const end = /[.!?]+(?:\s+|$)/;
    while (this.buf) {
      const m = this.buf.match(end);
      if (!m || m.index == null) break;
      const cut = m.index + m[0].length;
      out.push(...packEnglish(this.buf.slice(0, cut)));
      this.buf = this.buf.slice(cut);
    }
    const words = this.buf.split(/\s+/).filter(Boolean);
    if (flush) {
      out.push(...packEnglish(this.buf));
      this.buf = '';
    } else if (words.length > 22) {
      out.push(words.slice(0, 16).join(' '));
      this.buf = words.slice(16).join(' ');
    }
    return out.filter((s) => s.trim());
  }

  private drainHard(): string[] {
    const out: string[] = [];
    while (this.buf) {
      const m = this.buf.match(HARD_END);
      if (!m || m.index == null) break;
      const end = m.index + m[0].length;
      const piece = this.buf.slice(0, end);
      this.buf = this.buf.slice(end);
      if (piece.trim()) out.push(...packComplete(piece));
    }
    return out;
  }

  private drainSoft(): string[] {
    const out: string[] = [];
    while (this.buf) {
      const m = this.buf.match(SOFT_END);
      if (!m || m.index == null) break;
      const end = m.index + m[0].length;
      const piece = this.buf.slice(0, end);
      if (/[:：]/.test(m[0]) && /[0-9０-９]/.test(piece)) break;
      const isClose = CLOSE_END.test(m[0]);
      if (!isClose && charLen(piece) < SENTENCE_MAX) break;
      out.push(...packComplete(piece));
      this.buf = this.buf.slice(end);
    }
    return out;
  }

  private drainWords(): string[] {
    const out: string[] = [];
    while (segmenter && charLen(this.buf) >= TARGET_MAX + LOOKAHEAD && !PUNCT_ANY.test(this.buf)) {
      const open = (this.buf.split('（').length - 1) + (this.buf.split('(').length - 1);
      const close = (this.buf.split('）').length - 1) + (this.buf.split(')').length - 1);
      if (open > close) break;
      // 等后续文字确认词边界，未装满的尾段继续缓冲。
      if (/[0-9０-９]/.test(this.buf)) {
        const parts = numericParts(this.buf);
        this.buf = parts.pop()!;
        out.push(...parts);
        break;
      }
      const [first] = packWords(tokens(this.buf));
      if (!first || charLen(this.buf) - charLen(first) < LOOKAHEAD) break;
      out.push(first);
      this.buf = this.buf.slice(first.length);
    }
    return out;
  }
}
