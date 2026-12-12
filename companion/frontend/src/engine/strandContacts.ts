import * as THREE from 'three';

interface CapsuleBody {
  type: number; shapeType: number; groupIndex: number; boneIndex: number;
  name: string;
  width: number; height: number; position: number[]; rotation: [number, number, number];
}

/** Use the same animated garment and body volumes in Bullet and at the outside of each curl. */
export function createStrandContacts(mesh: THREE.SkinnedMesh, assignment: Uint8Array, guides: number, rows: number,
    values: Uint16Array, lower: THREE.Vector3, span: THREE.Vector3) {
  const bodies: CapsuleBody[] = mesh.geometry.userData.MMD?.rigidBodies ?? [];
  const capsules = bodies.filter(b => b.type === 0 && b.shapeType === 2 && b.groupIndex === 14).map(b => {
    const center = new THREE.Vector3().fromArray(b.position);
    const half = new THREE.Vector3(0, b.height * .5, 0).applyEuler(new THREE.Euler(...b.rotation));
    // The gathered outer sleeve stands slightly proud of its Bullet capsule.
    const padding = /^[左右](腕|ひじ)$/.test(b.name) ? .16 : .055;
    return { bone: mesh.skeleton.bones[b.boneIndex], a: center.clone().sub(half), b: center.add(half), radius: b.width + padding };
  });
  if (!capsules.length || capsules.length > 32 || capsules.some(c => !c.bone)) throw Error('发束碰撞体无效');
  const starts = capsules.map(() => new THREE.Vector4()), ends = capsules.map(() => new THREE.Vector4());
  const centers = new Float32Array(guides * rows * 3), counts = new Uint32Array(guides);
  for (let strand=0; strand<assignment.length; strand++) {
    const group = assignment[strand]-1;
    if (group<0) continue;
    counts[group]++;
    for (let row=0; row<rows; row++) {
      const i=(strand*rows+row)*4, j=(group*rows+row)*3;
      centers[j]+=values[i]/65535; centers[j+1]+=values[i+1]/65535; centers[j+2]+=values[i+2]/65535;
    }
  }
  const v = new THREE.Vector3(), matrix = new THREE.Matrix4();
  for (let i=0; i<guides*rows; i++) {
    v.fromArray(centers,i*3).divideScalar(counts[Math.floor(i/rows)] || 1).multiply(span).add(lower).toArray(centers,i*3);
  }
  const ranked = new Float64Array(4);
  return {
    starts, ends,
    update(inverseHair: THREE.Matrix4) {
      capsules.forEach((c,i) => {
        matrix.multiplyMatrices(inverseHair,c.bone.matrixWorld);
        v.copy(c.a).applyMatrix4(matrix);
        starts[i].set(v.x,v.y,v.z,c.radius * matrix.getMaxScaleOnAxis());
        v.copy(c.b).applyMatrix4(matrix); const a=starts[i];
        const dx=v.x-a.x,dy=v.y-a.y,dz=v.z-a.z;
        ends[i].set(dx,dy,dz,1/Math.max(.00001,dx*dx+dy*dy+dz*dz));
      });
    },
    // Four closest surfaces for this guide row. The shader resolves individual fibers,
    // including their different widths, after bone interpolation and wind.
    candidates(data: Float32Array, offset: number, index: number) {
      const j=index*3, x=centers[j],y=centers[j+1],z=centers[j+2];
      const px=data[offset]*x+data[offset+1]*y+data[offset+2]*z+data[offset+3];
      const py=data[offset+4]*x+data[offset+5]*y+data[offset+6]*z+data[offset+7];
      const pz=data[offset+8]*x+data[offset+9]*y+data[offset+10]*z+data[offset+11];
      ranked.fill(Infinity);
      const ids=offset+12;
      for(let k=0;k<4;k++)data[ids+k]=-1;
      for(let i=0;i<starts.length;i++) {
        const a=starts[i], e=ends[i], dx=px-a.x,dy=py-a.y,dz=pz-a.z;
        const t=Math.max(0,Math.min(1,(dx*e.x+dy*e.y+dz*e.z)*e.w));
        const ex=dx-t*e.x,ey=dy-t*e.y,ez=dz-t*e.z;
        const distance=Math.sqrt(ex*ex+ey*ey+ez*ez)-a.w;
        if(distance>=ranked[3])continue;
        let k=3;
        while(k>0 && distance<ranked[k-1]){
          ranked[k]=ranked[k-1]; data[ids+k]=data[ids+k-1]; k--;
        }
        ranked[k]=distance; data[ids+k]=i;
      }
    },
  };
}
