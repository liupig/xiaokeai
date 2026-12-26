import { Object3D, Vector3, type AnimationClip, type KeyframeTrack, type Interpolant, type PerspectiveCamera } from 'three';
import { danceFraming } from './danceFraming';
import type { Avatar, CamShotId } from './types';

type Shot = 'close' | 'bust' | 'half' | 'threeQ' | 'full' | 'long';
const radius: Record<Shot, number> = {
  close: 0.47, bust: 0.82, half: 1.06, threeQ: 1.53, full: 2.27, long: 3.25,
};
type Track = KeyframeTrack & { createInterpolant(): Interpolant };
type Landmarks = NonNullable<ReturnType<typeof danceFraming>>;

// Copy only the transforms on the landmark paths. Never seek the live mixer,
// change the playback clock, or rewind the model's physics for a camera decision.
function forecast(root: Object3D, avatar: Avatar, height: number, clip: AnimationClip) {
  const shadow = new Object3D();
  shadow.matrixAutoUpdate = false;
  const copies = new Map<Object3D, Object3D>([[root, shadow]]);
  const named = new Map<string, Object3D>();
  function copy(bone: Object3D): Object3D {
    const found = copies.get(bone);
    if (found) return found;
    const local = new Object3D();
    local.position.copy(bone.position);
    local.quaternion.copy(bone.quaternion);
    local.scale.copy(bone.scale);
    copies.set(bone, local);
    named.set(bone.name, local);
    (bone.parent ? copy(bone.parent) : shadow).add(local);
    return local;
  }
  const pose = danceFraming(root, avatar, height, copy);
  if (!pose) return null;
  const channels: Array<(t: number) => void> = [];
  for (const track of clip.tracks as Track[]) {
    const match = /^\.bones\[(.+)\]\.(position|quaternion)$/.exec(track.name);
    const node = match && named.get(match[1]);
    if (!node || !match) continue;
    const curve = track.createInterpolant();
    const value = match[2] === 'position' ? node.position : node.quaternion;
    channels.push(t => { value.fromArray(curve.evaluate(t)); });
  }
  if (!channels.length) return null;
  return (time: number) => {
    shadow.matrix.copy(root.matrixWorld);
    for (const sample of channels) sample(time);
    shadow.updateMatrixWorld(true);
    pose.update();
    return pose;
  };
}

class DanceWindow {
  min = new Vector3();
  max = new Vector3();
  span = new Vector3();
  samples = 0;
  front = 0;
  foot = 0;
  hands = 0;
  reach = 0;

  reset() {
    this.min.setScalar(Infinity);
    this.max.setScalar(-Infinity);
    this.samples = this.front = this.foot = this.hands = this.reach = 0;
  }

  add(p: Landmarks, h: number) {
    this.min.min(p.center);
    this.max.max(p.center);
    this.span.subVectors(this.max, this.min).divideScalar(h);
    this.samples++;
    if (p.facing > 0.42) this.front++;
    const [l, r] = p.ankles;
    const [a, b] = p.wrists;
    this.foot = Math.max(this.foot, Math.abs(l.y - r.y) / h, Math.abs(p.knees[0].y - p.knees[1].y) / h);
    this.reach = Math.max(this.reach, Math.abs(a.x - b.x) / h);
    if (Math.max(a.y, b.y) > p.center.y - 0.18 * h) this.hands++;
  }

  get steady() {
    return this.front >= this.samples * 0.78 && this.span.x < 0.21
      && this.span.y < 0.092 && this.span.z < 0.19;
  }
  get leaving() {
    return this.front < this.samples * 0.5 || this.span.x > 0.22
      || this.span.y > 0.105 || this.span.z > 0.20;
  }
  get wider(): Shot {
    if (this.foot > 0.12 || this.span.y > 0.14) return 'full';
    if (this.foot > 0.072 || this.reach > 0.65) return 'threeQ';
    return this.hands > this.samples * 0.58 && this.reach < 0.42 ? 'bust' : 'half';
  }
}

/** A short rolling forecast chooses the size. The live skeleton controls
 * the exact camera position, including a dancer travelling towards the lens. */
export function createDanceCamera(root: Object3D, avatar: Avatar, height: number,
  clip: AnimationClip, initial: CamShotId, camera: PerspectiveCamera) {
  const live = danceFraming(root, avatar, height);
  const predict = forecast(root, avatar, height, clip);
  if (!live || !predict || !(height > 0) || !(initial in radius)) return null;
  const near = new DanceWindow(), ahead = new DanceWindow();
  const lead = new Vector3(), desired = new Vector3(), filtered = new Vector3();
  const position = new Vector3(), target = new Vector3();
  const initialDirection = camera.getWorldDirection(new Vector3());
  const forward = new Vector3(0, 0, -1);
  const h = height;
  let shot: Shot = initial as Shot;
  let changed = 0, lastClose = -10, lastTime = -1, scanAt = 0, stableFor = 0;

  function change(next: Shot, time: number) {
    if (next === shot) return;
    if (shot === 'close') lastClose = time;
    changed = time;
    shot = next;
    stableFor = 0;
  }

  function choose(time: number, reset: boolean) {
    near.reset();
    ahead.reset();
    near.add(live!, h);
    ahead.add(live!, h);
    lead.copy(live!.center);
    for (let i = 1; i <= 15; i++) {
      const at = time + i * 0.2;
      if (at >= clip.duration) break;
      const next = predict!(at);
      if (i === 1) lead.copy(next.center);
      if (i <= 6) near.add(next, h);
      ahead.add(next, h);
    }
    const held = time - changed;
    const steady = ahead.steady && ahead.samples >= 13 && live!.facing > 0.4;
    stableFor = steady ? stableFor + 1 : 0;
    if (shot === 'close') {
      if (reset && (!steady || ahead.foot > 0.115)) {
        change(ahead.wider, time);
        lastClose = time - 10;
        return;
      }
      // Start the pull-back before a turn, dip or fast travelling step.
      if ((near.leaving && held >= 0.65) || held >= 4.8 || (held > 2 && near.foot > 0.15)) {
        change(ahead.wider, time);
      }
    } else if (stableFor >= (shot === 'bust' ? 3 : 4) && held >= 3.6
        && time - lastClose >= 8 && ahead.foot < 0.115) {
      // Already at shoulder distance, a shorter confirmation leaves more time for the expression.
      change('close', time);
    } else if (held >= 4.2 || (held >= 2.2 && near.foot > 0.14 && shot !== 'full')) {
      change(ahead.wider, time);
    }
  }

  return {
    position, target,
    get size() { return shot; },
    update(time: number, dt: number) {
      live.update(true);
      const reset = lastTime < 0 || time < lastTime || time - lastTime > 0.45;
      if (reset) {
        changed = scanAt = time;
        lastClose = time - 10;
        stableFor = 0;
        filtered.copy(camera.position);
        position.copy(camera.position);
      }
      if (time >= scanAt) {
        choose(time, reset);
        scanAt = time + 0.099;
      }
      lastTime = time;
      const face = live.center;
      const body = live.body(shot);
      const tight = shot === 'close';
      const wide = shot === 'full' || shot === 'long';
      const slope = Math.tan(camera.fov * Math.PI / 360);
      const horizontal = slope * camera.aspect;
      const distance = h * radius[shot] * Math.tan(16 * Math.PI / 180) / slope;
      // Follow the grounded leg, irrespective of which knee is lifted.
      const lowerY = shot === 'threeQ' ? Math.min(live.knees[0].y, live.knees[1].y)
        : shot === 'bust' ? live.chest.y : live.waist.y;
      const aimX = tight ? face.x : 0.5 * (face.x + live.waist.x);
      const aimY = tight ? face.y - h * 0.015
        : wide ? h * 0.54 : 0.5 * (face.y + lowerY);
      desired.set(aimX, aimY, face.z + distance);
      if (tight) {
        desired.x += (lead.x - face.x) * 0.32;
        desired.y += (lead.y - face.y) * 0.32;
        desired.z += (lead.z - face.z) * 0.32;
      }

      // Fit only what this size promises. A hand outside a portrait is normal.
      for (const points of [live.face, body]) {
        for (const p of points) {
          desired.z = Math.max(desired.z, p.z + Math.max(Math.abs(p.y - desired.y) / slope,
            Math.abs(p.x - desired.x) / horizontal) / 0.88);
        }
      }
      // Two low-pass stages keep breathing and individual steps off the camera.
      const moving = time - changed < 1.25;
      const speed = moving ? (tight ? 3.5 : 3.9) : (tight ? 8 : 5.5);
      const alpha = 1 - Math.exp(-Math.min(dt, 0.08) * speed);
      filtered.lerp(desired, alpha);
      const previousZ = position.z;
      position.lerp(filtered, alpha);
      const maxTravel = 2 * h * dt;
      position.z = Math.max(previousZ - maxTravel, Math.min(previousZ + maxTravel, position.z));
      // Protect the face even on a seek or an unpredicted fast step.
      for (const p of live.face) {
        position.z = Math.max(position.z, p.z + 0.28 * h);
        const y = (position.z - p.z) * slope * 0.95;
        const x = (position.z - p.z) * horizontal * 0.95;
        position.x = Math.max(p.x - x, Math.min(p.x + x, position.x));
        position.y = Math.max(p.y - y, Math.min(p.y + y, position.y));
      }
      initialDirection.lerp(forward, 1 - Math.exp(-6 * dt));
      target.copy(position).addScaledVector(initialDirection, Math.max(position.z - face.z, 0.4));
    },
  };
}
