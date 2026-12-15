// kid_paper_games drawing-game runtime. The game script uses the global `G`; see docs/game/runtime.md.
(function () {
  "use strict";
  const CFG = window.KPG_CONFIG;
  const L = CFG.language || "zh";
  const T = {
    zh: { setup: "家长设置", minutes: "玩多久", start: "开始，交给孩子", sound: "声音", music: "背景音乐",
      on: "开", off: "关", bye: "今天就玩到这里，下次见！", parent: "家长查看", gate: "请家长回答",
      wrong: "不对，再算算", report: "今天的结果", again: "再玩一次", close: "关闭", used: "今天的时间已经用完啦",
      tries: "共 %n 次，一次就对 %f 次", helped: "，需要帮忙 %h 次", missed: "出错的：", none: "这次没有记录到练习。",
      locked: "要再玩，请家长解锁。", unlock: "家长解锁", ok: "确定", min: "分钟" },
    en: { setup: "For parents", minutes: "Play time", start: "Start, hand it to the child", sound: "Sound", music: "Music",
      on: "On", off: "Off", bye: "That's all for today. See you next time!", parent: "For parents", gate: "Parents, please answer",
      wrong: "Not quite, try again", report: "Today's results", again: "Play again", close: "Close", used: "Today's play time is used up",
      tries: "%n tries, %f right the first time", helped: ", %h with help", missed: "Missed: ", none: "No practice was recorded.",
      locked: "A parent can unlock another round.", unlock: "Parent unlock", ok: "OK", min: "min" },
    fr: { setup: "Pour les parents", minutes: "Durée", start: "Commencer, donner à l'enfant", sound: "Son", music: "Musique",
      on: "Oui", off: "Non", bye: "C'est fini pour aujourd'hui. À bientôt !", parent: "Pour les parents", gate: "Parents, répondez",
      wrong: "Pas tout à fait, réessayez", report: "Résultats du jour", again: "Rejouer", close: "Fermer", used: "Le temps de jeu est écoulé",
      tries: "%n essais, %f justes du premier coup", helped: ", %h avec aide", missed: "Erreurs : ", none: "Aucun exercice enregistré.",
      locked: "Un parent peut débloquer une autre partie.", unlock: "Déblocage parent", ok: "OK", min: "min" },
  }[L] || {};

  const canvas = document.getElementById("stage");
  const ctx = canvas.getContext("2d");
  const W = CFG.scene.page[0], H = CFG.scene.page[1];
  const STOP = { stop: true };
  let view = { k: 1, ox: 0, oy: 0 };
  let over = false, ending = false, started = false, paused = false;
  let now = 0;
  const imgs = {};
  const sprites = [];
  const tweens = [];
  const fx = [];
  const records = [], notes = [];
  let warnFn = null, endFn = null, mainFn = null, tapWorld = null;
  let seconds = 300, startAt = 0, warned = false;

  // ------------------------------------------------------------ helpers
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const EASE = {
    linear: t => t,
    inOut: t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2,
    out: t => 1 - Math.pow(1 - t, 3),
    back: t => 1 + 2.7 * Math.pow(t - 1, 3) + 1.7 * Math.pow(t - 1, 2),
    bounce: t => { const n = 7.5625, d = 2.75; if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + .75; if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + .9375; return n * (t -= 2.625 / d) * t + .984375; },
  };
  function guard(p) {
    if (over && !ending) return Promise.reject(STOP);
    return p.then(v => { if (over && !ending) throw STOP; return v; });
  }
  function wait(ms) { return guard(new Promise(r => setTimeout(r, ms))); }
  const HEAD = { right: 0, down: Math.PI / 2, left: Math.PI, up: -Math.PI / 2 };

  function alphaMap(img) {
    const c = document.createElement("canvas");
    c.width = img.width; c.height = img.height;
    const x = c.getContext("2d"); x.drawImage(img, 0, 0);
    try { return x.getImageData(0, 0, c.width, c.height).data; } catch (e) { return null; }
  }

  // ------------------------------------------------------------ sprites
  class Sprite {
    constructor(img, o) {
      this.img = img; this.w = img.width; this.h = img.height;
      this.x = 0; this.y = 0; this.rot = 0; this.scale = 1; this.sx = 1; this.sy = 1; this.alpha = 1;
      this.z = 0; this.visible = true; this.flip = false; this.anim = "none"; this.head = "right";
      this.phase = Math.random() * 6; this.moving = 0; this.heading = 0; this.turn = 0;
      this.tapFn = null; this.dragOpt = null; this.bubble = null; this.alpha_ = null; this.id = "";
      Object.assign(this, o || {});
      this.home = { x: this.x, y: this.y };
      this.heading = HEAD[this.head] || 0;
      sprites.push(this);
    }
    get left() { return this.x - this.w * this.scale / 2; }
    get top() { return this.y - this.h * this.scale / 2; }
    to(props, ms, ease) {
      ms = ms == null ? 600 : ms;
      const from = {};
      for (const k in props) from[k] = this[k];
      const self = this;
      return guard(new Promise(res => tweens.push({ s: self, from, props, t0: now, ms, ease: EASE[ease || "inOut"], res })));
    }
    moveTo(x, y, opt) {
      opt = opt || {};
      const d = Math.hypot(x - this.x, y - this.y);
      const speed = opt.speed || 260;
      const ms = opt.ms || Math.max(250, d / speed * 1000);
      if (d > 2) {
        if (this.anim === "swim") this.turnTo(Math.atan2(y - this.y, x - this.x));
        else if (this.head === "left" || this.head === "right") this.flip = (x < this.x) !== (this.head === "left");
      }
      this.moving++;
      const p = this.to({ x, y }, ms, opt.ease || "inOut");
      const done = () => { this.moving = Math.max(0, this.moving - 1); };
      p.then(done, done);
      return p;
    }
    turnTo(angle) { this.turn = angle; }
    face(x, y) { if (this.anim === "swim") this.turnTo(Math.atan2(y - this.y, x - this.x)); else this.flip = (x < this.x) !== (this.head === "left"); }
    hop(height) { const y = this.y, h = height || this.h * this.scale * 0.25; return this.to({ y: y - h }, 180, "out").then(() => this.to({ y }, 220, "bounce")); }
    shake() { const x = this.x; return this.to({ x: x - 12 }, 70).then(() => this.to({ x: x + 12 }, 110)).then(() => this.to({ x: x - 8 }, 90)).then(() => this.to({ x }, 70)); }
    pulse() { const s = this.scale; return this.to({ scale: s * 1.18 }, 160, "out").then(() => this.to({ scale: s }, 260, "back")); }
    spin() { const r = this.rot; return this.to({ rot: r + Math.PI * 2 }, 700).then(() => { this.rot = r; }); }
    goHome(ms) { return this.moveTo(this.home.x, this.home.y, { ms }); }
    say(text, opt) { const ms = opt && opt.ms || readTime(text) + 2000; this.bubble = { text, until: now + ms }; return wait(Math.min(readTime(text), 2500)); }
    onTap(fn) { this.tapFn = fn; return this; }
    draggable(opt) { this.dragOpt = opt || {}; return this; }
    remove() { const i = sprites.indexOf(this); if (i >= 0) sprites.splice(i, 1); }
    show() { this.visible = true; return this; }
    hide() { this.visible = false; return this; }
    clone(o) { return new Sprite(this.img, Object.assign({ x: this.x, y: this.y, scale: this.scale, anim: this.anim, head: this.head, z: this.z }, o || {})); }
    contains(px, py) {
      if (!this.visible) return false;
      let dx = px - this.x, dy = py - this.y;
      const c = Math.cos(-this.rot), s = Math.sin(-this.rot);
      let lx = (dx * c - dy * s) / (this.scale * this.sx), ly = (dx * s + dy * c) / (this.scale * this.sy);
      if (this.flip) lx = -lx;
      const ix = Math.floor(lx + this.w / 2), iy = Math.floor(ly + this.h / 2);
      if (ix < 0 || iy < 0 || ix >= this.w || iy >= this.h) return false;
      if (this.isCard) return true;
      if (this.alpha_ === null) this.alpha_ = alphaMap(this.img) || false;
      if (!this.alpha_) return true;
      // forgiving: a small finger near the edge still counts
      for (const [ox, oy] of [[0, 0], [12, 0], [-12, 0], [0, 12], [0, -12]]) {
        const qx = clamp(ix + ox, 0, this.w - 1), qy = clamp(iy + oy, 0, this.h - 1);
        if (this.alpha_[(qy * this.w + qx) * 4 + 3] > 40) return true;
      }
      return false;
    }
    near(other, dist) {
      const ox = other.x != null ? other.x : other[0], oy = other.y != null ? other.y : other[1];
      return Math.hypot(this.x - ox, this.y - oy) < (dist || 80);
    }
  }

  function drawSprite(sp) {
    if (!sp.visible || sp.alpha <= 0) return;
    const t = now / 1000;
    let x = sp.x, y = sp.y, rot = sp.rot, sx = sp.sx * sp.scale, sy = sp.sy * sp.scale;
    const moving = sp.moving > 0 || sp.dragging;
    const ph = sp.phase + t;
    let bend = 0;
    switch (sp.anim) {
      case "swim": {
        const want = sp.turn != null ? sp.turn : sp.heading;
        let d = Math.atan2(Math.sin(want - sp.heading), Math.cos(want - sp.heading));
        sp.heading += d * Math.min(1, 0.12);
        rot += sp.heading - (HEAD[sp.head] || 0);
        bend = moving ? 0.16 : 0.06;
        y += Math.sin(ph * 1.3) * 3;
        break;
      }
      case "walk":
        if (moving) { y -= Math.abs(Math.sin(ph * 9)) * 10; rot += Math.sin(ph * 9) * 0.07; }
        else { sy *= 1 + Math.sin(ph * 2) * 0.02; }
        break;
      case "hop":
        if (moving) { y -= Math.abs(Math.sin(ph * 7)) * 26; sy *= 1 + Math.sin(ph * 14) * 0.05; }
        else { sy *= 1 + Math.sin(ph * 2.2) * 0.025; }
        break;
      case "sway": rot += Math.sin(ph * 1.4) * 0.05; break;
      case "float": y += Math.sin(ph * 0.9) * 5; rot += Math.sin(ph * 0.7) * 0.03; break;
    }
    ctx.save();
    ctx.globalAlpha = sp.alpha;
    if (sp.anim === "sway") {           // sway from the bottom, like a plant
      const by = y + sp.h * sy / 2;
      ctx.translate(x, by); ctx.rotate(rot); ctx.translate(0, -sp.h * sy / 2);
    } else { ctx.translate(x, y); ctx.rotate(rot); }
    ctx.scale(sp.flip ? -sx : sx, sy);
    if (sp.shadow !== false && !sp.isCard) {
      ctx.save(); ctx.globalAlpha = sp.alpha * 0.22;
      ctx.drawImage(silhouette(sp), -sp.w / 2 + 6, -sp.h / 2 + 10); ctx.restore();
    }
    if (bend) drawBent(sp, ph, bend); else ctx.drawImage(sp.img, -sp.w / 2, -sp.h / 2);
    ctx.restore();
  }

  function drawBent(sp, ph, amp) {
    // the body waves more toward the tail; the head stays steady
    const alongX = sp.head === "left" || sp.head === "right";
    const len = alongX ? sp.w : sp.h, n = 28, step = len / n;
    const headAtStart = sp.head === "left" || sp.head === "up";
    const A = (alongX ? sp.h : sp.w) * amp;
    for (let i = 0; i < n; i++) {
      const a0 = i * step;
      const u = headAtStart ? (a0 + step / 2) / len : 1 - (a0 + step / 2) / len;
      const off = A * Math.pow(u, 1.6) * Math.sin(ph * 5 - u * 5);
      if (alongX) ctx.drawImage(sp.img, a0, 0, step + 1, sp.h, -sp.w / 2 + a0, -sp.h / 2 + off, step + 1, sp.h);
      else ctx.drawImage(sp.img, 0, a0, sp.w, step + 1, -sp.w / 2 + off, -sp.h / 2 + a0, sp.w, step + 1);
    }
  }

  function card(text, o) {
    o = o || {};
    const fs = o.size || 64;
    const c = document.createElement("canvas");
    const m = c.getContext("2d");
    m.font = "bold " + fs + "px " + FONT;
    const tw = m.measureText(text).width;
    const w = o.w || Math.max(fs * 1.4, tw + fs * 0.8), h = o.h || fs * 1.5;
    c.width = w + 8; c.height = h + 8;
    m.fillStyle = "rgba(0,0,0,.18)"; roundRect(m, 6, 7, w, h, 18); m.fill();
    m.fillStyle = o.color || "#fff8e6"; roundRect(m, 2, 2, w, h, 18); m.fill();
    m.lineWidth = 4; m.strokeStyle = o.border || "#5a3d22"; roundRect(m, 2, 2, w, h, 18); m.stroke();
    m.fillStyle = o.ink || "#3a2614"; m.font = "bold " + fs + "px " + FONT;
    m.textAlign = "center"; m.textBaseline = "middle"; m.fillText(text, 2 + w / 2, 4 + h / 2);
    const sp = new Sprite(c, Object.assign({ isCard: true, z: 50, shadow: false }, o));
    sp.text = text;
    return sp;
  }
  function roundRect(m, x, y, w, h, r) { m.beginPath(); m.moveTo(x + r, y); m.arcTo(x + w, y, x + w, y + h, r); m.arcTo(x + w, y + h, x, y + h, r); m.arcTo(x, y + h, x, y, r); m.arcTo(x, y, x + w, y, r); m.closePath(); }
  const FONT = '"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC","Arial Rounded MT Bold",sans-serif';

  // ------------------------------------------------------------ sound: everything is synthesized, nothing is bundled
  let ac = null, master = null, soundOn = true, musicOn = false, musicTimer = null;
  function audio() {
    if (!ac) { const A = window.AudioContext || window.webkitAudioContext; if (!A) return null; ac = new A(); master = ac.createGain(); master.gain.value = 0.5; master.connect(ac.destination); }
    if (ac.state === "suspended") ac.resume();
    return ac;
  }
  function tone(f, t0, dur, type, vol, f2) {
    const a = audio(); if (!a || !soundOn) return;
    const o = a.createOscillator(), g = a.createGain();
    o.type = type || "sine"; o.frequency.setValueAtTime(f, a.currentTime + t0);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, a.currentTime + t0 + dur);
    g.gain.setValueAtTime(0.0001, a.currentTime + t0);
    g.gain.exponentialRampToValueAtTime(vol || 0.3, a.currentTime + t0 + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0001, a.currentTime + t0 + dur);
    o.connect(g); g.connect(master); o.start(a.currentTime + t0); o.stop(a.currentTime + t0 + dur + 0.05);
  }
  function noise(t0, dur, vol, hp) {
    const a = audio(); if (!a || !soundOn) return;
    const b = a.createBuffer(1, Math.floor(a.sampleRate * dur), a.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
    const s = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain();
    s.buffer = b; f.type = "bandpass"; f.frequency.value = hp || 900; g.gain.value = vol || 0.3;
    s.connect(f); f.connect(g); g.connect(master); s.start(a.currentTime + t0);
  }
  const SFX = {
    pop: () => tone(520, 0, .09, "sine", .35, 900),
    tap: () => tone(700, 0, .06, "triangle", .2),
    ding: () => { tone(1046, 0, .5, "sine", .3); tone(1568, .02, .4, "sine", .12); },
    good: () => { [523, 659, 784].forEach((f, i) => tone(f, i * .09, .25, "triangle", .28)); },
    tada: () => { [523, 659, 784, 1046].forEach((f, i) => tone(f, i * .1, i === 3 ? .7 : .2, "triangle", .3)); },
    oops: () => { tone(330, 0, .18, "sine", .25, 260); tone(262, .16, .25, "sine", .2, 220); },
    boing: () => tone(180, 0, .35, "sine", .35, 520),
    whoosh: () => noise(0, .35, .25, 1400),
    splash: () => { noise(0, .3, .35, 700); tone(900, .02, .12, "sine", .1, 300); },
    bubble: () => { tone(400, 0, .08, "sine", .25, 1100); tone(600, .07, .07, "sine", .15, 1300); },
    tick: () => tone(1500, 0, .03, "square", .08),
    nom: () => { tone(300, 0, .07, "square", .12, 200); tone(260, .09, .08, "square", .12, 180); },
  };
  function sfx(name) { try { (SFX[name] || SFX.tap)(); } catch (e) { /* sound is optional */ } }
  function music(on) {
    musicOn = on;
    if (musicTimer) { clearInterval(musicTimer); musicTimer = null; }
    if (!on) return;
    const scale = [392, 440, 523, 587, 659, 784];
    let i = 0;
    musicTimer = setInterval(() => {
      if (!soundOn || paused) return;
      const f = scale[(i * 3 + (i >> 2)) % scale.length];
      tone(f, 0, .5, "sine", .05); if (i % 4 === 0) tone(f / 2, 0, 1.2, "sine", .04);
      i++;
    }, 520);
  }

  // ------------------------------------------------------------ text (no synthetic voice for now: it sounded creepy)
  const subtitle = document.getElementById("subtitle");
  let subTimer = null;
  function readTime(text) { return 900 + text.length * (L === "zh" ? 240 : 70); }
  function speak(text) {
    subtitle.textContent = text; subtitle.style.opacity = 1;
    clearTimeout(subTimer);
    const ms = readTime(text);
    subTimer = setTimeout(() => { subtitle.style.opacity = 0; }, ms + 2500);
    return wait(Math.min(ms, 2500));
  }

  // ------------------------------------------------------------ effects
  function burst(x, y, kind) {
    const n = kind === "confetti" ? 60 : 16;
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, v = 120 + Math.random() * 260;
      fx.push({ kind, x: kind === "confetti" ? Math.random() * W : x, y: kind === "confetti" ? -20 : y,
        vx: kind === "confetti" ? (Math.random() - .5) * 80 : Math.cos(a) * v, vy: kind === "confetti" ? 150 + Math.random() * 200 : Math.sin(a) * v - (kind === "bubbles" ? 160 : 0),
        t0: now, life: kind === "confetti" ? 3500 : 900 + Math.random() * 500, r: 6 + Math.random() * 10, hue: Math.random() * 360 });
    }
  }
  function ripple(x, y) { fx.push({ kind: "ripple", x, y, t0: now, life: 1300 }); }
  function drawFx(dt) {
    for (let i = fx.length - 1; i >= 0; i--) {
      const f = fx[i], a = (now - f.t0) / f.life;
      if (a >= 1) { fx.splice(i, 1); continue; }
      ctx.save(); ctx.globalAlpha = 1 - a;
      if (f.kind === "ripple") {
        ctx.strokeStyle = "rgba(255,255,255,.8)"; ctx.lineWidth = 4;
        for (const d of [0, .25]) { const b = a - d; if (b > 0) { ctx.beginPath(); ctx.ellipse(f.x, f.y, 10 + b * 90, 6 + b * 55, 0, 0, 7); ctx.stroke(); } }
      } else {
        f.x += f.vx * dt; f.y += f.vy * dt;
        if (f.kind !== "bubbles") f.vy += 400 * dt * (f.kind === "confetti" ? 0.1 : 1);
        if (f.kind === "stars") { ctx.fillStyle = "hsl(" + (45 + f.hue % 20) + ",95%,60%)"; star(f.x, f.y, f.r); }
        else if (f.kind === "hearts") { ctx.fillStyle = "hsl(" + (340 + f.hue % 20) + ",85%,62%)"; heart(f.x, f.y, f.r); }
        else if (f.kind === "bubbles") { ctx.strokeStyle = "rgba(255,255,255,.9)"; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, 7); ctx.stroke(); }
        else { ctx.fillStyle = "hsl(" + f.hue + ",85%,60%)"; ctx.fillRect(f.x, f.y, f.r, f.r * .6); }
      }
      ctx.restore();
    }
  }
  function star(x, y, r) { ctx.beginPath(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 - Math.PI / 2, q = i % 2 ? r * .45 : r; ctx.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } ctx.fill(); }
  function heart(x, y, r) { ctx.beginPath(); ctx.moveTo(x, y + r * .4); ctx.bezierCurveTo(x - r * 1.2, y - r * .6, x - r * .4, y - r * 1.3, x, y - r * .5); ctx.bezierCurveTo(x + r * .4, y - r * 1.3, x + r * 1.2, y - r * .6, x, y + r * .4); ctx.fill(); }

  function drawBubbles() {
    for (const sp of sprites) {
      if (!sp.bubble || !sp.visible) continue;
      if (now > sp.bubble.until) { sp.bubble = null; continue; }
      const fs = 38; ctx.font = "bold " + fs + "px " + FONT;
      const tw = Math.min(ctx.measureText(sp.bubble.text).width, W * .6);
      const bx = clamp(sp.x - tw / 2 - 20, 10, W - tw - 50), by = Math.max(10, sp.y - sp.h * sp.scale / 2 - fs * 2.2);
      ctx.fillStyle = "rgba(255,255,255,.95)"; roundRect(ctx, bx, by, tw + 40, fs * 1.6, 22); ctx.fill();
      ctx.strokeStyle = "#5a3d22"; ctx.lineWidth = 3; ctx.stroke();
      ctx.fillStyle = "#3a2614"; ctx.textBaseline = "middle"; ctx.fillText(sp.bubble.text, bx + 20, by + fs * .82, W * .6);
    }
  }

  // ------------------------------------------------------------ frame loop
  function fit() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr;
    const k = Math.min(canvas.width / W, canvas.height / H);
    view = { k, ox: (canvas.width - W * k) / 2, oy: (canvas.height - H * k) / 2, dpr };
  }
  addEventListener("resize", fit);
  let last = 0;
  function frame(t) {
    const dt = Math.min(0.05, (t - last) / 1000 || 0); last = t; now = t;
    for (let i = tweens.length - 1; i >= 0; i--) {
      const tw = tweens[i], a = tw.ms ? clamp((now - tw.t0) / tw.ms, 0, 1) : 1, e = tw.ease(a);
      for (const k in tw.props) tw.s[k] = lerp(tw.from[k], tw.props[k], e);
      if (a >= 1) { tweens.splice(i, 1); tw.res(); }
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (view.ox > 1 || view.oy > 1) {        // fill the bars with a soft, dimmed copy of the drawing
      const k2 = Math.max(canvas.width / W, canvas.height / H);
      ctx.drawImage(bars(), (canvas.width - W * k2) / 2, (canvas.height - H * k2) / 2, W * k2, H * k2);
    }
    ctx.setTransform(view.k, 0, 0, view.k, view.ox, view.oy);
    ctx.drawImage(imgs.background, 0, 0, W, H);
    sprites.slice().sort((a, b) => a.z - b.z || (a.dragging ? 1 : 0) - (b.dragging ? 1 : 0)).forEach(drawSprite);
    drawFx(dt);
    drawBubbles();
    if (started && !over) {
      const left = timeLeft();
      if (!warned && left <= 30) { warned = true; if (warnFn) run(warnFn); }
      if (left <= 0) finish();
      drawClock(left);
    }
    requestAnimationFrame(frame);
  }
  let barsCache = null;
  function bars() {                          // filters are slow: make the blurred copy once
    if (!barsCache) {
      const c = document.createElement("canvas"), s = 0.1;
      c.width = Math.max(1, Math.round(W * s)); c.height = Math.max(1, Math.round(H * s));
      const m = c.getContext("2d");
      m.drawImage(imgs.background, 0, 0, c.width, c.height);
      m.fillStyle = "rgba(0,0,0,.45)"; m.fillRect(0, 0, c.width, c.height);
      barsCache = c;
    }
    return barsCache;
  }
  function silhouette(sp) {
    if (!sp.shadow_) {
      const c = document.createElement("canvas"); c.width = sp.w; c.height = sp.h;
      const m = c.getContext("2d"); m.drawImage(sp.img, 0, 0);
      m.globalCompositeOperation = "source-in"; m.fillStyle = "#000"; m.fillRect(0, 0, sp.w, sp.h);
      sp.shadow_ = c;
    }
    return sp.shadow_;
  }
  function drawClock(left) {
    ctx.setTransform(view.dpr, 0, 0, view.dpr, 0, 0);
    const r = 22, x = innerWidth - 40, y = 40, a = left / seconds;
    ctx.fillStyle = "rgba(255,255,255,.85)"; ctx.beginPath(); ctx.arc(x, y, r + 5, 0, 7); ctx.fill();
    ctx.fillStyle = a > .1 ? "#f6b73c" : "#e0604f";
    ctx.beginPath(); ctx.moveTo(x, y); ctx.arc(x, y, r, -Math.PI / 2, -Math.PI / 2 + a * Math.PI * 2); ctx.closePath(); ctx.fill();
  }
  function timeLeft() { return seconds - (Date.now() - startAt) / 1000; }

  // ------------------------------------------------------------ input
  let drag = null;
  function world(e) { const r = canvas.getBoundingClientRect(), d = view.dpr; return [((e.clientX - r.left) * d - view.ox) / view.k, ((e.clientY - r.top) * d - view.oy) / view.k]; }
  function topAt(x, y, want) {
    const list = sprites.filter(s => (want === "drag" ? s.dragOpt : (s.tapFn || s.dragOpt)) && s.contains(x, y));
    list.sort((a, b) => b.z - a.z);
    return list[0];
  }
  canvas.addEventListener("pointerdown", e => {
    if (!started || over || paused) return;
    audio();
    const [x, y] = world(e);
    const d = topAt(x, y, "drag");
    if (d) {
      drag = { s: d, dx: d.x - x, dy: d.y - y, x0: d.x, y0: d.y, moved: false };
      d.dragging = true; d.zSave = d.z; d.z = 1000; d._sc = d.scale; d.scale = d._sc * 1.08;
      canvas.setPointerCapture(e.pointerId); sfx("pop");
      if (d.dragOpt.onPick) run(() => d.dragOpt.onPick(d));
      return;
    }
    const s = topAt(x, y, "tap");
    if (s && s.tapFn) { sfx("tap"); run(() => s.tapFn(s, x, y)); return; }
    if (tapWorld) run(() => tapWorld(x, y));
  });
  canvas.addEventListener("pointermove", e => {
    if (!drag) return;
    const [x, y] = world(e);
    drag.s.x = clamp(x + drag.dx, 0, W); drag.s.y = clamp(y + drag.dy, 0, H);
    if (Math.hypot(drag.s.x - drag.x0, drag.s.y - drag.y0) > 8) drag.moved = true;
  });
  const up = () => {
    if (!drag) return;
    const d = drag; drag = null;
    const s = d.s; s.dragging = false; s.z = s.zSave; s.scale = s._sc;
    if (!d.moved && s.tapFn) { run(() => s.tapFn(s, s.x, s.y)); return; }
    const opt = s.dragOpt;
    Promise.resolve(opt.onDrop ? opt.onDrop(s, s.x, s.y) : true).then(ok => {
      if (ok === false && opt.snapBack !== false) s.to({ x: d.x0, y: d.y0 }, 300, "out").catch(() => {});
    }).catch(err => { if (err !== STOP) console.error(err); });
  };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);

  function run(fn) { try { const p = fn(); if (p && p.catch) p.catch(err => { if (err !== STOP) console.error(err); }); } catch (err) { if (err !== STOP) console.error(err); } }

  // ------------------------------------------------------------ records and report
  function record(skill, ok, o) { o = o || {}; records.push({ skill, ok: !!ok, item: o.item || "", help: !!o.help, first: o.first !== false, t: Date.now() }); }
  function reportHTML() {
    const by = {};
    for (const r of records) (by[r.skill] = by[r.skill] || []).push(r);
    const esc = s => String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
    let h = "";
    for (const k in by) {
      const rs = by[k], firsts = rs.filter(r => r.first);
      const right = firsts.filter(r => r.ok).length, helped = rs.filter(r => r.help).length;
      const miss = [...new Set(rs.filter(r => !r.ok && r.item).map(r => r.item))];
      h += "<h3>" + esc(k) + "</h3><p>" + T.tries.replace("%n", firsts.length).replace("%f", right) +
        (helped ? T.helped.replace("%h", helped) : "") + "</p>" + (miss.length ? "<p>" + T.missed + esc(miss.join("，")) + "</p>" : "");
    }
    if (notes.length) h += "<ul>" + notes.map(n => "<li>" + esc(n) + "</li>").join("") + "</ul>";
    return h || "<p>" + T.none + "</p>";
  }

  // ------------------------------------------------------------ shell: parent setup, time limit, ending, report
  const $ = id => document.getElementById(id);
  const KEY = "kpg-game-" + CFG.id;
  function panel(id) { for (const p of document.querySelectorAll(".panel")) p.hidden = p.id !== id; }
  function gate(then) {
    const a = 11 + Math.floor(Math.random() * 30), b = 11 + Math.floor(Math.random() * 30);
    panel("gate"); $("gate-q").textContent = a + " + " + b + " = ?"; $("gate-in").value = ""; $("gate-msg").textContent = "";
    $("gate-ok").onclick = () => {
      if (parseInt($("gate-in").value, 10) === a + b) then();
      else $("gate-msg").textContent = T.wrong;
    };
  }
  function setup() {
    $("title").textContent = CFG.title || "";
    for (const k of ["setup", "minutes", "sound", "music", "start", "parent", "again", "close", "unlock", "ok"]) {
      const el = document.querySelector("[data-t=" + k + "]"); if (el) el.textContent = T[k];
    }
    document.querySelectorAll("[data-t]").forEach(el => { if (T[el.dataset.t]) el.textContent = T[el.dataset.t]; });
    const mins = $("mins");
    [3, 5, 8, 10].forEach(m => {
      const b = document.createElement("button"); b.textContent = m + " " + T.min; b.className = m === 5 ? "on" : "";
      b.onclick = () => { seconds = m * 60; mins.querySelectorAll("button").forEach(x => x.className = ""); b.className = "on"; };
      mins.appendChild(b);
    });
    toggle("snd", true, v => { soundOn = v; });
    toggle("mus", false, v => { musicOn = v; });
    $("go").onclick = begin;
    $("bye-parent").onclick = () => gate(showReport);
    $("rep-again").onclick = () => { localStorage.removeItem(KEY); location.reload(); };
    $("rep-close").onclick = () => panel("bye");
    $("lock-unlock").onclick = () => gate(() => { localStorage.removeItem(KEY); location.reload(); });
    const lock = JSON.parse(localStorage.getItem(KEY) || "null");
    if (lock && Date.now() - lock.at < 3 * 3600 * 1000) { panel("lock"); $("lock-msg").textContent = T.used + "。" + T.locked; return; }
    panel("setup");
  }
  function toggle(id, init, set) {
    const el = $(id); let v = init;
    const show = () => { el.textContent = v ? T.on : T.off; el.className = v ? "on" : ""; set(v); };
    el.onclick = () => { v = !v; show(); }; show();
  }
  function begin() {
    audio(); panel(null); started = true; startAt = Date.now();
    localStorage.setItem(KEY, JSON.stringify({ at: Date.now() + seconds * 1000, done: false }));
    if (musicOn) music(true);
    if (mainFn) run(mainFn);
  }
  function finish() {
    if (over) return;
    over = true; drag = null;
    for (const sp of sprites) if (sp.isCard) sp.visible = false;   // questions vanish when time is up
    localStorage.setItem(KEY, JSON.stringify({ at: Date.now(), done: true }));
    ending = true;
    const story = endFn ? Promise.resolve().then(endFn).catch(e => { if (e !== STOP) console.error(e); }) : Promise.resolve();
    Promise.race([story, new Promise(r => setTimeout(r, 25000))]).then(() => {
      ending = false; music(false);
      $("bye-msg").textContent = T.bye; panel("bye");
    });
  }
  function showReport() { $("rep-body").innerHTML = reportHTML(); panel("report"); }

  function showError(e) {
    subtitle.textContent = "Game script error: " + (e && e.message || e); subtitle.style.opacity = 1;
  }
  window.addEventListener("error", ev => showError(ev.error || ev.message));

  // ------------------------------------------------------------ public API
  window.G = {
    W, H, language: L,
    part: id => sprites.find(s => s.id === id) || (() => { throw new Error("no part " + id); })(),
    parts: () => sprites.filter(s => s.id && !s.isCard),
    sprite: (img, o) => new Sprite(typeof img === "string" ? imgs[img] : img, o),
    card, wait, say: speak, sfx, music,
    stars: (x, y) => burst(x, y, "stars"), hearts: (x, y) => burst(x, y, "hearts"),
    bubbles: (x, y) => burst(x, y, "bubbles"), confetti: () => burst(0, 0, "confetti"), ripple,
    onTap: fn => { tapWorld = fn; },
    record, note: t => notes.push(t),
    start: fn => { mainFn = fn; }, warn: fn => { warnFn = fn; }, end: fn => { endFn = fn; },
    get over() { return over; }, timeLeft: () => Math.max(0, timeLeft()),
    random: (a, b) => a + Math.floor(Math.random() * (b - a + 1)),
    shuffle: a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; },
    pick: a => a[Math.floor(Math.random() * a.length)],
    _finish: finish, _records: records, _sprites: () => sprites,
  };

  // ------------------------------------------------------------ load
  const names = Object.keys(CFG.images);
  Promise.all(names.map(n => new Promise((res, rej) => { const i = new Image(); i.onload = () => { imgs[n] = i; res(); }; i.onerror = rej; i.src = CFG.images[n]; }))).then(() => {
    for (const p of CFG.scene.parts) new Sprite(imgs[p.id], { id: p.id, x: p.x + p.w / 2, y: p.y + p.h / 2, anim: p.anim, head: p.head, z: p.moves ? 10 : 1 });
    fit();
    try { window.KPG_GAME(); } catch (e) { console.error(e); showError(e); }
    setup();
    window.dispatchEvent(new Event("kpg-ready"));
    requestAnimationFrame(frame);
  });
})();
