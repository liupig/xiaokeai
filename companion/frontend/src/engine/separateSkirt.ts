import * as THREE from 'three';
import {skirtArmContacts} from './skirtArmClearance';

export interface SeparateSkirtProfile {
  panels: string[];
  anchors: string[];
  skin: string[];
  legs: string;
  ranks: Record<string,number>;
  referenceHeight: number;
}

const rows = 96;
const directions = 24;
const bearings = 96;
const tau = 2 * Math.PI;
const axes = Array.from({length: directions}, (_, i) => [Math.sin(tau*i/directions), Math.cos(tau*i/directions)]);
const dots = Float32Array.from({length: bearings*directions}, (_, i) => {
  const angle = tau * Math.floor(i/directions)/bearings;
  const axis = axes[i%directions];
  return Math.sin(angle)*axis[0] + Math.cos(angle)*axis[1];
});

// A cross-section of the posed body is shared as a coordinate system. Each
// textile retains its own radial cut and free edge. No textile is a collider.
export function attachSeparateSkirt(mesh: THREE.SkinnedMesh, slots: THREE.Material[][],
    hip: number, profile: SeparateSkirtProfile) {
  const {geometry, skeleton} = mesh;
  const index = geometry.index!;
  const position = geometry.getAttribute('position');
  const weights=geometry.getAttribute('skinWeight'), bones=geometry.getAttribute('skinIndex');
  const armBone=skeleton.bones.map(b=>{
    for(let a:THREE.Object3D|null=b; a; a=a.parent){
      if(/腕|ひじ|手首|手捩|指/.test(a.name) && !/足|つま先/.test(a.name))return true;
      if(/足首|足先|つま先/.test(a.name))return false;
    }
    return false;
  });
  const pivot = new THREE.Vector3().setFromMatrixPosition(skeleton.boneInverses[hip].clone().invert());
  const waist = profile.referenceHeight, height = waist*1.09;
  const anchors = new Set(profile.anchors??[]);
  const panels = new Set([...profile.panels,...anchors]), skin = new Set(profile.skin);
  const labels = new Float32Array(position.count);
  const touched = new Set<number>([hip]), sampleIds:number[]=[], arms:boolean[]=[];
  const occupied=new Set<string>();
  for(const g of geometry.groups) {
    const name = slots[0][g.materialIndex??0]?.name;
    if(panels.has(name)){
      const layer=anchors.has(name)?20:1+(profile.ranks[name]??0);
      for(let i=g.start;i<g.start+g.count;i++)labels[index.getX(i)]=layer;
    }else if(skin.has(name)){
      const leg=name===profile.legs;
      for(const v of new Set(index.array.slice(g.start,g.start+g.count))){
        const x=position.getX(v), y=position.getY(v), z=position.getZ(v);
        let arm=false;
        for(let j=0;j<4;j++)if(weights.getComponent(v,j)>.08 && armBone[bones.getComponent(v,j)])arm=true;
        if(y>height+1.4 && !arm)continue;
        const key=[Math.round(x/.13),Math.round(y/.13),Math.round(z/.13),Number(arm&&!leg)].join('/');
        if(occupied.has(key))continue;
        occupied.add(key);sampleIds.push(v);arms.push(arm&&!leg);
        for(let j=0;j<4;j++)if(weights.getComponent(v,j)>0)touched.add(bones.getComponent(v,j));
      }
    }
  }
  geometry.setAttribute('skirtLayer',new THREE.BufferAttribute(labels,1));
  const data=new Float32Array(rows*bearings*4);
  const texture=new THREE.DataTexture(data,bearings,rows,THREE.RGBAFormat,THREE.FloatType);
  texture.wrapS=THREE.RepeatWrapping;
  texture.minFilter=texture.magFilter=THREE.LinearFilter;
  texture.generateMipmaps=false;
  const hipMatrix=new THREE.Matrix4(), point=new THREE.Vector3(), origin=pivot.clone();
  const yaw=new THREE.Vector2(1,0);
  const uniforms={skirtField:{value:texture},skirtPivot:{value:new THREE.Vector2(pivot.x,pivot.z)},
    skirtOrigin:{value:origin},skirtYaw:{value:yaw},skirtHeight:{value:height},skirtScaleY:{value:1}};
  const reference=new Float32Array(rows*bearings),referenceX=new Float32Array(rows),referenceZ=new Float32Array(rows);
  const support=new Float32Array(rows*directions), padded=support.slice();
  const armSections=new Float32Array(2*support.length);

  const probes:number[][]=[], voxels=new Set<string>();
  for(let v=0;v<labels.length;v++){
    if(labels[v]===0||labels[v]>=19)continue;
    const x=position.getX(v)-pivot.x, z=position.getZ(v)-pivot.z;
    const radius=Math.hypot(x,z);
    const py=position.getY(v);
    if(py>4. && py<height && radius>.1){
      const voxel=[Math.round(x/.07),Math.round(py/.07),Math.round(z/.07)].join('/');
      if(!voxels.has(voxel)){
        voxels.add(voxel);
        probes.push([py*(rows-1)/height,((Math.atan2(x,z)*bearings/tau)%bearings+bearings)%bearings,radius,x/radius,z/radius]);
      }
    }

  }
  const shoulders=['左腕','右腕'].map(n=>skeleton.getBoneByName(n));
  const hands=['左手首','右手首'].map(n=>skeleton.getBoneByName(n));
  const savedArm=shoulders.map(()=>new THREE.Quaternion());
  const handWorld=new THREE.Vector3(), shoulderWorld=new THREE.Vector3(), shift=new THREE.Vector3();
  const from=new THREE.Vector3(), to=new THREE.Vector3(), scale=new THREE.Vector3();
  const turn=new THREE.Quaternion(), current=new THREE.Quaternion(), parentWorld=new THREE.Quaternion();
  let armCorrection=false;

  function readArms(){
    armSections.fill(-1e3);
    for(let i=0;i<sampleIds.length;i++){
      if(!arms[i])continue;
      point.fromBufferAttribute(position,sampleIds[i]);
      mesh.applyBoneTransform(sampleIds[i],point);
      const h=point.y/uniforms.skirtScaleY.value;
      if(h<-.18||h>height+.45)continue;
      const dx=point.x-origin.x,dz=point.z-origin.z;
      const x=yaw.x*dx+yaw.y*dz, z=-yaw.y*dx+yaw.x*dz;
      const row=THREE.MathUtils.clamp(Math.round(h*(rows-1)/height),0,rows-1);
      const off=(row+(position.getX(sampleIds[i])<pivot.x?rows:0))*directions;
      for(let k=0;k<directions;k++)armSections[off+k]=Math.max(armSections[off+k],x*axes[k][0]+z*axes[k][1]);
    }
  }

  // Apply a temporary shoulder rotation when the animated hand enters a fitted
  // skirt. A rigid rotation preserves arm length, fingers and sleeve attachment.
  // The stage restores the motion pose immediately after drawing the frame.
  function clearHands() {
    const amount=[0,0];
    for(let step=0;step<4;step++){
      const hits=skirtArmContacts(rows,bearings,axes,probes,data,armSections,step===0?-.052:.045);
      let moved=false;
      for(let side=0;side<2;side++){
        const hit=hits[side], shoulder=shoulders[side], hand=hands[side];
        if(!hit.weight || !shoulder?.parent || !hand || amount[side]>=.27)continue;
        shoulder.getWorldPosition(shoulderWorld);hand.getWorldPosition(handWorld);
        from.copy(handWorld).sub(shoulderWorld);const length=from.length();
        shift.set(yaw.x*hit.x-yaw.y*hit.z,0,yaw.y*hit.x+yaw.x*hit.z).transformDirection(mesh.matrixWorld);
        to.copy(from).addScaledVector(shift,mesh.getWorldScale(scale).x*THREE.MathUtils.clamp(hit.depth+.20,.18,1.65)).normalize();
        turn.setFromUnitVectors(from.normalize(),to);
        const angle=2*Math.acos(Math.min(1,Math.abs(turn.w)));
        if(angle<1e-5)continue;
        const limit=Math.min(angle,.27-amount[side]);amount[side]+=limit;
        if(limit<angle)turn.slerp(new THREE.Quaternion(),1-limit/angle);
        shoulder.getWorldQuaternion(current);
        shoulder.quaternion.copy(shoulder.parent.getWorldQuaternion(parentWorld).invert()).multiply(turn).multiply(current);
        shoulder.updateWorldMatrix(false,true);moved=true;
      }
      if(!moved)break;
      armCorrection=true;skeleton.update();readArms();
    }
  }
  function restoreArms(){
    if(!armCorrection)return;
    for(let i=0;i<2;i++){
      const bone=shoulders[i];
      if(bone){bone.quaternion.copy(savedArm[i]);bone.updateWorldMatrix(false,true);}
    }
    skeleton.update();
  }

  function smoothSlopes(pitch:number) {
    for(let k=0;k<directions;k++){
      for(let r=1;r<rows;r++){
        const i=r*directions+k;
        support[i]=Math.max(support[i],support[i-directions]-pitch*.75);
      }
      for(let r=rows-2;r>=0;r--){
        const i=r*directions+k;
        support[i]=Math.max(support[i],support[i+directions]-pitch*.75);
      }
    }
  }

  function measure(bind:boolean){
    support.fill(-1e3);armSections.fill(-1e3);
    const crouched=bind?0:1-THREE.MathUtils.smoothstep(uniforms.skirtScaleY.value,.38,.70);
    for(let i=0;i<sampleIds.length;i++){
      if(arms[i] && bind)continue;
      point.fromBufferAttribute(position,sampleIds[i]);
      if(!bind)mesh.applyBoneTransform(sampleIds[i],point);
      const dx=point.x-origin.x,dz=point.z-origin.z;
      const x=yaw.x*dx+yaw.y*dz, z=-yaw.y*dx+yaw.x*dz;
      const h=point.y/uniforms.skirtScaleY.value;
      if(h<-.18 || h>height+.45 || (arms[i] && Math.hypot(x,z)>7))continue;
      const row=Math.max(0,Math.min(rows-1,Math.round(h*(rows-1)/height)));
      const target=arms[i]?armSections:support;
      const offset=(row+(arms[i] && position.getX(sampleIds[i])<pivot.x?rows:0))*directions;
      for(let k=0;k<directions;k++)target[offset+k]=Math.max(target[offset+k],x*axes[k][0]+z*axes[k][1]);
    }
    const pitch=height/(rows-1)*uniforms.skirtScaleY.value;
    smoothSlopes(pitch);
    if(crouched>0){
      for(let i=0;i<support.length;i++){
        const arm=Math.max(armSections[i],armSections[i+support.length]);
        support[i]+=crouched*Math.max(0,arm-support[i]);
      }
      smoothSlopes(pitch);
    }
    for(let r=0;r<rows;r++)for(let k=0;k<directions;k++){
      const at=(d:number)=>support[Math.max(0,Math.min(rows-1,r+d))*directions+k];
      padded[r*directions+k]=(.04*(at(-6)+at(6))+.08*(at(-4)+at(4))+.12*(at(-2)+at(2))+.16*(at(-1)+at(1))+.20*at(0))+.045;
    }
    for(let r=0;r<rows;r++){
      const offset=r*directions;
      const mx=(padded[offset+directions/4]-padded[offset+directions*3/4])*.5;
      const mz=(padded[offset]-padded[offset+directions/2])*.5;
      if(bind){referenceX[r]=mx;referenceZ[r]=mz;}
      const cx=mx-referenceX[r],cz=mz-referenceZ[r];
      for(let b=0;b<bearings;b++){
        let radius=1e3;
        for(let k=0;k<directions;k++){
          const den=dots[b*directions+k];
          if(den>.001)radius=Math.min(radius,Math.max(.22,padded[offset+k]-axes[k][0]*cx-axes[k][1]*cz)/den);
        }
        const j=r*bearings+b;
        if(bind)reference[j]=radius;
        data[j*4]=radius-reference[j]+.092+.36*(1-Math.min(1,uniforms.skirtScaleY.value));data[j*4+1]=cx;data[j*4+2]=cz;data[j*4+3]=0;
      }
    }
    if(!bind && crouched<.98)clearHands();
    texture.needsUpdate=true;
  }
  measure(true);
  const saved:Array<()=>void>=[];
  const priorDepth=mesh.customDepthMaterial,priorDistance=mesh.customDistanceMaterial;
  const depth=priorDepth??new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
  const distance=priorDistance??new THREE.MeshDistanceMaterial();
  mesh.customDepthMaterial=depth;mesh.customDistanceMaterial=distance;
  const declarations=`
    attribute float skirtLayer;
    uniform sampler2D skirtField;
    uniform vec2 skirtPivot, skirtYaw;
    uniform vec3 skirtOrigin;
    uniform float skirtHeight, skirtScaleY;

    vec2 skirtRotate(vec2 p) {
      return vec2(skirtYaw.x*p.x-skirtYaw.y*p.y,skirtYaw.y*p.x+skirtYaw.x*p.y);
    }
    vec3 skirtSurface(vec3 p) {
      vec2 local=p.xz-skirtPivot;
      float r=max(.001,length(local));
      vec2 axis=local/r;
      float angle=atan(axis.x,axis.y)/6.28318530718;
      // Let the train meet the floor continuously while the ankle and upper gores stay free.
      float floorWeight=1.-smoothstep(.55,4.0,p.y);
      float hemHeight=max(.026,(p.y-.53*floorWeight)*skirtScaleY+.02*floorWeight);
      float row=clamp(hemHeight/(skirtHeight*skirtScaleY),0.,1.);
      vec4 section=texture2D(skirtField,vec2(angle+.5/${bearings}.,(row*${rows-1}.+.5)/${rows}.));
      float allowance=min(9.,skirtLayer-1.)*(.15*(1.-min(1.,skirtScaleY)));
      vec2 cut=skirtOrigin.xz+skirtRotate(section.yz+axis*(r+section.x+allowance));
      return vec3(cut.x,hemHeight,cut.y);
    }`;
  const warp=`
    if(skirtLayer>.5) {
      vec3 drape=skirtSurface(position);
      vec2 radial=skirtRotate(normalize(position.xz-skirtPivot));
      // A free hem retains a little of its own chain motion inside its allowance.
      float ease=.018*(1.-smoothstep(5.,13.,position.y))*clamp(dot(transformed.xz-drape.xz,radial),-1.,1.);
      float amount=skirtLayer<19.?1.:1.-smoothstep(15.30,16.75,position.y);
      drape.xz+=ease*radial;
      transformed=mix(transformed,drape,amount);
    }`;
  const normalWarp=`
    if(skirtLayer>.5) {
      vec2 n=normalize(position.xz-skirtPivot);
      vec3 tangent=vec3(n.y,0.,-n.x);
      vec3 up=vec3(0.,1.,0.);
      vec2 rotated=skirtRotate(n);
      vec3 radial=vec3(rotated.x,0.,rotated.y);
      vec3 dt=(skirtSurface(position+.045*tangent)-skirtSurface(position-.045*tangent))/.09;
      vec3 dy=(skirtSurface(position+.075*up)-skirtSurface(position-.075*up))/.15;
      vec3 basisNormal=normal;
      vec3 surfaceNormal=normalize(dot(basisNormal,tangent)*cross(dy,radial)+basisNormal.y*cross(radial,dt)
                        +dot(basisNormal.xz,n)*cross(dt,dy));
      float amount=skirtLayer<19.?1.:1.-smoothstep(15.30,16.75,position.y);
      objectNormal=normalize(mix(objectNormal,surfaceNormal,amount));
    }`;
  for(const material of new Set([...slots.flat().filter(m=>panels.has(m.name)),depth,distance])){
    const previous=material.onBeforeCompile,oldKey=material.customProgramCacheKey,key=oldKey.call(material);
    material.onBeforeCompile=function(shader,renderer){
      previous.call(this,shader,renderer);
      Object.assign(shader.uniforms,uniforms);
      shader.vertexShader=shader.vertexShader.replace('#include <skinning_pars_vertex>',
        '#include <skinning_pars_vertex>\n'+declarations).replace('#include <skinnormal_vertex>',
        '#include <skinnormal_vertex>\n'+normalWarp).replace('#include <skinning_vertex>','#include <skinning_vertex>\n'+warp);
    };
    material.customProgramCacheKey=()=>key+'-separate-skirt-v2';
    material.needsUpdate=true;
    saved.push(()=>{material.onBeforeCompile=previous;material.customProgramCacheKey=oldKey;material.needsUpdate=true;});
  }
  const watch=[...touched],last=new Float64Array(watch.length*16).fill(NaN);
  return {
    update(_renderer:THREE.WebGLRenderer){
      mesh.updateWorldMatrix(true,true);
      let changed=false;
      for(let j=0;j<watch.length;j++){
        const e=skeleton.bones[watch[j]].matrixWorld.elements;
        for(let k=0;k<16;k++)if(last[j*16+k]!==e[k]){changed=true;last[j*16+k]=e[k];}
      }
      if(!changed&&!armCorrection)return;
      armCorrection=false;
      for(let i=0;i<2;i++)if(shoulders[i])savedArm[i].copy(shoulders[i]!.quaternion);
      mesh.bindMatrixInverse.copy(mesh.matrixWorld).invert();
      hipMatrix.copy(mesh.bindMatrixInverse).multiply(skeleton.bones[hip].matrixWorld)
        .multiply(skeleton.boneInverses[hip]).multiply(mesh.bindMatrix);
      origin.copy(pivot).applyMatrix4(hipMatrix);
      yaw.set(hipMatrix.elements[0],hipMatrix.elements[2]).normalize();
      point.set(pivot.x,waist,pivot.z).applyMatrix4(hipMatrix);
      uniforms.skirtScaleY.value=THREE.MathUtils.clamp(point.y/waist,.18,2.8);
      measure(false);
      if(armCorrection)return restoreArms;
    },
    dispose(){
      saved.forEach(restore=>restore());geometry.deleteAttribute('skirtLayer');texture.dispose();
      mesh.customDepthMaterial=priorDepth;mesh.customDistanceMaterial=priorDistance;
      if(!priorDepth)depth.dispose();if(!priorDistance)distance.dispose();
    }
  };
}
