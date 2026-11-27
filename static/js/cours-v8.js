'use strict';
// The six reference chapters are server-rendered. Keep published custom courses accessible.
(async()=>{
 const logout=document.querySelector('#logout');
 if(logout) logout.addEventListener('click',async()=>{try{const r=await fetch('/api/auth/csrf');if(!r.ok)throw Error('Session indisponible');const {csrf_token}=await r.json();const out=await fetch('/api/auth/deconnexion',{method:'POST',headers:{'X-CSRF-Token':csrf_token,'Content-Type':'application/json'},body:'{}'});if(!out.ok)throw Error('Déconnexion indisponible');sessionStorage.clear();location.href='/';}catch(e){const m=document.querySelector('#message');m.hidden=false;m.textContent=e.message;}});
 try {
 const r=await fetch('/api/contenus');if(!r.ok)return;const data=await r.json();
 const area=document.querySelector('#course-extra');const seeds=JSON.parse(area.dataset.seeds);
 const extras=(data.cours||[]).filter(c=>c.id!=null && typeof c.titre==='string' && typeof c.contenu==='string' && !seeds.some(s=>s[0]===c.titre&&s[1]===c.contenu));
 if(!extras.length)return;
 const list=document.querySelector('#course-extra-list');area.hidden=false;
 for(const c of extras){const b=document.createElement('button');b.type='button';b.className='v4-secondary';b.textContent=c.titre;list.append(b);b.addEventListener('click',()=>{let panel=document.querySelector('#course-extra-content');if(!panel){panel=document.createElement('section');panel.id='course-extra-content';panel.className='course-definition';document.querySelector('#course-lesson').append(panel);}const h=document.createElement('h3'),p=document.createElement('p');h.textContent=c.titre;p.textContent=c.contenu;panel.replaceChildren(h,p);panel.scrollIntoView({block:'nearest'});});}
 }catch{/* built-in chapters and downloads remain available without MySQL */}
})();

// V11 : le chapitre détaillé s'ouvre au premier plan, sans déplacer la page.
(()=>{
 const trigger=document.querySelector('#course-more-trigger');
 const dialog=document.querySelector('#course-more-dialog');
 if(!trigger||!dialog)return;
 const root=document.documentElement;
 let previousOverflow='', previousScroll=0, active=false;
 trigger.addEventListener('click',()=>{
   if(dialog.open)return;
   previousOverflow=root.style.overflow;
   previousScroll=window.scrollY;
   dialog.showModal();
   active=true;
   root.style.overflow='hidden';
   trigger.setAttribute('aria-expanded','true');
 });
 for(const button of dialog.querySelectorAll('[data-course-close]'))button.addEventListener('click',()=>dialog.close());
 dialog.addEventListener('close',()=>{
   if(!active)return;
   active=false;
   root.style.overflow=previousOverflow;
   trigger.setAttribute('aria-expanded','false');
   trigger.focus({preventScroll:true});
   window.scrollTo(0,previousScroll);
 });
})();
