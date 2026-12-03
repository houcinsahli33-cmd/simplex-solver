'use strict';
(()=>{
const FR='Une entreprise fabrique deux produits A et B.\nLe bénéfice unitaire est de 40 DA pour A et de 30 DA pour B.\nLe produit A nécessite 2 heures de travail et le produit B nécessite 1 heure.\nL’entreprise dispose de 100 heures de travail et peut fabriquer au maximum 80 produits.\nDéterminer les quantités à produire pour maximiser le bénéfice.';
const EN='A company manufactures two products A and B.\nThe unit profit is 40 DA for A and 30 DA for B.\nProduct A requires 2 hours of work and product B requires 1 hour.\nThe company has 100 hours of work available and can manufacture at most 80 products.\nDetermine the quantities to produce to maximize profit.';
const PL='Max Z = 40x₁ + 30x₂\n\n2x₁ + x₂ ≤ 100\nx₁ + x₂ ≤ 80\n\nx₁, x₂ ≥ 0';
const invalid=()=>{throw new Error('Format non reconnu. Vérifiez les variables, les signes et les coefficients.');};
const norm=s=>s.replace(/[₀₁₂₃₄₅₆₇₈₉]/g,c=>String('₀₁₂₃₄₅₆₇₈₉'.indexOf(c))).replace(/≤/g,'<=').replace(/≥/g,'>=').replace(/[−–]/g,'-').replace(/×/g,'*').replace(/\u00a0/g,' ');
function terms(s){s=s.replace(/\s/g,'').toLowerCase();const result=new Map();let pos=0;const re=/([+-]?)(?:(\d+(?:\.\d+)?|\.\d+)\*?)?x([1-9]\d*)/y;while(pos<s.length){re.lastIndex=pos;const t=re.exec(s);if(!t||(pos&&!t[1]))invalid();const j=Number(t[3]),v=(t[1]==='-'?-1:1)*Number(t[2]??1);if(j>50||!Number.isFinite(v)||Math.abs(v)>1e12)invalid();result.set(j,(result.get(j)||0)+v);pos=re.lastIndex;}if(!result.size)invalid();return result;}
function parsePL(source){
 if(typeof source!=='string'||source.length>120000)invalid();
 const text=norm(source).replace(/x_([1-9]\d*)/gi,'x$1').replace(/\b(?:sous contraintes|subject to|s\.t\.)\s*:?/gi,'\n');
 const lines=text.split(/[\n;]/).map(s=>s.trim()).filter(Boolean);
 const first=lines.shift()?.match(/^(max(?:imiser|imize|imisation|imization)?|min(?:imiser|imize|imisation|imization)?)\s*(?:z\s*[:=]\s*|:\s*)?(.+)$/i);if(!first)invalid();
 const names=new Set(),number=/^(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:[eE][+-]?\d+)?/,identifier=/^[a-zA-Z][a-zA-Z0-9_]*/;
 function register(raw){const name=raw.toLowerCase();if(/^x\d/.test(name)&&!/^x[1-9]\d*$/.test(name))invalid();if(/^x\d+$/.test(name)&&Number(name.slice(1))>50)invalid();names.add(name);if(names.size>50)invalid();return name;}
 function finite(v){if(!Number.isFinite(v)||Math.abs(v)>1e12)invalid();return v;}
 function constant(v){return {c:finite(v),a:new Map()};}
 function scale(v,k){return {c:finite(v.c*k),a:new Map([...v.a].map(([n,x])=>[n,finite(x*k)]))};}
 function add(v,w,k=1){const a=new Map(v.a);for(const [n,x] of w.a)a.set(n,finite((a.get(n)||0)+k*x));return {c:finite(v.c+k*w.c),a};}
 function scalar(v){return [...v.a.values()].every(x=>x===0);}
 function mul(v,w){if(scalar(v))return scale(w,v.c);if(scalar(w))return scale(v,w.c);invalid();}
 function expr(source){const tokens=[];let i=0;while(i<source.length){const rest=source.slice(i),ch=rest[0];if(/\s/.test(ch)){i++;continue;}let m;if((m=rest.match(number))){tokens.push(['n',finite(Number(m[0].replace(',','.')))]);i+=m[0].length;}else if((m=rest.match(identifier))){tokens.push(['v',m[0]]);i+=m[0].length;}else if('+-*/()'.includes(ch)){tokens.push([ch]);i++;}else invalid();if(tokens.length>10000)invalid();}
 let pos=0,depth=0;const at=()=>tokens[pos]?.[0],take=()=>tokens[pos++];
 function atom(){if(++depth>32)invalid();let v;const k=at();if(k==='+'||k==='-'){take();v=scale(atom(),k==='-'?-1:1);}else if(k==='n'){v=constant(take()[1]);}else if(k==='v'){v={c:0,a:new Map([[register(take()[1]),1]])};}else if(k==='('){take();v=sum();if(at()!==')')invalid();take();}else invalid();depth--;return v;}
 function product(){let v=atom();while(at()==='*'||at()==='/'||at()==='v'||at()==='('){const op=at();if(op==='*'||op==='/')take();const w=atom();if(op==='/'){if(!scalar(w)||w.c===0)invalid();v=scale(v,1/w.c);}else v=mul(v,w);}return v;}
 function sum(){let v=product();while(at()==='+'||at()==='-'){const op=take()[0];v=add(v,product(),op==='-'?-1:1);}return v;}
 const v=sum();if(pos!==tokens.length)invalid();return v;}
 const objective=expr(first[2]);if(objective.c!==0)invalid();const rows=[],domains=[];
 for(let line of lines){line=line.replace(/^\{\s*|\s*\}$/g,'').replace(/^c\d+\s*:\s*/i,'');const m=line.match(/^(.+?)\s*(<=|>=|=)\s*(.+)$/);if(!m)invalid();const lhs=m[1].trim(),rhs=m[3].trim();
 if(m[2]==='>='&&/^0(?:[.,]0+)?$/.test(rhs)&&/^[a-zA-Z][a-zA-Z0-9_]*(?:\s*,\s*[a-zA-Z][a-zA-Z0-9_]*)*$/i.test(lhs)){for(const raw of lhs.split(',')){const n=register(raw.trim());domains.push([{c:0,a:new Map([[n,1]])},'>=',0]);}continue;}
 const diff=add(expr(lhs),expr(rhs),-1);rows.push([diff,m[2],finite(-diff.c)||0]);}
 if(!rows.length&&domains.length)rows.push(...domains);if(!rows.length||rows.length>50||!names.size)invalid();
 let ordered=[...names],indexed=ordered.every(n=>/^x[1-9]\d*$/.test(n));if(!indexed&&ordered.some(n=>/^x[1-9]\d*$/.test(n)))invalid();if(indexed){ordered.sort((a,b)=>Number(a.slice(1))-Number(b.slice(1)));if(ordered.some((n,i)=>n!=='x'+(i+1)))invalid();}
 const arr=v=>ordered.map(n=>v.a.get(n)||0);const C=arr(objective),A=rows.map(r=>arr(r[0])),b=rows.map(r=>r[2]);
 const result={n:ordered.length,m:rows.length,C,A,b,signes:rows.map(r=>r[1]),type_optimisation:first[1].toLowerCase().startsWith('max')?'MAX':'MIN',methode:'auto'};if(!indexed)result.variables=ordered;return result;
}


function parseText(source){
 const fail=()=>{throw Error('Énoncé non reconnu ou incomplet. Vérifiez les données ou saisissez le programme linéaire.');};
 if(source.length>20000)fail();
 try{return parsePL(source);}catch{}
 const s=source.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[’‘]/g,"'").replace(/(\d),(\d)/g,'$1.$2');
 if(/\b(entier[es]*|integer|binary|binaire|non.lineaire|nonlinear)\b/.test(s))fail();
 const max=/\b(maximis\w*|maximiz\w*|maximum (?:profit|benefice|gain))\b/.test(s),min=/\b(minimis\w*|minimiz\w*|minimum (?:cost|cout))\b/.test(s);if(max===min)fail();
 const num='(\\d+(?:\\.\\d+)?)', names=[];
 const pair=s.match(/\b(?:produits?|products?|articles?|items?|types?)\s+([a-z][a-z0-9_-]*)\s+(?:et|and)\s+([a-z][a-z0-9_-]*)\b/);
 if(pair){names.push(pair[1],pair[2]);}else fail();
 if(names[0]===names[1])fail();
 const esc=x=>x.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 const name=i=>'\\b'+esc(names[i])+'\\b';
 const objwords='(?:benefice|profit|gain|marge|revenue|cout|cost|prix|rapporte|earns?|yields?)';
 const units='(?:da|dzd|euros?|eur|dollars?|usd|\\$|€)';
 const C=names.map((_,i)=>{const p=name(i), matches=[];for(const re of [new RegExp(num+'\\s*'+units+'\\s*(?:pour|for)\\s*(?:(?:le produit|product)\\s+)?'+p,'g'),new RegExp(p+'[^.!?;\\n]{0,75}?'+objwords+'[^.!?;\\n\\d]{0,35}'+num+'\\s*'+units,'g'),new RegExp(p+'[^.!?;\\n]{0,40}?'+num+'\\s*'+units,'g')]){for(const m of s.matchAll(re))matches.push(Number(m[1]));if(matches.length)break;}if(!matches.length||new Set(matches).size!==1)fail();return matches[0];});
 const A=[],b=[],signes=[], used=new Set();
 const resource='(?:heures?|hours?|minutes?|kg|kilogrammes?|kilograms?|litres?|liters?|metres?|meters?|unites?|units?)';
 const req='(?:necessite[nt]*|requiert|require[s]?|needs?|consomme[nt]*|uses?|utilise[nt]*)';
 const caps=[...s.matchAll(new RegExp('(?:dispose(?:nt)?\\s+de|has|have|available\\s*:|disponible\\s*:|capacite\\s+de|capacity\\s+of|limited\\s+to)\\s*'+num+'\\s*('+resource+')','g'))];
 const unitKey=u=>/^(heure|hour)/.test(u)?'hours':/^(minute)/.test(u)?'minutes':/^(kg|kilogram)/.test(u)?'kg':/^(litre|liter)/.test(u)?'liters':/^(metre|meter)/.test(u)?'meters':'units';
 function add(row,sign,rhs){if(!row.every(Number.isFinite)||!Number.isFinite(rhs)||row.every(v=>v===0))fail();if(A.some((a,i)=>JSON.stringify(a)===JSON.stringify(row)&&b[i]===rhs&&signes[i]===sign))fail();A.push(row);b.push(rhs);signes.push(sign);}
 for(const cap of caps){const key=unitKey(cap[2]);if(used.has(key))fail();used.add(key);const row=names.map((_,i)=>{const re=new RegExp(name(i)+'[^.!?;\\n]{0,55}?'+req+'[^.!?;\\n\\d]{0,25}'+num+'\\s*('+resource+')','g');const vals=[...s.matchAll(re)].filter(m=>unitKey(m[2])===key).map(m=>Number(m[1]));if(vals.length!==1)fail();return vals[0];});add(row,'<=',Number(cap[1]));}
 const total=new RegExp('(au maximum|au plus|at most|no more than|au minimum|au moins|at least|exactement|exactly)\\s*'+num+'\\s*(?:produits?|products?|articles?|items?|unites?|units?)\\b','g');
 for(const m of s.matchAll(total)){const after=s.slice(m.index+m[0].length);if(/^\s*(?:de|of)\s+/.test(after))fail();add([1,1],/minimum|moins|least/.test(m[1])?'>=':/exact/.test(m[1])?'=':'<=',Number(m[2]));}
 // Reject unaccounted resource requirements rather than silently omit them.
 for(const m of s.matchAll(new RegExp(req+'[^.!?;\\n\\d]{0,25}'+num+'\\s*('+resource+')','g'))){if(!used.has(unitKey(m[2])))fail();}
 if(!A.length||A.length>50)fail();
 return {n:2,m:A.length,C,A,b,signes,type_optimisation:max?'MAX':'MIN',methode:'auto'};
}

if(typeof module==='object'&&module.exports){module.exports={parsePL,parseText,FR,EN,PL};return;}
const root=document.querySelector('#v32-input');if(!root||root.dataset.mode==='choix')return;
const $=id=>document.getElementById(id),src=$('v32-source'),mode=root.dataset.mode,submit=$('v32-submit'),key='simplex_v32_input_'+mode;let current=null;const lang=()=>window.SimplexLanguage?.language||'fr';const canonical=s=>s.trim().replace(/[’‘]/g,"'").replace(/\s+/g,' ');const sub=n=>String(n).replace(/\d/g,d=>'₀₁₂₃₄₅₆₇₈₉'[Number(d)]);function equation(a){return a.map((v,i)=>v===0?'':`${v<0?'−':'+ '}${Math.abs(v)===1?'':Math.abs(v)}x${sub(i+1)}`).filter(Boolean).join(' ').replace(/^\+ /,'')||'0';}
function placeholder(){src.placeholder=lang()==='en'?(mode==='texte'?'Paste your problem statement here…':'Enter your linear program here…'):(mode==='texte'?'Collez votre énoncé ici…':'Saisissez votre programme linéaire ici…');}
let analyzedSource=null,analyzedModel=null;
function update(){current=null;let note='Saisissez un problème ou chargez un exemple.';if(src.value===analyzedSource&&analyzedModel){current=analyzedModel;note='Modèle IA : vérifiez toutes les données avant de continuer.';}else if(src.value.trim()){try{if(mode==='pl'){current=parsePL(src.value);note='Modèle reconnu. Vérifiez les données avant de continuer.';}else {try{current=parsePL(src.value);note='Modèle reconnu. Vérifiez les données avant de continuer.';}catch{current=parseText(src.value);note='Aperçu local provisoire : vérifiez toutes les contraintes ou utilisez l’analyse IA.';}}}catch(e){note=e.message;}}$('v32-sense').textContent=current?(current.type_optimisation==='MAX'?'Maximisation':'Minimisation'):'—';$('v32-n').textContent=current?.n??'—';$('v32-m').textContent=current?.m??'—';if(mode==='texte'){$('v32-objective').textContent=current?`${current.type_optimisation==='MAX'?'Max':'Min'} Z = ${equation(current.C)}`:'—';$('v32-constraints').textContent=current?current.A.map((a,i)=>equation(a)+' '+current.signes[i].replace('<=','≤').replace('>=','≥')+' '+current.b[i]).join('\n'):'—';$('v32-conditions').textContent=current?Array.from({length:current.n},(_,i)=>'x'+sub(i+1)).join(', ')+' ≥ 0':'—';}else $('v32-lines').textContent=src.value.split('\n').map((_,i)=>i+1).join('\n');$('v32-preview-note').textContent=note+(current?.variables?.length?' '+current.variables.map((v,i)=>'x'+sub(i+1)+' = '+v).join(' ; '):'');submit.disabled=!current;if($('v32-edit-model'))$('v32-edit-model').disabled=!current;try{sessionStorage.setItem(key,src.value);}catch{}}
try{src.value=sessionStorage.getItem(key)||'';}catch{}src.addEventListener('input',()=>{analyzedSource=null;analyzedModel=null;update();});src.addEventListener('scroll',()=>{if($('v32-lines'))$('v32-lines').scrollTop=src.scrollTop;});$('v32-example').addEventListener('click',()=>{src.value=mode==='pl'?PL:lang()==='en'?EN:FR;update();src.focus();});$('v32-clear').addEventListener('click',()=>{src.value='';update();src.focus();});$('v32-format')?.addEventListener('click',()=>{$('v32-format-panel').scrollIntoView({block:'nearest',behavior:'smooth'});$('v32-format-panel').setAttribute('tabindex','-1');$('v32-format-panel').focus({preventScroll:true});});window.addEventListener('simplex-language-change',placeholder);submit.addEventListener('click',()=>{if(!current)return;if(mode==='texte'&&!confirm(lang()==='en'?'Confirm that all coefficients and constraints match your statement.':'Confirmez que tous les coefficients et contraintes correspondent à votre énoncé.'))return;try{sessionStorage.setItem('simplex_problem',JSON.stringify(current));sessionStorage.removeItem('simplex_result');sessionStorage.removeItem('simplex_draft');location.href='/standard';}catch{$('v32-preview-note').textContent='Stockage du navigateur saturé. Réduisez la taille du problème.';}});$('v32-edit-model')?.addEventListener('click',()=>{if(!current)return;const model=[`${current.type_optimisation} Z = ${equation(current.C)}`,...current.A.map((a,i)=>equation(a)+' '+current.signes[i]+' '+current.b[i])].join('\n');try{sessionStorage.setItem('simplex_v32_input_pl',model);location.href='/nouveau?mode=pl';}catch{}});const ai=$('v32-ai-analyze');if(ai)ai.addEventListener('click',async()=>{const text=src.value;if(!text.trim())return;const en=lang()==='en';if(!confirm(en?'Send this statement to the configured external AI service for analysis?':'Envoyer cet énoncé au service IA externe configuré pour analyse ?'))return;ai.disabled=true;submit.disabled=true;if($('v32-edit-model'))$('v32-edit-model').disabled=true;$('v32-preview-note').textContent=en?'Analyzing…':'Analyse en cours…';try{const r=await api('/api/simplex/analyser-v32','POST',{texte:text});if(src.value!==text)return;analyzedSource=text;analyzedModel=r;update();}catch(e){if(src.value===text){update();$('v32-preview-note').textContent=e.message;}}finally{ai.disabled=false;submit.disabled=!current;if($('v32-edit-model'))$('v32-edit-model').disabled=!current;}});window.addEventListener('simplex-language-change',()=>{if(ai)ai.textContent=lang()==='en'?'Analyze statement with AI':'Analyser l’énoncé avec IA';});if(ai&&lang()==='en')ai.textContent='Analyze statement with AI';placeholder();update();
})();

// V32_GENERAL_INPUT
