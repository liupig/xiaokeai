import { Bone, Euler, Quaternion, SkinnedMesh, Vector3 } from 'three';

/** Add a travelling wave to an explicitly authored tail, on top of the current pose. */
export function createTailMotion(mesh: SkinnedMesh, names: unknown) {
  if (!Array.isArray(names) || names.length !== 5 || !names.every(n => typeof n === 'string')) return;
  const bones = names.map(name => mesh.skeleton.getBoneByName(name));
  if (!bones.every((bone): bone is Bone => !!bone) ||
      bones.some((bone, i) => i > 0 && bone.parent !== bones[i - 1])) return;
  const pelvis = bones[0].parent;
  if (!pelvis) return;
  const previous = new Vector3(), location = new Vector3();
  const forward = new Vector3(), rotation = new Quaternion(), angles = new Euler(0, 0, 0, 'YXZ');
  const base = bones.map(() => new Quaternion());
  const offsets = bones.map(() => new Quaternion());
  let time = 0, phase = 0, speed = 0, turn = 0, lastHeading = 0;

  return {
    advance(dt: number) {
      if (dt <= 0) return;
      pelvis.getWorldPosition(location);
      forward.set(0, 0, 1).applyQuaternion(pelvis.getWorldQuaternion(rotation));
      const heading = Math.atan2(forward.x, forward.z);
      const distance = location.distanceTo(previous);
      const continuous = time > 0 && distance < .25;
      const delta = heading - lastHeading;
      const rate = continuous ? Math.atan2(Math.sin(delta), Math.cos(delta)) / dt : 0;
      const response = -Math.expm1(-dt * 3);
      speed += ((continuous ? Math.min(1, distance / dt) : 0) - speed) * response;
      turn += (Math.max(-1, Math.min(1, rate / 3)) - turn) * response;
      previous.copy(location);
      lastHeading = heading;
      time += dt;
      phase += dt * (1.50 + .17 * Math.sin(time * .51) + .72 * speed);
      const amplitude = -Math.expm1(-time * 2) * (1 + .24 * speed);
      // Leave the root fixed beneath the skirt. The tip peaks after the middle.
      for (let i = 1; i < bones.length; i++) {
        const t = i / (bones.length - 1);
        const wave = phase - 1.95 * t;
        angles.set(amplitude * (.015 + .058 * t) * Math.sin(wave + .9),
          amplitude * (.052 + .064 * t) * (.83 * Math.sin(wave) + .17 * Math.sin(phase * .61 - t)) - turn * .042 * t,
          amplitude * .032 * t * Math.sin(wave - .6), 'YXZ');
        offsets[i].setFromEuler(angles);
      }
    },
    apply() {
      for (let i = 1; i < bones.length; i++) {
        base[i].copy(bones[i].quaternion);
        bones[i].quaternion.multiply(offsets[i]);
      }
      bones[1].updateWorldMatrix(true, true);
    },
    restore() {
      for (let i = 1; i < bones.length; i++) bones[i].quaternion.copy(base[i]);
      bones[1].updateWorldMatrix(true, true);
    },
  };
}
