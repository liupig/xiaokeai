import * as THREE from 'three';
import grip from './cupGripPose.json';
import {levelTea} from './gestureModels';

const ease = THREE.MathUtils.smoothstep;
const axisX = new THREE.Vector3(1,0,0);
const axisY = new THREE.Vector3(0,1,0);
const axisZ = new THREE.Vector3(0,0,1);
const vec = () => new THREE.Vector3();
const quat = () => new THREE.Quaternion();
type Bone = THREE.Bone;

// The pose is measured in the local frame of the tapered cup. Reflect rotations
// through the sagittal plane for the left hand, including all three thumb bones.
function reflect(q: number[], sign: number) {
  return new THREE.Quaternion(q[0],q[1]*sign,q[2]*sign,q[3]).normalize();
}

/** A render-only correction for the two drinking clips. Keep the source VMD intact. */
export class CupGrip {
  private palm: THREE.Quaternion;
  private offset: THREE.Vector3;
  private digits: { bone: Bone; target: THREE.Quaternion; delay: number }[];
  private bones: Bone[];
  private undo: THREE.Quaternion[];
  private applied=false;
  private shoulder=vec();
  private joint=vec();
  private start=vec();
  private target=vec();
  private boneAxis=vec();
  private pole=vec();
  private a=vec();
  private b=vec();
  private tip=vec();
  private old=quat();
  private parent=quat();
  private correction=quat();
  private roll=quat();
  private desired=quat();

  static bind(rig: THREE.SkinnedMesh, side: '右'|'左') {
    const pick=(key:string)=>rig.skeleton.getBoneByName(side+key);
    const arm=pick('腕'), elbow=pick('ひじ'), twist=pick('手捩'), wrist=pick('手首');
    const head=rig.skeleton.getBoneByName('頭');
    if(!arm || !elbow || !twist || !wrist || !head || wrist.parent!==twist) return;
    const sign=side==='右'?1:-1;
    const digits=[];
    for(const [key,q] of Object.entries(grip.fingers)) {
      const bone=pick(key);
      if(!bone)return;
      const delay=['親','人','中','薬','小'].indexOf(key[0])*.55;
      digits.push({bone,target:reflect(q,sign),delay});
    }
    return new CupGrip(arm,elbow,twist,wrist,head,sign,digits);
  }

  private constructor(private arm:Bone, private elbow:Bone, private twist:Bone,
    private wrist:Bone, private head:Bone, private sign:number, digits:CupGrip['digits']) {
    this.palm=reflect(grip.palm,sign);
    this.offset=vec().fromArray(grip.offset);this.offset.x*=sign;
    this.digits=digits;
    this.bones=[arm,elbow,twist,wrist,...digits.map(d=>d.bone)];
    this.undo=this.bones.map(quat);
    this.boneAxis.copy(wrist.position).normalize();
  }

  restore() {
    if(!this.applied)return;
    for(let j=0;j<this.bones.length;j++)this.bones[j].quaternion.copy(this.undo[j]);
    this.arm.updateWorldMatrix(true,true);
    this.applied=false;
  }

  private turn(bone:Bone, from:THREE.Vector3, to:THREE.Vector3) {
    bone.getWorldQuaternion(this.old);
    bone.parent!.getWorldQuaternion(this.parent).invert();
    this.correction.setFromUnitVectors(from.normalize(),to.normalize());
    bone.quaternion.copy(this.parent).multiply(this.correction).multiply(this.old).normalize();
    bone.updateWorldMatrix(false,true);
  }

  // Intersect the upper- and lower-arm reach spheres. Project the original
  // elbow onto the solution circle so the bend follows the recorded gesture.
  private reach() {
    const {arm,elbow,wrist,shoulder,joint,start,target,a,b,pole,tip}=this;
    arm.getWorldPosition(shoulder);
    elbow.getWorldPosition(joint);
    const u=shoulder.distanceTo(joint),v=joint.distanceTo(start);
    const d=a.subVectors(target,shoulder).length();
    if(d<1e-5 || u<1e-5 || v<1e-5)return;
    a.divideScalar(d);
    const dist=THREE.MathUtils.clamp(d,Math.abs(u-v)+1e-5,u+v-1e-5);
    const h=(u*u-v*v+dist*dist)/(2*dist);
    pole.subVectors(joint,shoulder);
    pole.addScaledVector(a,-pole.dot(a)).normalize();
    tip.copy(shoulder).addScaledVector(a,h).addScaledVector(pole,Math.sqrt(Math.max(0,u*u-h*h)));
    this.turn(arm,a.subVectors(joint,shoulder),b.subVectors(tip,shoulder));
    elbow.getWorldPosition(joint);
    this.turn(elbow,wrist.getWorldPosition(a).sub(joint),b.subVectors(target,joint));
  }

  apply(cup:THREE.Group, f:number, scale:number, basis:THREE.Quaternion) {
    this.restore();
    const standing=this.sign===1;
    const on=standing?24:61, off=standing?112:136;
    const alpha=ease(f,on,on+5)*(1-ease(f,off-5,off));
    cup.visible=alpha>0;
    const weight=ease(f,on-(standing?14:22),on)*(1-ease(f,off,off+(standing?13:23)));
    if(weight<=0)return;
    const {wrist,twist,head,desired,start,target,a,b,roll,boneAxis}=this;
    for(let i=0;i<this.bones.length;i++)this.undo[i].copy(this.bones[i].quaternion);
    this.applied=true;
    // Keep the cup upright while lifting. Two separate approaches preserve the
    // pause between sips in the standing clip.
    const near=standing?ease(f,30,59)*(1-ease(f,94,111)):ease(f,68,97)*(1-ease(f,110,132));
    const between=standing?ease(f,73,82)*(1-ease(f,82,91)):0;
    const lift=standing?ease(f,23,52)*(1-ease(f,94,114)):ease(f,61,92)*(1-ease(f,112,135));
    const angle=.685*near*(1-.32*between);
    const yaw=this.sign*(-.36+.63*lift);
    wrist.getWorldPosition(start);
    cup.quaternion.copy(basis).multiply(roll.setFromAxisAngle(axisX,-angle));
    head.getWorldPosition(target);
    head.getWorldQuaternion(desired);
    target.add(a.set(0,-.016,.070).multiplyScalar(scale).applyQuaternion(desired));
    target.sub(a.set(0,.0673+.015*between,-.047-.013*between).multiplyScalar(scale).applyQuaternion(cup.quaternion));
    cup.quaternion.multiply(roll.setFromAxisAngle(axisY,yaw));
    const offset=b.copy(this.offset).multiplyScalar(scale).applyQuaternion(cup.quaternion);
    cup.position.copy(start).sub(offset).lerp(target,near);
    target.copy(cup.position).add(offset);
    if(near>0)this.reach();
    // Split forearm twist from wrist swing instead of bending the wrist to
    // compensate for a rotating palm. This also works on a backwards seek.
    twist.getWorldQuaternion(desired).invert().multiply(cup.quaternion).multiply(this.palm);
    const p=desired.x*boneAxis.x+desired.y*boneAxis.y+desired.z*boneAxis.z;
    roll.set(boneAxis.x*p,boneAxis.y*p,boneAxis.z*p,desired.w).normalize();
    twist.quaternion.multiply(roll).normalize();
    wrist.quaternion.copy(roll.invert().multiply(desired)).normalize();
    if(weight<1){
      // While the hand is in the lap, the forearm rolls through a large arc.
      // Ease to the pickup orientation before the cup appears.
      const out=Math.max(on-f,f-off,0);
      if(!standing){
        const pickup=this.correction.setFromAxisAngle(boneAxis,-.59);
        twist.quaternion.slerp(pickup,ease(out,0,6));
      }
      twist.quaternion.slerp(this.undo[2],1-weight);
      wrist.quaternion.slerp(this.undo[3],1-weight);
    }
    for(const {bone,target:q,delay} of this.digits){
      const gripWeight=ease(f,on-12+delay,on)*(1-ease(f,off,off+12-delay));
      bone.quaternion.slerp(q,gripWeight);
      // The thumb opposes first. The four fingers settle one after another
      // and peel away in reverse order, without sliding the palm on the cup.
      if(delay>0 && bone.name.endsWith('１')){
        const closed=ease(f,on-1+delay,on+4+delay)*(1-ease(f,off-4-delay,off+1-delay));
        bone.quaternion.multiply(roll.setFromAxisAngle(axisZ,
          -this.sign*(.054+.024*delay)*(1-closed)*gripWeight));
      }
    }
    this.arm.updateWorldMatrix(true,true);
    if(!cup.visible)return;
    for(const o of cup.children){
      if(!(o instanceof THREE.Mesh))continue;
      const m=o.material, faded=alpha<1;
      if(m.transparent!==faded){m.transparent=faded;m.needsUpdate=true}
      m.opacity=alpha;
      o.castShadow=!faded && o.name!=='Tea';
    }
    levelTea(cup,angle,yaw);
  }
}
