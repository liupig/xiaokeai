import * as THREE from 'three';

/** Soft floor occlusion. A single transparent pass follows the animated soles, not the IK targets. */
export class StageContact {
  private readonly soles: { heel: THREE.Bone; toe?: THREE.Bone; knee?: THREE.Bone; height: number }[];
  private readonly pelvis: THREE.Bone | undefined;
  private readonly ankles = [new THREE.Vector3(), new THREE.Vector3()];
  private readonly toes = [new THREE.Vector3(), new THREE.Vector3()];
  private readonly knees = [new THREE.Vector3(), new THREE.Vector3()];
  private readonly hip = new THREE.Vector3();
  private readonly direction = new THREE.Vector2();
  readonly surface: THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>;

  constructor(rig: THREE.SkinnedMesh) {
    const bone = (name: string) => rig.skeleton.getBoneByName(name);
    this.pelvis = bone('下半身');
    this.soles = ['右', '左'].flatMap(side => {
      const heel = bone(side + '足首');
      if (!heel) return [];
      const height = heel.getWorldPosition(new THREE.Vector3()).y - rig.position.y;
      return [{ heel, toe: bone(side + 'つま先') ?? bone(side + '足先EX'), knee: bone(side + 'ひざ'),
        height: THREE.MathUtils.clamp(height, .035, .18) }];
    });
    const material = new THREE.ShaderMaterial({
      depthWrite: false, transparent: true, toneMapped: false,
      uniforms: {
        ankles: { value: this.ankles }, toes: { value: this.toes }, knees: { value: this.knees },
        hip: { value: this.hip }, lightOffset: { value: this.direction },
        radius: { value: 1.6 }, opacity: { value: 1 },
      },
      vertexShader: `
        varying vec2 floorPoint;
        void main() {
          vec4 point = modelMatrix * vec4(position, 1.);
          floorPoint = point.xz;
          gl_Position = projectionMatrix * viewMatrix * point;
        }`,
      fragmentShader: `
        uniform vec3 ankles[2], toes[2], knees[2], hip;
        uniform vec2 lightOffset;
        uniform float radius, opacity;
        varying vec2 floorPoint;
        float penumbra(vec2 a, vec2 b, float width) {
          vec2 v = b - a;
          float t = clamp(dot(floorPoint - a, v) / max(dot(v, v), .00001), 0., 1.);
          vec2 d = floorPoint - mix(a, b, t);
          return exp(-dot(d, d) / (width * width));
        }
        void main() {
          float edge = 1. - smoothstep(radius - .08, radius, length(floorPoint));
          if (edge <= 0.) discard;
          float occlusion = 0.;
          for (int i=0; i<2; ++i) {
            vec3 heel = ankles[i], toe = toes[i], knee = knees[i];
            float h = max(0., .55 * heel.y + .45 * toe.y);
            float weight = exp(-h * 14.);
            occlusion += weight * .58 * penumbra(heel.xz, toe.xz, .043 + h * .48);
            occlusion += .28 * exp(-h * 6.) * penumbra(heel.xz, toe.xz + lightOffset * .045, .108 + h * .5);
            float k = max(0., knee.y - .075);
            occlusion += .45 * exp(-k * 7.) * penumbra(heel.xz, knee.xz, .09 + k * .5);
          }
          float low = 1. - smoothstep(.14, .65, hip.y);
          vec2 center = (ankles[0].xz + ankles[1].xz) * .5;
          vec2 root = mix(center, hip.xz, .26 + .74 * low);
          occlusion += (.33 + .72 * low) * penumbra(root, root + lightOffset * (.33 - low * .24), .255);
          float alpha = (1. - exp(-occlusion)) * edge * opacity;
          gl_FragColor = vec4(.019, .021, .046, alpha);
        }`,
    });
    this.surface = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 2.8), material);
    this.surface.name = 'PMX floor contact';
    this.surface.rotation.x = -Math.PI / 2;
    this.surface.visible = false;
    this.surface.renderOrder = 1;
  }

  update(key: THREE.DirectionalLight, radius: number, opacity: number) {
    this.surface.visible = this.soles.length === 2 && opacity > 0;
    if (!this.surface.visible) return;
    for (let i=0; i<2; i++) {
      const { heel, toe, knee, height } = this.soles[i];
      heel.getWorldPosition(this.ankles[i]);
      this.ankles[i].y -= height;
      if (toe) toe.getWorldPosition(this.toes[i]);
      else this.toes[i].copy(this.ankles[i]).z += .13;
      if (knee) knee.getWorldPosition(this.knees[i]);
      else this.knees[i].set(this.ankles[i].x, .6, this.ankles[i].z);
    }
    if (this.pelvis) this.pelvis.getWorldPosition(this.hip);
    else this.hip.lerpVectors(this.ankles[0], this.ankles[1], .5).y = 1;
    this.surface.position.set(this.hip.x, .0014, this.hip.z);
    this.direction.set(-key.position.x, -key.position.z).normalize();
    const uniforms = this.surface.material.uniforms;
    uniforms.radius.value = radius;
    uniforms.opacity.value = opacity;
  }

  dispose() {
    this.surface.removeFromParent();
    this.surface.geometry.dispose();
    this.surface.material.dispose();
  }
}
