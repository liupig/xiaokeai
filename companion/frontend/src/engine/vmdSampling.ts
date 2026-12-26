import * as THREE from 'three';

type VmdTrack = THREE.KeyframeTrack & {
  createInterpolant(result?: THREE.TypedArray): THREE.Interpolant;
};

/**
 * The MMD loader treats adjacent keys as a hard cut. The knee and seated
 * revisions use those keys for continuous 30 fps motion. In particular a
 * rounded Float32 time can otherwise leave the leg one whole frame behind.
 * Keep authored Bezier curves on every longer span, including in mixed tracks.
 */
export function interpolateBakedKeys(clip: THREE.AnimationClip, url: string) {
  if (!/^\/assets\/motions\/xiaokeai-(original|dance)\//.test(url)) return;
  const adjacent = 1.5 / 30;
  for (const track of clip.tracks as VmdTrack[]) {
    if (!/^\.bones\[.+\]\.(quaternion|position)$/.test(track.name)) continue;
    if (!track.times.some((t, i, a) => i > 0 && t - a[i - 1] < adjacent)) continue;
    const create = track.createInterpolant;
    const smooth = track.getValueSize() === 4
      ? THREE.QuaternionLinearInterpolant.prototype.interpolate_
      : THREE.LinearInterpolant.prototype.interpolate_;
    track.createInterpolant = function (result) {
      const curve = create.call(this, result);
      const bezier = curve.interpolate_;
      curve.interpolate_ = function (i, a, t, b) {
        return (b - a < adjacent ? smooth : bezier).call(this, i, a, t, b);
      };
      return curve;
    };
  }
}
