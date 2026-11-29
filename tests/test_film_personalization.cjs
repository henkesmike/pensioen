const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {execFileSync} = require('node:child_process');

const config = JSON.parse(readFileSync('frontend/config/films.json', 'utf8'));
const plans = JSON.parse(readFileSync('frontend/config/partnerpensioen.json', 'utf8'));
const template = readFileSync('frontend/films/partnerpensioen-config.txt', 'utf8');
const calls = [];
let invalidTimeline = false;
const elements = new Map();
const player = {removeAttribute(name) { delete this[name]; }};
const profile = {self: 'mMuslim', partner: 'vHijab', plan: 'A'};
globalThis.document = {
  getElementById(id) {
    if (id === 'personal-player') return player;
    if (!elements.has(id)) elements.set(id, {focus() {}, addEventListener(type, fn) { this[type] = fn; }});
    return elements.get(id);
  }
};
globalThis.fetch = async path => {
  calls.push(path);
  if (path === '/config/films.json') return {ok: true, json: async () => config};
  if (path === '/config/partnerpensioen.json') {
    return {ok: true, json: async () => {
      const data = structuredClone(plans);
      if (invalidTimeline) data.regelingen.A.timeline[0].end = -1;
      data.regelingen.Z = structuredClone(data.regelingen.A);
      return data;
    }};
  }
  if (path === '/api/regelingen') return {ok: false};
  assert.equal(path, '/films/partnerpensioen-config.txt');
  return {ok: true, text: async () => template};
};

async function open(path) {
  await elements.get('columns').click({
    target: {closest: () => ({pathname: path, href: path, hasAttribute: () => true})},
    preventDefault() {}
  });
}

async function test() {
  const {initPlayback} = await import('../frontend/js/playback.js');
  initPlayback(() => profile);

  invalidTimeline = true;
  await open('/partnerpensioen-demo.html');
  assert.equal(player.src, '/partnerpensioen-demo.html');
  assert.match(elements.get('film-status').textContent, /standaardversie/);

  invalidTimeline = false;
  await open('/partnerpensioen-demo.html');
  assert.match(player.srcdoc, /"self":"mMuslim","partner":"vHijab","plan":"A"/);
  assert.ok(player.srcdoc.includes('/assets/personages/moslim-vrouw-hijab.webp'));
  assert.doesNotMatch(player.srcdoc, /__PENSIOEN_(CONFIG|PROFILE)__/);
  const [, script] = player.srcdoc.match(/<script type="module">([\s\S]*?)<\/script>/);
  execFileSync(process.execPath, ['--input-type=module', '--check'], {input: script});

  assert.match(player.srcdoc, /a-partnerpensioen\.mp3/);
  assert.match(player.srcdoc, /a-uitdienst\.mp3/);
  assert.doesNotMatch(player.srcdoc, /b-partnerpensioen\.mp3/);

  profile.plan = 'Z';
  await open('/partnerpensioen-demo.html');
  assert.match(player.srcdoc, /const variants = \{"Z":/);
  profile.plan = 'MISSING';
  await open('/partnerpensioen-demo.html');
  assert.match(elements.get('film-status').textContent, /standaardversie/);

  await open('/scheiden-adam.html');
  assert.equal(player.src, '/scheiden-adam.html');
  const attributes = {};
  const image = {setAttribute: (name, value) => { attributes[name] = value; }};
  player.contentDocument = {querySelector: () => image, getElementById: () => image};
  player.onload();
  assert.equal(attributes.href, config.sprites.vHijab.image);
  assert.deepEqual(calls, ['/config/films.json', '/films/partnerpensioen-config.txt',
    '/config/partnerpensioen.json', '/api/regelingen', '/config/partnerpensioen.json', '/api/regelingen']);
}

test().catch(error => { console.error(error); process.exitCode = 1; });
