// A future shape stays editable as a card in an older viewer.
const forms=new Map(guide.objects.shapes.map(s=>[s.id,s]));
const objectMeshes=new Map([['coin',miniatures.personal]]);
const shapeFor=item=>forms.get(item.shape||'coin')||forms.get('card');
function modelFor(item){
  if(item.id!=='personal')return miniatures[item.id];
  const spec=shapeFor(item);
  if(!objectMeshes.has(spec.id))objectMeshes.set(spec.id,buildObject(spec));
  return objectMeshes.get(spec.id);
}
function contour(spec){
  if(spec.body==='polygon')return spec.outline;
  const x=(spec.width||1)/2,y=(spec.height||1)/2;
  if(spec.body==='oval')return Array.from({length:64},(_,i)=>[x*cos(i*TAU/64),y*sin(i*TAU/64)]);
  const points=[],r=spec.round;
  for(let i=0;i<4;i++){
    const cx=(i===0||i===3?1:-1)*(x-r),cy=(i<2?1:-1)*(y-r);
    for(let j=0;j<=7;j++){
      const a=TAU*(i+j/7)/4;
      points.push([cx+r*cos(a),cy+r*sin(a)]);
    }
  }
  return points;
}
// Counterclockwise outlines fan out from the origin. Three indexed parts
// share a continuous profile, from the enamel back through a gold bevel.
function buildObject(spec){
  const points=contour(spec),d=spec.depth/2,n=points.length;
  const face=spec.body==='oval'&&spec.depth>.3?.84:.93,rgb=color(spec.color);
  const normals=points.map((_,i)=>{
    const a=points[(i+n-1)%n],b=points[(i+1)%n];
    const x=b[1]-a[1],y=a[0]-b[0],length=Math.hypot(x,y);
    return [x/length,y/length];
  });
  function part(name,shade,rings){
    const v=[],normal=[],faces=[];
    for(const [j,[s,z,r,nz]] of rings.entries()){
      for(const [i,[x,y]] of points.entries()){
        v.push(x*s,y*s,z*d);
        normal.push(normals[i][0]*r,normals[i][1]*r,nz);
        if(j){
          const a=j*n+i,b=j*n+(i+1)%n;
          faces.push(a-n,b-n,a,b-n,b,a);
        }
      }
    }
    return geometry(new Float32Array(v),new Float32Array(normal),new Uint16Array(faces),name,shade);
  }
  return {id:'personal',center:[0,0,0],extent:[spec.width||1,spec.height||1,2*d],parts:[
    part('Body',rgb,[[0,-1,0,-1],[face,-1,.2,-.98],[.99,-.72,.94,-.34],[1,.39,1,.08],[.99,.69,.89,.46]]),
    part('Rim gold',[1,.78,.42],[[.99,.69,.89,.46],[face+.032,.965,.43,.9],[face,1,0,1]]),
    part('stamp',rgb,[[face,1,0,1],[0,1,0,1]])
  ]};
}
function motif(g,style,ink){
  g.save();g.fillStyle=g.strokeStyle=ink;g.lineWidth=5;g.lineCap='round';g.lineJoin='round';
  const circle=(x,y,r)=>{g.beginPath();g.arc(x,y,r,0,TAU);g.fill();};
  if(style==='eyelet'){
    g.fillStyle='#ffda90';circle(91,256,24);
    g.fillStyle='#162433';circle(91,256,14);
  }else if(style==='list'){
    g.fillRect(188,41,136,22);
    for(const y of [148,244,340]){
      g.strokeRect(102,y,32,32);
      g.beginPath();g.moveTo(111,y+14);g.lineTo(120,y+24);g.lineTo(140,y-6);g.stroke();
    }
  }else if(style==='bricks'){
    g.globalAlpha=.25;
    for(let i=0;i<5;i++){
      const y=66+i*95;
      g.fillRect(0,y,512,5);
      for(let x=(i%2)*85;x<512;x+=170)g.fillRect(x,y,5,95);
    }
  }else if(style==='moon'){
    g.fillStyle='#ffdc94';circle(256,111,47);
    g.globalCompositeOperation='destination-out';circle(277,93,39);
    g.globalCompositeOperation='source-over';
    for(const [x,y,r] of [[331,125,6],[306,82,4],[177,154,5],[171,118,3],[268,429,4]])circle(x,y,r);
  }
  g.restore();
}
// Prefer whole words. Very long labels and scripts without spaces can wrap
// at individual graphemes. Keep each line inside the safe area of the shape.
function fitWords(g,text,width,height){
  const segmenter=typeof Intl.Segmenter==='function'?new Intl.Segmenter(undefined,{granularity:'grapheme'}):null;
  const glyphs=s=>segmenter?[...segmenter.segment(s)].map(v=>v.segment):Array.from(s);
  for(const split of [false,true]){
    for(let size=Math.min(150,Math.floor(height*.85));size>=(split?8:32);size-=2){
      g.font='bold '+size+'px sans-serif';
      const lines=[];
      let line='',failed=false;
      for(const word of text.split(/\s+/)){
        const candidate=line?line+' '+word:word;
        if(g.measureText(candidate).width<=width){line=candidate;continue;}
        if(line)lines.push(line);
        if(g.measureText(word).width<=width){line=word;continue;}
        if(!split){failed=true;break;}
        line='';
        for(const ch of glyphs(word)){
          if(line&&g.measureText(line+ch).width>width){lines.push(line);line='';}
          line+=ch;
        }
      }
      if(line)lines.push(line);
      if(!failed&&lines.length<=3&&lines.length*size*1.17<=height)return {lines,spacing:size*1.17};
    }
  }
  g.font='bold 12px sans-serif';
  return {lines:[text],spacing:14};
}
function objectSurface(item){
  const spec=shapeFor(item),c=document.createElement('canvas');
  c.width=c.height=512;
  const g=c.getContext('2d'),[r,green,b]=color(item.color||spec.color);
  const light=!!item.picture||.213*r+.715*green+.072*b<.57;
  const ink=light?'#fff8e6':'#12283b';
  if(item.picture){
    const p=item.picture,k=512/min(p.width,p.height);
    g.drawImage(p,(512-k*p.width)/2,(512-k*p.height)/2,k*p.width,k*p.height);
  }else motif(g,spec.decor,ink);
  const text=item.inscription?.trim()||(!item.picture&&(item.glyph??'✦'));
  if(!text)return c;
  const [x,y,w,h]=spec.label,width=w*512,height=h*512;
  g.translate(256+x*512,256-y*512);
  const {lines,spacing}=fitWords(g,text,width,height);
  if(item.picture){
    g.fillStyle='rgba(5,15,30,.78)';
    g.fillRect(-width/2-4,-spacing*lines.length/2-6,width+8,spacing*lines.length+12);
  }
  g.fillStyle=ink;g.textAlign='center';g.textBaseline='middle';
  g.shadowColor=light?'rgba(0,0,0,.65)':'rgba(255,255,255,.35)';g.shadowBlur=4;g.shadowOffsetY=2;
  lines.forEach((s,i)=>g.fillText(s,0,(i-(lines.length-1)/2)*spacing,width));
  return c;
}
function stampFor(item){
  const key=JSON.stringify([item.shape,item.color,item.inscription,item.glyph,item.image]);
  if(!prints.has(key)){
    // Keep previews bounded even during long editing sessions.
    if(prints.size>=20){
      const oldest=prints.keys().next().value;
      gl.deleteTexture(prints.get(oldest));prints.delete(oldest);
    }
    prints.set(key,tex(3,objectSurface(item)));
  }
  gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,prints.get(key));
}
