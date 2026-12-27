
// Personal-object editor. Create every choice from templates.json so that
// adding a shape never changes the catalog indices in a user's design.
let currentShape='coin',editingObject=false,objectYaw=-.15,objectPitch=.1;
function objectLocale(){
  return max(0,['en','es','pt','fr','zh'].indexOf(typeof visualLocale==='string'?visualLocale:'en'));
}
function draft(){
  return {id:'personal',shape:currentShape,inscription:$('inscription').value.trim(),
    glyph:currentShape==='coin'?$('glyph').value.trim():'',color:$('recolor').checked?$('tint').value:null,...(preview||{})};
}
function showObject(){
  if($('objectEditor').hidden||$('custom').hidden||mode!=='box')return;
  if(!editingObject||playing)becomeManual();
  editingObject=true;dirty=true;
}
function setShape(id){
  currentShape=id;
  for(const b of $('shapes').children)mark(b,b.dataset.shape===shapeFor({shape:id}).id);
  $('glyph').parentElement.hidden=id!=='coin';
  objectYaw=-.15;objectPitch=.1;
  showObject();
}
function refreshWords(){
  const language=objectLocale();
  for(const b of $('shapes').children)b.lastChild.textContent=forms.get(b.dataset.shape).names[language];
  for(const [i,b] of [...$('suggestions').children].entries())b.textContent=guide.objects.suggestions[i][language+1];
}
function shapePictures(){
  for(const b of $('shapes').children){
    if(b.firstChild.hasAttribute('src'))continue;
    chamber({solo:{id:'personal',shape:b.dataset.shape,glyph:''}});
    b.firstChild.src=canvas.toDataURL('image/png');
  }
}
function setupObjects(){
  for(const spec of forms.values()){
    const b=document.createElement('button'),image=new Image();
    image.alt='';b.append(image,document.createTextNode(spec.names[0]));
    b.dataset.shape=spec.id;
    b.onclick=()=>setShape(spec.id);$('shapes').append(b);
  }
  for(const [shape,word] of guide.objects.suggestions){
    const b=document.createElement('button');
    b.textContent=word;
    b.onclick=()=>{
      $('inscription').value=b.textContent;
      setShape(shape);$('prompts').open=false;
      $('inscription').scrollIntoView({block:'nearest'});
    };
    $('suggestions').append(b);
  }
  $('textObject').onclick=()=>{objects();selectPanel('custom');setShape('card');};
  $('useLabel').onclick=()=>{$('inscription').value=$('label').value;showObject();};
  $('duplicate').onclick=()=>{
    const copy=draft(),label=$('label').value;
    objects();
    $('label').value=label;
    $('glyph').value=copy.glyph;$('inscription').value=copy.inscription;
    $('recolor').checked=!!copy.color;
    if(copy.color)$('tint').value=copy.color;
    if(typeof syncHex==='function')syncHex('tint');
    setPreview(copy.picture?{image:copy.image,picture:copy.picture}:null);
    setShape(copy.shape);
    $('scroll').scrollTop=0;
  };
  for(const id of ['inscription','glyph','recolor'])$(id).oninput=showObject;
}
