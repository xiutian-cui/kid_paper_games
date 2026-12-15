# Drawing game workflow

All paths are relative to the repository root. Run every command from the root.
The game for one drawing lives in `work/<id>/` (`id`: short, lowercase, no spaces).

You are the game maker. The parent brings the drawing, the child, and ideally an idea of
what to practise. You do everything else: cut the drawing apart, plan the play, write the
game, check it. Read `docs/game/design.md` before planning and `docs/game/runtime.md`
before writing code.

## 1. Check the environment

`python3 -m kpg doctor`. If packages are missing, see the install phase in `PERMISSIONS.md`.

## 2. Get the drawing and talk to the parent

Copy the parent's photo into `work/<id>/photo.jpg` (or .png). Look at it.

Ask everything you still need in ONE message, in the parent's language, then wait:

- The child's age and what they can already do in the subject (for example "adds within
  10", "knows 20 English words", "can't read yet"). Required: never guess the level.
- What to practise, if the parent has an idea. If not, propose one or two plays from
  `design.md` that fit this drawing and this child, and let the parent pick.
- Anything else you need for this drawing (what a thing in the drawing is, if unclear).

If the drawing shows a known cartoon character, add one sentence: fine for their own
child, but the game should not be shared publicly. Then carry on as normal.

## 3. Flatten the page

Write `work/<id>/game.json`:

```json
{ "id": "koi", "photo": "photo.jpg", "title": "小锦鲤", "language": "zh" }
```

`language`: zh, en or fr, the language of the words in the game. `title`: shown on the
parent's start screen.

Run `python3 -m kpg game page work/<id>/game.json`. It writes `photo_view.png` (the photo
with a grid) and `page.png` / `page_grid.png` (the page, long side 1600 px).

If the paper is tilted, or the photo shows the table or wall around it, read the four
paper corners off `photo_view.png` and add them, then run `page` again:

```json
"corners": [[528, 318], [737, 317], [737, 578], [530, 578]]
```

Order: top-left, top-right, bottom-right, bottom-left. `page.png` should now show only the
paper, upright. Everything from here on uses `page.png` coordinates.

## 4. Plan the game with the parent

Read `docs/game/design.md`. Look at `page.png`, plan the game from what is in this
drawing, show the parent the plan and wait for their answer.

## 5. Choose the parts and cut them out

Look at `page_grid.png`. Every thing the plan uses is a part. Add them to game.json:

```json
"parts": [
  {"id": "fish_a", "box": [90, 450, 630, 1115], "anim": "swim", "head": "up"},
  {"id": "leaf1",  "box": [465, 60, 730, 350],  "anim": "float"},
  {"id": "flower", "box": [190, 1110, 860, 1578], "anim": "sway", "moves": false}
]
```

- `box`: [x0, y0, x1, y1], a little larger than the thing, with only background along
  its edge. The background is learned from that edge.
- `anim`: how it moves by itself. `swim` (fish, birds, anything that glides; the body
  waves), `walk`, `hop`, `sway` (plants: rocks from the bottom), `float` (bobs gently),
  `none`.
- `head`: which way the thing faces in the drawing: left, right, up or down.
  Swimmers turn toward where they go; walkers flip.
- `moves: false`: it stays where it is drawn, so the background keeps it. Animated
  parts and parts that move leave a hole that is filled from the surrounding texture.

Run `python3 -m kpg game cut work/<id>/game.json`. Look at all three pictures it names:

- `cuts.png`: every cut-out on a checkerboard. Each must be the whole thing (no missing
  fin, tail or leg), with no background around it and no piece of a neighbour.
- `scene_check.png`: the parts placed back on the background. It should look like the drawing.
- `background.png`: the page without the moving parts. The holes should read as plain
  background, with no copy of a character in them.

If a cut is wrong, fix it and run `cut` again. Options per part:

- a larger or smaller `box`
- `"tolerance": 25`: how different from the background a colour must be to count as
  the part. Lower keeps more (pale parts on a pale page), higher keeps less.
- `"background": [[x, y], ...]`: page points that are surely background, inside the box
- `"drop": [[x0, y0, x1, y1], ...]`: boxes that are surely not this part
- `"keep": [[x, y], ...]`: points on pieces of the part that got dropped

Two or three tries at most. If a part still will not come out clean, either keep it
`"moves": false`, leave it out, or repair it (below). Tell the parent in one sentence which
part and why ("the white petals are too close to the white paper"), and what would help
next time (a darker outline, a plain background, a flat photo in daylight).

**Repair.** A cut-out that looks broken (ragged edge, a missing piece, a hole) may be
repaired lightly in the child's own style: same colours, same crayon strokes, nothing
added that the child did not draw. Save it as a transparent PNG in `work/<id>/` and point
the part at it with `"image": "fish_a_fixed.png"`. The game centres it where the part
was. Never turn anything into a known character or a lookalike, even if the drawing
shows one or the parent asks.

## 6. Write the game

Write `work/<id>/game.js` for the agreed plan, against `docs/game/runtime.md`. The parts
are already on the stage where the child drew them.

## 7. Build and check

Run `python3 -m kpg game build work/<id>/game.json`. It writes `work/<id>/game.html`, one
file with everything inside; it works offline and needs no server. If `node` is installed,
the script's syntax is checked.

Then review your own work before you hand it over. Read game.js once more as the child
would play it, step by step from the start screen to the ending:

- Does every question have exactly one right answer, and can the child reach it with the
  moves the game offers?
- Can the child get stuck (a card lost under a part, nothing to tap, a question repeating
  forever)?
- Is the drawing the game? The child's characters carry the play; nothing in it would
  survive swapping in another drawing.
- Does the difficulty match what the parent said, start easy and grow?
- Is there enough play for the longest time the parent can pick (10 minutes)?
- Does the ending run when time is up, and does every answer call `G.record`?

Fix what you find and build again. If you can open a browser, also play it yourself.

## 8. Hand it over

Tell the parent, in their language and briefly:

- where `game.html` is, and to open it in a browser (on a tablet: send the file to it,
  or open it on the computer and let the child play there)
- what the game practises and how the child plays it, in two sentences
- that they set the time on the start screen; when the time is up the story ends and the
  game locks until a parent unlocks it; the results are behind a small sum for the parent
- anything you could not cut out or had to leave still

Do not upload or send the game anywhere yourself.
