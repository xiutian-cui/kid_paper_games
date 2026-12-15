# The parent shell (what game.js gets)

`python3 -m kpg game work/<id>/game.json` wraps your game in a fixed shell and writes one
offline file, `work/<id>/game.html`. The shell owns the parent's side: the start screen
where the parent sets 3 to 10 minutes, the timer, the ending, the lock after the game, and
the report behind a small sum for the parent. Do not build any of that yourself.

Everything else is yours: write the game in plain JavaScript (canvas, DOM, CSS, Web Audio;
no modules, no network, no outside libraries). There is no game API.

## game.json

```json
{ "id": "letters", "title": "字母小队", "language": "zh" }
```

- `id`: the folder name. `title`: on the parent's start screen.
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
