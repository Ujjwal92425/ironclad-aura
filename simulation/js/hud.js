// DOM only: loading screen, error box, prompt, action buttons and the touch stick.
const $ = (id) => document.getElementById(id);

export function showError(err, what = 'Something went wrong') {
  console.error(err);
  $('error').hidden = false;
  $('error-text').textContent = `${what}: ${err?.message || err}`;
  $('loading').hidden = true;
}

export function progress(fraction) {
  const bar = $('bar');
  const pct = Math.max(parseFloat(bar.style.width) || 0, Math.round(fraction * 100)); // never runs backwards
  bar.style.width = `${pct}%`;
  $('loading-text').textContent = `Preparing the field… ${pct}%`;
}

export function loaded() {
  $('loading').classList.add('done');
  setTimeout(() => ($('loading').hidden = true), 700);
}

let shown = '';
export function setPrompt(text) {
  if (text === shown) return;
  shown = text;
  $('prompt').textContent = text;
  $('prompt').hidden = !text;
}

// Buttons call onAction(name) / onHold(name, down). Returns the touch stick's live vector.
export function bindControls({ onAction, onHold }) {
  for (const b of document.querySelectorAll('[data-action]')) {
    b.addEventListener('click', () => { onAction(b.dataset.action); b.blur(); });
  }
  $('prompt').addEventListener('click', () => onAction('sit'));
  for (const b of document.querySelectorAll('[data-hold]')) {
    const set = (down) => () => { onHold(b.dataset.hold, down); b.classList.toggle('on', down); };
    b.addEventListener('pointerdown', (e) => { b.setPointerCapture(e.pointerId); set(true)(); });
    for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(t, set(false));
  }
  $('help-toggle').addEventListener('click', (e) => {
    $('help').hidden = !$('help').hidden;
    e.currentTarget.blur();
  });
  if (matchMedia('(pointer: coarse)').matches) $('help').hidden = true;

  const stick = { x: 0, y: 0 };
  const pad = $('stick');
  const knob = pad.firstElementChild;
  const drag = (e) => {
    if (!pad.hasPointerCapture(e.pointerId)) return;
    const r = pad.getBoundingClientRect();
    let x = (e.clientX - r.left - r.width / 2) / (r.width / 2);
    let y = (e.clientY - r.top - r.height / 2) / (r.height / 2);
    const len = Math.max(1, Math.hypot(x, y));
    stick.x = x / len;
    stick.y = y / len;
    knob.style.transform = `translate(${stick.x * 34}px, ${stick.y * 34}px)`;
  };
  const release = () => {
    stick.x = stick.y = 0;
    knob.style.transform = '';
  };
  pad.addEventListener('pointerdown', (e) => { pad.setPointerCapture(e.pointerId); drag(e); });
  pad.addEventListener('pointermove', drag);
  pad.addEventListener('pointerup', release);
  pad.addEventListener('pointercancel', release);
  return stick;
}
