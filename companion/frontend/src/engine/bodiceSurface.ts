import * as THREE from 'three';

/** Polar cross sections of the actual upper garment in chest bind space. */
export function createBodiceSurface(mesh: THREE.SkinnedMesh) {
  const chest = mesh.skeleton.getBoneByName('上半身2');
  if (!chest || !Array.isArray(mesh.material) || !mesh.geometry.index) return;
  const {geometry} = mesh, index=geometry.index!, position=geometry.getAttribute('position');
  const names=new Set(['靛青 · 哑光斜纹','珍珠白 · 密褶细棉']);
  const columns=40, rows=30, bottom=15.70, step=.13, centerZ=-.06;
  const data=new Float32Array(rows*columns);
  const angles=Array.from({length:columns},(_,i)=>[Math.cos(i*2*Math.PI/columns),Math.sin(i*2*Math.PI/columns)]);
  const vertices=[new THREE.Vector3(),new THREE.Vector3(),new THREE.Vector3()];
  const section=[new THREE.Vector2(),new THREE.Vector2()];
  for(const group of geometry.groups) {
    if(!names.has(mesh.material[group.materialIndex ?? 0]?.name))continue;
    for(let f=group.start;f<group.start+group.count;f+=3) {
      vertices.forEach((v,j)=>v.fromBufferAttribute(position,index.getX(f+j)));
      const lo=Math.max(0,Math.ceil((Math.min(vertices[0].y,vertices[1].y,vertices[2].y)-bottom)/step));
      const hi=Math.min(rows-1,Math.floor((Math.max(vertices[0].y,vertices[1].y,vertices[2].y)-bottom)/step));
      for(let row=lo;row<=hi;row++){
        const y=bottom+row*step;let hits=0;
        for(let k=0;k<3;k++){
          const a=vertices[k],b=vertices[(k+1)%3];
          if((a.y>y)===(b.y>y))continue;
          const t=(y-a.y)/(b.y-a.y);
          section[hits++].set(a.x+t*(b.x-a.x),a.z+t*(b.z-a.z)-centerZ);
        }
        if(hits!==2)continue;
        const [a,b]=section, dx=b.x-a.x, dz=b.y-a.y;
        for(let col=0;col<columns;col++){
          const [x,z]=angles[col],den=x*dz-z*dx;
          if(Math.abs(den)<1e-8)continue;
          const t=(a.x*z-a.y*x)/den,r=(a.x*dz-a.y*dx)/den;
          if(t>=0 && t<=1 && r>data[row*columns+col])data[row*columns+col]=r;
        }
      }
    }
  }
  if(!data.some(r=>r>0))return;
  // Fill small openings in the neckline from the closest sections. Cap the top
  // separately in the vertex shader, so the locks can still rest beside the neck.
  for(let row=1;row<rows;row++)for(let col=0;col<columns;col++){
    const i=row*columns+col;
    if(!data[i])data[i]=data[i-columns]*.96;
  }
  // 16-bit normalized radii, packed into two bytes; explicit bilinear lookup
  // avoids depending on float texture filtering support.
  const pixels=new Uint8Array(data.length*4);
  for(let i=0;i<data.length;i++){
    const r=Math.min(65535,Math.round(data[i]*16384));
    pixels[i*4]=r>>8;pixels[i*4+1]=r&255;
  }
  const texture=new THREE.DataTexture(pixels,columns,rows,THREE.RGBAFormat);
  texture.wrapS=THREE.RepeatWrapping;texture.magFilter=texture.minFilter=THREE.LinearFilter;texture.needsUpdate=true;
  const fromHair=new THREE.Matrix4(),toHair=new THREE.Matrix4();
  const inverseBind=mesh.skeleton.boneInverses[mesh.skeleton.bones.indexOf(chest)].clone().invert();
  return {texture,fromHair,toHair,grid:new THREE.Vector4(bottom,step,columns,rows),centerZ,
    update(hair: THREE.Object3D) {
      fromHair.copy(chest.matrixWorld).invert().multiply(hair.matrixWorld).premultiply(inverseBind);
      toHair.copy(fromHair).invert();
    },
  };
}
