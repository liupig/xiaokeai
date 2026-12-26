// Find a wrist that actually enters the dress. The open front and side slits
// have no samples, so a hand swinging through free space keeps its authored pose.
export function skirtArmContacts(rows:number, cols:number, axes:number[][], probes:number[][],
    field:Float32Array, wrists:Float32Array, near:number) {
  const planes=axes.length;
  const contacts=[{x:0,z:0,weight:0,depth:0},{x:0,z:0,weight:0,depth:0}];
  for(const [row, angle, radius, ux, uz] of probes){
    const y=Math.floor(row), y1=Math.min(rows-1,y+1), fy=row-y;
    const b=Math.floor(angle), next=(b+1)%cols, u=angle-b;
    const j00=(y*cols+b)*4, j01=(y*cols+next)*4, j10=(y1*cols+b)*4, j11=(y1*cols+next)*4;
    const sample=(c:number)=>(1-fy)*((1-u)*field[j00+c]+u*field[j01+c])+fy*((1-u)*field[j10+c]+u*field[j11+c]);
    const rr=radius+sample(0), x=sample(1)+rr*ux, z=sample(2)+rr*uz;
    for(let side=0;side<2;side++){
      const offset=(side*rows+Math.round(row))*planes;
      if(x>wrists[offset+planes/4]+near || -x>wrists[offset+3*planes/4]+near ||
          z>wrists[offset]+near || -z>wrists[offset+planes/2]+near)continue;
      let meet=Infinity;
      for(let k=0;k<planes;k++){
        meet=Math.min(meet,wrists[offset+k]-x*axes[k][0]-z*axes[k][1]);
        if(meet < -near)break;
      }
      if(meet < -near)continue;
      const hit=contacts[side], w=.01+Math.max(0,meet);
      hit.x+=ux*w;hit.z+=uz*w;hit.weight+=w;
      const farSide=(Math.round(Math.atan2(-ux,-uz)*planes/(2*Math.PI))+planes)%planes;
      hit.depth=Math.max(hit.depth,rr+ux*sample(1)+uz*sample(2)+wrists[offset+farSide]);
    }
  }
  return contacts;
}
