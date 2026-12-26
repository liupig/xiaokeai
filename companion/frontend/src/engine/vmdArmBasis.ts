import * as THREE from 'three';

/**
 * A PMX fitted in a different rest pose can supply target-to-source rotations
 * for its upper arm, forearm, forearm twist and hand in Three's coordinate system.
 * Convert each local track with the two adjacent frames. This preserves the
 * VMD interpolator, wrist roll and the angle between successive phalanges.
 */
export function alignVmdArms(clip: THREE.AnimationClip, basis: unknown) {
  if (!basis || typeof basis !== 'object') return;
  const tracks = new Map(clip.tracks.map(track => [track.name, track]));
  const identity = new THREE.Quaternion();
  const q = new THREE.Quaternion();
  for (const side of ['左', '右']) {
    const row = (basis as Record<string, unknown>)[side];
    if (!Array.isArray(row) || row.length !== 4 || !row.every(v =>
      Array.isArray(v) && v.length === 4 && v.every(Number.isFinite) &&
      Math.abs(Math.hypot(...v) - 1) < 0.001)) continue;
    const [upper, lower, twist, hand] = row.map(v => new THREE.Quaternion().fromArray(v).normalize());
    const name = (bone: string) => `.bones[${side}${bone}].quaternion`;
    const fullArm = tracks.has(name('腕'));
    function convert(bone: string, parent: THREE.Quaternion, target: THREE.Quaternion, fill = false) {
      const key = name(bone);
      const track = tracks.get(key);
      const inverse = parent.clone().invert();
      if (!track) {
        if (fill && fullArm) {
          clip.tracks.push(new THREE.QuaternionKeyframeTrack(key, [0], inverse.multiply(target).toArray()));
        }
        return;
      }
      if (track.getValueSize() !== 4) return;
      for (let i = 0; i < track.values.length; i += 4) {
        q.fromArray(track.values, i).premultiply(inverse).multiply(target).normalize().toArray(track.values, i);
      }
    }
    convert('腕', identity, upper);
    convert('腕捩', upper, upper);
    convert('ひじ', fullArm ? upper : lower, lower, true);
    convert('手捩', lower, fullArm ? twist : lower, true);
    convert('手首', fullArm ? twist : hand, hand, true);
    for (const digit of ['親指', '人指', '中指', '薬指', '小指']) {
      for (const joint of digit === '親指' ? '０１２' : '１２３') convert(digit + joint, hand, hand);
    }
  }
}
