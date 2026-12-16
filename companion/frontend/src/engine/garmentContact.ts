import * as THREE from 'three';
import {attachSeparateSkirt, type SeparateSkirtProfile} from './separateSkirt';

type Group = { materials: string[]; direction: 'front' | 'back' | 'around' | 'ring' | 'petticoat'; layer: number; gap: number; support?: boolean; continuousLining?: boolean };
export interface GarmentContactProfile {
  hip: string;
  ankle: string;
  skin: string[];
  groups: Group[];
  separateSkirt?: SeparateSkirtProfile;
}

// Each tile stores the outermost posed triangle seen from one horizontal direction
// in the pelvis frame. Instancing draws all eight directions in a single pass.
const tile = 320;
const views = 8;
const width = 4 * tile;
const height = 2 * tile;

const declarations = `
attribute vec4 garmentContact;
attribute vec3 contactFacingDelta;
uniform mat4 contactLocal, contactModel;
uniform vec3 contactOrigin;
uniform float contactRange, contactFold;
uniform sampler2D contactBody, contactInner, contactOuter, contactArms, contactTop;
uniform vec4 shinStart[14], shinEnd[14];

vec2 contactAxis(float index) {
  float angle=index*.7853981634;
  return vec2(sin(angle),cos(angle));
}
vec2 contactTile(float index) {
  return vec2(mod(index,4.),floor(index*.25));
}
float surfaceAt(sampler2D atlas,vec3 p,vec2 n,float i) {
  vec2 xy=vec2(dot(p.xz,vec2(n.y,-n.x)),p.y);
  vec2 uv=xy/(2.*contactRange)+.5;
  if(any(lessThan(uv,vec2(.002))) || any(greaterThan(uv,vec2(.998)))) return -2.*contactRange;
  vec4 hit=texture2D(atlas,(contactTile(i)+uv)/vec2(4.,2.));
  if(hit.a<.02)return -2.*contactRange;
  return ((hit.r*65280.+hit.g*255.)/(65534.*hit.a)*2.-1.)*contactRange;
}
float contactDepth(sampler2D atlas,vec3 p,vec2 grain,float i,float gap) {
  vec2 n=contactAxis(i);
  return max(0.,(surfaceAt(atlas,p,n,i)+gap-dot(p.xz,n))/max(.65,dot(grain,n)));
}
vec3 clearSurface(sampler2D atlas,vec3 p,vec2 grain,float gap,float rangeLimit) {
  float bearing=mod(atan(grain.x,grain.y)*1.273239545+8.,8.);
  float i=floor(bearing),f=fract(bearing);
  float a=contactDepth(atlas,p,grain,i,gap),b=contactDepth(atlas,p,grain,mod(i+1.,8.),gap);
  float travel=mix(a,b,smoothstep(.04,.96,f));
  if(rangeLimit<=0.)travel=min(max(a,b),travel+.20);
  // A cloth panel on the far side of an open slit is not a local support.
  if(rangeLimit>0.)travel*=1.-smoothstep(rangeLimit,1.65*rangeLimit,travel);
  p.xz+=grain*travel;
  return p;
}
vec3 clearArm(vec3 p,float base,vec2 grain,float gap) {
  vec4 d=vec4(surfaceAt(contactArms,p,vec2(0,1),base)-p.z,
              surfaceAt(contactArms,p,vec2(1,0),base+1.)-p.x,
              surfaceAt(contactArms,p,vec2(0,-1),base+2.)+p.z,
              surfaceAt(contactArms,p,vec2(-1,0),base+3.)+p.x)+.075;
  if(min(min(d.x,d.y),min(d.z,d.w))<=0.)return p;
  vec3 best=p;float cost=1e5;
  for(int j=0;j<4;j++){
    vec2 n=contactAxis(float(j)*2.);
    vec3 q=p;q.xz+=n*(d[j]+.04);
    float score=d[j]+3.*contactDepth(contactBody,q,grain,mod(floor(atan(grain.x,grain.y)*1.273239545+8.5),8.),gap);
    if(score<cost){cost=score;best=q;}
  }
  return best;
}
bool withinSkin(vec3 p,float gap) {
  for(int i=0;i<8;i++){
    vec2 n=contactAxis(float(i));
    if(dot(p.xz,n)>surfaceAt(contactBody,p,n,float(i))+gap)return false;
  }
  return true;
}
// When a knee folds back onto the garment, a cloth triangle can span the
// ankle silhouette between samples. Dilate the local profile by one texel and
// move parallel to the sampled ray so its screen coordinates stay fixed.
vec3 clearFold(vec3 p,vec2 grain,float gap) {
  float view=mod(floor(atan(grain.x,grain.y)*1.273239545+8.5),8.);
  vec2 n=contactAxis(view);
  float pad=3.*contactRange/${tile.toFixed(1)};
  vec3 side=vec3(n.y,0.,-n.x)*pad;
  vec3 up=vec3(0.,pad,0.);
  float d=surfaceAt(contactBody,p,n,view);
  d=max(d,max(surfaceAt(contactBody,p+side,n,view),surfaceAt(contactBody,p-side,n,view)));
  d=max(d,max(surfaceAt(contactBody,p+up,n,view),surfaceAt(contactBody,p-up,n,view)));
  p.xz+=n*contactFold*max(0.,d+gap+.21-dot(p.xz,n));
  return p;
}
vec3 layHem(vec3 p,vec2 grain,float layer) {
  float floorHeight=.025+layer*.012;
  float slack=max(0.,floorHeight-p.y);
  if(slack>0.){
    // Transfer excess length to the train, retaining the left and right gores.
    vec2 fall=normalize(grain*.7+vec2(position.x-contactOrigin.x,0.)*.23+vec2(.0001,0.));
    p.xz+=fall*slack*.83;
    float ripple=.5+.5*cos(2.2*slack+position.x*1.7+position.z);
    p.y=floorHeight+.12*ripple*smoothstep(0.,.9,slack);
  }
  return p;
}
vec3 liftOverFoot(vec3 p,float gap) {
  vec3 origin=(contactModel*vec4(contactOrigin,1.)).xyz;
  vec2 uv=(p.xz-origin.xz)/(2.*contactRange)+.5;
  if(any(lessThan(uv,vec2(0.)))||any(greaterThan(uv,vec2(1.))))return p;
  vec4 hit=texture2D(contactTop,uv);
  if(hit.a<.02)return p;
  float y=((hit.r*65280.+hit.g*255.)/(65534.*hit.a)*2.-1.)*contactRange+origin.y;
  float lift=max(0.,y+gap-p.y);
  float grounded=1.-smoothstep(1.75,3.25,y);
  p.y+=contactFold*grounded*lift;
  return p;
}
vec3 clearShins(vec3 p,float gap){
  for(int i=0;i<8;i++){
    vec4 a=shinStart[i],b=shinEnd[i];
    vec3 off=p-a.xyz;
    off-=b.xyz*clamp(dot(off,b.xyz)*b.w,0.,1.);
    float d=length(off),r=a.w+mix(.06,.24,contactFold)+gap;
    if(a.w>0. && d<r && d>.001)p+=off*((r-d)/d);
  }
  return p;
}
// The petticoat opens at the front. When the feet cross, the low train
// falls to the sides and rear instead of being trapped underneath the feet.
vec3 openSeatedTrain(vec3 p,vec2 grain){
  vec2 side=normalize((contactModel*vec4(1.,0.,0.,0.)).xz+vec2(.00001,0.));
  vec2 n=normalize(grain.x*side+grain.y*vec2(-side.y,side.x));
  float furthest=dot(p.xz,n);
  for(int i=0;i<8;i++){
    vec4 a=shinStart[i],b=shinEnd[i];
    if(a.w<=0.)continue;
    float t=abs(b.y)>.001?clamp((p.y-a.y)/b.y,0.,1.):.5;
    vec3 c=a.xyz+b.xyz*t;
    float r=a.w+.34;
    vec3 heights=abs(vec3(a.y,c.y,a.y+b.y)-p.y);
    vec3 extent=vec3(dot(a.xz,n),dot(c.xz,n),dot(a.xz+b.xz,n))+r
                -1.75*max(vec3(0.),heights-r);
    furthest=max(furthest,max(extent.x,max(extent.y,extent.z)));
  }
  float pooled=contactFold*(1.-smoothstep(1.85,3.85,p.y));
  p.xz+=n*(furthest-dot(p.xz,n))*pooled;
  return p;
}
// Across a side vent the lining spans both legs. A row of cloth needs a
// continuous support plane here, even in the empty space between two calves.
vec3 clearClothCapsules(vec3 p,vec2 grain,float gap){
  vec2 n=normalize((contactModel*vec4(grain.x,0.,grain.y,0.)).xz+vec2(.00001,0.));
  vec2 lateral=vec2(n.y,-n.x);
  float start=dot(p.xz,n),support=start;
  for(int i=0;i<14;i++){
    vec4 a=shinStart[i];vec3 d=shinEnd[i].xyz;
    if(a.w<=0.)continue;
    vec2 offset=vec2(dot(p.xz-a.xz,lateral),p.y-a.y);
    vec2 axis=vec2(dot(d.xz,lateral),d.y);
    float t=clamp(dot(offset,axis)/(dot(axis,axis)+.001),0.,1.);
    vec3 mid=a.xyz+t*d, end=a.xyz+d;
    float r=a.w+gap+.24;
    vec3 dist=vec3(length(offset),length(offset-t*axis),length(offset-axis));
    // A tangent extension of the circular cross section keeps its slope finite
    // at the silhouette. A distant calf must not lift the opposite side panel.
    vec3 arc=min(dist/r,vec3(.75));
    vec3 reach=vec3(dot(a.xz,n),dot(mid.xz,n),dot(end.xz,n))
               +r*sqrt(1.-arc*arc)-1.134*max(vec3(0.),dist-.75*r);
    support=max(support,max(reach.x,max(reach.y,reach.z)));
  }
  p.xz+=n*(support-start);
  return p;
}
vec3 drapeLining(vec3 p,vec2 grain,float gap){
  // Preserve the order of the long warp lines around the body. Independent
  // tangential pulls from two skirt chains can turn a whole row back on itself.
  vec3 cut=(contactModel*vec4(position+contactFacingDelta,1.)).xyz;
  vec2 n=normalize((contactModel*vec4(grain.x,0.,grain.y,0.)).xz+vec2(.00001,0.));
  cut.xz+=n*clamp(dot(p.xz-cut.xz,n),-.45,.65);
  return clearClothCapsules(cut,grain,gap);
}
`;

function displacement(passes: number, atlasPass=false, continuousLining=false, sewn=false) {
  return `
  if(garmentContact.z>.5){
    vec3 facingOffset=vec3(0.);
    if(abs(garmentContact.z-1.25)>.01 && dot(contactFacingDelta,contactFacingDelta)>0.){
      ${atlasPass?'mat4 facingSkin=contactUnbind*skin*contactBind;':
        'mat4 facingSkin=bindMatrixInverse*(skinWeight.x*boneMatX+skinWeight.y*boneMatY+skinWeight.z*boneMatZ+skinWeight.w*boneMatW)*bindMatrix;'}
      facingOffset=(facingSkin*vec4(contactFacingDelta,0.)).xyz;
    }
    vec2 grain=normalize(garmentContact.xy);
    vec3 draped=layHem(transformed+facingOffset,grain,garmentContact.z);
    vec3 p=(contactLocal*vec4(draped,1.)).xyz-contactOrigin;
    vec3 sewn=p;
    float fittedLining=smoothstep(-7.,-1.,position.y-contactOrigin.y);
    float skinGap=garmentContact.w*(garmentContact.z<1.5?mix(1.45,.52,fittedLining*(1.-contactFold)):1.);
    p=clearSurface(contactBody,p,grain,skinGap,0.);
    ${passes >= 2 ? 'if(garmentContact.z>1.5)p=clearSurface(contactInner,p,grain,garmentContact.w*.65,.32);' : ''}
    ${passes >= 3 ? 'if(garmentContact.z>2.5)p=clearSurface(contactOuter,p,grain,garmentContact.w*.7,.32);' : ''}
    p=clearArm(p,0.,grain,garmentContact.w);
    p=clearArm(p,4.,grain,garmentContact.w);
    p=clearSurface(contactBody,p,grain,skinGap,0.);
    // The skirt is stitched underneath the crossed sash. The top seam follows
    // its original skinning unless a raised leg actually reaches this high.
    float anchored=smoothstep(-.65,.15,position.y-contactOrigin.y);
    float release=smoothstep(.42,.88,length(p.xz-sewn.xz));
    p=mix(p,sewn,.89*anchored*(1.-release)*(1.-contactFold));
    if(anchored>.001 && withinSkin(p,.09))p=clearSurface(contactBody,p,grain,.068,0.);
    float loose=1.-smoothstep(0.,.72,position.y-contactOrigin.y);
    ${passes>=2?'if(loose>0. && garmentContact.z>1.5)p=mix(p,clearSurface(contactInner,p,grain,.048,.24),loose);':''}
    ${passes>=3?'if(loose>0. && garmentContact.z>2.5)p=mix(p,clearSurface(contactOuter,p,grain,.075,.24),loose);':''}
    if(contactFold>.001)p=clearFold(p,grain,garmentContact.w);
    transformed=layHem((contactModel*vec4(p+contactOrigin,1.)).xyz,grain,garmentContact.z);
    transformed=layHem(clearShins(transformed,skinGap),grain,garmentContact.z);
    if(contactFold>.001){
      if(garmentContact.z>1.1 && garmentContact.z<1.3)transformed=openSeatedTrain(transformed,grain);
      else transformed=liftOverFoot(transformed,garmentContact.w);
    }
    ${continuousLining ? `if(abs(garmentContact.z-1.25)<.01){
      float free=smoothstep(1.25,2.75,contactOrigin.y-position.y)*(1.-contactFold);
      transformed=layHem(mix(transformed,drapeLining(draped,grain,skinGap),free),grain,garmentContact.z);
    }` : ''}
    ${sewn ? `if(garmentContact.z>2. && garmentContact.z<2.09){
      float edge=clamp((garmentContact.z-2.)/.08,0.,1.)*(1.-contactFold);
      vec3 freeEdge=clearClothCapsules(draped,grain,skinGap+.09);
      transformed=layHem(mix(transformed,freeEdge,edge),grain,2.);
    }` : ''}
    transformed-=facingOffset;
  }`;
}

interface GarmentContactController {
  update(renderer: THREE.WebGLRenderer): void | (() => void);
  dispose(): void;
}

export function attachGarmentContact(mesh: THREE.SkinnedMesh, slots: THREE.Material[][],
    profile: GarmentContactProfile): GarmentContactController | undefined {
  const {geometry,skeleton}=mesh;
  const index=geometry.index, hip=skeleton.bones.findIndex(b=>b.name===profile.hip);
  const ankle=skeleton.bones.findIndex(b=>b.name===profile.ankle);
  if(!index || hip<0 || ankle<0 || !Array.isArray(profile.groups) || !Array.isArray(profile.skin))return;
  if(profile.separateSkirt)return attachSeparateSkirt(mesh,slots,hip,profile.separateSkirt);
  const byName=new Map<string,Group>();
  for(const group of profile.groups) {
    if(![1,2,3].includes(group.layer) || !Number.isFinite(group.gap) || group.gap<=0) return;
    for(const name of group.materials)byName.set(name,group);
  }
  const bindCenter=(i:number)=>new THREE.Vector3().setFromMatrixPosition(skeleton.boneInverses[i].clone().invert());
  const pivot=bindCenter(hip), span=Math.abs(pivot.y-bindCenter(ankle).y);
  if(span<.01)return;
  const pos=geometry.getAttribute('position'), boneIds=geometry.getAttribute('skinIndex');
  const weights=geometry.getAttribute('skinWeight'), touched=new Set<number>([hip]);
  const labels=new Float32Array(pos.count*4),indices:number[][]=[[],[],[],[],[]];
  const continuousLining=profile.groups.some(group=>group.continuousLining);
  function inBranch(bone:THREE.Bone,pattern:RegExp){
    for(let parent:THREE.Object3D|null=bone;parent;parent=parent.parent){
      if(pattern.test(parent.name))return true;
    }
    return false;
  }
  const footBones=skeleton.bones.map(bone=>inBranch(bone,/足首|足先|つま先|足.*指|toe|foot/i));
  const arm=skeleton.bones.map((bone,i)=>!footBones[i] && inBranch(bone,/腕|ひじ|手首|手捩|指|forearm|hand|finger/i));
  const armVertices=new Uint8Array(pos.count);
  const footTriangles:number[]=[];
  const footVertices=new Uint8Array(pos.count);
  for(const group of geometry.groups) {
    const name=slots[0][group.materialIndex??0]?.name;
    const garment=byName.get(name),skin=profile.skin.includes(name);
    if(!garment && !skin)continue;
    for(let j=group.start;j<group.start+group.count;j+=3) {
      const a=index.getX(j),b=index.getX(j+1),c=index.getX(j+2);
      for(const vi of [a,b,c]){
        for(let n=0;n<4;n++){
          const bone=boneIds.getComponent(vi,n), w=weights.getComponent(vi,n);
          if(w>.00001)touched.add(bone);
          if(skin && arm[bone] && w>.1)armVertices[vi]=1;
          if(skin && footBones[bone] && w>.05)footVertices[vi]=1;
        }
        if(!garment)continue;
        let x=0,z=garment.direction==='back'?-1:1;
        if(garment.direction==='ring' || garment.direction==='petticoat'){
          const u=geometry.getAttribute('uv').getX(vi);
          const angle=garment.direction==='ring' ? (u-.5)*2*Math.PI :
            THREE.MathUtils.lerp(.45,1.72,THREE.MathUtils.smoothstep(pivot.y-pos.getY(vi),.8,4.3))*(1-2*u)+2*Math.PI*u;
          x=Math.sin(angle);z=Math.cos(angle);
        }else if(garment.direction==='around'){
          x=pos.getX(vi)-pivot.x;
          z=pos.getZ(vi)-pivot.z;
          const len=Math.hypot(x,z);
          if(len>.0001){x/=len;z/=len;}else{z=1;}
        }
        const lining=garment.direction==='petticoat' ? (garment.continuousLining ? .25 : .125) : 0;
        labels.set([x,z,garment.layer+lining,garment.gap],vi*4);
      }
      if(skin) {
        if(footVertices[a]||footVertices[b]||footVertices[c])footTriangles.push(a,b,c);
        if(armVertices[a]||armVertices[b]||armVertices[c])
          indices[pos.getX(a)<0?3:4].push(a,b,c);
        else if(Math.min(pos.getY(a),pos.getY(b),pos.getY(c))<pivot.y+span*.17)indices[0].push(a,b,c);
      } else if(garment && garment.layer<3 && garment.support!==false)indices[garment.layer].push(a,b,c);
    }
  }
  if(!indices[0].length || !indices[1].length || !indices[2].length)return;
  // These panels are sewn as pairs with corresponding PMX grid vertices.
  // Resolve the outer face once and preserve the signed, skinned thickness.
  const facingDelta=new Float32Array(pos.count*3);
  const sewnFinishes=new Set<string>();
  const groupsByName=new Map(geometry.groups.map(g=>[slots[0][g.materialIndex??0]?.name,g]));
  function orderedVertices(group:{start:number;count:number}){
    return Array.from(new Set(index!.array.slice(group.start,group.start+group.count))).sort((a,b)=>a-b);
  }
  // Reconstruct the cut circumference from the exported UV rows. The PMX
  // bind positions have been individually unposed for several different bones.
  // Using those positions as a rigid pattern folds neighbouring rows across
  // each other, even though each original seam is continuous.
  const uv=geometry.getAttribute('uv');
  for(const [name,group] of groupsByName){
    if(!byName.get(name)?.continuousLining)continue;
    const rows=new Map<number,number[]>();
    for(const i of orderedVertices(group)){
      const t=Math.round(uv.getY(i)*100000)/100000;
      if(!rows.has(t))rows.set(t,[]);
      rows.get(t)!.push(i);
    }
    const point=new THREE.Vector3(),bounds=new THREE.Box3();
    const rings=Array.from(rows,([t,vertices])=>{
      bounds.makeEmpty();
      let y=0;
      for(const i of vertices){
        point.fromBufferAttribute(pos,i);
        bounds.expandByPoint(point);y+=point.y;
      }
      const angle=.45+.97*THREE.MathUtils.smoothstep(t,.15,.41);
      const depth=(bounds.max.z-bounds.min.z)/(1+Math.cos(angle));
      return {vertices,t,angle,cut:[(bounds.min.x+bounds.max.x)/2,y/vertices.length,
        bounds.min.z+depth,(bounds.max.x-bounds.min.x)/2,depth]};
    }).sort((a,b)=>a.t-b.t);
    rings.forEach(({vertices,t,angle},r)=>{
      const cut=[0,0,0,0,0];
      for(let d=-2;d<=2;d++){
        const sample=rings[Math.max(0,Math.min(rings.length-1,r+d))].cut;
        for(let k=0;k<cut.length;k++)cut[k]+=sample[k]*(3-Math.abs(d))/9;
      }
      for(const i of vertices){
        const a=angle+(2*Math.PI-2*angle)*uv.getX(i);
        const fold=.065*Math.cos(9*a+.48*t)+.028*Math.cos(15*a-.68*t);
        const x=(cut[3]+fold)*Math.sin(a),z=(cut[4]+fold)*Math.cos(a);
        const length=Math.max(.001,Math.hypot(x,z));
        labels[i*4]=x/length;labels[i*4+1]=z/length;
        facingDelta.set([cut[0]+x-pos.getX(i),cut[1]-pos.getY(i),cut[2]+z-pos.getZ(i)],3*i);
      }
    });
  }
  for(const [name,group] of groupsByName){
    if(!name?.endsWith('·酒红织里') || !byName.has(name))continue;
    const face=groupsByName.get(name.replace(/·酒红织里$/,'·面料'));
    if(!face)continue;
    const inside=orderedVertices(group),outside=orderedVertices(face);
    if(inside.length!==outside.length)continue;
    if(continuousLining && slots[0][group.materialIndex??0]?.side===THREE.FrontSide){
      sewnFinishes.add(name);
      sewnFinishes.add(name.replace(/·酒红织里$/,'·面料'));
      // The first triangle contains the diagonal of the first woven quad.
      // It spans one full row plus one vertex in the exported PMX sewing grid.
      const first=Array.from(index.array.slice(face.start,face.start+3),v=>outside.indexOf(v));
      const columns=Math.max(...first)-Math.min(...first)-1;
      if(columns>1 && outside.length%columns===0){
        const rowCount=outside.length/columns;
        for(let j=0;j<outside.length;j++){
          const u=(j%columns)/(columns-1),v=Math.floor(j/columns)/(rowCount-1);
          const edge=1.-THREE.MathUtils.smoothstep(Math.min(u,1.-u),.055,.24);
          labels[4*outside[j]+2]+= .08*edge*THREE.MathUtils.smoothstep(v,.14,.32);
        }
      }
    }
    for(let j=0;j<inside.length;j++){
      const i=inside[j],o=outside[j];
      for(let k=0;k<3;k++)facingDelta[3*i+k]=pos.getComponent(o,k)-pos.getComponent(i,k);
      labels.copyWithin(4*i,4*o,4*o+4);
    }
  }
  geometry.setAttribute('contactFacingDelta',new THREE.BufferAttribute(facingDelta,3));
  geometry.setAttribute('garmentContact',new THREE.BufferAttribute(labels,4));
  const targets=Array.from({length:4},()=>new THREE.WebGLRenderTarget(width,height,{
    minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,depthBuffer:true,stencilBuffer:false,
  }));
  // Extend the leg profile across its silhouette with a bounded slope. Without
  // this support, adjacent vertices can resolve to opposite sides of a shin.
  const fairTargets=Array.from({length:2},()=>new THREE.WebGLRenderTarget(width,height,{depthBuffer:false}));
  const footTargets=Array.from({length:2},()=>new THREE.WebGLRenderTarget(tile,tile,{depthBuffer:false}));
  const fairGeometry=new THREE.PlaneGeometry(2,2);
  const fairMaterial=new THREE.ShaderMaterial({
    uniforms:{surface:{value:targets[0].texture},stepUV:{value:new THREE.Vector2()},tiles:{value:new THREE.Vector2()},
      folded:{value:0},span:{value:span*1.52}},
    depthTest:false,depthWrite:false,blending:THREE.NoBlending,toneMapped:false,
    vertexShader:`varying vec2 texCoord;
    void main(){texCoord=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`varying vec2 texCoord;uniform sampler2D surface;uniform vec2 stepUV,tiles;uniform float folded,span;
    float sampleHeight(vec2 uv){
      if(any(notEqual(floor(uv*tiles),floor(texCoord*tiles))))return -1.;
      vec4 h=texture2D(surface,uv);
      return h.a>.02?(h.r*65280.+h.g*255.)/(65534.*h.a):-1.;
    }
    void main(){
      float direct=sampleHeight(texCoord),top=direct;
      const float radii[6]=float[6](1.,2.,4.,7.,11.,16.);
      for(int i=0;i<6;i++){
        float r=radii[i];vec2 step=r*stepUV;
        top=max(top,max(sampleHeight(texCoord-step),sampleHeight(texCoord+step))-1.45*r/${tile.toFixed(1)});
      }
      if(tiles.y>1.){
        float y=(fract(texCoord.y*tiles.y)*2.-1.)*span;
        float seam=smoothstep(-.9,-.24,y)*(1.-folded);
        top=mix(top,direct,seam);
      }
      if(top<0.){gl_FragColor=vec4(0.);return;}
      float q=floor(clamp(top,0.,1.)*65534.+.5);
      gl_FragColor=vec4(floor(q/256.),mod(q,256.),0.,255.)/255.;
    }`,
  });
  const fairScene=new THREE.Scene(),quad=new THREE.Mesh(fairGeometry,fairMaterial);
  quad.frustumCulled=false;fairScene.add(quad);
  // MMDLoader expresses each PMX contact capsule in its attached bone frame.
  const capsules:{bone:THREE.Bone;a:THREE.Vector3;b:THREE.Vector3;radius:number}[]=[];
  let shinIndex=0,thighIndex=8;
  for(const body of geometry.userData.MMD?.rigidBodies??[]){
    if(body.type!==0 || body.shapeType!==2 || body.groupIndex!==12)continue;
    const bone=skeleton.bones[body.boneIndex];
    if(!bone)continue;
    let index:number;
    if(/[胫脚]·裙布接触/.test(body.name) && shinIndex<8)index=shinIndex++;
    else if(continuousLining && /腿·裙布接触/.test(body.name) && thighIndex<14)index=thighIndex++;
    else continue;
    const center=new THREE.Vector3().fromArray(body.position);
    const half=new THREE.Vector3(0,body.height*.5,0).applyEuler(new THREE.Euler(...body.rotation as [number,number,number]));
    capsules[index]={bone,a:center.clone().sub(half),b:center.add(half),radius:body.width};
    touched.add(body.boneIndex);
  }
  const starts=Array.from({length:14},()=>new THREE.Vector4(0,0,0,0));
  const ends=starts.map(()=>new THREE.Vector4(0,0,0,0));
  const capsuleMatrix=new THREE.Matrix4(),a=new THREE.Vector3(),delta=new THREE.Vector3();
  targets.push(new THREE.WebGLRenderTarget(tile,tile,{minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter}));
  const uniforms={
    contactLocal:{value:new THREE.Matrix4()},contactModel:{value:new THREE.Matrix4()},
    contactOrigin:{value:pivot},contactRange:{value:span*1.52},contactFold:{value:0},
    contactBody:{value:fairTargets[1].texture},contactInner:{value:targets[1].texture},contactOuter:{value:targets[2].texture},
    contactArms:{value:targets[3].texture},contactTop:{value:footTargets[1].texture},contactBones:{value:skeleton.boneTexture},contactBind:{value:mesh.bindMatrix},contactUnbind:{value:mesh.bindMatrixInverse},
    shinStart:{value:starts},shinEnd:{value:ends},
  };
  const camera=new THREE.Camera();
  const rigs=[...indices,footTriangles].map((tri,pass)=>{
    const g=new THREE.InstancedBufferGeometry();
    for(const key of ['position','skinWeight','skinIndex','garmentContact','contactFacingDelta'])g.setAttribute(key,geometry.getAttribute(key));
    const directions=[];
    const armPass=pass===3||pass===4,topPass=pass===5;
    const count=topPass?1:armPass?4:views;
    for(let i=0;i<count;i++){
      const a=i*(armPass?Math.PI/2:Math.PI/4);
      directions.push(Math.sin(a),Math.cos(a),i%4,armPass?pass-3:Math.floor(i/4));
    }
    g.setAttribute('atlasView',new THREE.InstancedBufferAttribute(new Float32Array(directions),4));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(tri),1));
    g.instanceCount=count;
    const material=new THREE.ShaderMaterial({
      uniforms,side:THREE.DoubleSide,depthTest:true,depthWrite:true,blending:THREE.NoBlending,toneMapped:false,
      vertexShader:`#include <common>
      ${declarations}
      attribute vec4 skinIndex,skinWeight;
      uniform highp sampler2D contactBones;
      uniform mat4 contactBind,contactUnbind;
      mat4 posedBone(float idx){
        int n=int(idx)*4,width=textureSize(contactBones,0).x;
        ivec2 uv=ivec2(n%width,n/width);
        return mat4(texelFetch(contactBones,uv,0),texelFetch(contactBones,uv+ivec2(1,0),0),
                    texelFetch(contactBones,uv+ivec2(2,0),0),texelFetch(contactBones,uv+ivec2(3,0),0));
      }
      attribute vec4 atlasView; varying vec2 tileUV; varying float storedDepth;
      void main(){
        mat4 skin=skinWeight.x*posedBone(skinIndex.x)+skinWeight.y*posedBone(skinIndex.y)
                 +skinWeight.z*posedBone(skinIndex.z)+skinWeight.w*posedBone(skinIndex.w);
        vec3 transformed=(contactUnbind*skin*contactBind*vec4(position,1.)).xyz;
        ${pass===1||pass===2 ? displacement(pass,true,continuousLining && pass===1,sewnFinishes.size>0 && pass===2) : ''}
        vec3 local=(contactLocal*vec4(transformed,1.)).xyz-contactOrigin;
        vec2 n=atlasView.xy;
        tileUV=.5+.5*vec2(dot(local.xz,vec2(n.y,-n.x)),local.y)/contactRange;
        storedDepth=.5+.5*dot(local.xz,n)/contactRange;
        gl_Position=vec4((atlasView.zw+tileUV)/vec2(4.,2.)*2.-1.,1.-2.*storedDepth,1.);
        ${topPass?`vec3 delta=transformed-(contactModel*vec4(contactOrigin,1.)).xyz;
        tileUV=.5+.5*delta.xz/contactRange;storedDepth=.5+.5*delta.y/contactRange;
        gl_Position=vec4(tileUV*2.-1.,1.-2.*storedDepth,1.);`:''}
      }`,
      fragmentShader:`varying vec2 tileUV; varying float storedDepth;
      void main(){
        if(any(lessThan(tileUV,vec2(0.)))||any(greaterThan(tileUV,vec2(1.))))discard;
        float q=floor(clamp(storedDepth,0.,1.)*65534.+.5);
        gl_FragColor=vec4(floor(q/256.),mod(q,256.),0.,255.)/255.;
      }`,
    });
    const proxy=new THREE.Mesh(g,material);
    proxy.frustumCulled=false;proxy.matrixAutoUpdate=false;
    const scene=new THREE.Scene();scene.add(proxy);
    return {scene,proxy,g,material};
  });
  const restores:(()=>void)[]=[];
  function patch(mat:THREE.Material) {
    const compile=mat.onBeforeCompile,cache=mat.customProgramCacheKey,key=cache.call(mat);
    const liningMaterial=byName.get(mat.name)?.continuousLining===true;
    const sewn=sewnFinishes.has(mat.name);
    const facing=sewn && mat.name.endsWith('·酒红织里');
    const resolveLining=liningMaterial || (continuousLining && !byName.has(mat.name));
    mat.onBeforeCompile=function(shader,renderer){
      compile.call(this,shader,renderer);
      Object.assign(shader.uniforms,uniforms);
      shader.vertexShader=shader.vertexShader
        .replace('#include <skinning_pars_vertex>','#include <skinning_pars_vertex>\n'+declarations)
        .replace('#include <skinning_vertex>','#include <skinning_vertex>\n'+displacement(3,false,resolveLining,
          sewn || (sewnFinishes.size>0 && !byName.has(mat.name))));
      if(liningMaterial || sewn){
        // The lining has a continuous satin grain across each side vent. Both
        // sides share its broad reflection at grazing angles. Derive its axis
        // from the cut so a collision triangle cannot invert that reflection.
        const varying='varying vec3 liningWarpNormal; varying float liningSeam;\n';
        shader.vertexShader=varying+shader.vertexShader.replace('#include <skinning_vertex>',`
          #include <skinning_vertex>
          float warpAngle=atan(garmentContact.x,garmentContact.y);
          float drop=clamp((contactOrigin.y-position.y)/contactRange,0.,1.);
          float crease=.17*sin(9.*warpAngle+.48*drop)+.08*sin(15.*warpAngle-.68*drop);
          vec3 warp=vec3(.78*sin(warpAngle+crease),.11,1.13*cos(warpAngle+crease));
          liningSeam=clamp((garmentContact.z-2.)/.08,0.,1.);
          liningWarpNormal=normalMatrix*mat3(contactModel)*warp;`);
        const normalChunk=THREE.ShaderChunk.normal_fragment_begin
          .replace('float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;','float faceDirection = 1.;')
          .replace('normalize( vNormal )','normalize( liningWarpNormal )');
        shader.fragmentShader=varying+shader.fragmentShader;
        if(liningMaterial || facing)shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_begin>',normalChunk);
        if(sewn){
          // Wine silk scatters light through the turned edge. At grazing
          // incidence the face and the lining converge to the dyed yarn colour.
          shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
            vec3 weave=normalize(liningWarpNormal);
            vec3 sight=isOrthographic ? vec3(0.,0.,1.) : normalize(vViewPosition);
            float edge=max(liningSeam,1.-smoothstep(.06,.36,abs(dot(weave,sight))));
            float softLight=.48;
            #if NUM_DIR_LIGHTS > 0
              softLight+=.24*abs(dot(weave,directionalLights[0].direction));
            #endif
            vec3 dyedEdge=vec3(.093,.011,.026)*softLight;
            outgoingLight=mix(outgoingLight,dyedEdge,${facing?'max(.84,edge)':'edge*.86'});
            #include <opaque_fragment>`);
        }
      }
    };
    mat.customProgramCacheKey=()=>key+'-garment-contact-v2-'+Number(resolveLining)+Number(liningMaterial)+Number(sewn)+Number(facing);
    mat.needsUpdate=true;
    restores.push(()=>{mat.onBeforeCompile=compile;mat.customProgramCacheKey=cache;mat.needsUpdate=true;});
  }
  for(const mat of new Set(slots.flat()))if(byName.has(mat.name))patch(mat);
  const priorDepth=mesh.customDepthMaterial,priorDistance=mesh.customDistanceMaterial;
  const depth=priorDepth??new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
  const distance=priorDistance??new THREE.MeshDistanceMaterial();
  patch(depth);patch(distance);mesh.customDepthMaterial=depth;mesh.customDistanceMaterial=distance;
  const foot=new THREE.Vector3(),boneList=[...touched],previous=new Float64Array(boneList.length*16).fill(NaN);
  const clear=new THREE.Color(),viewport=new THREE.Vector4(),scissor=new THREE.Vector4();
  return {
    update(renderer:THREE.WebGLRenderer){
      mesh.updateWorldMatrix(true,true);
      const matrix=uniforms.contactModel.value;
      mesh.bindMatrixInverse.copy(mesh.matrixWorld).invert();
      matrix.copy(mesh.bindMatrixInverse).multiply(skeleton.bones[hip].matrixWorld)
        .multiply(skeleton.boneInverses[hip]).multiply(mesh.bindMatrix);
      uniforms.contactLocal.value.copy(matrix).invert();
      foot.setFromMatrixPosition(skeleton.bones[ankle].matrixWorld).applyMatrix4(mesh.bindMatrixInverse)
        .applyMatrix4(uniforms.contactLocal.value);
      uniforms.contactFold.value=1.-THREE.MathUtils.smoothstep((pivot.y-foot.y)/span,.40,.72);
      let changed=false;
      for(let j=0;j<boneList.length;j++){
        const values=skeleton.bones[boneList[j]].matrixWorld.elements;
        for(let n=0;n<16;n++)if(previous[16*j+n]!==values[n]){
          changed=true;previous[16*j+n]=values[n];
        }
      }
      if(!changed)return;
      capsules.forEach((shape,i)=>{
        capsuleMatrix.multiplyMatrices(mesh.bindMatrixInverse,shape.bone.matrixWorld);
        a.copy(shape.a).applyMatrix4(capsuleMatrix);
        delta.copy(shape.b).applyMatrix4(capsuleMatrix).sub(a);
        starts[i].set(a.x,a.y,a.z,shape.radius*capsuleMatrix.getMaxScaleOnAxis());
        ends[i].set(delta.x,delta.y,delta.z,1/Math.max(.00001,delta.lengthSq()));
      });
      if(!skeleton.boneTexture)skeleton.computeBoneTexture();
      skeleton.update();
      uniforms.contactBones.value=skeleton.boneTexture;
      const target=renderer.getRenderTarget(), face=renderer.getActiveCubeFace(),mip=renderer.getActiveMipmapLevel();
      const alpha=renderer.getClearAlpha(),auto=renderer.autoClear,test=renderer.getScissorTest(),xr=renderer.xr.enabled;
      renderer.getClearColor(clear);renderer.getViewport(viewport);renderer.getScissor(scissor);
      try{
        renderer.xr.enabled=false;renderer.autoClear=false;renderer.setClearColor(0,0);
        for(const i of [0,3,4,5,1,2]){
          if(i===5 && uniforms.contactFold.value<=.001)continue;
          const rig=rigs[i];
          rig.proxy.matrix.copy(mesh.matrixWorld);rig.proxy.matrixWorldNeedsUpdate=true;
          renderer.setRenderTarget(targets[i===5?4:Math.min(i,3)]);renderer.setScissorTest(false);
          if(i!==4)renderer.clear(true,true,false);
          renderer.render(rig.scene,camera);
          if(i===0 || i===5){
            const padded=i===5?footTargets:fairTargets,raw=i===5?targets[4]:targets[0];
            fairMaterial.uniforms.tiles.value.set(raw.width/tile,raw.height/tile);
            fairMaterial.uniforms.folded.value=uniforms.contactFold.value;
            for(let axis=0;axis<2;axis++){
              fairMaterial.uniforms.surface.value=axis?padded[0].texture:raw.texture;
              fairMaterial.uniforms.stepUV.value.set(axis?0:1/raw.width,axis?1/raw.height:0);
              renderer.setRenderTarget(padded[axis]);renderer.render(fairScene,camera);
            }
          }
        }
      }finally{
        renderer.setRenderTarget(target,face,mip);renderer.setViewport(viewport);renderer.setScissor(scissor);renderer.setScissorTest(test);
        renderer.setClearColor(clear,alpha);renderer.autoClear=auto;renderer.xr.enabled=xr;
      }
    },
    dispose(){
      restores.reverse().forEach(f=>f());geometry.deleteAttribute('garmentContact');geometry.deleteAttribute('contactFacingDelta');
      mesh.customDepthMaterial=priorDepth;mesh.customDistanceMaterial=priorDistance;
      if(!priorDepth)depth.dispose();if(!priorDistance)distance.dispose();
      for(const rig of rigs){
        for(const name of ['position','skinWeight','skinIndex','garmentContact','contactFacingDelta'])rig.g.deleteAttribute(name);
        rig.g.dispose();rig.material.dispose();
      }
      targets.forEach(t=>t.dispose());
      fairMaterial.dispose();fairGeometry.dispose();[...fairTargets,...footTargets].forEach(t=>t.dispose());
    },
  };
}
