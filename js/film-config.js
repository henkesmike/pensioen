import { avatarIds } from './portraits.js?v=regelingformulier-20261130';

let filmDataRequest;
let partnerTemplateRequest;
let partnerPlansRequest;
const isPositive = value => Number.isFinite(value) && value > 0;
const isImage = value => typeof value === 'string' &&
  (/^data:image\/(webp|png|jpeg);base64,[A-Za-z0-9+/]+=*$/.test(value) ||
   /^\/assets\/personages\/[\w-]+\.webp(?:\?v=[\w-]+)?$/.test(value));

const isEyePatch = patch => isImage(patch?.image) &&
  Number.isFinite(patch.left) && Number.isFinite(patch.top) &&
  isPositive(patch.width) && isPositive(patch.height);

const validSizing = sprite =>
  (sprite.scale === undefined || isPositive(sprite.scale)) &&
  (sprite.baselineOffset === undefined || Number.isFinite(sprite.baselineOffset));

async function fetchFilmFile(path) {
  const response = await fetch(path, {cache:'no-cache', signal:AbortSignal.timeout(10000)});
  if (!response.ok) throw new Error('Filmgegevens niet beschikbaar');
  return response;
}

function loadFilmData() {
  if (!filmDataRequest) {
    filmDataRequest = fetchFilmFile('/config/films.json').then(response => response.json()).then(data => {
      const partner = data?.partner;
      if (data?.schema_version !== 1 || !Array.isArray(partner?.personages) ||
          !partner.animaties || !Number.isFinite(partner.titleFade) ||
          !partner.figuren || !data.sprites) {
        throw new Error('Ongeldige filmconfiguratie');
      }
      for (const id of avatarIds) {
        const figure = partner.figuren[id];
        const sprite = data.sprites[id];
        if (!isImage(figure?.image) || !isPositive(figure.width) || !validSizing(figure) ||
            !Array.isArray(figure.eyePatches) ||
            figure.eyePatches.length !== 2 || !figure.eyePatches.every(isEyePatch) || !isImage(figure.mouth?.image) ||
            !['left', 'top', 'width', 'height'].every(key => Number.isFinite(figure.mouth[key])) ||
            !isImage(sprite?.image) || !isPositive(sprite.width) || !validSizing(sprite)) {
          throw new Error('Ongeldige personageconfiguratie');
        }
      }
      return data;
    }).catch(error => {
      filmDataRequest = undefined;
      throw error;
    });
  }
  return filmDataRequest;
}

const isTime = value => Number.isFinite(value) && value >= 0;
const animationTracks = new Set(['fund', 'neutral', 'happy', 'participant', 'percent',
  'income', 'options', 'coverage', 'bar', 'employer']);

function validPlayback(playback) {
  if (typeof playback?.audio !== 'string' ||
      !(/^\/assets\/partnerpensioen\/[a-z0-9-]+\.mp3$/.test(playback.audio) ||
        /^data:audio\/mpeg;base64,[A-Za-z0-9+/]+=*$/.test(playback.audio)) ||
      !Array.isArray(playback.timeline) || !playback.timeline.length) return false;
  return playback.timeline.every((cue, index, timeline) =>
    typeof cue?.text === 'string' && cue.text.trim() && isTime(cue.start) &&
    isTime(cue.end) && cue.end > cue.start && (!index || cue.start >= timeline[index - 1].end) &&
    cue.changes && typeof cue.changes === 'object' && !Array.isArray(cue.changes) &&
    Object.entries(cue.changes).every(([id, change]) =>
      animationTracks.has(id) && Number.isFinite(change?.to) && isTime(change.duration)) &&
    (cue.card === undefined || (isTime(cue.card?.from) &&
      isTime(cue.card.until) && cue.card.until > cue.card.from)));
}

function loadPartnerPlans() {
  if (!partnerPlansRequest) {
    const staticPlans = fetchFilmFile('/config/partnerpensioen.json')
      .then(response => response.json()).then(data => {
        const plans = data?.regelingen;
        if (data?.schema_version !== 1 || !plans || Array.isArray(plans) ||
            typeof plans !== 'object' ||
            !Object.entries(plans).every(([code, plan]) =>
              /^[A-Z][A-Z0-9]*$/.test(code) && Number.isInteger(plan?.percentage) &&
              plan.percentage >= 1 && plan.percentage <= 100 && Number.isInteger(plan.maanden) &&
              plan.maanden >= 1 && plan.maanden <= 120 &&
              validPlayback(plan) && validPlayback(plan.uitdienst))) {
          throw new Error('Ongeldige Partnerpensioen-configuratie');
        }
        return plans;
      });
    const catalogue = fetchFilmFile('/api/regelingen').then(response => response.json())
      .then(data => Array.isArray(data?.regelingen) ? data.regelingen : null).catch(() => null);
    partnerPlansRequest = Promise.all([staticPlans, catalogue]).then(([plans, rules]) => {
      if (rules === null) return plans;
      const missingVoice = {
        audio: '/assets/partnerpensioen/iks.mp3',
        timeline: [{
          text: 'X', start: 0, end: .79,
          changes: Object.fromEntries([...animationTracks].map(key => [key, {to: 0, duration: 0}]))
        }]
      };
      return Object.fromEntries(rules.map(rule => {
        const {code, naam, percentage, maanden, voiceOver, voiceSource} = rule;
        return [code, (voiceSource === "static" || voiceSource === undefined) && Object.hasOwn(plans, code)
          ? {...plans[code], naam}
          : {...missingVoice, naam, percentage, maanden, voiceOver, uitdienst: missingVoice}];
      }));
    }).catch(error => {
      partnerPlansRequest = undefined;
      throw error;
    });
  }
  return partnerPlansRequest;
}

async function loadGeneratedVoice(code, plan) {
  if (!plan.voiceOver) return plan;
  const response = await fetchFilmFile('/api/regelingen?voice=' + encodeURIComponent(code));
  const voice = await response.json();
  if (!validPlayback(voice)) throw new Error('Ongeldige voice-over.');
  return {...plan, audio: voice.audio, timeline: voice.timeline};
}

function loadPartnerTemplate() {
  if (!partnerTemplateRequest) {
    partnerTemplateRequest = fetchFilmFile('/films/partnerpensioen-config.txt').then(response => response.text()).then(template => {
      if (!template.includes('__PENSIOEN_CONFIG__') || !template.includes('__PENSIOEN_PROFILE__') ||
          !template.includes('__PENSIOEN_REGELINGEN__')) {
        throw new Error('Ongeldig filmsjabloon');
      }
      return template;
    }).catch(error => {
      partnerTemplateRequest = undefined;
      throw error;
    });
  }
  return partnerTemplateRequest;
}

function scriptJSON(value) {
  return JSON.stringify(value).replace(/</g, '\\u003c');
}


export { loadGeneratedVoice, loadFilmData, loadPartnerPlans, loadPartnerTemplate, scriptJSON };
