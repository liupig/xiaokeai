import { Vector3, type Object3D, type PerspectiveCamera } from 'three';
import type { Avatar, CamShotId } from './types';

/** A dance shot passes when its subject is visible for more than half the take. */
export function danceShotPasses(outsideSeconds: number, duration: number) {
  return duration > 0 && outsideSeconds < duration / 2 - 1e-7;
}

export function outOfPicture(camera: PerspectiveCamera, points: Vector3[], projected: Vector3) {
  return points.some(point => {
    projected.copy(point).project(camera);
    return !(Math.abs(projected.x) <= 1 && Math.abs(projected.y) <= 1 && Math.abs(projected.z) <= 1);
  });
}

/** Landmarks follow the PMX skeleton. The same vectors are reused for every camera. */
export function danceFraming(root: Object3D, avatar: Avatar, height: number,
  resolve: (bone: Object3D) => Object3D = bone => bone) {
  const originalHead = avatar.bone('head');
  if (!originalHead) return null;
  const head = resolve(originalHead);
  const eyeL = root.getObjectByName('左目');
  const eyeR = root.getObjectByName('右目');
  const chest = avatar.bone('chest');
  const waist = avatar.bone('spine');
  const markers = new Map<Object3D, Vector3>();
  function points(...bones: (Object3D | null | undefined)[]) {
    const result: Vector3[] = [];
    for (const original of bones) {
      if (!original) continue;
      const bone = resolve(original);
      const point = markers.get(bone) ?? new Vector3();
      markers.set(bone, point);
      result.push(point);
    }
    return result;
  }
  const pair = (name: string) => points(root.getObjectByName('左' + name), root.getObjectByName('右' + name));
  const shoulders = points(avatar.bone('leftUpperArm'), avatar.bone('rightUpperArm'), chest);
  const knees = pair('ひざ');
  const wrists = pair('手首');
  const ankles = pair('足首');
  if (!waist || shoulders.length < 3 || knees.length !== 2 || wrists.length !== 2 || ankles.length !== 2) {
    return null;
  }
  const eyes = points(eyeL, eyeR);
  const center = new Vector3(), up = new Vector3(), right = new Vector3();
  const forehead = new Vector3(), chin = new Vector3(), cheekL = new Vector3(), cheekR = new Vector3();
  // Decorations, hair and outstretched hands do not define the bounds of a face shot.
  const face = [forehead, chin, cheekL, cheekR, ...eyes];
  const [waistPoint] = points(waist);
  const half = [...shoulders, waistPoint];
  const threeQ = [...half, ...knees];
  const full = [...threeQ, ...wrists, ...ankles, ...pair('つま先')];
  const empty: Vector3[] = [];
  return {
    face, center, wrists, ankles, knees, chest: shoulders[2], waist: waistPoint,
    get facing() { return right.x; },
    body(size: CamShotId) {
      switch (size) {
        case 'close': return empty;
        case 'bust': return shoulders;
        case 'half': return half;
        case 'threeQ': return threeQ;
        default: return full;
      }
    },
    update(refreshWorld = false) {
      if (refreshWorld) {
        head.updateWorldMatrix(true, false);
        for (const bone of markers.keys()) bone.updateWorldMatrix(true, false);
      }
      for (const [bone, point] of markers) point.setFromMatrixPosition(bone.matrixWorld);
      up.setFromMatrixColumn(head.matrixWorld, 1).normalize();
      right.setFromMatrixColumn(head.matrixWorld, 0).normalize();
      if (eyes.length === 2) center.lerpVectors(eyes[0], eyes[1], 0.5);
      else center.setFromMatrixPosition(head.matrixWorld).addScaledVector(up, 0.02 * height);
      forehead.copy(center).addScaledVector(up, 0.043 * height);
      chin.copy(center).addScaledVector(up, -0.052 * height);
      cheekL.copy(center).addScaledVector(right, 0.04 * height);
      cheekR.copy(center).addScaledVector(right, -0.04 * height);
    },
  };
}
