import { $ } from './dom.js';

import { loadPartnerPlans } from './film-config.js?v=regelingformulier-20261130';
import { avatarIds, portraits } from './portraits.js?v=regelingformulier-20261130';

export function initProfile() {
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

  const profileForm = $('personal-profile');
  const plan = $('plan');
  loadPartnerPlans().then(plans => {
    const selected = plan.value;
    plan.replaceChildren(plan.options[0], ...Object.entries(plans).map(([code, rule]) => new Option(rule.naam || 'Regeling ' + code, code)));
    if (Object.hasOwn(plans, selected)) plan.value = selected;
  }).catch(() => {
    // Keep the existing choices available for the standard film.
  });
  const settings = $('personal-settings');
  const filmUnlock = $('film-unlock');
  const filmLinks = [...$('columns').querySelectorAll('[data-film-url]')];
  const lockIcon = '<svg class="film-lock" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>';
  const wheels = [...profileForm.querySelectorAll('.wheel')];
  const picked = [0,1];
  let profile;
  function drawReel(index, direction = 0) {
    const wheel = wheels[index];
    const reel = wheel.querySelector('.reel');
    const old = reel.lastElementChild;
    const portrait = new Image();
    portrait.src = portraits[picked[index]];
    portrait.alt = 'Gekozen portret';
    reel.replaceChildren(portrait);
    if (!old || !direction || reducedMotion.matches || !portrait.animate) return;
    reel.prepend(old);
    const timing = {duration:220,easing:'ease-out'};
    old.animate([{transform:'translateY(0)'},{transform:'translateY(' + (-direction * 100) + '%)'}],timing).onfinish = () => old.remove();
    portrait.animate([{transform:'translateY(' + (direction * 100) + '%)'},{transform:'translateY(0)'}],timing);
  }
  function move(index, direction) {
    const count = portraits.length;
    let next = (picked[index] + direction + count) % count;
    if (next === picked[1-index]) next = (next + direction + count) % count;
    picked[index] = next;
    drawReel(index,direction);
  }
  wheels.forEach((wheel,index) => {
    drawReel(index);
    wheel.querySelectorAll('button').forEach(button => button.addEventListener('click', () => move(index, Number(button.dataset.direction))));
    wheel.addEventListener('keydown', event => {
      if (!['ArrowUp','ArrowDown'].includes(event.key)) return;
      event.preventDefault();
      move(index,event.key === 'ArrowDown' ? 1 : -1);
    });
    const reel = wheel.querySelector('.reel');
    let lastMove = -Infinity;
    reel.addEventListener('wheel', event => {
      if (!event.deltaY || event.ctrlKey) return;
      event.preventDefault();
      const now = performance.now();
      if (now - lastMove < 230) return;
      lastMove = now;
      move(index,Math.sign(event.deltaY));
    },{passive:false});
    let startY;
    reel.addEventListener('pointerdown', event => {
      if (event.pointerType === 'mouse') return;
      startY = event.clientY;
      reel.setPointerCapture(event.pointerId);
    });
    reel.addEventListener('pointerup', event => {
      const delta = event.clientY - startY;
      startY = undefined;
      if (Math.abs(delta) >= 28) move(index,-Math.sign(delta));
    });
    reel.addEventListener('pointercancel', () => {startY = undefined;});
  });
  function updateFilmAvailability() {
    const locked = !profile;
    filmUnlock.hidden = !locked;
    for (const link of filmLinks) {
      if (locked) {
        link.removeAttribute('href');
        link.setAttribute('role', 'link');
        link.setAttribute('aria-disabled', 'true');
        link.setAttribute('aria-describedby', 'film-unlock');
        link.lastElementChild.innerHTML = lockIcon;
      } else {
        link.href = link.dataset.filmUrl;
        link.removeAttribute('role');
        link.removeAttribute('aria-disabled');
        link.removeAttribute('aria-describedby');
        link.lastElementChild.textContent = '›';
      }
    }
  }

  filmUnlock.querySelector('a').addEventListener('click', event => {
    event.preventDefault();
    settings.open = true;
    plan.focus();
  });
  profileForm.addEventListener('submit', event => {
    event.preventDefault();
    if (!plan.value) return;
    profile = {
      plan: plan.value,
      relationship: profileForm.elements.relationship.value,
      self: avatarIds[picked[0]],
      partner: avatarIds[picked[1]]
    };
    clearInterval(rotation);
    updatePortraits();
    updateFilmAvailability();
    settings.open = false;
    settings.querySelector('summary').focus();
  });
  function updatePortraits() {
    const hero = document.querySelector('.hero .portraits');
    hero.removeAttribute('aria-hidden');
    hero.replaceChildren(...['Jij','Jouw partner'].map((label,index) => {
      const card = document.createElement('figure');
      card.className = 'portrait-card';
      const slot = document.createElement('div');
      slot.className = 'portrait-slot';
      const image = new Image();
      image.src = portraits[picked[index]];
      image.alt = '';
      const caption = document.createElement('figcaption');
      caption.textContent = label;
      slot.append(image);
      card.append(slot,caption);
      return card;
    }));
  }
  const rotatingSlots = [...document.querySelectorAll('.hero .portrait-slot img')];
  const displayed = [-1, -1];
  function randomPortrait(slot) {
    const choices = portraits.filter((_, index) => !displayed.includes(index));
    const portrait = choices[Math.floor(Math.random() * choices.length)];
    displayed[slot] = portraits.indexOf(portrait);
    rotatingSlots[slot].src = portrait;
  }
  rotatingSlots.forEach((_, index) => randomPortrait(index));
  let nextSlot = 0;
  const rotation = setInterval(() => {
    if (profile || reducedMotion.matches || document.hidden) return;
    const index = nextSlot;
    nextSlot = 1 - nextSlot;
    const image = rotatingSlots[index];
    image.classList.add('fading');
    setTimeout(() => {
      if (!profile) randomPortrait(index);
      image.classList.remove('fading');
    }, 1000);
  }, 5000);
  updateFilmAvailability();
  window.addEventListener('pageshow', updateFilmAvailability);
  return () => profile;
}
