export function subtitleAt(cues, time) {
  return cues.find(({start, end}) => time >= start && time <= end)?.text ?? '';
}

export function followAudio(audio, render) {
  let frame;

  function draw() {
    render(audio.currentTime);
  }

  function stop() {
    cancelAnimationFrame(frame);
  }

  function tick() {
    draw();
    if (!audio.paused && !audio.ended) frame = requestAnimationFrame(tick);
  }

  audio.addEventListener('play', () => {
    stop();
    tick();
  });
  audio.addEventListener('pause', () => {
    stop();
    draw();
  });
  audio.addEventListener('seeked', draw);
  audio.addEventListener('ended', () => {
    stop();
    draw();
  });
  return draw;
}
