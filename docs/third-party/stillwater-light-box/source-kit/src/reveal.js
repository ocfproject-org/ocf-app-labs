// Short demonstration rendered from the exact player geometry.
const shot=document.createElement('canvas');
shot.width=canvas.width=864;
shot.height=canvas.height=648;
const brush=shot.getContext('2d');
function reveal(sec){
  const t=sec/10,swap=ramp(.27,.355,t);
  const orb={id:'expectations'};
  if(swap<1){
    chamber({solo:orb,soloYaw:mix(-.62,.32,ramp(-.05,.4,t)),soloPitch:.15});
    brush.drawImage(canvas,0,0);
  }
  if(swap>0){
    const motion=ramp(.27,.91,t),drop=ramp(.47,.77,t);
    const yaw=mix(-.39,.19,motion);
    const lid=1-ramp(.795,.973,t);
    const progress=mix(.301,1,drop);
    chamber({paint:skin(0),yaw,pitch:.44+.36*sin(motion*2.31),
       lift:mix(.23,-.08,motion),clock:sec,lid,zoom:mix(1.18,1.02,motion),items:[{...orb,progress}]});
    brush.globalAlpha=swap;
    brush.drawImage(canvas,0,0);
    brush.globalAlpha=1;
  }
  const fade=brush.createLinearGradient(0,500,0,648);
  fade.addColorStop(0,'rgba(2,10,20,0)');fade.addColorStop(1,'rgba(2,10,20,.88)');
  brush.fillStyle=fade;brush.fillRect(0,500,864,148);
  brush.textAlign='left';brush.fillStyle='#fbd48d';brush.font='14px DM';
  brush.letterSpacing='2.5px';brush.fillText('OCF   /   STILLWATER',32,567);
  brush.letterSpacing='0px';brush.fillStyle='#fff5e1';brush.font='bold 44px CG';
  brush.fillText('Expectations',31,615);
  brush.textAlign='right';brush.font='18px DM';brush.fillStyle='#c0d4dd';
  brush.fillText('Energy Conversion Box',829,610);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Preview WebGL error');
  return shot.toDataURL('image/jpeg',.96);
}
