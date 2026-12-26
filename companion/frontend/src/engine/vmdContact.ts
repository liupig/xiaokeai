import * as THREE from 'three';
import pack from '../../../assets/motions/xiaokeai-original/manifest.json';

type Hold = { start: number; stop: number; ratio: number };
type Contact = Hold & { reach?: Hold; overhead?: boolean; heart: boolean };
const contacts = new Map<string, Contact>();
const hearts = new Set(pack.collections['比心合集']);
for (const motion of pack.motions) if (motion.contact) {
  contacts.set(motion.file, { ...motion.contact, heart: hearts.has(motion.id) });
}
const revisions = new Map(pack.motions.map(row => [row.file, row.sha256.slice(0, 16)]));

/** Keep saved asset IDs and paths stable while retiring cached bytes from older editions. */
export function originalVmdRequest(url: string) {
  const path = url.split(/[?#]/, 1)[0];
  if (!path.startsWith('/assets/motions/' + pack.pack + '/') || url.includes('?')) return url;
  try {
    const file = decodeURIComponent(path.slice(('/assets/motions/' + pack.pack + '/').length));
    const revision = revisions.get(file);
    return revision ? path + '?edition=' + revision + url.slice(path.length) : url;
  } catch { return url; }
}
const vertical = new THREE.Vector3(0, 1, 0);
const overheadAxis = new THREE.Vector3(0, 0, -1);

function sample(track: THREE.KeyframeTrack) {
  // These clips are authored with linear Bezier channels on even frames.
  return new THREE.QuaternionLinearInterpolant(track.times, track.values, 4);
}

/** Fit joined hands to different shoulder widths once, when a clip enters the model's cache. */
export function fitHandContact(clip: THREE.AnimationClip, skeleton: THREE.Skeleton, url: string) {
  const path = url.split(/[?#]/, 1)[0];
  const file = path.slice(path.lastIndexOf('/') + 1);
  if (!path.endsWith('/motions/' + pack.pack + '/' + file)) return;
  let name = file;
  try { name = decodeURIComponent(file); } catch { return; }
  const contact = contacts.get(name);
  if (!contact) return;
  const { start, stop, reach, overhead, heart } = contact;
  const axis = overhead ? overheadAxis : vertical;
  const tracks = new Map(clip.tracks.map(track => [track.name, track]));
  const fit = (side: string, sign: number) => {
    const knuckle = skeleton.getBoneByName(side + '中指１');
    const shoulder = skeleton.getBoneByName(side + '肩');
    const key = '.bones[' + side + '肩].quaternion';
    const track = tracks.get(key);
    if (!knuckle || !shoulder || !track) return;
    const palm = knuckle.position.length();
    if (palm < 1e-5) return;
    // Accumulate FK in the chest frame, including twist and auxiliary parent bones.
    const inChest = (joint: THREE.Bone, frame: number) => {
      const p = joint.position.clone(), pivot = new THREE.Vector3();
      let passed = false, bone = joint.parent;
      while (bone && !/^上半身[2２]?$/.test(bone.name)) {
        const k = tracks.get('.bones[' + bone.name + '].quaternion');
        const q = k ? new THREE.Quaternion().fromArray(sample(k).evaluate(frame / pack.fps)) : bone.quaternion;
        p.applyQuaternion(q).add(bone.position);
        if (bone === shoulder) passed = true;
        if (passed) pivot.applyQuaternion(q).add(bone.position);
        bone = bone.parent;
      }
      return bone && passed ? { p, pivot } : undefined;
    };
    const correction = (hold: Hold) => {
      // V08/V10 hearts were authored with the fingertips touching. Reusing
      // the old middle-knuckle spacing here crossed the fingers by ~5 cm.
      // Preserve fitted poses and only compensate for a different arm span.
      const tip = heart && skeleton.getBoneByName(side + '人指先');
      const frame = tip ? (hold.start + hold.stop) / 2 : hold.start;
      const point = inChest(tip || knuckle, frame);
      if (!point) return 0;
      const { p, pivot } = point;
      if (tip && !overhead) {
        const thumb = skeleton.getBoneByName(side + '親指先');
        const second = thumb && inChest(thumb, frame);
        if (second) p.lerp(second.p, .5);
      }
      // Above the head only the index fingers meet. The thumbs stay apart.
      const depth = overhead ? p.y - pivot.y : p.z - pivot.z;
      if (depth < palm) return 0;
      const radius = Math.hypot(p.x - pivot.x, depth);
      const target = tip ? 0 : sign * hold.ratio * palm;
      const goal = (target - pivot.x) / radius;
      const angle = Math.asin(THREE.MathUtils.clamp(goal, -1, 1)) - Math.atan2(p.x - pivot.x, depth);
      return Math.abs(angle) < .012 || Math.abs(angle) > .37 ? 0 : angle;
    };
    const delta = correction(contact), extended = reach ? correction(reach) : delta;
    if (!delta && !extended) return;
    const curve = sample(track), q = new THREE.Quaternion(), rotation = new THREE.Quaternion();
    const times: number[] = [], values: number[] = [];
    const end = Math.round(clip.duration * pack.fps);
    for (let f = 0; f <= end; f += 2) {
      const t = f / pack.fps;
      const w = THREE.MathUtils.smoothstep(Math.min(f - start, (reach?.stop ?? stop) - f), -14, 0);
      const angle = reach ? THREE.MathUtils.lerp(delta, extended, THREE.MathUtils.smoothstep(f, stop, reach.start)) : delta;
      q.fromArray(curve.evaluate(t)).premultiply(rotation.setFromAxisAngle(axis, angle * w)).normalize();
      times.push(t);
      values.push(q.x, q.y, q.z, q.w);
    }
    return new THREE.QuaternionKeyframeTrack(key, times, values);
  };
  const left = fit('左', 1), right = fit('右', -1);
  for (const track of [left, right]) {
    if (track) clip.tracks[clip.tracks.indexOf(tracks.get(track.name)!)] = track;
  }
}
