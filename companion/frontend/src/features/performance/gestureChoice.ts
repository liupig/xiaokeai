import type { Intent } from './lexicon';
import pack from '../../../../assets/motions/xiaokeai-original/manifest.json';

/** IDs describe variants of the local pack, never an approval or a playback URL. */
export interface GestureCue { intent: Intent; ids: number[] }
type Rule = [RegExp, Intent, number[]];

const heart = /(?<!将心)比(?:一?下|一?个|两颗|一?颗|個)?(?:大大的|大|小|双手|单手|头顶|指尖|手指)?(?:爱|小|半|双)?心|(?:来个|送你|一颗|手指|指尖|头顶|双手|大|小)爱心|指尖心|手指心|小心心|半颗心|[送给回]你.{0,4}颗心|一边一颗心|剪刀手变成心|爱你|喜欢你|想你了|心动|[❤💕💗💖🫰🫶]/u;
const kiss = /飞吻|亲(?:一下|一个|亲|你一口)|么么哒|\bmua+h?\b/i;
const decline = /不(?:要|想|用|必|喜欢|会|准|可以|能|需要|太想|是让|打算|爱你|心动|比心|亲亲)|(?<!特)别(?!难过|哭|伤心|着急|担心)|禁止|停止|取消|拒绝|没让|讨厌|莫要|不再/;
const parts = (text: string) => text.replace(/能不能|可不可以|要不要|想不想|会不会/g, '')
  .split(/[，。！？；,!?;\n]|(?:改成|换成|只要|而是)/).map(t => t.trim());

export function declinesGesture(text: string, intent: Intent) {
  const re = intent === 'heart' ? heart : intent === 'kiss' ? kiss : null;
  const last = re && parts(text).reverse().find(t => re.test(t));
  return !!last && decline.test(last);
}

const hearts: Rule[] = [
  [/坐.{0,5}(?:接住|收到|收好)/, 'sit', [200]],
  [/坐.{0,5}(?:一半|半颗|半心)/, 'sit', [197,198]],
  [/坐着|坐姿|坐下|膝边/, 'sit', [196,198,199]],
  [/头顶|头上|举高|大爱心|大大的心/, 'heart', [209]],
  [/半颗|半心|一半|拼心|一起拼|合个心/, 'heart', [214]],
  [/剪刀手|比耶|变成心/, 'heart', [215]],
  [/两颗|双指|双手.{0,3}指|每只手|一边一|双心|一对心/, 'heart', [210,216]],
  [/左手|左边/, 'heart', [83,149,151,213]],
  [/右手|右边/, 'heart', [81,84,150,152,212,218]],
  [/收到|接住|回你|回赠|接过/, 'heart', [213]],
  [/再见|拜拜|挥手|下次见/, 'heart', [82]],
  [/害羞|表白|告白/, 'heart', [85,217]],
  [/双手|两手|胸前|🫶/u, 'heart', [80,148,211,215,217]],
  [/手指|单手|小心心|指尖|迷你|🫰/u, 'heart', [81,83,84,149,150,151,152,212,213,218]],
];
export const standingHearts = pack.collections['比心合集'].filter(id => pack.motions[id-1]?.intent === 'heart');
const byTitle = new Map(pack.motions.map(m => [m.title, m]));
// The two floor sits have new display titles. Preserve exact requests saved with the old titles.
for (const m of pack.motions) {
  const original = m.file.replace(/^原创·\d+\s+/, '').replace(/\.vmd$/i, '');
  if (!byTitle.has(original)) byTitle.set(original, m);
}

// A generic speech beat should not suddenly count down, ask for a photograph
// or play a guessing game. Those performances need a corresponding cue.
export const neutralVariants: Partial<Record<Intent, number[]>> = {
  talk: [9,37,39,41,44,133,136,232],
  look: [7,104,160,227],
  think: [8,51,52,53,54,55,228,231],
  shy: [12,57,67,68,69,147,181,187,188,237],
  greet: [1,2,3,17,18,21,22,145,189,192],
  bow: [11,127], clap: [71,72,194,224],
  comfort: [13,77,139,140,144,222,225],
  cute: [16,58,87,128,146,201,202], tease: [70,86,193,240],
  heart: standingHearts,
};

const promises: Rule[] = [
  [/拉[钩勾]|打勾勾/, 'heart', [172]],
  [/爱你手势|我爱你手语/, 'heart', [175]],
];
const actions: Rule[] = [
  [/掌心开花|送你一朵花/, 'cute', [201]],
  [/酒窝|戳戳脸/, 'cute', [202]],
  [/捧脸|托着脸/, 'cute', [128,201]],
  [/兔耳朵|小兔耳/, 'cute', [174]],
  [/取景框|拍个照|合张影/, 'cute', [16,87,155,174,177]],
  [/倒数|三二一|3、2、1/, 'talk', [180]],
  [/讲个秘密|保密|不告诉别人/, 'tease', [168,204]],
  [/猜.{0,6}哪只手/, 'tease', [206]],
  [/纸飞机/, 'greet', [208]],
  [/送你.{0,4}礼物|小礼盒/, 'comfort', [176]],
  [/抱抱|拥抱|抱一下|抱紧|抱一个/, 'comfort', [78,221]],
  [/摸摸头|摸摸你的头/, 'comfort', [76]],
  [/拍拍肩|拍.{0,3}肩膀/, 'comfort', [77,222]],
  [/点赞|点个赞|大拇指|好棒|太厉害|真优秀/, 'comfort', [74,173,223]],
  [/鼓掌|掌声|拍手|👏/u, 'clap', [71,72,194,224]],
  [/击掌|high five/i, 'clap', [75]],
  [/碰拳|击拳/, 'clap', [141]],
  [/加油|打气|你能行/, 'comfort', [73,139]],
  [/难过|伤心|别哭|陪着你|有我在|安慰|没关系|慢慢来|没事的/, 'comfort', [13,77,140,222,225]],
  [/道歉|对不起|抱歉|我错了/, 'bow', [47,143,236]],
  [/再见|拜拜|下次见|回头见|晚安|告别|挥手告别/, 'greet', [4,20,190,191]],
  [/打招呼|挥挥?手|招招?手|你好|哈喽|早安|早上好|晚上好|欢迎回来|\b(?:hello|hi)\b/i, 'greet', [1,2,3,17,18,21,22,145,189,192]],
  [/鞠躬|谢谢|感谢|辛苦啦/, 'bow', [11,127]],
  [/比个?耶|剪刀手|✌/u, 'cute', [16,87]],
  [/猜拳.{0,3}石头|出石头/, 'tease', [169]],
  [/出剪刀/, 'tease', [170]],
  [/猜拳.{0,3}布|我出布/, 'tease', [171]],
  [/猜拳|石头剪刀布/, 'tease', [169,170,171]],
  [/眨[一眨下]*眼|暗号/, 'tease', [86,193]],
  [/小声|悄悄话|偷偷告诉/, 'tease', [204]],
  [/我在听|认真听|听着呢/, 'look', [7,160,227]],
  [/没听清|再说一遍|再说一次/, 'look', [35,130]],
  [/你先说|请继续|接着说|轮到你了/, 'talk', [34,134,167,205,235]],
  [/想起来了|恍然大悟|我懂了/, 'think', [56,239]],
  [/举手提问|有个问题/, 'talk', [48]],
  [/我来介绍|介绍一下自己/, 'talk', [38]],
  [/先等等|等一下|打住/, 'shake', [32,138]],
  [/我说错了|重新说|纠正一下/, 'talk', [233]],
  [/你先来|请你先/, 'talk', [167,235]],
  [/侧耳|听我说/, 'look', [7,227]],
  [/哈哈|呵呵|嘿嘿|咯咯|笑死了|忍不住笑/, 'cute', [60,61,184,238]],
  [/让我想|想一想|思考一下|想想看/, 'think', [8,51,52,53,54,55,231]],
  [/分[成几两三四]点|首先|第一点|其次|补充一点/, 'talk', [40,41,232]],
  [/哪个|两种选择|二选一|选左|选右/, 'talk', [43,234]],
  [/讲解|解释一下|说明一下/, 'talk', [9,37,39,44]],
  [/点头|听懂了|点点头/, 'nod', [5,25,26,27,28,131,226]],
  [/摇头|不同意|不合适|不用啦/, 'shake', [6,29,49,137,229,230]],
  [/害羞|脸红|不好意思/, 'shy', [12,67,68,69,147,187,237]],
  [/伸(?:个|一下)?懒腰|舒展一下/, 'stretch', [88,89,253,254,255]],
  [/坐在地上看云|侧坐看云|坐下看云/, 'sit', [264]],
  [/并膝交叠坐|盘腿坐下|坐到地上|坐在地上/, 'sit', [124]],
  [/坐下来|坐一会|坐下吧|请坐|坐着聊/, 'sit', [125,126]],
  [/擦擦眼|揉揉眼|揉眼睛/, 'idle', [258]],
  [/歇歇眼|休息一下眼睛/, 'stretch', [252]],
  [/喝口水|喝点水/, 'idle', [91]],
  [/整理头发|撩头发/, 'idle', [95,250]],
  [/看看表|看一下手表/, 'look', [96]],
];

export function gestureCue(text: string): GestureCue | undefined {
  // An explicit request can address every title, including standalone idles.
  const request = text.trim().match(/^(?:请|麻烦)?(?:你)?(?:做|演|表演|来|播放)(?:一个|个|一下|一遍|一段)?[「『“"]?(.+?)[」』”"]?[吧呀。！!]*$/);
  const exact = request && byTitle.get(request[1]);
  if (exact) return { intent: exact.intent as Intent, ids: [exact.id] };
  const clauses = parts(text).filter(t => t && !decline.test(t));
  const positive = clauses.join('，');
  const direct = promises.find(([re]) => re.test(positive));
  if (direct) return { intent: direct[1], ids: direct[2] };
  if (heart.test(positive) && !declinesGesture(text, 'heart')) {
    const pick = hearts.find(([re]) => re.test(positive));
    return { intent: pick?.[1] ?? 'heart', ids: pick?.[2] ?? standingHearts };
  }
  if (kiss.test(positive) && !declinesGesture(text, 'kiss')) {
    return { intent: 'kiss', ids: /晚安|双手/.test(positive) ? [220] : [79,219,220] };
  }
  const rule = actions.find(([re]) => re.test(positive));
  if (rule) return { intent: rule[1], ids: rule[2] };
}
