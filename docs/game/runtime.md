# Game runtime (what game.js can use)

`game.js` is plain JavaScript (no modules, no imports, no network). It runs once, after
the pictures are loaded and before the parent presses start. Everything goes through the
global `G`. The parent's start screen, the timer, the ending lock and the report are
built in: do not make your own.

Coordinates are pixels of `page.png` (`G.W` × `G.H`, origin top-left). The whole page is
always visible; the screen scales it. Each part starts where the child drew it, with
`x, y` at its centre.

## Life cycle

```js
G.start(async () => { ... });   // the parent pressed start: the game itself
G.warn(async () => { ... });    // 30 seconds left (optional): e.g. "the sun is setting"
G.end(async () => { ... });     // time is up: the ending story, at most 25 seconds
```

When time is up, `G.over` turns true, question cards disappear, and any `await` on a
`G` animation or `G.wait` inside the game stops the running function quietly. So write
the game as a loop, `while (!G.over) { ... }`, and put the ending in `G.end`, where
animations work again. Taps and drags stop working at the end.

## Parts and other sprites

```js
const fish = G.part("fish_a");   // a part from game.json; throws if the id is wrong
G.parts();                       // all parts
G.sprite("boat", {x: 300, y: 900, anim: "float"})  // an extra picture listed in game.json "images"
fish.clone({x: 200, y: 300})     // another copy of the same drawing
```

Sprite fields you may read and set: `x, y` (centre), `rot` (radians), `scale`, `alpha`,
`z` (drawing order: still parts 1, moving parts 10, cards 50), `visible`, `flip`,
`anim` (swim, walk, hop, sway, float, none), `id`, `home` ({x, y}, where it was drawn),
`w, h` (picture size before `scale`).

Movement and reactions (all return promises; `await` them or not):

```js
await fish.moveTo(x, y, {speed: 260});   // px per second; or {ms: 1200}; swimmers turn, walkers flip
await fish.to({scale: 1.5, alpha: 0.5}, 600, "out");  // tween any fields; eases: linear inOut out back bounce
fish.face(x, y);
fish.hop(); fish.shake(); fish.pulse(); fish.spin(); fish.goHome();
fish.say("我还想吃 3 颗");                // speech bubble above it
fish.show(); fish.hide(); fish.remove();
fish.near(other, 120);                   // centre distance under 120 px; other is a sprite or [x, y]
```

## Input

Taps and drags hit the drawn pixels of a sprite (a little forgiving at the edges), the top
one first. Use big targets: a child's finger is not a mouse.

```js
fish.onTap((sprite, x, y) => { ... });
card.draggable({
  onPick: sprite => { ... },               // optional
  onDrop: (sprite, x, y) => {              // return false (or a promise of false) to snap back
    if (!sprite.near(fish, 160)) return false;
    ...
  },
});
G.onTap((x, y) => { ... });                // taps on empty spots
```

A drag that does not move counts as a tap.

## Cards

```js
const c = G.card("7", {x: 400, y: 1400, size: 90});   // a rounded card with text; c.text is "7"
```

Options: `size` (font px, default 64), `w`, `h`, `color` (fill), `border`, `ink` (text
colour). Cards are ordinary sprites: `draggable`, `onTap`, `moveTo`, `remove`. Use them for
numbers, letters, words, coins, clock times. Remove the cards of a question when it is done.

## Words, sound and effects

```js
await G.say("帮小鱼找到 3 颗珍珠");  // a caption at the top of the screen; waits up to 2.5 s
G.sfx("good");                       // pop tap ding good tada oops boing whoosh splash bubble tick nom
G.music(true);                       // soft background tune (the parent can switch it off)
G.stars(x, y); G.hearts(x, y); G.bubbles(x, y); G.confetti(); G.ripple(x, y);
```

All sound is synthesized in the browser; there are no sound files. There is no voice.

## Recording for the parent

```js
G.record("Addition within 10", ok, {item: "3+?=7", first: true, help: false});
G.note("Liked feeding the fish most");   // optional extra line in the report
```

Call `record` for every answer the child gives. `first: false` for a second try at the same
question; the report counts "right the first time" from first tries only. `help: true` if
a hint was showing.

## Helpers

`G.wait(ms)`, `G.random(a, b)` (integer, both ends included), `G.shuffle(list)`,
`G.pick(list)`, `G.timeLeft()` (seconds), `G.language` (zh, en or fr), `G.over`.

## A minimal game

```js
const fish = G.part("fish_a");
G.start(async () => {
  await G.say("小鱼饿了，还要吃几颗？");
  while (!G.over) {
    const want = G.random(3, 7), have = G.random(1, want - 1), answer = want - have;
    fish.say("吃了 " + have + " 颗，想吃 " + want + " 颗");
    const opts = G.shuffle([answer, answer + 1, Math.max(1, answer - 1)].filter((v, i, a) => a.indexOf(v) === i));
    let first = true;
    const cards = opts.map((n, i) => G.card(String(n), {x: G.W * (0.25 + i * 0.25), y: G.H * 0.88, size: 90}));
    await new Promise(done => cards.forEach(c => c.draggable({
      onDrop: async card => {
        if (!card.near(fish, 160)) return false;
        const ok = Number(card.text) === answer;
        G.record("还差几个（10 以内）", ok, {item: have + "+?=" + want, first});
        first = false;
        if (!ok) { G.sfx("oops"); fish.shake(); return false; }
        card.hide(); G.sfx("nom"); await fish.pulse(); done();
      },
    })));
    cards.forEach(c => c.remove());
    G.stars(fish.x, fish.y);
  }
});
G.end(async () => {
  await G.say("吃饱啦，小鱼回家睡觉了");
  await fish.moveTo(-300, fish.y, {speed: 180});
});
```
