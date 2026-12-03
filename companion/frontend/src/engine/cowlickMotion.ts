import { Bone, Euler, Quaternion, SkinnedMesh } from 'three';

/** A light idle sway layered onto the authored spring bones for a single crest. */
export function createCowlickMotion(mesh: SkinnedMesh, names: unknown) {
  if (!Array.isArray(names) || names.length !== 4 || !names.every(name => typeof name === 'string')) return;
  const bones = names.map(name => mesh.skeleton.getBoneByName(name));
  if (!bones.every((bone): bone is Bone => !!bone) ||
      bones[0].parent !== mesh.skeleton.getBoneByName('頭') ||
      bones.slice(1).some((bone, i) => bone.parent !== bones[i])) return;

  const pose = bones.map(() => new Quaternion());
  const offsets = bones.map(() => new Quaternion());
  const angles = new Euler();
  let elapsed = 0;
  return {
    advance(dt: number) {
      if (dt <= 0) return;
      elapsed += dt;
      const phase = 2.24 * elapsed + .21 * Math.sin(.72 * elapsed);
      const fade = -.55 * Math.expm1(-2.6 * elapsed);
      for (let i = 0; i < bones.length; i++) {
        const t = (i + 1) / bones.length;
        const wave = phase - 1.30 * t;
        angles.set(
          fade * (.009 + .014 * t) * Math.sin(wave + .8),
          fade * (.017 + .021 * t) * Math.sin(wave - .55),
          fade * (.030 + .024 * t) * (.83 * Math.sin(wave) + .17 * Math.sin(.67 * phase - t)),
        );
        offsets[i].setFromEuler(angles);
      }
    },
    apply() {
      for (let i = 0; i < bones.length; i++) {
        pose[i].copy(bones[i].quaternion);
        bones[i].quaternion.multiply(offsets[i]);
      }
      bones[0].updateWorldMatrix(true, true);
    },
    restore() {
      for (let i = 0; i < bones.length; i++) bones[i].quaternion.copy(pose[i]);
      bones[0].updateWorldMatrix(true, true);
    },
  };
}
