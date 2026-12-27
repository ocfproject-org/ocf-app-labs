// Stable IDs and original English are defined by the generated locale catalog.
// Stored item labels remain user data, not translation inputs.
let visualLocale='en',labelEdited=false;
function tr(id){return localeCatalog[visualLocale]?.[id]??localeCatalog.en[id]??id;}
function itemLabel(item){
 if(!item)return '';
 return item.id!=='personal'&&!item.customLabel&&guide.symbols[item.id]===item.label
   ?tr('symbol_'+item.id):item.label;
}
function applyVisualLocale(locale){
 visualLocale=Object.hasOwn(localeCatalog,locale)?locale:'en';
 document.documentElement.lang=visualLocale==='zh'?'zh-Hans':visualLocale;
 if(visualLocale==='en')return;
 // Translate immutable UI text and accessibility attributes once, before any
 // user-entered strings exist in the DOM. Dynamic labels are separately keyed.
 const byEnglish=new Map(Object.entries(localeCatalog.en).map(([id,en])=>[en,id]));
 const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 const textNodes=[];while(walk.nextNode())textNodes.push(walk.currentNode);
 for(const node of textNodes){
   if(['SCRIPT','STYLE'].includes(node.parentElement?.tagName))continue;
   const key=byEnglish.get(node.nodeValue.trim());
   if(key)node.nodeValue=node.nodeValue.replace(node.nodeValue.trim(),tr(key));
 }
 for(const node of document.querySelectorAll('[aria-label],[title],[placeholder],[alt]'))
   for(const attr of ['aria-label','title','placeholder','alt']){
     const value=node.getAttribute(attr),key=byEnglish.get(value);
     if(key)node.setAttribute(attr,tr(key));
   }
 for(const [i,button] of [...$('levels').children].entries()){
   button.title=tr('focus')+' '+(i+15)+' · '+tr('color_'+(i+15));
   button.setAttribute('aria-label',button.title);
 }
 for(const [i,button] of [...$('swatches').children].entries()){
   const label=[...button.childNodes].find(n=>n.nodeType===Node.TEXT_NODE);
   if(label)label.nodeValue=tr('skin_'+i);
 }
}
