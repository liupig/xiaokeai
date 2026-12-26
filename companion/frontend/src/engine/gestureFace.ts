import * as THREE from 'three';

// These are secondary facial accents, never speech visemes. Manual expressions
// and the live director take precedence. PMX models can omit any of these names.
const cues = new Map<number, [string, number][]>();
function accent(ids: number[], ...channels: [string, number][]) {
  for (const id of ids) cues.set(id, channels);
}
accent([1,2,3,4,10,11,17,19,20,22,23,24,25,28,34,38,44,73,74,75,76,77,78,87,99,111,
  118,122,127,131,139,145,153,155,163,167,169,170,171,172,176,177,179,180], ['にこり',.37]);
accent([16,18,21,58,60,71,72,86,112,128,141,146,158,173,174,175], ['にこり',.66], ['笑い',.28]);
accent([12,57,61,67,68,69,79,80,81,82,83,84,85,147,148,149,150,151,152,168],
  ['照れ',.34], ['にこり',.34]);
accent([7,8,29,35,46,47,51,52,54,55,62,63,90,113,114,115,130,137,142,143,162,164], ['困る',.46]);
accent([30,31,32,49,53,64,70,138], ['怒り',.42]);
accent([48,56,59,65,104,106,161,165], ['びっくり',.48]);
accent([13,94,100,110,132,140,144], ['笑い',.19], ['にこり',.21]);
accent([181,187,188,193,199,200,204], ['照れ',.41], ['にこり',.31]);
accent([182,184,190,192,196,201,202], ['にこり',.64], ['笑い',.19]);
accent([183,185,186,189,191,194,195,197,198,205,206,208], ['にこり',.41]);
accent([203], ['困る',.26]);
accent([207], ['びっくり',.23], ['にこり',.25]);
accent([209,210,211,212,213,214,215,216,217,218,219,220,237], ['照れ',.36], ['にこり',.41]);
accent([221,222,225,226,227,229,232,235,241,244,247,250,259,262,264], ['にこり',.26]);
accent([223,224,238,240], ['にこり',.61], ['笑い',.23]);
accent([228,231,233,236,252,258,260], ['困る',.33]);
accent([234,239,245], ['びっくり',.29]);
accent([242,246,253,254,255,256,261,263], ['笑い',.13]);

/** Apply for the render pass only. No residual values when stopping or scrubbing. */
export class GestureFace {
  private saved: [number, number][] = [];
  constructor(private rig: THREE.SkinnedMesh) {}

  apply(row: { id: number; previewFrame: number; lastFrame: number }, frame: number) {
    const channels = cues.get(row.id);
    const { morphTargetDictionary: dict, morphTargetInfluences: weights } = this.rig;
    if (!channels || !dict || !weights) return;
    const { previewFrame: peak, lastFrame: end } = row;
    const early = Math.min(peak * .65, 22);
    const attack = THREE.MathUtils.smoothstep(frame, Math.max(0, peak-early-8), peak-early*.33);
    const fade = 1 - THREE.MathUtils.smoothstep(frame, peak + (end-peak)*.21, Math.min(end-1, peak+49));
    const gain = attack * fade;
    if (gain <= .001) return;
    for (const [name, amplitude] of channels) {
      const i = dict[name];
      if (i === undefined || weights[i] >= amplitude * gain) continue;
      this.saved.push([i, weights[i]]);
      weights[i] = amplitude * gain;
    }
  }

  restore() {
    const weights = this.rig.morphTargetInfluences!;
    for (const [i, original] of this.saved) weights[i] = original;
    this.saved.length = 0;
  }
}
