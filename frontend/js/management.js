import { $ } from './dom.js';

export function initManagement() {
  const passwordDialog=$('password-dialog'), passwordInput=$('password-input');
  $('manage-regulations').addEventListener('click',()=>{passwordInput.value='';passwordDialog.showModal();passwordInput.focus()});
  $('password-cancel').addEventListener('click',()=>passwordDialog.close());
  const passwordForm = $('password-form');
  const loginButton = passwordForm.querySelector('button[type="submit"]');
  passwordForm.addEventListener('submit', async event => {
    event.preventDefault();
    loginButton.disabled = true;
    try {
      const response = await fetch('/api/regelingen?actie=login', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({password: passwordInput.value})
      });
      const state = await response.json();
      if (!response.ok || state.authenticated !== true) {
        throw new Error(state.error || 'Inloggen is niet gelukt.');
      }
      sessionStorage.setItem('regelingbeheer-toegang', 'ja');
      location.href = '/?beheer=regelingen';
    } catch (error) {
      passwordInput.setCustomValidity(error.message || 'Inloggen is niet gelukt.');
      passwordInput.reportValidity();
      passwordInput.setCustomValidity('');
      passwordInput.select();
    } finally {
      loginButton.disabled = false;
    }
  });
  const managementForm=$('regulation-form');
  if(managementForm){
   const save=$('save-regulation'), cancel=$('cancel-regulation'), managementStatus=$('management-status');
   cancel.addEventListener('click',()=>location.replace('/'));
   managementForm.addEventListener('submit',async event=>{
    event.preventDefault();
    if(!managementForm.reportValidity())return;
    save.disabled=true;cancel.disabled=true;
    managementStatus.style.color='#46574d';
    managementStatus.textContent='Regeling wordt opgeslagen en de voice-over wordt direct gegenereerd…';
    try{
     const values=Object.fromEntries(new FormData(managementForm));
     const response=await fetch('/api/regelingen',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({months:Number(values.months),percentage:Number(values.percentage)})});
     const job=await response.json();
     if(!response.ok)throw new Error(job.error||'De aanvraag kon niet worden gestart.');
     const deadline=Date.now()+10*60*1000;
     while(Date.now()<deadline){
      await new Promise(resolve=>setTimeout(resolve,2000));
      const check=await fetch('/api/regelingen/jobs/'+encodeURIComponent(job.id),{cache:'no-store'});
      const state=await check.json();
      if(!check.ok)throw new Error(state.error||'De voortgang kon niet worden opgehaald.');
      if(state.state==='failed')throw new Error(state.error||'De voice-over kon niet worden gemaakt.');
      if(state.state==='preview-ready'){
       sessionStorage.setItem('regelingbeheer-resultaat',JSON.stringify({code:state.code,preview_url:state.preview_url}));
       location.replace('/');
       return;
      }
     }
     throw new Error('De aanvraag duurt langer dan verwacht. Vernieuw de pagina en probeer het later opnieuw.');
    }catch(error){
     managementStatus.style.color='#8a381d';
     managementStatus.textContent=error.message||'Er ging iets mis. Probeer het later opnieuw.';
     save.disabled=false;cancel.disabled=false;
    }
   });
  }
  const savedResult=sessionStorage.getItem('regelingbeheer-resultaat');
  if(savedResult){
    sessionStorage.removeItem('regelingbeheer-resultaat');
    try{
      const result=JSON.parse(savedResult), notice=document.createElement('p'), link=document.createElement('a');
      notice.className='management-status';
      notice.append(document.createTextNode('Regeling '+result.code+' is opgeslagen. Script en voice-over zijn gegenereerd. '));
      link.href=result.preview_url;link.target='_blank';link.rel='noopener noreferrer';link.textContent='Bekijk de conceptvideo';
      notice.append(link,document.createTextNode(' Live zetten gebeurt pas na controle en akkoord.'));
      $('regulation-result').append(notice);
    }catch{}
  }
}
