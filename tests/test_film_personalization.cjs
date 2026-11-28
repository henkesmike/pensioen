const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');

const home = readFileSync('frontend/index.html', 'utf8');
const config = JSON.parse(readFileSync('frontend/config/films.json', 'utf8'));
const plans = JSON.parse(readFileSync('frontend/config/partnerpensioen.json', 'utf8'));
const template = readFileSync('frontend/films/partnerpensioen.txt', 'utf8');
const loader = home.slice(home.indexOf('let filmDataRequest;'), home.indexOf('const profileForm'));
const click = home.slice(home.indexOf('function personalizeDivorce'), home.indexOf("</script>\n</body>"));
const calls = [];
let invalidTimeline = false;
const elements = new Map();
const player = {removeAttribute(name) { delete this[name]; }};
const context = vm.createContext({
  avatarIds: Object.keys(config.sprites),
  profile: {self: 'mAsian', partner: 'vHijab', plan: 'A'},
  $: id => {
    if (!elements.has(id)) elements.set(id, {focus() {}, addEventListener(type, fn) { this[type] = fn; }});
    return elements.get(id);
  },
  filmTopics: {}, settings: {}, filmPanel: {}, lastLink: null, player,
  AbortSignal,
  fetch: async path => {
    calls.push(path);
    if (path === '/config/films.json') {
      return {ok: true, json: async () => config};
    }
    if (path === '/config/partnerpensioen.json') {
      return {ok: true, json: async () => {
        const data = structuredClone(plans);
        if (invalidTimeline) data.regelingen.A.timeline[0].end = -1;
        data.regelingen.Z = structuredClone(data.regelingen.A);
        return data;
      }};
    }
    assert.equal(path, '/films/partnerpensioen.txt');
    return {ok: true, text: async () => template};
  }
});
vm.runInContext(loader + click, context);

async function open(path) {
  await elements.get('columns').click({
    target: {closest: () => ({pathname: path, href: path, hasAttribute: () => true})},
    preventDefault() {}
  });
}

async function test() {
  invalidTimeline = true;
  await open('/partnerpensioen-demo.html');
  assert.equal(player.src, '/partnerpensioen-demo.html');
  assert.match(elements.get('film-status').textContent, /standaardversie/);

  invalidTimeline = false;
  await open('/partnerpensioen-demo.html');
  assert.match(player.srcdoc, /"self":"mAsian","partner":"vHijab","plan":"A"/);
  assert.ok(player.srcdoc.includes('/assets/personages/moslim-vrouw-hijab.webp'));
  assert.doesNotMatch(player.srcdoc, /__PENSIOEN_(CONFIG|PROFILE)__/);
  for (const [, script] of player.srcdoc.matchAll(/<script>([\s\S]*?)<\/script>/g)) {
    new vm.Script(script);
  }

  assert.match(player.srcdoc, /a-partnerpensioen\.mp3/);
  assert.match(player.srcdoc, /a-uitdienst\.mp3/);
  assert.doesNotMatch(player.srcdoc, /b-partnerpensioen\.mp3/);

  context.profile.plan = 'Z';
  await open('/partnerpensioen-demo.html');
  assert.match(player.srcdoc, /const variants = \{"Z":/);
  context.profile.plan = 'MISSING';
  await open('/partnerpensioen-demo.html');
  assert.match(elements.get('film-status').textContent, /standaardversie/);

  await open('/scheiden-adam.html');
  assert.equal(player.src, '/scheiden-adam.html');
  const attributes = {};
  const image = {setAttribute: (name, value) => { attributes[name] = value; }};
  player.contentDocument = {querySelector: () => image, getElementById: () => image};
  player.onload();
  assert.equal(attributes.href, config.sprites.vHijab.image);
  assert.deepEqual(calls, ['/config/films.json', '/films/partnerpensioen.txt',
    '/config/partnerpensioen.json', '/config/partnerpensioen.json']);
}

test().catch(error => { console.error(error); process.exitCode = 1; });
