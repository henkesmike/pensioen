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
  const actions = $('regulation-actions');
  const select = $('regulation-select');
  const status = $('management-status');
  const voice = $('regulation-voice');
  const voiceStatus = $('regulation-voice-status');
  const save = $('save-regulation');
  const remove = $('delete-regulation');
  let mode;
  let rules = [];
  let parameters = [];
  let busy = false;

  async function request(query = '', payload) {
    const response = await fetch('/api/regelingen' + query, payload === undefined ? undefined : {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'De aanvraag is niet gelukt.');
    return result;
  }

  async function run(pending, action) {
    if (busy) return;
    busy = true;
    actions.querySelectorAll('button').forEach(button => { button.disabled = true; });
    select.disabled = save.disabled = remove.disabled = true;
    status.textContent = pending;
    try {
      await action();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      busy = false;
      actions.querySelectorAll('button').forEach(button => { button.disabled = false; });
      select.disabled = save.disabled = remove.disabled = false;
    }
  }

  async function generateVoice(code) {
    const job = await request('?actie=voice', {code});
    const deadline = Date.now() + 10 * 60 * 1000;
    while (Date.now() < deadline) {
      await new Promise(resolve => setTimeout(resolve, 2000));
      const response = await fetch('/api/regelingen/jobs/' + encodeURIComponent(job.id), {cache: 'no-store'});
      const state = await response.json();
      if (!response.ok || state.state === 'failed') throw new Error(state.error || 'Voice-over maken is mislukt.');
      if (state.state === 'preview-ready') return;
    }
    throw new Error('De voice-over wordt nog gemaakt. Open het beheer later opnieuw voor de status.');
  }

  function renderParameters(rule) {
    $('regulation-parameters').replaceChildren(...parameters.map(parameter => {
      const row = document.createElement('div');
      row.className = 'regulation-parameter';
      const label = document.createElement('label');
      label.htmlFor = 'regeling-' + parameter.key;
      label.textContent = parameter.label;
      const input = document.createElement('input');
      input.id = label.htmlFor;
      input.name = parameter.key;
      input.type = 'number';
      input.min = parameter.min;
      input.max = parameter.max;
      input.required = true;
      input.value = rule?.parameters[parameter.key] ?? '';
      const value = document.createElement('div');
      value.className = 'regulation-value';
      value.append(input, parameter.unit);
      const id = document.createElement('code');
      id.textContent = parameter.id;
      row.append(label, value, id);
      return row;
    }));
  }

  function render() {
    const rule = rules.find(item => item.code === select.value);
    const editing = mode === 'edit';
    $('regulation-picker').hidden = !(editing || mode === 'delete');
    $('regulation-delete').hidden = !(mode === 'delete' && rule);
    form.hidden = !(mode === 'new' || (editing && rule));
    if (mode === 'delete' && rule) {
      $('regulation-delete-description').textContent = `‘${rule.naam}’ uit de keuzelijst verwijderen?`;
    }
    if (form.hidden) return;
    $('regulation-form-title').textContent = editing ? 'Regeling wijzigen' : 'Nieuwe regeling';
    $('regulation-name').value = editing ? rule.naam : '';
    renderParameters(editing ? rule : undefined);
    voice.checked = false;
    voiceStatus.textContent = editing && rule.voiceOver
      ? 'Er is een voice-over. Bij gewijzigde parameters vervalt die opname.'
      : 'Zonder opname speelt de tijdelijke voice-over ‘iks’ af.';
  }

  async function refresh(code = '') {
    const result = await request();
    rules = result.regelingen;
    parameters = result.parameters;
    select.replaceChildren(new Option(rules.length ? 'Maak een keuze' : 'Geen regelingen beschikbaar', ''),
      ...rules.map(rule => new Option(rule.naam, rule.code)));
    select.value = code;
  }

  function activate(next) {
    mode = next;
    actions.querySelectorAll('[data-action]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.action === mode));
    });
    render();
  }

  actions.addEventListener('click', event => {
    const button = event.target.closest('button[data-action]');
    if (!button || busy) return;
    status.textContent = '';
    select.value = '';
    activate(button.dataset.action);
    if (mode === 'new') $('regulation-name').focus();
    else select.focus();
  });
  select.addEventListener('change', () => { status.textContent = ''; render(); });
  $('cancel-regulation').addEventListener('click', () => location.replace('/'));
  remove.addEventListener('click', () => run('Regeling wordt verwijderd…', async () => {
    await request('?actie=verwijder', {code: select.value});
    await refresh();
    render();
    status.textContent = 'Regeling verwijderd.';
  }));
  form.addEventListener('submit', event => {
    event.preventDefault();
    const editing = mode === 'edit';
    const values = new FormData(form);
    const generate = voice.checked;
    const payload = Object.fromEntries(parameters.map(parameter => [parameter.key, Number(values.get(parameter.key))]));
    payload.naam = values.get('naam');
    if (editing) payload.code = select.value;
    run('Regeling wordt opgeslagen…', async () => {
      const result = await request(editing ? '?actie=wijzig' : '', payload);
      let message = 'Regeling opgeslagen.';
      if (generate && !result.voiceOver) {
        status.textContent = 'Regeling opgeslagen. Voice-over wordt gemaakt…';
        try {
          await generateVoice(result.code);
          message += ' Voice-over beschikbaar.';
        } catch (error) {
          message += ' ' + error.message;
        }
      }
      await refresh(result.code);
      activate('edit');
      status.textContent = message;
    });
  });
  run('Regelingen worden geladen…', async () => {
    await refresh();
    status.textContent = '';
  });
}
