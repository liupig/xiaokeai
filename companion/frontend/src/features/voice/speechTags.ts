/** 本地兜底流也可能把一个舞台标记拆成多次 delta。仅派发舞台事件。 */
const stageNames = ['emo', 'act', 'dance', 'cam', 'expr', 'intent', 'motion', 'outfit', 'param', 'preset', 'stand'] as const;
type StageName = typeof stageNames[number];
const protocol = [...stageNames, 'duplex', 'draw', 'lookup', 'glance', 'play', 'watch'];
const tag = new RegExp('\\[(' + protocol.join('|') + '):([^\\[\\]]*)\\]', 'gi');

export function stripSpeechTags(text: string): string {
  return text.replace(tag, '').replace(new RegExp('\\[(?:' + protocol.join('|') + ')(?::[^\\[\\]]*)?$', 'i'), '');
}

export class StageTextStream {
  private pending = '';

  reset() { this.pending = ''; }

  feed(delta: string, prose: (s: string) => void, cue: (type: StageName, value: string) => void) {
    let text = this.pending + delta;
    this.pending = '';
    const open = text.lastIndexOf('[');
    if (open >= 0 && open > text.lastIndexOf(']')) {
      const tail = text.slice(open + 1).toLowerCase();
      if (protocol.some(name => name.startsWith(tail) || tail.startsWith(name + ':'))) {
        this.pending = text.slice(open);
        text = text.slice(0, open);
      }
    }
    let start = 0;
    for (const match of text.matchAll(tag)) {
      if (match.index! > start) prose(text.slice(start, match.index));
      const name = match[1].toLowerCase() as StageName;
      const value = match[2].trim();
      if (stageNames.includes(name) && (value || name === 'dance')) cue(name, value);
      start = match.index! + match[0].length;
    }
    if (start < text.length) prose(text.slice(start));
  }

  flush() {
    const tail = stripSpeechTags(this.pending);
    this.reset();
    return tail;
  }
}
