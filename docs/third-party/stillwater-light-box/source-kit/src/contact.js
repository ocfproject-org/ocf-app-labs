// Render a technical contact sheet directly from the meshes and procedural flight.
async function catalogue(){
  await Promise.all([document.fonts.load('17px DM'),document.fonts.load('48px CG')]);
  const c=document.createElement('canvas');
  c.width=1260;c.height=1260;
  const ctx=c.getContext('2d');
  ctx.fillStyle='#091723';ctx.fillRect(0,0,c.width,c.height);
  function frame(x,y,w,h,render){
    canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);
    render();ctx.drawImage(canvas,x,y);
  }
  const text=(msg,x,y,font='20px DM',color='#f1f4f6',align='center')=>{
    ctx.font=font;ctx.textAlign=align;ctx.fillStyle=color;ctx.fillText(msg,x,y);
  };
  frame(0,0,756,710,()=>chamber({yaw:-.45,lid:1,pitch:.58,paint:skin(0),zoom:.85,lift:.27,
    items:['thought','concern','work','stress','money','distraction','expectations'].map(id=>({id,progress:id==='expectations'?.345:1}))}));
  for(let i=0;i<3;i++){
    let x=756, y=i*236,j=[1,2,3][i];
    frame(x,y,504,236,()=>chamber({yaw:-.49+i*.48,pitch:.49,paint:skin(j),zoom:.84,lid:0}));
    text(skin(j).title,1212,y+211,'16px DM','#ecd4aa','right');
  }
  text('O C F     /     S T I L L W A T E R',36,43,'17px DM','#f0d29c','left');
  text('Energy Conversion Box',34,93,'45px CG','#faf3e7','left');
  for(const [i,it] of baseItems.entries()){
    const x=i<7?90+i*180:180+(i-7)*180,y=712+Math.floor(i/7)*144;
    frame(x-54,y,108,108,()=>chamber({solo:it}));
    text(it.label,x,y+121,'18px DM','#dbe7e9');
  }
  for(const [i,[n,name,c]] of guide.levels.entries()){
    frame(i*180,1014,180,188,()=>travel((i+.475)/7));
    text(n+'  '+name,i*180+90,1237,'20px DM',c);
  }
  return c.toDataURL('image/jpeg',.96);
}
