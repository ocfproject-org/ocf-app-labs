// Motion reel and proof sheet. Both are captured from the live WebGL renderer.
const shots=[
 ['surf','Ocean surf','PREPARATION',0,0,0],
 ['beach','Tide line','BEACH WALK',0,.86,0],
 ['forest','Sunlit forest','WOODLAND WALK',1,.87,0],
 ['meadow','Wildflower meadow','MEADOW WALK',1,.86,0],
 ['cave','Crystal cave','CAVERN WALK',3,.93,.17],
 ['passage','Through the veil','RAINBOW CROSSING',9.5,1.24,0,'rainbow'],
 ['falls','Waterfall grotto','AMBER LIGHT',0,0,0,'#ff930e'],
 ['falls','Waterfall grotto','RAINBOW LIGHT',0,0,0,'rainbow'],
 ['aurora','Aurora lake','STILLNESS',0,0,0]
];
function plate(w,h){
  const p=document.createElement('canvas');
  p.width=w;p.height=h;
  return p;
}
function paint(x,i,t,w,h,gallery=false){
  const [id,name,sub,start,speed,yaw,light]=shots[i];
  if(canvas.width!==w||canvas.height!==h){ canvas.width=w;canvas.height=h; }
  const dist=start+speed*t;
  render({id,dist,aspect:w/h,t:2.2+t,bob:.009*sin(dist*9),sway:.014*sin(dist*4.5),
    pitch:0,yaw,tint:color(light?.startsWith('#')?light:'#73d5fb'),mix:light?1:0,rainbow:light==='rainbow'});
  if(gl.getError()!==gl.NO_ERROR)throw Error('Graphics error in '+id);
  x.drawImage(canvas,0,0,w,h);
  x.save();
  x.scale(w/800,h/500);
  const shade=x.createLinearGradient(0,323,0,500);
  shade.addColorStop(0,'rgba(2,12,22,0)');shade.addColorStop(1,'rgba(1,11,22,0.91)');
  x.fillStyle=shade;x.fillRect(0,323,800,177);
  x.fillStyle='#f6d697';x.font='14px DM';x.letterSpacing='2.4px';
  x.fillText('0'+(i+1)+'   /   '+sub,34,422);
  x.fillStyle='#f9f7ed';x.font='bold 41px CG';x.letterSpacing='0px';
  x.fillText(name,33,466);
  if(!gallery){
    x.textAlign='right';x.letterSpacing='2px';x.font='12px DM';
    x.fillStyle='#fbf9e4cf';x.fillText('OCF   /   PATHS',765,466);
  }
  x.restore();
}
function proof(){
  const w=584,h=365,gap=6;
  const c=plate(3*w+4*gap,3*h+4*gap),x=c.getContext('2d');
  x.fillStyle='#081521';x.fillRect(0,0,c.width,c.height);
  for(let i=0;i<shots.length;i++){
    x.save();x.translate(gap+i%3*(w+gap),gap+Math.floor(i/3)*(h+gap));
    paint(x,i,i===5?0:1.3,w,h,true);x.restore();
  }
  return c.toDataURL('image/jpeg',.94);
}
const frame=plate(800,500),extra=plate(800,500);
function reel(sec){
  const i=Math.floor(sec/4),t=sec-4*i;
  const x=frame.getContext('2d');
  paint(x,i,t,800,500);
  if(t<.55&&i>0){
    paint(extra.getContext('2d'),i-1,t+4,800,500);
    x.globalAlpha=1-ease(t/.55);
    x.drawImage(extra,0,0);x.globalAlpha=1;
  }
  return frame.toDataURL('image/jpeg',.96);
}
