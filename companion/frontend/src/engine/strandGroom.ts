import * as THREE from 'three';
import { createStrandContacts } from './strandContacts';
import { createBodiceSurface } from './bodiceSurface';

// One camera-facing strip instance follows one authored curve. Point radii and
// rest positions share an integer texture so camera distance never merges hairs.
const fiberVertex = `
precision highp usampler2D;
uniform usampler2D fibers;
uniform vec3 lower, span;
uniform float radiusScale, pixelHeight;
uniform int rows, crown;
uniform vec2 breeze;
#ifdef CURL_GUIDES
attribute float curlGuide;
uniform sampler2D curlRows;
#ifdef CONTACT_COUNT
uniform vec4 contactStart[CONTACT_COUNT], contactEdge[CONTACT_COUNT];
#ifdef BODICE_CONTACT
uniform sampler2D bodiceRadii;
uniform mat4 hairToBodice, bodiceToHair;
uniform vec4 bodiceGrid;
uniform float bodiceCenterZ;
void drapeOnBodice(inout vec3 p,vec3 bindP,float along,vec3 lastNormal) {
  vec3 local=(hairToBodice*vec4(p,1.)).xyz;
  float h=(local.y-bodiceGrid.x)/bodiceGrid.y;
  float freeEnd=smoothstep(.08,.245,along)*smoothstep(-1.25,.4,h)*
                (1.-smoothstep(bodiceGrid.w-2.5,bodiceGrid.w+.4,h));
  if(freeEnd<=0.) return;
  vec2 radial=local.xz-vec2(0.,bodiceCenterZ);
  float d=length(radial);
  vec2 n=normalize(radial+vec2(.0001,0.) + (1.-smoothstep(0.,.30,d))*.12*normalize(bindP.xz+vec2(.0001,0.)));
  float u=atan(n.y,n.x)/6.2831853+.5/bodiceGrid.z;
  vec2 rg=texture2D(bodiceRadii,vec2(u,(h+.5)/bodiceGrid.w)).rg;
  float boundary=dot(rg,vec2(65280.,255.))/16384. + .12;
  if(d<boundary){
    vec3 radialStep=mat3(bodiceToHair)*vec3(n.x,0.,n.y);
    vec3 slide=radialStep-min(0.,dot(radialStep,lastNormal))*lastNormal;
    p+=slide*((boundary-d)*freeEnd/max(.24,dot(slide,normalize(radialStep))));
  }
}
#endif
void slideFiber(inout vec3 p, inout vec3 tangent, inout vec3 lastNormal, int id, float freeEnd) {
  if (id < 0) return;
  vec4 a=contactStart[id], e=contactEdge[id];
  vec3 delta=p-a.xyz;
  vec3 n=delta-e.xyz*clamp(dot(delta,e.xyz)*e.w,0.,1.);
  float d=length(n);
  if (d>=a.w) return;
  n=d>.0001 ? n/d : vec3(0.,0.,-1.);
  // If cloth and arm overlap, slide along the first contact instead of pushing
  // a fiber straight back through it while resolving the second.
  vec3 slide=n-min(0.,dot(n,lastNormal))*lastNormal;
  p+=slide*((a.w-d)*freeEnd/max(.24,dot(n,slide)));
  lastNormal=n;
  tangent-=n*dot(tangent,n)*smoothstep(0.,.16,a.w-d)*freeEnd;
}
#endif
#endif
varying float edge, coverage, shade, pigment, along;
#ifdef PAINTED_FIBERS
uniform sampler2D fiberColors;
varying vec4 fiberColor;
#endif
#ifdef LOCAL_STRAND_DYE
attribute vec3 strandGain;
varying vec3 dyeGain;
#endif
#if !defined(STRAND_SHADOW) && NUM_DIR_LIGHTS > 0
struct DirectionalLight { vec3 direction; vec3 color; };
uniform DirectionalLight directionalLights[NUM_DIR_LIGHTS];
#endif
vec4 pointAt(int row) {
  int i = gl_InstanceID * rows + clamp(row,0,rows-1);
  vec4 q = vec4(texelFetch(fibers, ivec2(i % 2048, i / 2048), 0)) / 65535.;
  return vec4(lower + q.xyz*span, q.w*radiusScale);
}
vec3 gust(vec3 p,float t,float phase) {
  vec3 meters = vec3(p.x,-p.z,p.y)*.08;
  float lag = -3.1*t + dot(meters.xy,vec2(7.2,3.8));
  float amp = t*t*mix(.0038,.037,smoothstep(0.,1.,(1.68-meters.z)/.58));
  if (gl_InstanceID < crown) amp *= .55;
  float x = .76*(sin(phase+lag+.3)-sin(lag+.3))
          + .24*(sin(2.*phase+2.*lag+.4)-sin(2.*lag+.4));
  return 12.5*amp*vec3(x,.31*(sin(phase+lag-.9)-sin(lag-.9)),
                          -.47*(sin(phase+lag+1.7)-sin(lag+1.7)));
}
void main() {
  int row = int(position.y);
  vec4 samplePoint = pointAt(row);
  #ifdef PAINTED_FIBERS
    int colorIndex = gl_InstanceID * rows + row;
    fiberColor = texelFetch(fiberColors, ivec2(colorIndex % 2048,colorIndex / 2048),0);
  #endif
  along = float(row) / float(rows-1);
  #ifdef LOCAL_STRAND_DYE
    dyeGain = mix(vec3(1.),strandGain,.18+.82*smoothstep(.12,.77,along));
  #endif
  vec3 center = samplePoint.xyz;
  if (breeze.x+breeze.y > 0.) {
    center += breeze.x*gust(samplePoint.xyz,along,2.094395) + breeze.y*gust(samplePoint.xyz,along,4.188790);
  }
  vec3 direction = pointAt(row+1).xyz-pointAt(row-1).xyz;
  #ifdef CURL_GUIDES
  if (curlGuide > .5) {
    ivec2 uv = ivec2(CURL_TEXELS*row,int(curlGuide)-1);
    vec4 x = texelFetch(curlRows,uv,0), y = texelFetch(curlRows,uv+ivec2(1,0),0), z = texelFetch(curlRows,uv+ivec2(2,0),0);
    vec4 p = vec4(center,1.);
    center = vec3(dot(x,p),dot(y,p),dot(z,p));
    direction = vec3(dot(x.xyz,direction),dot(y.xyz,direction),dot(z.xyz,direction));
    #ifdef CONTACT_COUNT
    float freeEnd=smoothstep(.20,.43,along)*(1.-smoothstep(19.05,20.05,samplePoint.y));
    vec3 lastNormal=vec3(0.);
    if(freeEnd>0.) {
      ivec4 ids=ivec4(texelFetch(curlRows,uv+ivec2(3,0),0));
      for(int k=3;k>=0;k--) slideFiber(center,direction,lastNormal,ids[k],freeEnd);
    }
    #ifdef BODICE_CONTACT
    drapeOnBodice(center,samplePoint.xyz,along,lastNormal);
    #endif
    #endif
  }
  #endif
  vec3 tangent = normalize(mat3(modelViewMatrix)*direction + vec3(1.e-9));
  vec4 mv = modelViewMatrix * vec4(center,1.);
  vec2 axis = tangent.xy - tangent.z*mv.xy/min(-.0001,mv.z);
  vec2 lateral = normalize(vec2(-axis.y,axis.x)+vec2(1.e-9));
  float perPixel = 2.*mix(1.,-mv.z,step(.5,-projectionMatrix[2].w)) / (projectionMatrix[1].y*pixelHeight);
  float radius = samplePoint.w*length(modelViewMatrix[0].xyz);
  float width = max(radius,.65*perPixel);
  coverage = min(1.,radius/width);
  edge = position.x;
  mv.xy += lateral*width*edge;
  gl_Position = projectionMatrix*mv;
  #ifndef STRAND_SHADOW
  pigment = fract(sin(float(gl_InstanceID%4093)*11.117)*2173.13);
  vec3 light = normalize(mat3(viewMatrix)*vec3(-.45,.78,.60));
  #if NUM_DIR_LIGHTS > 0
    light = directionalLights[0].direction;
  #endif
  vec3 h = normalize(light+normalize(-mv.xyz));
  float th = clamp(dot(tangent,h),-1.,1.);
  float glint = pow(max(0.,1.-th*th),19.);
  float tl=dot(tangent,light);
  shade = .64+.22*sqrt(max(0.,1.-tl*tl))+.72*glint;
  #endif
}`;
const colorFragment = `
varying float edge, coverage, shade, pigment, along;
#ifdef PAINTED_FIBERS
varying vec4 fiberColor;
#endif
#ifdef LOCAL_STRAND_DYE
varying vec3 dyeGain;
#endif
void main() {
  float alpha = coverage*(1.-smoothstep(.67,1.,abs(edge)));
  if (alpha < .014) discard;
  #ifdef STRAND_CORE
    // Only resolved fibre centres occlude the far side of the groom. Keep the
    // tapered ends and subpixel edges in the regular coverage pass.
    if (alpha < .38 || abs(edge) > .64) discard;
    alpha = 1.;
  #endif
  vec3 dye = mix(vec3(.027,.031,.111),vec3(.102,.132,.43),pigment*pigment);
  vec3 color = dye * shade * mix(.73,1.,smoothstep(0.,.37,along));
  #ifdef LOCAL_STRAND_DYE
    color *= dyeGain;
    // The local blue dye catches a broad cool sheen on the rounded cheek locks.
    // Keep darker fibers between glints so the separate locks still read in profile.
    float dyed = smoothstep(.02,.48,dyeGain.b-1.);
    float sheen = smoothstep(.68,1.58,shade);
    color += dyed * (.44+.56*pigment) * (.35+.65*sheen)
           * vec3(.105,.133,.295) * smoothstep(.09,.45,along);
  #endif
  color += vec3(.032,.045,.094)*pow(max(0.,shade-.86)*1.3,2.);
  #ifdef PAINTED_FIBERS
    vec3 painted = fiberColor.rgb * (.80+.22*shade) * (.89+.20*pigment);
    color = mix(color,painted,fiberColor.a);
  #endif
  gl_FragColor = vec4(color,alpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const depthFragment = `
#include <packing>
varying float edge,coverage;
void main() {
  if(coverage*(1.-abs(edge))<.13) discard;
  gl_FragColor=packDepthToRGBA(gl_FragCoord.z);
}`;

interface StrandTint { start: number; count: number; gain: [number, number, number] }

interface CurlProfile { chains: string[][]; first: number; step: number; assignment: string; surfaceContact?: boolean }

function curlPalette(mesh: THREE.SkinnedMesh, profile: CurlProfile, rows: number, count: number,
    values: Uint16Array, lower: THREE.Vector3, span: THREE.Vector3) {
  const {chains, first, step} = profile;
  const assignment = Uint8Array.from(atob(profile.assignment), c => c.charCodeAt(0));
  if (assignment.length !== count || !chains.length || chains.length > 255 || !(step > 0) ||
      assignment.some(id => id > chains.length)) throw Error('卷发分束数据无效');
  const blocks = chains.map(chain => chain.map(name => {
    const i = mesh.skeleton.bones.findIndex(b=>b.name===name);
    if (i<0) throw Error('缺少卷发骨骼 '+name);
    return {bone:mesh.skeleton.bones[i], inverse:mesh.skeleton.boneInverses[i], matrix:new THREE.Matrix4()};
  }));
  const contacts=profile.surfaceContact ? createStrandContacts(mesh,assignment,blocks.length,rows,values,lower,span) : undefined;
  const texels=contacts ? 4 : 3;
  const stride=4*texels;
  const data = new Float32Array(stride*rows*blocks.length);
  const texture = new THREE.DataTexture(data,texels*rows,blocks.length,THREE.RGBAFormat,THREE.FloatType);
  const rigid = new THREE.Matrix4(), inv = new THREE.Matrix4();
  function sync(hair: THREE.Mesh) {
    inv.copy(hair.matrixWorld).invert();
    contacts?.update(inv);
    blocks.forEach((chain,k)=>{
      for (const guide of chain) {
        guide.matrix.multiplyMatrices(inv,guide.bone.matrixWorld).multiply(guide.inverse).multiply(mesh.bindMatrix);
      }
      for (let row=0;row<rows;row++) {
        const t = THREE.MathUtils.clamp((row/(rows-1)-first)/step,0,chain.length);
        const lo = Math.floor(t), hi = Math.min(lo+1,chain.length), f=t-lo;
        const a=(lo ? chain[lo-1].matrix : rigid).elements, b=(hi ? chain[hi-1].matrix : rigid).elements;
        for(let y=0;y<3;y++) for(let x=0;x<4;x++){
          const i=4*x+y;
          data[(k*rows+row)*stride+4*y+x]=a[i]+(b[i]-a[i])*f;
        }
        contacts?.candidates(data,(k*rows+row)*stride,k*rows+row);
      }
    });
    texture.needsUpdate=true;
  }
  return {attribute:new THREE.InstancedBufferAttribute(assignment,1),texture,sync,contacts,texels};
}

export async function attachStrandGroom(mesh: THREE.SkinnedMesh, url: URL, tints: StrandTint[] = [], physics?: CurlProfile, solidCores = false) {
  const head = mesh.skeleton.getBoneByName('頭');
  if (!head) throw Error('发丝缺少头部骨骼');
  const response = await fetch(url);
  if (!response.ok) throw Error('发丝数据 HTTP '+response.status);
  const buffer = await response.arrayBuffer();
  const header = new DataView(buffer);
  const count = header.getUint32(4,true), rows = header.getUint32(8,true);
  const points = count*rows;
  const magic=header.getUint32(0,false);
  const painted=magic===0x58485332;
  if ((!painted && magic!==0x58485331) || rows<2 || rows>256 || !count || points>4194304
      || buffer.byteLength!==44+(painted?12:8)*points) throw Error('发丝数据格式错误');
  if (!Array.isArray(tints) || tints.some(t => !t || !Number.isInteger(t.start) || t.start < 0 ||
      !Number.isInteger(t.count) || t.count <= 0 || t.start+t.count>count || !Array.isArray(t.gain) ||
      t.gain.length!==3 || t.gain.some(x => !Number.isFinite(x) || x<0 || x>4))) {
    throw Error('发束染色范围无效');
  }
  const vector = (offset:number) => new THREE.Vector3(...[0,4,8].map(i=>header.getFloat32(offset+i,true)));
  const width=2048, height=Math.ceil(points/width);
  const values=new Uint16Array(width*height*4);
  values.set(new Uint16Array(buffer,44,points*4));
  const texture=new THREE.DataTexture(values,width,height,THREE.RGBAIntegerFormat,THREE.UnsignedShortType);
  texture.internalFormat='RGBA16UI';
  texture.needsUpdate=true;
  let fiberColors: THREE.DataTexture | undefined;
  if (painted) {
    const colors = new Uint8Array(width*height*4);
    colors.set(new Uint8Array(buffer,44+points*8,points*4));
    fiberColors = new THREE.DataTexture(colors,width,height);
    fiberColors.colorSpace = THREE.SRGBColorSpace;
    fiberColors.needsUpdate = true;
  }

  const geometry = new THREE.InstancedBufferGeometry();
  const positions=[], indices=[];
  for(let row=0;row<rows;row++){
    positions.push(-1,row,0,1,row,0);
    if(row>0){const i=row*2; indices.push(i-2,i-1,i,i,i-1,i+1);}
  }
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  geometry.setIndex(indices);
  geometry.instanceCount=count;
  const curls=physics && curlPalette(mesh,physics,rows,count,values,vector(16),vector(28));
  const bodice=physics?.surfaceContact && createBodiceSurface(mesh);
  if(curls) geometry.setAttribute('curlGuide',curls.attribute);
  const curlDefines = curls ? {CURL_GUIDES:1,CURL_TEXELS:curls.texels,
    ...(curls.contacts ? {CONTACT_COUNT:curls.contacts.starts.length} : {}),...(bodice ? {BODICE_CONTACT:1} : {})} : {};
  if (tints.length) {
    const gains = new Float32Array(count*3).fill(1);
    for (const {start,count: length,gain} of tints) {
      for (let i=start;i<start+length;i++) gains.set(gain,i*3);
    }
    geometry.setAttribute('strandGain',new THREE.InstancedBufferAttribute(gains,3));
  }
  const strandUniforms={
    fibers:{value:texture},lower:{value:vector(16)},span:{value:vector(28)},
    radiusScale:{value:header.getFloat32(40,true)},rows:{value:rows},crown:{value:header.getUint32(12,true)},
    pixelHeight:{value:900},breeze:{value:new THREE.Vector2()},curlRows:{value:curls?.texture},
    contactStart:{value:curls?.contacts?.starts},contactEdge:{value:curls?.contacts?.ends},
    ...(bodice ? {bodiceRadii:{value:bodice.texture},hairToBodice:{value:bodice.fromHair},bodiceToHair:{value:bodice.toHair},
      bodiceGrid:{value:bodice.grid},bodiceCenterZ:{value:bodice.centerZ}} : {})
  };
  const uniforms={...THREE.UniformsUtils.clone(THREE.UniformsLib.lights),...strandUniforms,fiberColors:{value:fiberColors}};
  const material=new THREE.ShaderMaterial({uniforms,lights:true,vertexShader:fiberVertex,fragmentShader:colorFragment,
    defines:{...curlDefines,...(tints.length ? {LOCAL_STRAND_DYE:1} : {}),...(painted ? {PAINTED_FIBERS:1} : {})},
    side:THREE.DoubleSide,transparent:true,depthWrite:false});
  material.forceSinglePass=true;
  // Shadow draws run before Three binds the current scene's lights to the color material.
  const shadow=new THREE.ShaderMaterial({uniforms:strandUniforms,defines:{STRAND_SHADOW:1,...curlDefines},
    vertexShader:fiberVertex,fragmentShader:depthFragment,side:THREE.DoubleSide});
  const hair=new THREE.Mesh(geometry,material);
  hair.name='单根发丝';
  // Accumulate subpixel coverage over the opaque scalp and painted facial layers.
  hair.renderOrder=1;
  hair.userData.strands=count;
  hair.frustumCulled=false;
  hair.customDepthMaterial=shadow;
  const size=new THREE.Vector2();
  const dict=mesh.morphTargetDictionary, weights=mesh.morphTargetInfluences;
  function sync(renderer:THREE.WebGLRenderer){
    curls?.sync(hair);
    if(bodice)bodice.update(hair);
    uniforms.pixelHeight.value=renderer.getDrawingBufferSize(size).y;
    if(dict && weights) uniforms.breeze.value.set(weights[dict['微风A']] || 0,weights[dict['微风B']] || 0);
  }
  hair.onBeforeRender=sync;
  hair.onBeforeShadow=sync;
  let coreMaterial: THREE.ShaderMaterial | undefined;
  if (solidCores) {
    coreMaterial = new THREE.ShaderMaterial({
      uniforms, lights:true, vertexShader:fiberVertex, fragmentShader:colorFragment,
      defines:{...material.defines, STRAND_CORE:1}, side:THREE.DoubleSide,
      polygonOffset:true, polygonOffsetFactor:1, polygonOffsetUnits:1,
    });
    const core = new THREE.Mesh(geometry, coreMaterial);
    core.name='发丝遮挡'; core.frustumCulled=false; core.onBeforeRender=sync;
    hair.add(core);
  }
  mesh.add(hair);
  head.attach(hair);
  return {hair,dispose(){
    hair.removeFromParent();geometry.dispose();texture.dispose();fiberColors?.dispose();curls?.texture.dispose();material.dispose();coreMaterial?.dispose();shadow.dispose();
    if(bodice)bodice.texture.dispose();
  }};
}
