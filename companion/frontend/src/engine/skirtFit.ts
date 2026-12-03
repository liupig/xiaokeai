import * as THREE from 'three';

/** Keep the circumference of an authored closed skirt around both animated thighs.
 * The PMX already has conventional skinning for viewers without this profile. */
export function attachSkirtFit(mesh: THREE.SkinnedMesh, slots: THREE.Material[][],
    profile: { materials: string[]; waist: number; fullFollow: number; sewnPanels?: string[]; frontDrape?: boolean }) {
  const { skeleton, geometry } = mesh;
  const sewn = new Set(profile.sewnPanels ?? []);
  const names = new Set([...profile.materials,...sewn]);
  const joints = ['下半身','右足D','左足D'].map(name => skeleton.bones.findIndex(b => b.name === name));
  if (joints.includes(-1) || !(profile.waist > profile.fullFollow) || !geometry.index) return;
  const centers = joints.slice(1).map(i => new THREE.Vector3().setFromMatrixPosition(
    skeleton.boneInverses[i].clone().invert()));
  if (centers[1].x <= centers[0].x) return;
  const fitted = new Uint8Array(geometry.getAttribute('position').count);
  for (const group of geometry.groups) {
    const name = slots[0][group.materialIndex ?? 0]?.name;
    if (!names.has(name)) continue;
    const panel = sewn.has(name) ? 2 : 1;
    for (let i = group.start; i < group.start + group.count; i++) fitted[geometry.index.getX(i)] = panel;
  }
  geometry.setAttribute('skirtPanel', new THREE.BufferAttribute(fitted,1));
  const uniforms = {
    skirtBones: { value: new THREE.Vector3(...joints as [number, number, number]) },
    skirtRight: { value: centers[0] }, skirtLeft: { value: centers[1] },
    skirtHeights: { value: new THREE.Vector2(profile.fullFollow,profile.waist) },
  };
  const declarations = `
    attribute float skirtPanel;
    uniform vec3 skirtBones, skirtRight, skirtLeft;
    uniform vec2 skirtHeights;
    float supportAt(vec3 p) {
      return .45*(skirtPanel>1.5 ? 1.-smoothstep(skirtHeights.x,skirtHeights.y,p.y) : 1.);
    }
    mat4 skirtBone(float i) { return bindMatrixInverse * getBoneMatrix(i) * bindMatrix; }
    mat4 fitSkirt(vec3 p) {
      mat4 pelvis = skirtBone(skirtBones.x);
      mat4 right = skirtBone(skirtBones.y), left = skirtBone(skirtBones.z);
      vec3 r = vec3(skirtRight.x,p.y,skirtRight.z), l = vec3(skirtLeft.x,p.y,skirtLeft.z);
      vec3 pr = (right*vec4(r,1.)).xyz, pl = (left*vec4(l,1.)).xyz;
      vec3 axis = pl-pr, up = right[1].xyz+left[1].xyz;
      vec3 x = length(axis) > .0001 ? normalize(axis) : normalize(pelvis[0].xyz);
      vec3 z = cross(x,up);
      if (length(z) < .0001) z = pelvis[2].xyz-x*dot(pelvis[2].xyz,x);
      z = normalize(z);
      mat3 basis = mat3(x,normalize(cross(z,x)),z);
      float across = clamp((p.x-r.x)/(l.x-r.x),0.,1.);
      vec3 shift = mix(pr,pl,across)-basis*mix(r,l,across);
      mat4 ring = mat4(vec4(basis[0],0.),vec4(basis[1],0.),vec4(basis[2],0.),vec4(shift,1.));
      float waist = smoothstep(skirtHeights.x,skirtHeights.y,p.y);
      return (1.-waist)*ring + waist*pelvis;
    }`;
  const restore: (() => void)[] = [];
  // A bilateral bend lifts the skirt, but need not rotate the whole apron onto
  // the thighs. Restore the authored leg clearance for large or split steps.
  const drape = profile.frontDrape ? `
    if (skirtPanel > .5) {
      mat4 hip = getBoneMatrix(skirtBones.x);
      vec3 up = normalize(hip[1].xyz);
      vec3 l = normalize(getBoneMatrix(skirtBones.z)[1].xyz);
      vec3 r = normalize(getBoneMatrix(skirtBones.y)[1].xyz);
      float bent = 1. - min(dot(l, up), dot(r, up));
      float split = 1. - dot(l, r);
      float front = smoothstep(-.35, .65, position.z - .5*(skirtLeft.z+skirtRight.z));
      float relax = .96 * front * (1.-smoothstep(.30,.79,bent)) * (1.-smoothstep(.12,.53,split));
      ${['X','Y','Z','W'].map(axis => `if (skinIndex.${axis.toLowerCase()} == skirtBones.y || skinIndex.${axis.toLowerCase()} == skirtBones.z)
        boneMat${axis} = (1.-relax)*boneMat${axis} + relax*hip;`).join('\n')}
    }` : '';
  function patch(material: THREE.Material) {
    const compile = material.onBeforeCompile, cache = material.customProgramCacheKey;
    const key = cache.call(material);
    material.customProgramCacheKey = () => key+(profile.frontDrape ? '-front-drape-v1' : '-closed-skirt-v2');
    material.onBeforeCompile = function(shader,renderer) {
      compile.call(this,shader,renderer);
      Object.assign(shader.uniforms,uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <skinning_pars_vertex>', '#include <skinning_pars_vertex>\n#ifdef USE_SKINNING\n'+declarations+'\n#endif')
        .replace('#include <skinbase_vertex>', '#include <skinbase_vertex>\n#ifdef USE_SKINNING\nfloat skirtSupport=supportAt(position); mat4 skirtMatrix; if(skirtPanel>.5) skirtMatrix=fitSkirt(position);\n'+drape+'\n#endif')
        .replace('#include <skinnormal_vertex>', '#include <skinnormal_vertex>\n#ifdef USE_SKINNING\nif(skirtPanel>.5) objectNormal=mix(objectNormal,mat3(skirtMatrix)*normal,skirtSupport);\n#endif')
        .replace('#include <skinning_vertex>', '#include <skinning_vertex>\n#ifdef USE_SKINNING\nif(skirtPanel>.5) transformed=mix(transformed,(skirtMatrix*vec4(position,1.)).xyz,skirtSupport);\n#endif');
    };
    material.needsUpdate = true;
    restore.push(() => {
      material.onBeforeCompile = compile; material.customProgramCacheKey = cache; material.needsUpdate = true;
    });
  }
  for (const material of new Set(slots.flat())) if (names.has(material.name)) patch(material);
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  const distance = new THREE.MeshDistanceMaterial();
  const oldDepth = mesh.customDepthMaterial, oldDistance = mesh.customDistanceMaterial;
  patch(depth); patch(distance);
  mesh.customDepthMaterial = depth; mesh.customDistanceMaterial = distance;
  return () => {
    restore.forEach(fn => fn()); geometry.deleteAttribute('skirtPanel');
    mesh.customDepthMaterial = oldDepth; mesh.customDistanceMaterial = oldDistance;
    depth.dispose(); distance.dispose();
  };
}
