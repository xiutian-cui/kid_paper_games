# Roadmap

**Status: on hold since 2026-12-14.** Free coloring and color-by-number are done and
published. Nothing below is started unless it says so, and nothing has a date.

Each new activity is one folder in `skills/`. The skill asks the parent for whatever is
missing (age, level, pages), then produces the PDF. The rules in `AGENTS.md` and
`PERMISSIONS.md` apply: numpy, scipy and Pillow only, no network at run time.

## Planned activities

### 1. Math worksheets

Pure code, no image generation.

- Collect a few dozen common exercise types (counting, comparing, addition and
  subtraction, making ten, patterns, matching) and write our own variations. Do not
  copy pages from commercial worksheets.
- One template per type, with random numbers and constraints: result range, no negative
  results, no repeated question on a page.
- Tag templates by level (within 10, within 20, with pictures, numbers only) so the
  agent can choose from a request like "age 4, addition within 10, 10 pages".
- Always produce an answer key.

Done when: one request produces a correct, printable book and its answer key.

### 2. Dot-to-dot

Image generation plus code.

- Needs its own prompt: a single subject with a clear outline and no background. The
  coloring scenes have too many characters to reuse.
- Replace only the outer outline with numbered dots, always one on each corner; keep
  inner details such as eyes and mouth.
- Dot count sets the level: about 20 for age 4, up to about 80 for older children.
- Trace the outline with numpy/scipy; do not add OpenCV.

Done when: connecting the dots in order gives back the subject, and no numbers overlap.

### 3. Picture mazes

The hard one. The goal is a maze that is part of the drawing, in the style of Xu and
Kaplan, "Image-guided maze construction" (SIGGRAPH 2007), not a grid cut to a shape.

- Tried 2026-12-13: mazes drawn directly by the image model. Too easy even after
  removing all child-related wording and asking for maximum complexity. Dropped.
- Tried 2026-12-13: grid maze inside a silhouette (random DFS, BFS answer). Works, but
  it is the plain version, and thin parts such as a star on a tree get lost.
- Next approach: the model draws only the line art; code splits it into regions, fills
  each with dense passages that follow its shape, and joins regions through one or two
  narrow openings. The original outline becomes the outer wall. Passage width sets the
  level.

The experiments are in the maintainer's local `private/out/raw/exp_maze/`.

Done when: the drawing is recognizable, and code confirms exactly one solution.

### Last: detective book

Comes after the other activities, because it is built from them. Each page is an
existing activity (maze, dot-to-dot, math) whose answer gives one symbol. A final summary
page collects the symbols and reveals where the treasure is; the parent chooses the
hiding place.

So every activity should have one clear answer that a later page can use.

## Other ideas, not planned yet

- Code only: word search, crossword, tic-tac-toe and dots-and-boxes sheets, tracing,
  picture sudoku, bingo cards, patterns.
- Image plus code: spot the difference, shadow matching, cut-and-paste puzzles, memory
  cards.
- Mostly design work: origami, board games such as snakes and ladders.

## Settled, do not reopen

- Color-by-number uses two images (line art, then a colored copy). A single colored
  image leaves out lines where colors meet.
- Runs in the user's local agent, not in the ChatGPT website's sandbox.
- No packaged executables. MIT license, no support promised.
