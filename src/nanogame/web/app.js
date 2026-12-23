"use strict";
// The page side of nanogame: draws the scenes Python sends, sends back touch, keys and tilt,
// plays sounds. Messages: see _Runtime.receive and scene() in ../__init__.py, _desktop.py.

const W = 400;
const $ = (id) => document.getElementById(id);
const canvas = $("canvas"), ctx = canvas.getContext("2d");
const phone = $("phone"), screenEl = $("screen");
let ws = null, scene = null, logicalH = 722, scale = 1, dirty = true;

// ------------------------------------------------------------ connection

function send(m) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); }

function setStatus(text, cls) { const s = $("status"); s.textContent = text; s.className = cls || ""; }

function connect() {
  ws = new WebSocket("ws://" + location.host + "/ws");
  ws.onmessage = (e) => onMessage(JSON.parse(e.data));
  ws.onclose = () => { setStatus("Waiting for the game…", "off"); setTimeout(connect, 300); };
  ws.onerror = () => ws.close();
}

function onMessage(m) {
  switch (m.t) {
    case "config": return onConfig(m);
    case "frame":
      scene = m; dirty = true;
      $("empty").hidden = !m.empty;
      return;
    case "print": return log(m.s, m.err);
    case "hint": $("hint").textContent = "💡 " + m.text; $("hint").hidden = false; return;
    case "error":
      $("error").textContent = m.text; $("error").hidden = false;
      $("again").hidden = false;
      return setStatus("Stopped with an error", "err");
    case "stopped":
      $("again").hidden = false;
      return setStatus("Stopped · ↻ to run again", "off");
    case "ended":
      // Nothing was drawn: the greeting stays, there is nothing to play again
      $("again").hidden = !!(scene && scene.empty);
      return setStatus("The program ended · ↻ to run again", "off");
    case "vibrate":
      phone.classList.remove("shake"); void phone.offsetWidth; phone.classList.add("shake");
      if (navigator.vibrate) navigator.vibrate(Math.round(m.s * 1000));
      return;
    case "sound": return m.file ? playFile(m.file, m.v) : playSound(m.name, m.v);
    case "tone": return tone(m.f, m.s, m.v, now());
    case "melody": return melody(m.notes, m.beat, m.v);
    case "music": return startMusic(m.file, m.v);
    case "music_stop": return stopMusic();
  }
}

let webVersion = null;
function onConfig(m) {
  if (webVersion !== null && webVersion !== m.web) return location.reload();
  webVersion = m.web;
  $("file").textContent = m.file;
  document.title = m.file + " · nanogame";
  $("console").textContent = "";
  $("hint").hidden = $("error").hidden = $("again").hidden = true;
  stopMusic();
  phone.classList.toggle("keys", !!m.keys);
  $("pult").hidden = !m.keys;
  scene = null;
  $("empty").hidden = true;
  measured.clear();
  resize();
  send({ t: "size", h: logicalH });
  send({ t: "autoreload", on: $("autoreload").checked });
  sendTilt(true);
  setStatus("Running " + m.file);
}

function log(s, err) {
  const c = $("console");
  const span = document.createElement("span");
  if (err) span.className = "err";
  span.textContent = s;
  c.appendChild(span);
  c.scrollTop = c.scrollHeight;
}

$("restart").onclick = () => send({ t: "restart" });
// On the phone the IDE shows this over a finished program's canvas: the learner gets
// "play again" without writing a restart into the game.
$("again").onclick = () => send({ t: "restart" });
$("stop").onclick = () => { send({ t: "stop" }); stopMusic(); };
$("rounded").checked = localStorage.getItem("nanogame.rounded") === "1";
phone.classList.toggle("round", $("rounded").checked);
$("rounded").onchange = (e) => {
  localStorage.setItem("nanogame.rounded", e.target.checked ? "1" : "0");
  phone.classList.toggle("round", e.target.checked);
};
$("autoreload").checked = localStorage.getItem("nanogame.autoreload") !== "0";
$("autoreload").onchange = (e) => {
  localStorage.setItem("nanogame.autoreload", e.target.checked ? "1" : "0");
  send({ t: "autoreload", on: e.target.checked });
};

// ------------------------------------------------------------ drawing

function resize() {
  // The phone keeps its size and shrinks to fit the window; coordinates come from its rect.
  phone.style.transform = "";
  const fit = Math.min(1, (innerHeight - 24) / phone.offsetHeight, (document.querySelector("main").clientWidth - 24) / phone.offsetWidth);
  phone.style.transform = fit < 1 ? "scale(" + fit + ")" : "";
  const r = screenEl.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(r.width * dpr);
  canvas.height = Math.round(r.height * dpr);
  scale = r.width / W;
  logicalH = Math.round(r.height / scale);
  ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
  dirty = true;
}

const images = new Map();
function image(name) {
  let img = images.get(name);
  if (!img) {
    img = new Image();
    img.onload = () => { send({ t: "imgsize", name, w: img.naturalWidth, h: img.naturalHeight }); dirty = true; };
    img.src = "/file/" + encodeURIComponent(name);
    images.set(name, img);
  }
  return img.complete && img.naturalWidth ? img : null;
}

const FONT = 'system-ui, "Segoe UI", "Segoe UI Emoji", "Apple Color Emoji", sans-serif';
const measured = new Set();

function draw() {
  requestAnimationFrame(draw);
  if (!dirty) return;
  dirty = false;
  ctx.clearRect(0, 0, W, logicalH);
  if (!scene) return;
  if (scene.bg.startsWith("#")) {
    ctx.fillStyle = scene.bg;
    ctx.fillRect(0, 0, W, logicalH);
  } else {
    const img = image(scene.bg);
    if (img) {   // cover
      const k = Math.max(W / img.naturalWidth, logicalH / img.naturalHeight);
      const w = img.naturalWidth * k, h = img.naturalHeight * k;
      ctx.drawImage(img, (W - w) / 2, (logicalH - h) / 2, w, h);
    }
  }
  for (const o of scene.objs) drawThing(o);
}

// One thing; a figure ("f") draws its parts inside its own place, turn, scale and opacity.
function drawThing(o) {
    ctx.save();
    ctx.globalAlpha *= Math.max(0, Math.min(1, o.op));
    ctx.fillStyle = ctx.strokeStyle = o.c;
    if (o.k === "ln") {
      ctx.lineWidth = o.w; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(o.x1, o.y1); ctx.lineTo(o.x2, o.y2); ctx.stroke();
      ctx.restore();
      return;
    }
    ctx.translate(o.x, o.y);
    if (o.a) ctx.rotate(o.a * Math.PI / 180);
    ctx.lineJoin = "round";
    if (o.k === "f") {
      if (o.s !== 1) ctx.scale(o.s, o.s);
      if (o.f) ctx.scale(-1, 1);
      const parts = o.parts.slice().sort((a, b) => a.l - b.l);
      for (const p of parts) drawThing(p);
    } else if (o.k === "c") {
      ctx.beginPath(); ctx.arc(0, 0, Math.max(0, o.r), 0, Math.PI * 2);
      if (o.o > 0) { ctx.lineWidth = o.o; ctx.stroke(); } else ctx.fill();
    } else if (o.k === "r") {
      ctx.beginPath(); ctx.roundRect(-o.w / 2, -o.h / 2, o.w, o.h, Math.min(o.rd, Math.abs(o.w) / 2, Math.abs(o.h) / 2));
      if (o.o > 0) { ctx.lineWidth = o.o; ctx.stroke(); } else ctx.fill();
    } else if (o.k === "p") {
      ctx.beginPath();
      o.pts.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py)));
      ctx.closePath();
      if (o.o > 0) { ctx.lineWidth = o.o; ctx.stroke(); } else ctx.fill();
    } else if (o.k === "t") {
      ctx.font = o.size + "px " + FONT;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(o.s, 0, 0);
      const key = o.s + "\u0000" + o.size;
      if (!measured.has(key)) {
        measured.add(key);
        send({ t: "measure", s: o.s, size: o.size, w: ctx.measureText(o.s).width });
      }
    } else if (o.k === "s") {
      if (o.f) ctx.scale(-1, 1);
      if (o.file) {
        const img = image(o.img);
        if (img) ctx.drawImage(img, -o.w / 2, -o.h / 2, o.w, o.h);
      } else {
        ctx.font = o.size + "px " + FONT;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(o.img, 0, o.size * 0.06);
      }
    }
    ctx.restore();
}

// ------------------------------------------------------------ touch

let press = null;
function logical(e) {
  const r = canvas.getBoundingClientRect();
  return { x: (e.clientX - r.left) / scale, y: (e.clientY - r.top) / scale };
}
canvas.addEventListener("pointerdown", (e) => {
  canvas.setPointerCapture(e.pointerId);
  const p = logical(e);
  press = { x: p.x, y: p.y, t: performance.now() };
  send({ t: "down", x: p.x, y: p.y });
});
canvas.addEventListener("pointermove", (e) => {
  if (!press) return;
  const p = logical(e);
  send({ t: "move", x: p.x, y: p.y });
});
function up(e) {
  if (!press) return;
  const p = logical(e);
  const dx = p.x - press.x, dy = p.y - press.y;
  let swipe = null;
  if (Math.max(Math.abs(dx), Math.abs(dy)) > 30 && performance.now() - press.t < 700) {
    swipe = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up");
  }
  press = null;
  send({ t: "up", x: p.x, y: p.y, swipe });
}
canvas.addEventListener("pointerup", up);
canvas.addEventListener("pointercancel", up);

// ------------------------------------------------------------ keys (pult + keyboard)

const keyState = {};
function setKey(k, v) {
  if (!!keyState[k] === v) return;
  keyState[k] = v;
  const b = document.querySelector('#pult [data-k="' + k + '"]');
  if (b) b.classList.toggle("on", v);
  send({ t: "key", k, v });
}
for (const b of document.querySelectorAll("#pult button")) {
  b.addEventListener("pointerdown", (e) => { b.setPointerCapture(e.pointerId); setKey(b.dataset.k, true); });
  b.addEventListener("pointerup", () => setKey(b.dataset.k, false));
  b.addEventListener("pointercancel", () => setKey(b.dataset.k, false));
}
const KEYMAP = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", KeyZ: "a", Space: "a", KeyX: "b" };
const TILTKEYS = { KeyA: [-1, 0], KeyD: [1, 0], KeyW: [0, -1], KeyS: [0, 1] };
const tiltHeld = new Set();
addEventListener("keydown", (e) => {
  if (KEYMAP[e.code]) { setKey(KEYMAP[e.code], true); e.preventDefault(); }
  else if (TILTKEYS[e.code]) tiltHeld.add(e.code);
  else if (e.code === "KeyR" && !e.ctrlKey) send({ t: "restart" });
});
addEventListener("keyup", (e) => {
  if (KEYMAP[e.code]) setKey(KEYMAP[e.code], false);
  tiltHeld.delete(e.code);
});
addEventListener("blur", () => { for (const k in keyState) setKey(k, false); tiltHeld.clear(); });

// ------------------------------------------------------------ tilt

const tiltNow = { x: 0, y: 0 }, tiltSent = { x: 9, y: 9 };
let padDrag = false;
const pad = $("tiltpad");
function padSet(e) {
  const r = pad.getBoundingClientRect();
  tiltNow.x = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width) * 2 - 1));
  tiltNow.y = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height) * 2 - 1));
}
pad.addEventListener("pointerdown", (e) => { pad.setPointerCapture(e.pointerId); padDrag = true; padSet(e); });
pad.addEventListener("pointermove", (e) => { if (padDrag) padSet(e); });
pad.addEventListener("pointerup", () => { padDrag = false; });
function sendTilt(force) {
  if (force || Math.abs(tiltNow.x - tiltSent.x) > 0.005 || Math.abs(tiltNow.y - tiltSent.y) > 0.005) {
    tiltSent.x = tiltNow.x; tiltSent.y = tiltNow.y;
    send({ t: "tilt", x: +tiltNow.x.toFixed(3), y: +tiltNow.y.toFixed(3) });
    $("tiltdot").style.left = (50 + tiltNow.x * 50) + "%";
    $("tiltdot").style.top = (50 + tiltNow.y * 50) + "%";
    $("tiltval").textContent = "x " + tiltNow.x.toFixed(2) + " · y " + tiltNow.y.toFixed(2);
  }
}
setInterval(() => {
  if (!padDrag) {   // keys tilt the phone; letting go levels it, like putting it down
    let tx = 0, ty = 0;
    for (const c of tiltHeld) { tx += TILTKEYS[c][0]; ty += TILTKEYS[c][1]; }
    tiltNow.x += (tx - tiltNow.x) * 0.15;
    tiltNow.y += (ty - tiltNow.y) * 0.15;
    if (Math.abs(tiltNow.x) < 0.01) tiltNow.x = 0;
    if (Math.abs(tiltNow.y) < 0.01) tiltNow.y = 0;
  }
  sendTilt(false);
}, 1000 / 60);

// ------------------------------------------------------------ sound

let ac = null, master = null;
function unlock() {
  if (!ac) {
    ac = new AudioContext();
    master = ac.createGain();
    master.gain.value = 0.5;
    master.connect(ac.destination);
  }
  ac.resume();
  $("sound").hidden = true;
}
addEventListener("pointerdown", unlock, { capture: true });
addEventListener("keydown", unlock, { capture: true });
const now = () => (ac ? ac.currentTime : 0);

function osc(type, f0, f1, dur, vol, t0) {
  if (!ac) return;
  const o = ac.createOscillator(), g = ac.createGain();
  o.type = type;
  o.frequency.setValueAtTime(f0, t0);
  if (f1) o.frequency.exponentialRampToValueAtTime(f1, t0 + dur);
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(Math.max(0.0002, vol), t0 + 0.006);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  o.connect(g).connect(master);
  o.start(t0);
  o.stop(t0 + dur + 0.05);
}
function noise(dur, vol, t0, cutoff) {
  if (!ac) return;
  const n = Math.floor(ac.sampleRate * dur), buf = ac.createBuffer(1, n, ac.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const src = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain();
  src.buffer = buf; f.type = "lowpass"; f.frequency.value = cutoff;
  g.gain.setValueAtTime(vol, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  src.connect(f).connect(g).connect(master);
  src.start(t0);
}
const N = (s) => 440 * Math.pow(2, (s - 69) / 12);   // midi → Hz
const SOUNDS = {
  pop: (v, t) => osc("sine", 380, 900, 0.08, 0.6 * v, t),
  click: (v, t) => osc("square", 1800, 0, 0.025, 0.15 * v, t),
  coin: (v, t) => { osc("square", N(83), 0, 0.07, 0.25 * v, t); osc("square", N(88), 0, 0.3, 0.25 * v, t + 0.07); },
  jump: (v, t) => osc("square", 220, 700, 0.18, 0.25 * v, t),
  hit: (v, t) => { noise(0.12, 0.5 * v, t, 1500); osc("sine", 160, 50, 0.15, 0.6 * v, t); },
  laser: (v, t) => osc("sawtooth", 1500, 160, 0.2, 0.2 * v, t),
  explode: (v, t) => { noise(0.7, 0.8 * v, t, 700); osc("sine", 90, 30, 0.5, 0.6 * v, t); },
  power: (v, t) => { osc("square", 300, 1200, 0.4, 0.18 * v, t); osc("triangle", 600, 2400, 0.4, 0.2 * v, t); },
  win: (v, t) => [72, 76, 79, 84].forEach((m, i) => osc("triangle", N(m), 0, i === 3 ? 0.4 : 0.12, 0.45 * v, t + i * 0.11)),
  lose: (v, t) => [67, 64, 60, 48].forEach((m, i) => osc("square", N(m), 0, i === 3 ? 0.5 : 0.17, 0.2 * v, t + i * 0.18)),
};
function playSound(name, v) {
  if (!ac) return nudgeSound();
  SOUNDS[name](v, now());
}
function tone(f, s, v, t) {
  if (!ac) return nudgeSound();
  osc("triangle", f, 0, Math.max(0.03, s), v, t);
}
function melody(notes, beat, v) {
  if (!ac) return nudgeSound();
  let t = now();
  for (const f of notes) {
    if (f) osc("triangle", f, 0, beat * 0.9, v, t);
    t += beat;
  }
}
function playFile(name, v) {
  const a = new Audio("/file/" + encodeURIComponent(name));
  a.volume = Math.max(0, Math.min(1, v));
  a.play().catch(nudgeSound);
}
let musicEl = null;
function startMusic(name, v) {
  stopMusic();
  musicEl = new Audio("/file/" + encodeURIComponent(name));
  musicEl.loop = true;
  musicEl.volume = Math.max(0, Math.min(1, v));
  musicEl.play().catch(nudgeSound);
}
function stopMusic() { if (musicEl) { musicEl.pause(); musicEl = null; } }
function nudgeSound() { const b = $("sound"); b.hidden = false; b.animate([{ transform: "scale(1.15)" }, { transform: "none" }], 200); }
$("sound").onclick = unlock;

// ------------------------------------------------------------ start

addEventListener("resize", () => { resize(); });
resize();
requestAnimationFrame(draw);
connect();
