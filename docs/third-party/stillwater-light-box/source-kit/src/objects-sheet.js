// Composite live draws at twice display resolution, including the inscriptions.
async function catalogue(){
  await Promise.all([document.fonts.load('17px DM'),document.fonts.load('48px CG')]);
  const c=document.createElement('canvas'),g=c.getContext('2d');
  c.width=1320;c.height=1260;
  g.fillStyle='#091723';g.fillRect(0,0,c.width,c.height);
  function frame(x,y,w,h,options){
    canvas.width=2*w;canvas.height=2*h;
    chamber(options);g.drawImage(canvas,x,y,w,h);
  }
  function text(msg,x,y,font,color,align='left'){
    g.fillStyle=color;g.font=font;g.textAlign=align;g.fillText(msg,x,y);
  }
  const gold='#e9c88a',cream='#fff6e5',muted='#aac4d4';
  frame(608,0,712,624,{paint:skin(0),yaw:-.34,pitch:.59,lift:.18,zoom:.95,
    items:[{id:'personal',shape:'card',inscription:'Worry'},{id:'personal',shape:'night',inscription:'Fatigue'},
      {id:'personal',shape:'ember',inscription:'Anger'},{id:'personal',shape:'tag',inscription:'Deadlines'},
      {id:'expectations',progress:.36}]});
  frame(14,137,580,470,{solo:{id:'expectations'},soloYaw:-.14,soloPitch:.12});
  text('O C F     /     E N E R G Y   C O N V E R S I O N   B O X',50,57,'17px DM',gold);
  text('Expectations',46,132,'73px CG',cream);
  g.fillStyle='#2a4357';g.fillRect(50,630,1220,1);
  text('Personal objects',48,704,'49px CG',cream);
  text('Choose a shape. Give it your own words.',1270,699,'23px DM',muted,'right');
  const example={coin:'What if?',card:'Friday deadline',tag:'Work',stone:'Anxiety',cube:'Old patterns',
    chat:'I should',list:'Plans',wall:'Defenses',ember:'Anger',night:'Fatigue'};
  for(const [i,spec] of guide.objects.shapes.entries()){
    const x=160+(i%5)*250,y=735+Math.floor(i/5)*251;
    frame(x-106,y,212,212,{solo:{id:'personal',shape:spec.id,inscription:example[spec.id]||spec.names[0]},soloYaw:spec.id==='cube'?-.38:-.21,soloPitch:spec.id==='cube'?.24:.14});
    text(spec.names[0],x,y+223,'20px DM',muted,'center');
  }
  if(gl.getError()!==gl.NO_ERROR)throw Error('Catalog rendering failed');
  return c.toDataURL('image/jpeg',.96);
}
