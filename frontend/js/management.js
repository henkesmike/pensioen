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
  if (!document.documentElement.classList.contains('management-mode')) return;
  const form = $('regulation-form');
  const list = $('regulation-list');
  const status = $('management-status');

  async function request(query = '', payload) {
    const response = await fetch('/api/regelingen' + query, payload === undefined ? undefined : {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'De aanvraag is niet gelukt.');
    return result;
  }

  async function run(button, pending, success, action) {
    button.disabled = true;
    status.textContent = pending;
    try {
      await action();
      status.textContent = success;
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }

  async function checkVoice(id) {
    const deadline = Date.now() + 10 * 60 * 1000;
    while (Date.now() < deadline) {
      await new Promise(resolve => setTimeout(resolve, 2000));
      const response = await fetch('/api/regelingen/jobs/' + encodeURIComponent(id), {cache: 'no-store'});
      const job = await response.json();
      if (!response.ok || job.state === 'failed') throw new Error(job.error || 'Voice-over maken is mislukt.');
      if (job.state === 'preview-ready') return;
    }
    throw new Error('De voice-over wordt nog verwerkt. Open het beheer opnieuw om de status te zien.');
  }

  function button(text) {
    const element = document.createElement('button');
    element.type = 'button';
    element.textContent = text;
    return element;
  }

  async function refresh() {
    const {regelingen} = await request();
    list.replaceChildren(...regelingen.map(rule => {
      const row = document.createElement('div');
      row.className = 'regulation-entry';
      const input = document.createElement('input');
      input.type = 'text';
      input.value = rule.naam;
      input.maxLength = 80;
      input.setAttribute('aria-label', 'Naam van regeling ' + rule.code);
      const details = document.createElement('span');
      details.textContent = `${rule.code} · ${rule.percentage}% · ${rule.maanden} mnd`;
      const save = button('Naam opslaan');
      const voice = button(rule.voiceOver ? 'Voice-over klaar' : 'Voice-over maken');
      const remove = button('Verwijderen');
      voice.disabled = rule.voiceOver;
      save.addEventListener('click', () => run(save, 'Naam wordt opgeslagen…', 'Naam opgeslagen.', async () => {
        const updated = await request('?actie=naam', {code: rule.code, naam: input.value});
        input.value = updated.naam;
      }));
      voice.addEventListener('click', () => run(voice, 'Voice-over wordt gemaakt…', 'Voice-over beschikbaar.', async () => {
        const job = await request('?actie=voice', {code: rule.code});
        await checkVoice(job.id);
        await refresh();
      }));
      remove.addEventListener('click', () => {
        if (!confirm(`Regeling ‘${input.value}’ verwijderen?`)) return;
        run(remove, 'Regeling wordt verwijderd…', 'Regeling verwijderd.', async () => {
          await request('?actie=verwijder', {code: rule.code});
          await refresh();
        });
      });
      row.append(input, details, save, voice, remove);
      return row;
    }));
    if (!regelingen.length) list.textContent = 'Er zijn geen regelingen.';
  }

  $('cancel-regulation').addEventListener('click', () => location.replace('/'));
  form.addEventListener('submit', event => {
    event.preventDefault();
    const values = new FormData(form);
    run($('save-regulation'), 'Regeling wordt opgeslagen…', 'Regeling opgeslagen.', async () => {
      await request('', {naam: values.get('naam'), percentage: Number(values.get('percentage')),
        months: Number(values.get('months'))});
      await refresh();
      form.reset();
    });
  });
  refresh().catch(error => { status.textContent = error.message; });
}
