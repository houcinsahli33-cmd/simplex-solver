'use strict';
const $=s=>document.querySelector(s), E=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e;};
const svgNS='http://www.w3.org/2000/svg';
function svgNode(tag,attrs={}){const e=document.createElementNS(svgNS,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,String(v)));return e;}
function icon(name){const e=svgNode('svg',{class:'ui-icon',viewBox:'0 0 24 24','aria-hidden':'true'}),u=svgNode('use',{href:'/static/images/icons.svg#'+name});e.append(u);return e;}
function iconButton(name,label,fn,cls='secondary'){const b=button('',fn,cls);b.append(icon(name));b.title=label;b.setAttribute('aria-label',label);return b;}
const page=document.body.dataset.page, connected=document.body.dataset.connected==='1'; let token='', precision=4;
const fmt=v=>v===null||v===undefined?'—':typeof v==='number'?Number(v.toFixed(precision)).toLocaleString('fr-FR',{maximumFractionDigits:precision}):String(v);
const methodNames={auto:'Automatique',classique:'Simplexe classique',grand_m:'Grand M symbolique',deux_phases:'Deux phases'};
function msg(t,error=false){const m=$('#message');m.hidden=false;m.className='notice '+(error?'error':'');m.textContent=t;window.scrollTo({top:0,behavior:'smooth'});}
async function api(url,method='GET',data){if(method!=='GET'&&!token){const r=await fetch('/api/auth/csrf');if(!r.ok)throw Error('Session indisponible.');token=(await r.json()).csrf_token;}const r=await fetch(url,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':token,'X-Simplex-Language':window.SimplexLanguage?.language||'fr'},body:data===undefined?undefined:JSON.stringify(data)});const o=await r.json().catch(()=>({message:'Réponse du serveur indisponible.'}));if(!r.ok)throw Error(o.message||o.erreur||'Erreur '+r.status);if(o.csrf_token)token=o.csrf_token;return o;}
const safe=fn=>async(...args)=>{try{await fn(...args);}catch(e){msg(e.message||String(e),true);}};
function bind(form,fn){if(!form)return;form.addEventListener('submit',safe(async e=>{e.preventDefault();const b=form.querySelector('button:not([type=button]):not([type=reset])')||document.querySelector('button[form="'+form.id+'"]');if(b)b.disabled=true;try{await fn(Object.fromEntries(new FormData(form)),form);}finally{if(b)b.disabled=false;}}));}
const button=(t,fn,cls='secondary')=>{const b=E('button',t,cls);b.type='button';b.addEventListener('click',safe(fn));return b;};
function table(headers,rows,opts={}){const wrap=E('div',undefined,'tablewrap'),t=E('table'),h=E('thead'),hr=E('tr');headers.forEach(x=>hr.append(E('th',x)));h.append(hr);t.append(h);const body=E('tbody');rows.forEach((row,i)=>{const tr=E('tr');if(opts.objective!==undefined&&i>=opts.objective)tr.className='objective';row.forEach((v,j)=>{const td=E('td');if(v instanceof Node)td.append(v);else if(headers[j]==='Statut'&&['actif','bloque','en_attente','publie','brouillon'].includes(v)){td.append(E('span',({actif:'Actif',bloque:'Bloqué',en_attente:'En attente',publie:'Publié',brouillon:'Brouillon'})[v],'status-chip '+v));}else td.textContent=fmt(v);if(opts.entrante===j-1)td.classList.add('enter');if(opts.entrante===j-1&&opts.sortante===i)td.classList.add('pivot');tr.append(td);});body.append(tr);});t.append(body);wrap.append(t);return wrap;}
function store(k,v){try{sessionStorage.setItem(k,JSON.stringify(v));}catch{throw Error('Stockage du navigateur saturé. Réduisez la taille du problème.');}}
function read(k){try{return JSON.parse(sessionStorage.getItem(k));}catch{return null;}}
function problem(){return read('simplex_problem');}
let currentResult=null;
async function run(p){const r=await api('/api/simplex/resoudre','POST',p);store('simplex_problem',p);try{store('simplex_result',r);}catch{const small={...r,graphique:null,vues_graphiques:null};try{store('simplex_result',small);}catch{sessionStorage.removeItem('simplex_result');}}return r;}
async function result(){if(currentResult)return currentResult;let r=read('simplex_result');if(!r){const p=problem();if(!p||!p.C)throw Error('Créez d’abord un problème et saisissez ses coefficients.');r=await run(p);}return currentResult=r;}
function equation(a,names){return a.map((v,i)=>`${i&&v>=0?'+ ':i?'− ':v<0?'− ':''}${fmt(Math.abs(v))} ${names[i]}`).join(' ');}
function original(p){const n=p.C.map((_,i)=>'x'+(i+1));const e=E('div');e.append(E('div',`${p.type_optimisation} Z = ${equation(p.C,n)}`,'mathline'));p.A.forEach((a,i)=>e.append(E('div',`${equation(a,n)} ${p.signes[i].replace('<=','≤').replace('>=','≥')} ${fmt(p.b[i])}`,'mathline')));e.append(E('p','x ≥ 0'));return e;}
function field(n,value,label,cls){const e=E('input');e.type='number';e.step='any';e.required=true;e.value=value??0;e.setAttribute('aria-label',label);if(cls)e.className=cls;return e;}
// Public workflow: the five stages use real solver data, not screenshot values.
const subDigits='₀₁₂₃₄₅₆₇₈₉';
const subName=s=>String(s).replace(/\d/g,d=>subDigits[Number(d)]);
const sample={C:[12,8],A:[[4,4],[6,3],[2,6]],b:[1400,1800,1800],signes:['<=','<=','<='],type_optimisation:'MAX',methode:'auto'};
const variableNames=n=>Array.from({length:n},(_,i)=>'x'+(i+1));
function mathTerms(a,names){let list=[];a.forEach((v,i)=>{if(v===0)return;const num=fmt(Math.abs(v));list.push((list.length?(v<0?' − ':' + '):v<0?'−':'')+(Math.abs(v)===1?'':num)+subName(names[i]));});return list.join('')||'0';}
function mathCard(p,standard){const root=E('div',undefined,'math-model');const obj=E('div',undefined,'math-objective'),label=E('span',p.type_optimisation==='MIN'?'Minimiser':'Maximiser','math-label');obj.append(label,E('div','Z = '+mathTerms(p.C,variableNames(p.C.length)),'math-expression'));root.append(obj);const cons=E('div',undefined,'math-constraints'),exp=E('div',undefined,'math-expression');cons.append(E('span','Sous contraintes','math-label'));if(standard){standard.tableau.forEach(row=>exp.append(E('div',mathTerms(row.slice(0,-1),standard.noms)+' = '+fmt(row.at(-1)))));exp.append(E('div',standard.noms.map(subName).join(', ')+' ≥ 0'));}else{p.A.forEach((a,i)=>exp.append(E('div',mathTerms(a,variableNames(p.C.length))+' '+p.signes[i].replace('<=','≤').replace('>=','≥')+' '+fmt(p.b[i]))));exp.append(E('div',variableNames(p.C.length).map(subName).join(', ')+' ≥ 0'));}cons.append(exp);root.append(cons);return root;}
function showInfo(kind){const d=E('dialog'),texts={privacy:['Confidentialité','Les calculs publics sont effectués sans compte. Les données du problème restent dans le navigateur pendant la session. Les exercices enregistrés dans un espace personnel sont associés à votre compte. Les données d’authentification sont traitées par le serveur.'],terms:['Conditions d’utilisation','Simplex Solver est un outil pédagogique de programmation linéaire. Vérifiez les données et les résultats avant tout usage professionnel. Utilisez le service sans surcharger le serveur.']};const [t,desc]=texts[kind];d.append(E('h2',t),E('p',desc),button('Fermer',()=>d.close(),'v4-secondary'));document.body.append(d);d.addEventListener('close',()=>d.remove());d.showModal();}
function clearProblem(){sessionStorage.removeItem('simplex_problem');sessionStorage.removeItem('simplex_result');sessionStorage.removeItem('simplex_draft');}
function configured(){const p=problem()||{};return {n:p.n||p.C?.length||2,m:p.m||p.A?.length||3,type_optimisation:p.type_optimisation||'MAX',methode:p.methode||'auto',...p};}
function setupConfiguration(){/* V32_50_CONTROLS */for(const id of ['n','m']){const el=document.getElementById(id);if(el)el.max='50';}const p=configured();$('#n').value=p.n;$('#m').value=p.m;$('#new-form').elements.sens.value=p.type_optimisation;function update(){const d=Object.fromEntries(new FormData($('#new-form'))),n=Number($('#n').value),m=Number($('#m').value),root=$('#config-preview');root.replaceChildren();if(n===2&&m===3){root.append(mathCard({...sample,type_optimisation:d.sens}));root.append(E('p','Exemple illustratif','result-meta'));}else{root.append(E('div',(d.sens==='MIN'?'Minimiser':'Maximiser')+' Z = '+(n<=4?variableNames(n).map((x,i)=>'c'+subName(String(i+1))+subName(x)).join(' + '):'∑ cⱼxⱼ'),'math-expression'),E('p',`${n} variable(s) de décision · ${m} contrainte(s)`,'result-meta'),E('p','Les coefficients seront saisis à l’étape suivante.'));}}
 $('#new-form').addEventListener('input',update);$('#new-form').addEventListener('change',update);update();bind($('#new-form'),async d=>{const n=Number($('#n').value),m=Number($('#m').value);const old=problem()||{};const next={...old,n,m,type_optimisation:d.sens,methode:old.methode||'auto'};if(old.C){next.C=Array.from({length:n},(_,j)=>old.C[j]??0);next.A=Array.from({length:m},(_,i)=>Array.from({length:n},(_,j)=>old.A?.[i]?.[j]??0));next.b=Array.from({length:m},(_,i)=>old.b?.[i]??0);next.signes=Array.from({length:m},(_,i)=>old.signes?.[i]??'<=');}store('simplex_problem',next);sessionStorage.removeItem('simplex_result');location.href='/modelisation';});}
function setupPublicModel(){const p=configured(),n=p.n,m=p.m,form=$('#model-form'),target=$('#objective'),rows=$('#constraints');$('#problem-title').value=p.titre||'Mon problème';$('#model-sense').value=p.type_optimisation;target.append(E('b','Z ='));for(let j=0;j<n;j++){const t=E('span',undefined,'term');if(j)t.append(E('span','+'));t.append(field(j,p.C?.[j],`Objectif x${j+1}`),E('span',subName('x'+(j+1))));target.append(t);}
 function renumber(){[...rows.children].forEach((row,i)=>{row.firstElementChild.textContent=subName('C'+(i+1));row.querySelectorAll('.coef').forEach((e,j)=>e.setAttribute('aria-label',`Contrainte ${i+1}, coefficient x${j+1}`));row.querySelector('.rhs').setAttribute('aria-label',`Contrainte ${i+1}, second membre`);});}
 function collect(){return {C:[...target.querySelectorAll('input')].map(e=>Number(e.value)),A:[...rows.children].map(r=>[...r.querySelectorAll('.coef')].map(e=>Number(e.value))),b:[...rows.children].map(r=>Number(r.querySelector('.rhs').value)),signes:[...rows.children].map(r=>r.querySelector('select').value),type_optimisation:$('#model-sense').value,methode:p.methode||'auto',titre:$('#problem-title').value||'Mon problème',n,m:rows.children.length};}
 function refresh(persist=true){renumber();const data=collect(),valid=form.checkValidity()&&[...data.C,...data.A.flat(),...data.b].every(x=>Number.isFinite(x)&&Math.abs(x)<=1e12);$('#model-preview').replaceChildren(mathCard(data));const status=$('#model-valid');status.classList.toggle('invalid',!valid);const content=E('div');content.append(E('strong',valid?'Le modèle est valide.':'Vérifiez les coefficients.'),E('p',valid?'Vous pouvez passer à l’étape suivante (forme standard).':'Les nombres doivent être finis et les champs remplis.'));status.replaceChildren(content);$('#solve').disabled=!valid;if(persist){sessionStorage.removeItem('simplex_result');if(valid)store('simplex_problem',data);}}
 function add(a=[],s='<=',b=0){const row=E('div',undefined,'constraint');row.append(E('span','C','constraint-index'));for(let j=0;j<n;j++){const t=E('span',undefined,'term');if(j)t.append(E('span','+'));t.append(field(j,a[j],`Contrainte x${j+1}`,'coef'),E('span',subName('x'+(j+1))));row.append(t);}const select=E('select');select.setAttribute('aria-label','Signe');for(const v of ['<=','>=','=']){const o=E('option',v.replace('<=','≤').replace('>=','≥'));o.value=v;select.append(o);}select.value=s;row.append(select,field(0,b,'Second membre','rhs'),iconButton('trash','Supprimer cette contrainte',()=>{if(rows.children.length<=1){msg('Une contrainte au minimum.',true);return;}row.remove();refresh();},'danger'));rows.append(row);}
 for(let i=0;i<m;i++)add(p.A?.[i],p.signes?.[i],p.b?.[i]);$('#add-row').onclick=()=>{if(rows.children.length>=50){msg('50 contraintes au maximum.',true);return;}add();refresh();};$('#clear-model').onclick=()=>{if(!confirm(window.SimplexLanguage?.translate('Effacer les coefficients saisis ?') || 'Effacer les coefficients saisis ?'))return;form.querySelectorAll('input[type=number]').forEach(e=>e.value='0');rows.querySelectorAll('select').forEach(e=>e.value='<=');refresh();};form.addEventListener('input',()=>refresh());form.addEventListener('change',()=>refresh());refresh(false);bind(form,async()=>{const data=collect();if(!form.checkValidity())return;sessionStorage.removeItem('simplex_result');store('simplex_problem',data);location.href='/standard';});}
function v32Metrics(root,r,isStandard=false){if(!root||root.querySelector('[data-v32-metrics]'))return;const p=problem();if(!p?.C)return;const row=E('p',undefined,'result-meta');row.dataset.v32Metrics='1';const entries=[['Variables','Variables',p.C.length],['Contraintes','Constraints',p.b.length]];if(!isStandard&&Number.isFinite(r.pivots))entries.push(['Pivots','Pivots',r.pivots]);const seconds=isStandard?r.temps_standard:r.temps_execution;if(Number.isFinite(seconds)&&seconds>=0)entries.push([isStandard?'Temps de mise en forme standard':'Temps d’exécution (calcul, hors graphiques)',isStandard?'Standard form time':'Execution time (calculation, excluding graphs)',seconds]);const render=()=>{const en=window.SimplexLanguage?.language==='en';row.replaceChildren();entries.forEach(([fr,eng,v],i)=>{if(i)row.append(document.createTextNode(' · '));const label=E('span',en?eng:fr);const value=E('strong',typeof v==='number'&&i===entries.length-1&&Number.isFinite(seconds)?(seconds<1?new Intl.NumberFormat(en?'en':'fr',{maximumFractionDigits:3}).format(seconds*1000)+' ms':new Intl.NumberFormat(en?'en':'fr',{maximumFractionDigits:3}).format(seconds)+' s'):String(v));row.append(label,document.createTextNode(' : '),value);});};render();root.append(row);window.addEventListener('simplex-language-change',render);}
function displayStandard(r){const p=problem();$('#standard-original').replaceChildren(mathCard(p));$('#standard-equations').replaceChildren(mathCard(p,r.standard));const s=r.standard,rows=$('#introduced');rows.replaceChildren();const extras=s.noms.slice(p.C.length);for(const name of extras){const type=name.startsWith('a')?'variable artificielle':name.startsWith('e')?'variable de surplus':'variable d’écart';rows.append(E('p',`${subName(name)} : ${type} (${subName('C'+name.slice(1))})`));}if(!extras.length)rows.append(E('p','Aucune variable supplémentaire.'));rows.append(E('p','Base : '+s.base.map(j=>subName(s.noms[j])).join(', ')));v32Metrics(rows,r,true);$('#method').value=p.methode||'auto';if(s.artificielles.length){$('#method').querySelector('[value=classique]').disabled=true;if(p.methode==='classique')$('#method').value='auto';}$('#next-resolution').onclick=safe(async()=>{const b=$('#next-resolution'),method=$('#method').value;b.disabled=true;try{if(method!==p.methode){store('simplex_problem',{...p,methode:method});sessionStorage.removeItem('simplex_result');}location.href='/resolution';}finally{b.disabled=false;}});}
function cbValue(p,s,j){const name=s.noms[j];if(s.phase==='Nettoyage')return '—';if(s.phase.toLowerCase().includes('phase i')&&!s.phase.toLowerCase().includes('phase ii'))return name.startsWith('a')?-1:0;if(name.startsWith('a')&&s.phase.toLowerCase().includes('grand'))return '−M';if(name.startsWith('x'))return (p.type_optimisation==='MIN'?-1:1)*p.C[Number(name.slice(1))-1];return 0;}
function iterationTable(s,{ratios=true}={}){const p=problem(),headers=['Base','Cᴮ',...s.noms.map(subName),'b'];if(ratios)headers.push('θ');const rows=s.tableau.map((a,k)=>{const basic=k<s.base.length,values=[basic?subName(s.noms[s.base[k]]):(s.objectifs[k-s.base.length]==='Z transforme'?(p.type_optimisation==='MAX'?'Z':'−Z'):s.objectifs[k-s.base.length]||'Z'),basic?cbValue(p,s,s.base[k]):'—',...a];if(ratios)values.push(basic&&s.rapports?(s.rapports[k]===null?'∞':s.rapports[k]):'—');return values;});const wrap=table(headers,rows,{objective:s.base.length});const tr=wrap.querySelectorAll('tbody tr');if(s.entrante!==null&&s.entrante!==undefined){tr.forEach(row=>row.children[s.entrante+2]?.classList.add('enter'));if(s.sortante!==null&&s.sortante!==undefined){tr[s.sortante]?.children[s.entrante+2]?.classList.add('pivot');if(ratios)tr[s.sortante]?.lastElementChild.classList.add('ratio-min');}}return wrap;}
function displayIterations(r){const tabs=$('#iteration-tabs'),root=$('#iteration-content'),detail=$('#iteration-detail'),note=$('#iteration-note'),controls=$('#iteration-controls'),h=r.historique;v32Metrics(note.parentElement,r);if(!h.length){root.append(E('p',r.message));return;}function draw(i){const s=h[i];root.replaceChildren(iterationTable(s));detail.replaceChildren();[...tabs.children].forEach((b,j)=>{b.classList.toggle('active',i===j);b.setAttribute('aria-selected',String(i===j));});const enter=s.entrante!=null?s.noms[s.entrante]:null,leave=s.sortante!=null?s.noms[s.base[s.sortante]]:null;for(const [t,v,c] of [['Variable entrante :',enter?subName(enter):'—',''],['Variable sortante :',leave?subName(leave):'—',''],['Élément pivot :',fmt(s.pivot),'pivot-value']]){const line=E('div',undefined,'v4-detail-row');line.append(E('span',t),E('b',v,c));detail.append(line);}detail.append(E('hr',undefined,'v4-detail-rule'),E('h3','Calcul du rapport (θ)'));if(s.rapports&&enter){const rt=table(['Ligne','b',subName('a'+(s.entrante+1)),'θ = b / a'],s.base.map((j,k)=>[subName(s.noms[j]),s.tableau[k].at(-1),s.tableau[k][s.entrante],s.rapports[k]===null?'∞':fmt(s.rapports[k])+(s.sortante===k?' (min)':'')]));if(s.sortante!=null)rt.querySelectorAll('tbody tr')[s.sortante]?.classList.add('ratio-row');detail.append(rt);}else detail.append(E('p',s.note||'Aucun pivot à calculer pour ce tableau.'));note.textContent=`${s.phase} · Tableau ${i} : `+(s.note||(enter?'Choix de la variable entrante et de la variable sortante.':'Fin du tableau.'))+(r.type_optimisation==='MIN'?' Le moteur maximise l’objectif opposé.':'');controls.replaceChildren();for(const [t,j,disabled,cls] of [['⏮ Première',0,i===0,'v4-secondary'],['‹ Précédente',i-1,i===0,'v4-secondary'],['Suivante ›',i+1,i===h.length-1,'v4-primary'],['Dernière ⏭',h.length-1,i===h.length-1,'v4-secondary']]){const b=button(t,()=>draw(j),cls);b.disabled=disabled;controls.append(b);}}
 h.forEach((s,i)=>{const b=button('Itération '+i+(i===h.length-1?' (Finale)':''),()=>draw(i),'tab');b.setAttribute('role','tab');tabs.append(b);});tabs.setAttribute('role','tablist');draw(0);}
function displayResults(r){const ok=r.statut==='optimal',summary=$('#solution-summary'),final=$('#final-table'),interp=$('#interpretation'),graph=$('#result-graph');const status=E('div',undefined,'v4-status'+(ok?'':' invalid'));const label={non_borne:'Problème non borné',irrealisable:'Problème irréalisable',methode_incompatible:'Méthode incompatible',erreur_numerique:'Erreur numérique',limite_iterations:'Limite des itérations atteinte'};status.append(E('strong',ok?'Solution optimale trouvée':label[r.statut]||r.statut));if(!ok)summary.closest('.v4-card').querySelector('.v4-card-head').lastChild.textContent=' État de la résolution';summary.append(status);v32Metrics(summary,r);if(ok){const grid=E('div',undefined,'v4-result-values');grid.append(E('div',(r.type_optimisation==='MIN'?'Z min':'Z max')+' = '+fmt(r.z)));r.x.forEach((v,i)=>grid.append(E('div',subName('x'+(i+1))+' = '+fmt(v))));summary.append(grid);interp.append(E('p',`La valeur optimale de la fonction objectif est ${fmt(r.z)}.`,'checkline'));r.x.forEach((v,i)=>interp.append(E('p',`Valeur de ${subName('x'+(i+1))} : ${fmt(v)}.`,'checkline')));interp.append(E('p','Les contraintes sont respectées et la solution est optimale.','checkline'));if(r.solutions_multiples===null)interp.append(E('p','Unicité de la solution : indéterminée.'));if(r.solutions_multiples)interp.append(E('p','Plusieurs solutions optimales existent.','checkline'));if(r.autre_solution)interp.append(E('p','Autre optimum : '+r.autre_solution.map(fmt).join(' ; ')));}else{interp.append(E('p',r.message||'Aucune solution optimale disponible.'));if(r.rayon)interp.append(E('p','Direction non bornée : '+r.rayon.map(fmt).join(' ; ')));}
 summary.append(E('p',`${methodNames[r.methode]} · ${r.pivots} pivot(s)${r.degenerescence?' · Dégénérescence rencontrée':''}`,'result-meta'));if(r.historique?.length)final.append(iterationTable(r.historique.at(-1),{ratios:false}));else final.append(E('p','Aucun tableau final disponible.'));renderPremiumGraph(graph,r,true);$('#export-pdf').onclick=safe(downloadPDF);if($('#save-result'))$('#save-result').onclick=safe(async()=>{const b=$('#save-result');b.disabled=true;try{msg((await api('/api/historique','POST',problem())).message);}finally{b.disabled=false;}});}
// V5: graph presentation shared by the two public pages.
function premiumLegend(items,r){
 const legend=E('section',undefined,'premium-legend');legend.append(E('h3','Légende'));
 for(const l of items||[]){
  const line=E('div',undefined,'premium-legend-line'),sw=svgNode('svg',{viewBox:'0 0 28 16',width:28,height:16,'aria-hidden':'true'}),c=/^#[0-9a-f]{6}$/i.test(l.couleur)?l.couleur:'#7428e8';
  if(l.type==='zone')sw.append(svgNode('rect',{x:2,y:2,width:24,height:12,rx:2,fill:c,'fill-opacity':.32,stroke:c}));
  else if(l.type==='segment'){sw.append(svgNode('line',{x1:3,x2:25,y1:8,y2:8,stroke:c,'stroke-width':9,'stroke-opacity':.24,'stroke-linecap':'round'}),svgNode('line',{x1:3,x2:25,y1:8,y2:8,stroke:c,'stroke-width':4,'stroke-linecap':'round'}));}
  else if(l.type==='point')sw.append(svgNode('circle',{cx:14,cy:8,r:5,fill:c,stroke:'#fff','stroke-width':1.5}));
  else sw.append(svgNode('line',{x1:1,x2:27,y1:8,y2:8,stroke:c,'stroke-width':2.4,'stroke-linecap':'round','stroke-dasharray':l.type==='tirets'?'5 4':'none'}));
  line.append(sw,E('span',l.label.replace(/([xs])([0-9]+)/g,(_,a,b)=>a+subName(b)).replace(/<=/g,'≤').replace(/>=/g,'≥')));legend.append(line);
 }

 return legend;
}

// V324: visual panels only, all values come from the current solved model.
function v324Panels(legend,items,p,r){
 const en=window.SimplexLanguage?.language==='en', tr=(fr,eng)=>en?eng:fr;
 const rows=Array.from(legend.querySelectorAll('.premium-legend-line'));
 const active=[],other=[],special=[];
 const optimal=r?.statut==='optimal'&&Array.isArray(r.x);
 rows.forEach((row,i)=>{
  const match=String(items[i]?.label||'').match(/^C(\d+)\s*:/);
  if(!match){special.push(row);return;}
  const j=Number(match[1])-1,a=p.A[j],b=Number(p.b[j]);
  const lhs=optimal&&Array.isArray(a)?a.reduce((acc,v,k)=>acc+Number(v)*Number(r.x[k]),0):NaN;
  const binding=Number.isFinite(lhs)&&Number.isFinite(b)&&Math.abs(lhs-b)<=1e-7*Math.max(1,Math.abs(lhs),Math.abs(b));
  (binding?active:other).push(row);
 });
 const copy=rows=>rows.map(row=>row.cloneNode(true));
 const key=E('section',undefined,'v324-key');key.append(E('h3',tr('Légende','Legend')));
 const keyList=E('div',undefined,'v324-key-list');keyList.tabIndex=0;
 keyList.append(...copy(special),...copy(active),...copy(other));key.append(keyList);
 const side=E('aside',undefined,'v324-side');
 const summary=E('section',undefined,'v324-card');
 summary.append(E('h3',tr('Résumé du problème','Problem summary')));
 const obj=p.C.map((v,i)=>({v:Number(v),i})).filter(o=>o.v!==0).map((o,i)=>`${i?(o.v<0?' − ':' + '):(o.v<0?'−':'')}${Math.abs(o.v)===1?'':fmt(Math.abs(o.v))}${subName('x'+(o.i+1))}`).join('')||'0';
 const dl=E('dl',undefined,'v324-summary');
 const sense=(p.type_optimisation||r.type_optimisation)==='MIN'?'Min':'Max';
 const stats=[[tr('Fonction objectif','Objective function'),sense+' Z = '+obj],[tr('Variables','Variables'),p.C.length],[tr('Contraintes','Constraints'),p.A.length],[tr('Contraintes actives','Binding constraints'),optimal?active.length:'—']];
 for(const [name,value] of stats){dl.append(E('dt',name),E('dd',String(value)));}summary.append(dl);
 const constraints=E('section',undefined,'v324-card v324-constraints');
 const head=E('h3',tr('Contraintes','Constraints'));head.append(E('span',String(p.A.length),'v324-count'));constraints.append(head);
 const group=(label,entries,open,cls)=>{
  const d=E('details',undefined,'v324-group '+cls);d.open=open;
  d.append(E('summary',label+' ('+entries.length+')'));
  const list=E('div',undefined,'v324-list');list.tabIndex=0;list.append(...copy(entries));d.append(list);return d;
 };
 const aa=group(tr('Contraintes actives','Binding constraints'),active,true,'v324-active');
 const oo=group(tr('Autres contraintes','Other constraints'),other,false,'');
 if(optimal)constraints.append(aa);constraints.append(oo);
 const toggle=E('button',tr('Voir les '+p.A.length+' contraintes','View all '+p.A.length+' constraints'),'v324-toggle');toggle.type='button';toggle.setAttribute('aria-expanded','false');
 toggle.addEventListener('click',()=>{const open=!oo.open;oo.open=open;if(optimal)aa.open=true;toggle.setAttribute('aria-expanded',String(open));toggle.textContent=open?tr('Réduire les contraintes','Collapse constraints'):tr('Voir les '+p.A.length+' contraintes','View all '+p.A.length+' constraints');});
 oo.addEventListener('toggle',()=>{toggle.setAttribute('aria-expanded',String(oo.open));toggle.textContent=oo.open?tr('Réduire les contraintes','Collapse constraints'):tr('Voir les '+p.A.length+' contraintes','View all '+p.A.length+' constraints');});
 constraints.append(toggle);side.append(summary,constraints);
 return {key,side};
}

// V325: interactive orthographic view of the server-computed clipped polyhedron.
function v325View(plot,g){
 const en=window.SimplexLanguage?.language==='en', tr=(a,b)=>en?b:a;
 const wrap=E('div',undefined,'v325-view');const controls=E('div',undefined,'v325-tools');
 const svg=svgNode('svg',{viewBox:'0 0 640 530',role:'img','aria-label':tr('Domaine admissible en trois dimensions','Three-dimensional feasible region')});
 svg.classList.add('v325-svg');svg.setAttribute('tabindex','0');
 let az=-.92,el=.48,zoom=1,drag=null;
 const reset=()=>{az=-.92;el=.48;zoom=1;draw();};
 const ctl=(glyph,label,fn)=>{const b=button('',fn,'v325-tool');b.append(v327Icon(glyph));b.type='button';b.title=label;b.setAttribute('aria-label',label);controls.append(b);return b;};
 ctl('reset',tr('Réinitialiser la vue','Reset view'),reset);
 ctl('plus',tr('Zoom avant','Zoom in'),()=>{zoom=Math.min(2.5,zoom*1.15);draw();});
 ctl('minus',tr('Zoom arrière','Zoom out'),()=>{zoom=Math.max(.55,zoom/1.15);draw();});
 ctl('full',tr('Plein écran','Fullscreen'),()=>v327Fullscreen(wrap));
 wrap.append(controls,svg);plot.prepend(wrap);
 const project=p=>{const [x,y,z]=p.map(v=>v-.5),a=x*Math.cos(az)-y*Math.sin(az),b=x*Math.sin(az)+y*Math.cos(az);return [320+a*345*zoom,265-(z*Math.cos(el)-b*Math.sin(el))*345*zoom,b*Math.cos(el)+z*Math.sin(el)];};
 const add=(name,attrs,text)=>{const el=svgNode(name,attrs);if(text!==undefined)el.textContent=text;svg.append(el);return el;};
 const line=(a,b,color='#d9cfee',width=1,dash)=>{const p=project(a),q=project(b);add('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:color,'stroke-width':width,...(dash?{'stroke-dasharray':dash}:{})});};
 const dot=(p,color,r=3)=>{const q=project(p);add('circle',{cx:q[0],cy:q[1],r,fill:color,stroke:'#fff','stroke-width':1.3});};
 const label=(p,text,dx=0,dy=0)=>{const q=project(p);add('text',{x:q[0]+dx,y:q[1]+dy,fill:'#171438','font-size':13,'text-anchor':'middle'},text);};
 function draw(){
  svg.replaceChildren();
  for(let i=0;i<=5;i++){const t=i/5;line([t,0,0],[t,1,0]);line([0,t,0],[1,t,0]);line([0,0,t],[0,1,t]);line([0,t,0],[0,t,1]);line([0,0,t],[1,0,t]);line([t,0,0],[t,0,1]);}
  const faces=[...g.planes.map(p=>({points:p.points,color:p.color,alpha:.18})),...g.faces.map(p=>({points:p,color:'#7922e6',alpha:.37}))];
  faces.sort((a,b)=>depth(a)-depth(b));
  function depth(f){return f.points.reduce((s,p)=>s+project(p)[2],0)/Math.max(1,f.points.length);}
  for(const f of faces){if(f.points.length>=3)add('polygon',{points:f.points.map(p=>project(p).slice(0,2).join(',')).join(' '),fill:f.color,'fill-opacity':f.alpha,stroke:f.color,'stroke-width':1.25,'stroke-opacity':.75});else if(f.points.length===2)line(...f.points,f.color,2.5);else if(f.points.length===1)dot(f.points[0],f.color);}
  for(let k=0;k<3;k++){const end=[0,0,0];end[k]=1;line([0,0,0],end,'#151039',2);label(end,['x₁','x₂','x₃'][k],k===2?-15:16,k===2?-8:16);for(let j=1;j<=5;j++){const p=[0,0,0];p[k]=j/5;label(p,fmt(g.scale[k]*j/5),k===2?-20:0,k===2?3:16);}}
  label([0,0,0],'0',-10,15);for(const p of g.vertices)dot(p,'#7922e6',2.8);
  if(g.optimum){dot(g.optimum,'#7922e6',6);const q=project(g.optimum);const x=Math.max(8,Math.min(410,q[0]+22)),y=Math.max(8,Math.min(440,q[1]-78));add('line',{x1:q[0],y1:q[1],x2:x,y2:y+60,stroke:'#7922e6','stroke-width':2});add('rect',{x,y,width:220,height:70,rx:10,fill:'#f5ebff',stroke:'#7922e6','stroke-width':1.5});[tr('Solution optimale','Optimal solution'),'('+g.optimum.map((v,i)=>fmt(v*g.scale[i])).join(' ; ')+')','Z = '+fmt(g.z)].forEach((t,i)=>add('text',{x:x+110,y:y+19+i*20,'text-anchor':'middle',fill:'#5913cf','font-size':14,'font-weight':700},t));}
 }
 svg.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];svg.setPointerCapture(e.pointerId);});
 svg.addEventListener('pointermove',e=>{if(!drag)return;az+=(e.clientX-drag[0])*.008;el=Math.max(-1.35,Math.min(1.35,el+(e.clientY-drag[1])*.008));drag=[e.clientX,e.clientY];draw();});
 for(const event of ['pointerup','pointercancel','lostpointercapture'])svg.addEventListener(event,()=>{drag=null;});
 svg.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();az+=e.key==='ArrowRight'?.12:e.key==='ArrowLeft'?-.12:0;el=Math.max(-1.35,Math.min(1.35,el+(e.key==='ArrowUp'?.1:e.key==='ArrowDown'?-.1:0)));draw();});
 draw();return wrap;
}


// V327_GRAPH_CONTROLS
function v327Icon(kind){
 const svg=svgNode('svg',{viewBox:'0 0 24 24',width:22,height:22,fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'});
 const paths={reset:'M3 11a9 9 0 1 1 3 7 M3 4v7h7',plus:'M15 15l5 5 M7 10h6 M10 7v6',minus:'M15 15l5 5 M7 10h6',full:'M8 3H3v5 M16 3h5v5 M21 16v5h-5 M3 16v5h5'};
 if(kind==='plus'||kind==='minus')svg.append(svgNode('circle',{cx:10,cy:10,r:7}));
 svg.append(svgNode('path',{d:paths[kind]}));return svg;
}
function v327Fullscreen(el){
 if(document.fullscreenElement){document.exitFullscreen?.().catch(()=>{});return;}
 const fallback=()=>{el.classList.toggle('v327-full');};
 if(el.requestFullscreen)el.requestFullscreen().catch(fallback);else fallback();
}
function v327ImageControls(plot,im){
 const en=window.SimplexLanguage?.language==='en',tr=(a,b)=>en?b:a;
 const wrap=E('div',undefined,'v327-view'),tools=E('div',undefined,'v325-tools'),viewport=E('div',undefined,'v327-viewport');
 im.replaceWith(wrap);viewport.append(im);wrap.append(tools,viewport);let scale=1;
 const draw=()=>{im.style.width=scale>1?(scale*100)+'%':'';im.style.maxWidth=scale>1?'none':'';im.classList.toggle('v327-zoomed',scale>1);viewport.classList.toggle('v328-scrolling',scale>1);};
 const ctl=(kind,label,fn)=>{const b=button('',fn,'v325-tool');b.type='button';b.title=label;b.setAttribute('aria-label',label);b.append(v327Icon(kind));tools.append(b);};
 ctl('reset',tr('Réinitialiser','Reset'),()=>{scale=1;draw();viewport.scrollTo(0,0);});
 ctl('plus',tr('Zoom avant','Zoom in'),()=>{scale=Math.min(3,scale*1.25);draw();});
 ctl('minus',tr('Zoom arrière','Zoom out'),()=>{scale=Math.max(1,scale/1.25);draw();});
 ctl('full',tr('Plein écran','Fullscreen'),()=>v327Fullscreen(wrap));
}

function renderPremiumGraph(root,r,compact,options={}){
 const v=r.vues_graphiques||{};root.replaceChildren();root.classList.toggle('v325-has3d',!!v.domaine3d);
 if(!r.graphique){root.append(E('p','Graphique non disponible.'));return;}
 const tabs=E('div',undefined,'premium-tabs'),panel=E('div',undefined,'premium-panel');
 const modes=v.domaine3d&&v.geometrie3d?[['domaine3d',window.SimplexLanguage?.language==='en'?'Feasible region (3D)':'Domaine admissible (3D)'],['evolution','Évolution de Z']]:v.domaine?[['domaine','Domaine admissible'],['evolution','Évolution de Z']]:[['evolution','Évolution de Z']];
 let selected=modes.some(([mode])=>mode===options.initialMode)?options.initialMode:modes[0][0];
 const toolbar=E('div',undefined,'premium-tools');toolbar.append(tabs);root.append(toolbar,panel);
 const explanation=E('p',undefined,'premium-domain-note');explanation.setAttribute('role','status');root.append(explanation);
 function draw(mode){
  selected=mode;
  [...tabs.children].forEach(b=>{const active=b.dataset.mode===mode;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});
  const im=E('img',undefined,'premium-plot');im.src=v[mode]||r.graphique;im.alt=mode==='domaine'?'Domaine admissible et solution du problème':'Évolution de la fonction objectif';
  const plot=E('div',undefined,'premium-plot-frame');plot.append(im);panel.replaceChildren();panel.classList.toggle('has-legend',mode==='domaine'&&!!v.domaine);panel.append(plot);
  panel.classList.remove('v324-layout','v325-3d','v327-evolution');
  panel.classList.toggle('v327-compact',compact);
  if(mode!=='domaine3d')v327ImageControls(plot,im);
  if(mode==='domaine3d'&&v.geometrie3d){
   panel.classList.add('v324-layout','v325-3d');
   const g=v.geometrie3d, p=problem(), en=window.SimplexLanguage?.language==='en';
   const items=[...g.legend];
   if(g.vertices.length)items.unshift({label:en?'Visible feasible region':'Domaine admissible visible',couleur:'#7922e6',type:g.rank===1?'segment':g.rank===0?'point':'zone'});
   if(g.optimum)items.push({label:(en?'Optimal solution':'Solution optimale')+' ('+g.optimum.map((x,i)=>fmt(x*g.scale[i])).join(' ; ')+')',couleur:'#7922e6',type:'point'});
   im.remove();v325View(plot,g);
   if(p?.C&&p?.A){const legend=premiumLegend(items,r);if(compact){panel.classList.remove('v324-layout');panel.classList.add('has-legend');panel.append(legend);}else{const parts=v324Panels(legend,items,p,r);plot.append(parts.key);panel.append(parts.side);}}
  }
  if(mode==='domaine'&&v.domaine){
   const legend=premiumLegend(v.legende,r), p=problem();
   if(!compact&&p?.C&&p?.A){
    panel.classList.add('v324-layout');
    const parts=v324Panels(legend,v.legende||[],p,r);
    plot.append(parts.key); panel.append(parts.side);
   }else panel.append(legend);
  }
  if(mode==='evolution'&&!compact){
   const p=problem();
   if(p?.C&&p?.A){
    const items=p.A.map((a,i)=>({label:'C'+(i+1)+' : '+a.map((v,j)=>fmt(v)+' x'+(j+1)).join(' + ')+' '+(p.signes?.[i]||'?')+' '+fmt(p.b[i]),couleur:'#77718a',type:'ligne'}));
    const parts=v324Panels(premiumLegend(items,r),items,p,r);
    parts.side.querySelectorAll('.premium-legend-line svg').forEach(el=>el.remove());
    panel.classList.add('v324-layout','v327-evolution');panel.append(parts.side);
   }
  }
  const items=v.legende||[];
  let note='';
  if(mode==='domaine'){
   if(r.statut==='irrealisable')note='Aucun domaine admissible : les contraintes sont incompatibles.';
   else if(items.some(l=>l.type==='segment'))note='Le segment violet représente le domaine admissible visible. Il ne possède pas de surface à colorier.';
   else if(items.some(l=>l.label.startsWith('Point admissible')))note='Le domaine admissible visible est réduit à un point.';
   else if(items.some(l=>l.type==='zone'))note='La zone violette représente les points admissibles dans la fenêtre affichée.';
   else note='Aucun domaine admissible visible dans cette fenêtre.';
  }
  if(mode==='domaine3d')note=window.SimplexLanguage?.language==='en'?'Exact constraints within the displayed positive box. Drag to rotate. The window does not certify boundedness.':'Contraintes exactes dans la fenêtre positive affichée. Glissez pour tourner. La fenêtre ne prouve pas que le domaine est borné.';
  if(v.domaine3d)dl.href=mode==='domaine3d'?v.domaine3d:r.graphique;
  if(v.erreur3d)note=window.SimplexLanguage?.language==='en'?'3D display unavailable for this numerical range.':'Affichage 3D indisponible pour cette plage numérique.';
  explanation.textContent=note;explanation.hidden=!note;
 }
 for(const [mode,label] of modes){const b=button(label,()=>draw(mode),'premium-tab');b.dataset.mode=mode;tabs.append(b);}
 const links=E('div',undefined,'premium-links');const dl=E('a',compact?'PNG complet':'Télécharger le graphique PNG',compact?'linkbtn':'v4-secondary');dl.prepend(icon('download'));dl.href=r.graphique;dl.download='simplex-graphique.png';links.append(dl);
 if(compact){
  const enlarge=button('Agrandir',()=>{
   const dialog=E('dialog',undefined,'premium-graph-dialog');dialog.setAttribute('aria-labelledby','premium-dialog-title');
   const head=E('div',undefined,'premium-dialog-head'),title=E('h2','Représentation graphique');title.id='premium-dialog-title';
   const close=button('✕ Fermer',()=>dialog.close(),'premium-close');close.setAttribute('aria-label','Fermer');close.autofocus=true;
   head.append(title,close);const content=E('div',undefined,'premium-dialog-content');dialog.append(head,content);root.append(dialog);
   renderPremiumGraph(content,r,false,{initialMode:selected,modal:true});
   dialog.addEventListener('close',()=>{dialog.remove();enlarge.focus({preventScroll:true});},{once:true});
   dialog.showModal();
  },'premium-enlarge');links.append(enlarge);
 }else if(!options.modal){const close=E('a','✕ Fermer','v4-secondary');close.href='/resultats';toolbar.append(close);}
 root.append(links);if(!compact)root.append(E('p','Les points intermédiaires du Grand M ou de la phase I peuvent ne pas être admissibles. Le domaine affiché est limité à la fenêtre du graphique.','graph-note'));
 draw(selected);
}
async function downloadPDF(){
 const b=$('#export-pdf'),p=problem();if(!p?.C)throw Error('Aucun problème à exporter.');b.disabled=true;
 try{
  if(!token){const t=await api('/api/auth/csrf');token=t.csrf_token;}
  const response=await fetch('/api/simplex/export-pdf',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':token,'X-Simplex-Language':window.SimplexLanguage?.language||'fr'},body:JSON.stringify(p)});
  if(!response.ok){const err=await response.json().catch(()=>({}));throw Error(err.message||'Export PDF indisponible.');}
  if(!(response.headers.get('Content-Type')||'').includes('application/pdf'))throw Error('Réponse PDF invalide.');
  const url=URL.createObjectURL(await response.blob()),a=E('a');a.href=url;a.download='simplex-resultats.pdf';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
 }finally{b.disabled=false;}
}
async function initPublic(){document.querySelectorAll('[data-new]').forEach(a=>a.addEventListener('click',clearProblem));document.querySelectorAll('[data-info]').forEach(b=>b.onclick=()=>showInfo(b.dataset.info));document.querySelectorAll('[data-step]').forEach(btn=>btn.onclick=()=>{const input=document.getElementById(btn.dataset.target);input.value=String(Math.max(Number(input.min),Math.min(Number(input.max),Number(input.value||input.min)+Number(btn.dataset.step))));input.dispatchEvent(new Event('change',{bubbles:true}));});if($('#logout'))$('#logout').onclick=safe(async()=>{await api('/api/auth/deconnexion','POST',{});sessionStorage.clear();location.href='/';});if(connected&&['nouveau','standard','resolution','resultats'].includes(page)){try{const prefs=(await api('/api/profil')).parametres;if(prefs)precision=prefs.precision_decimale;}catch{}}
 if(page==='nouveau')setupConfiguration();if(page==='modelisation')setupPublicModel();if(page==='standard'){const p=problem();if(!p?.C)throw Error('Créez d’abord un problème et saisissez ses coefficients.');displayStandard(await api('/api/simplex/standard-v32','POST',p));}if(page==='resolution')displayIterations(await result());if(['resultats','graphique'].includes(page)){let r=await result();if((!r.graphique||r.graphique_version!==11||(r.graphique_langue||'fr')!==(window.SimplexLanguage?.language||'fr'))&&problem()?.C)r=await run(problem());if(page==='resultats')displayResults(r);else renderPremiumGraph($('#graph-content'),r,false);}}
safe(initPublic)();

// V32: refresh only the graph on a language change; keep the exercise and current page.
let v32GraphSequence=0;
window.addEventListener('simplex-language-change',safe(async()=>{
 if(!['resultats','graphique'].includes(page))return;
 const p=problem();if(!p?.C)return;
 const root=$(page==='resultats'?'#result-graph':'#graph-content');if(!root)return;
 const lang=window.SimplexLanguage?.language||'fr', seq=++v32GraphSequence;
 const old=read('simplex_result');
 if(old?.graphique&&(old.graphique_langue||'fr')===lang){renderPremiumGraph(root,old,page==='resultats');return;}
 const r=await api('/api/simplex/resoudre','POST',p);
 if(seq!==v32GraphSequence||JSON.stringify(problem())!==JSON.stringify(p)||lang!==(window.SimplexLanguage?.language||'fr'))return;
 currentResult=r;try{store('simplex_result',r);}catch{}
 renderPremiumGraph(root,r,page==='resultats');
}));

// V32_GENERAL_INPUT
