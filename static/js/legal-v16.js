'use strict';
(()=>{
 let trigger=null, previousOverflow='';
 for(const dialog of document.querySelectorAll('.legal-dialog')){
   for(const button of dialog.querySelectorAll('[data-legal-close]'))button.addEventListener('click',()=>dialog.close());
   dialog.addEventListener('close',()=>{document.body.style.overflow=previousOverflow;trigger?.focus({preventScroll:true});trigger=null;});
 }
 for(const button of document.querySelectorAll('[data-legal]'))button.addEventListener('click',()=>{
   const dialog=document.getElementById('legal-'+button.dataset.legal);if(!dialog||dialog.open)return;
   trigger=button;previousOverflow=document.body.style.overflow;document.body.style.overflow='hidden';dialog.showModal();
 });
 const form=document.getElementById('legal-contact-form');if(!form)return;
 const status=document.getElementById('legal-contact-status'),submit=document.querySelector('[form="legal-contact-form"]');
 form.addEventListener('submit',async(event)=>{
   event.preventDefault();if(submit.disabled)return;submit.disabled=true;status.hidden=false;status.classList.remove('success');status.textContent='Envoi en cours…';
   try{
     const csrf=await fetch('/api/auth/csrf',{cache:'no-store'});if(!csrf.ok)throw Error('Session indisponible.');
     const {csrf_token}=await csrf.json();
     const response=await fetch('/api/contact',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf_token},body:JSON.stringify(Object.fromEntries(new FormData(form)))});
     const data=await response.json().catch(()=>({}));if(!response.ok)throw Error(data.message||'Envoi impossible. Réessayez plus tard.');
     status.classList.add('success');status.textContent=data.message;form.reset();
   }catch(error){status.textContent=error.message||'Envoi impossible.';}finally{submit.disabled=false;}
 });
})();
