import { $ } from './dom.js';

import { loadGeneratedVoice, loadFilmData, loadPartnerPlans, loadPartnerTemplate, scriptJSON } from './film-config.js?v=beheer-regelingen-20261129';

export function initPlayback(getProfile) {
  const settings = $('personal-settings');
  const filmTopics = $('film-topics');
  const filmPanel = $('personal-film');
  const player = $('personal-player');
  let lastLink;

  function personalizeDivorce(divorceSprites, profile) {
    const doc = player.contentDocument;
    const roles = [['participant','self',575],['partner','partner',700]];
    const targets = roles.map(([role,key,center]) => ({
      image:doc?.querySelector('#'+role+' image'),
      share:doc?.getElementById(role+'-share'),
      sprite:divorceSprites[profile[key]],
      center
    }));
    if (!targets.every(({image,share,sprite}) => image && share && sprite)) {
      $('film-status').textContent = 'Dit filmpje gebruikt de standaardportretten.';
      return;
    }
    for (const {image,share,sprite,center} of targets) {
      image.setAttribute('href',sprite.image);
      image.setAttribute('width',sprite.width);
      image.setAttribute('x',center-sprite.width/2);
      const scale = sprite.scale ?? 1;
      const offset = sprite.baselineOffset ?? 0;
      image.setAttribute('transform',
        `translate(${center} ${342 + offset}) scale(${scale}) translate(${-center} -342)`);
      share.setAttribute('href',sprite.image);
    }
  }
  let filmRequest = 0;
  $('columns').addEventListener('click',async event => {
    const profile = getProfile();
    const link = event.target.closest('a.item');
    if (!link?.hasAttribute('href') || !profile || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    lastLink = link;
    $('film-status').textContent = '';
    filmTopics.hidden = true;
    settings.hidden = true;
    filmPanel.hidden = false;
    const request = ++filmRequest;
    player.onload = null;
    player.removeAttribute('srcdoc');
    $('close-personal-film').focus();
    $('film-status').textContent = 'Filmpje laden…';
    try {
      const divorce = link.pathname === '/scheiden-adam.html';
      const [data, template, plans] = await Promise.all([
        loadFilmData(), divorce ? null : loadPartnerTemplate(), divorce ? null : loadPartnerPlans()
      ]);
      if (request !== filmRequest) return;
      $('film-status').textContent = '';
      if (divorce) {
        player.onload = () => personalizeDivorce(data.sprites, profile);
        player.src = link.href;
      } else {
        if (!Object.hasOwn(plans, profile.plan)) throw new Error('Regeling niet beschikbaar');
        const plan = await loadGeneratedVoice(profile.plan, plans[profile.plan]);
        if (request !== filmRequest) return;
        player.srcdoc = template
          .replace('__PENSIOEN_REGELINGEN__', () => scriptJSON({[profile.plan]: plan}))
          .replace('__PENSIOEN_CONFIG__', () => scriptJSON(data.partner))
          .replace('__PENSIOEN_PROFILE__', () => scriptJSON(profile));
      }
    } catch {
      if (request !== filmRequest) return;
      $('film-status').textContent = 'De persoonlijke versie kon niet worden geladen. De standaardversie wordt geopend.';
      player.src = link.href;
    }
  });
  $('close-personal-film').addEventListener('click',() => {
    filmRequest++;
    player.onload = null;
    player.removeAttribute('src');
    player.removeAttribute('srcdoc');
    filmPanel.hidden = true;
    settings.hidden = false;
    filmTopics.hidden = false;
    lastLink?.focus();
  });
}
