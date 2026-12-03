(()=>{'use strict';
const start=()=>{
 const body=document.body;if(!body?.classList.contains('public-v4'))return;
 const page=body.dataset.page;
 if(!['modelisation','standard','resolution','resultats','nouveau'].includes(page))return;
 const auto=document.getElementById('v32-input');
 if(page==='nouveau'&&(!auto||!['texte','pl'].includes(auto.dataset.mode)))return;
 let pending=false;
 const queue=()=>{if(pending)return;pending=true;requestAnimationFrame(()=>{pending=false;refresh();});};
 const find=id=>document.getElementById(id);
 function dimensions(){
  if(auto)return [Number(find('v32-n')?.textContent)||0,Number(find('v32-m')?.textContent)||0];
  if(page==='modelisation'){const n=find('objective')?.querySelectorAll('input').length||0;const m=find('constraints')?.children.length||0;if(n||m)return [n,m];}
  try{const p=JSON.parse(sessionStorage.getItem('simplex_problem')||'null');return [p?.C?.length||Number(p?.n)||0,p?.A?.length||Number(p?.m)||0];}catch{return [0,0];}
 }
 function refresh(){
  const [n,m]=dimensions();const large=n>8||m>10;
  body.classList.toggle('v32-large-layout',large);
  for(const wrap of document.querySelectorAll('#iteration-content .tablewrap,#iteration-detail .tablewrap,#final-table .tablewrap')){
   const row=wrap.querySelector('tr');const wide=large&&((row?.children.length||0)>8||(wrap.querySelector('tbody')?.rows.length||0)>10);
   wrap.classList.toggle('v32-wide-table',wide);
   if(wide&&!wrap.hasAttribute('tabindex')){wrap.tabIndex=0;wrap.dataset.v32ScrollFocus='1';}
   else if(!wide&&wrap.dataset.v32ScrollFocus){wrap.removeAttribute('tabindex');delete wrap.dataset.v32ScrollFocus;}
  }
  // Preserve ordinary values. Adapt only if text is unusually long or its box overflows.
  for(const el of document.querySelectorAll('.v4-result-values>div,.v4-detail-row>b')){
   const text=el.textContent.trim();const parent=el.parentElement;
   const long=text.length>19||el.scrollWidth>el.clientWidth+2||el.getBoundingClientRect().width>parent.clientWidth+2;
   if(long)el.classList.add('v32-fit-number');
  }
  for(const root of document.querySelectorAll('.v4-result-values'))root.classList.toggle('v32-long-result',!!root.querySelector('.v32-fit-number'));
  for(const el of document.querySelectorAll('#objective input,#constraints input')){
   const length=el.value.length;const long=length>6;
   if(long){el.classList.add('v32-fit-input');el.style.setProperty('--v32-input-width',`${Math.min(25,Math.max(9,length+4))}ch`);}
   else if(el.classList.contains('v32-fit-input')){el.classList.remove('v32-fit-input');el.style.removeProperty('--v32-input-width');}
  }
 }
 const ids=['objective','constraints','standard-original','standard-equations','iteration-content','iteration-detail','solution-summary','final-table','v32-n','v32-m'];
 const observer=new MutationObserver(queue);
 for(const id of ids){const root=find(id);if(root)observer.observe(root,{childList:true,subtree:true,characterData:true});}
 if(page==='modelisation')find('model-form')?.addEventListener('input',queue);
 window.addEventListener('resize',queue,{passive:true});
 window.addEventListener('simplex-language-change',queue);
 refresh();
};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
