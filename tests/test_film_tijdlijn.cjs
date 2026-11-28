const assert = require('node:assert/strict');

(async () => {
  const {followAudio, subtitleAt} = await import('../frontend/js/film-tijdlijn.js');
  const audio = Object.assign(new EventTarget(), {currentTime: 0, paused: true, ended: false});
  const captions = [
    {start: 0, end: 0.5, text: 'Start proefscenario'},
    {start: 1, end: 2, text: 'Tweede scène'}
  ];
  const frames = new Map();
  let nextId = 0;
  globalThis.requestAnimationFrame = draw => {
    frames.set(++nextId, draw);
    return nextId;
  };
  globalThis.cancelAnimationFrame = id => frames.delete(id);
  let rendered;
  const draw = followAudio(audio, seconds => { rendered = subtitleAt(captions, seconds); });
  draw();
  assert.equal(rendered, 'Start proefscenario');

  audio.paused = false;
  audio.dispatchEvent(new Event('play'));
  assert.equal(frames.size, 1);
  const [id, tick] = frames.entries().next().value;
  frames.delete(id);
  audio.currentTime = 0.75;
  tick();
  assert.equal(rendered, '');

  audio.paused = true;
  audio.dispatchEvent(new Event('pause'));
  assert.equal(frames.size, 0);
  audio.currentTime = 2;
  audio.dispatchEvent(new Event('seeked'));
  assert.equal(rendered, 'Tweede scène');

  audio.ended = true;
  audio.currentTime = 3;
  audio.dispatchEvent(new Event('ended'));
  assert.equal(rendered, '');
  assert.equal(frames.size, 0);
})().catch(error => { console.error(error); process.exitCode = 1; });
