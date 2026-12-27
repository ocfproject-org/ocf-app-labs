// Only used by the optional film renderer. All scene pixels come from the live WebGL player.
const plate=document.createElement('canvas');
plate.width=canvas.width=960;
plate.height=canvas.height=720;
gl.viewport(0,0,960,720);
const ink=plate.getContext('2d');
function filmFrame(kind,u){
  let title,number;
  if(kind==='light'){
    let i=travel(u);
    title=guide.levels[i][1];
    number='F O C U S    '+(15+i);
  }else{
    [number,title]=boxFilm(u);
  }
  ink.drawImage(canvas,0,0);
  const gradient=ink.createLinearGradient(0,540,0,720);
  gradient.addColorStop(0,'rgba(3,9,22,0)');gradient.addColorStop(1,'rgba(3,9,22,.85)');
  ink.fillStyle=gradient;ink.fillRect(0,540,960,180);
  ink.textAlign='center';
  ink.fillStyle='#fce0af';ink.font='bold 14px Arial,sans-serif';ink.fillText(number,480,623);
  ink.fillStyle='#f3f7fb';ink.font='40px Georgia,serif';ink.fillText(title,480,669);
  ink.fillStyle='#ffffff30';ink.fillRect(340,694,280,2);
  ink.fillStyle='#fee3b9';ink.fillRect(340,694,280*u,2);
  return plate.toDataURL('image/jpeg',.977);
}
function boxFilm(u){
  const t=u*30;
  const display=['thought','distraction','money','work','stress','fear'];
  const phase=(t-4)/2.9;
  const items=display.map((id,i)=>({id,progress:clamp(phase-i)}));
  const lid=ramp(1.3,3.8,t)*(1-ramp(21.9,24.5,t));
  const paint=t<24.8?0:t<26.1?1:t<27.4?3:t<28.7?2:4;
  chamber({clock:t,yaw:-.5+.61*sin(t*.18),pitch:.44+.13*sin(t*.45)+.27*ramp(17,21.8,t)-.18*ramp(22,25,t),
    lift:-.255,zoom:.794,lid,paint:skin(paint),items});
  if(t<4)return ['O C F    /    P R E P A R A T I O N','Energy Conversion Box'];
  if(t<21.4)return ['P L A C E    I N S I D E',guide.symbols[display[Math.floor(phase)]]];
  if(t<24.8)return ['C L O S E    T H E    L I D','Let it rest here'];
  return ['C H O O S E    A    F I N I S H',skin(paint).title];
}
