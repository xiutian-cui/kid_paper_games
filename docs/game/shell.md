# The parent shell (what game.js gets)

`python3 -m kpg game work/<id>/game.json` wraps your game in a fixed shell and writes one
offline file, `work/<id>/game.html`. `python3 -m kpg play work/<id>/game.json` serves it
to a tablet on the home network (`workflow.md`, step 9). The shell owns the parent's side: the start screen
where the parent sets 3 to 10 minutes, the timer, the ending, the lock after the game, and
the report behind a small sum for the parent. Do not build any of that yourself.

Everything else is yours. There is no game API. Write the game in plain JavaScript (no
modules, no network), with the bundled engine or without one.

## game.json

```json
{ "id": "letters", "title": "字母小队", "language": "zh" }
```

- `id`: the folder name. `title`: on the parent's start screen.
- `engine`: `"phaser"` bundles Phaser 3.90.0 (MIT, `kpg/vendor/`) into the page as the
  global `Phaser`. Recommended: it handles touch, scaling to any screen, drag and drop,
  tweens and sound on tablets and phones. Leave it out for a game in plain canvas or DOM.
- `language`: zh, en or fr, the language of the shell's screens.
- `script` (default `game.js`) and `assets` (default `assets/`): every file under the
  assets folder is bundled into the page: pictures (png, jpg, webp, gif, svg), sounds
  (mp3, ogg, wav, m4a), json and txt. Large pictures are scaled down to 2000 px.

## window.KPG

```js
KPG.stage            // an empty full-screen <div>: put your canvas or elements in it
KPG.assets           // {"letters/a.png": "data:image/png;base64,...", ...}, keys are paths inside assets/
KPG.language         // "zh", "en" or "fr"
KPG.start(fn)        // fn runs when the parent presses start (sound may play from then on)
KPG.warn(fn)         // optional: fn runs when 30 seconds are left
KPG.end(fn)          // fn runs when time is up: the ending story; may return a promise, at most 25 s
KPG.over             // true once time is up
KPG.timeLeft()       // seconds left
KPG.finish()         // end early, e.g. when the story is complete
KPG.record(skill, ok, {item, first, help})   // every answer the child gives, see below
KPG.note(text)       // optional extra line in the parent's report
```

The script runs once when the page loads, before the parent presses start: load your
pictures and draw the first frame then, so the drawing is already visible behind the start
screen. When time is up the shell blocks all taps on the stage; only the ending runs.

`KPG.record("CVC words", ok, {item: "c_t → cat", first: true, help: false})`:

- `skill`: a name the parent understands; the report groups by it.
- `item`: the question, so the parent sees which ones were missed.
- `first: false` for another try at the same question; "right the first time" counts
  first tries only. `help: true` if a hint was showing.

## With Phaser

The page is a tablet or phone screen in either orientation, or a computer. Let Phaser fit
the paper to it and draw into the shell's stage:

```js
const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: KPG.stage,
  backgroundColor: "#2a2a2a",
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH, width: 1600, height: 1200 },
  scene: { preload, create, update },
});
function preload() {
  for (const [key, url] of Object.entries(KPG.assets)) {
    if (/\.(png|jpe?g|webp|gif|svg)$/i.test(key)) this.load.image(key, url);
    else if (/\.(mp3|ogg|wav|m4a)$/i.test(key)) this.load.audio(key, url);
  }
}
```

Use the paper's own size and shape for `width` and `height`. Start the play in
`KPG.start`, not in `create`: the parent's start screen is still up while the scene loads.
