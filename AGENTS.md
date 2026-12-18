# kid_paper_games (developer notes)

Open-source collection of printable paper activities for kids, distributed as agent
skills: the user's own agent reads a skill, asks the parent a few questions, generates
images, and runs our Python code to lay out a print-ready PDF.

If you are an agent asked by a parent to make something, start from `README.md` and the
skill in `skills/`; this file is for developing the project.

## Layout

- `skills/<name>/SKILL.md`: one folder per user-facing skill.
- `docs/<activity>/`: shared instructions the skills point to (prompts, workflow, themes).
- `kpg/`: Python package, run as `python3 -m kpg <command>` from the repo root.
  `kpg/game_shell.html` is the parent shell around a drawing game the agent writes.
- `fonts/`: bundled Fredoka (OFL). Users may drop a Chinese font here.
- `work/`: per-book output, git-ignored. `private/`: maintainer's private material, git-ignored.

## Rules

- External docs (README, PERMISSIONS) are bilingual Chinese/English. Printed pages
  support exactly zh, en, fr and bilingual (en + zh); all wording lives in `kpg/i18n.py`.
  Internal docs, code and comments are English.
- Stay inside `PERMISSIONS.md`. A feature that needs more permissions needs an
  explicit change to that file first.
- Dependencies: numpy, scipy, Pillow only. Code must run on Python 3.8 (last version
  for Windows 7): no `match`, no `X | Y` types, no walrus-heavy code.
- No personal data in the repository: no real children's names or photos in code,
  docs, examples or tests. Use made-up names.
- Page design rules:
  - Background areas are never numbered (kids would color the whole background).
  - The name area is a line, never a box.
  - Every page carries the credit line (`layout.CREDIT`).
  - All pages of a book share one layout, derived from `book.json` by `kpg.layout`.
- Keep skills short; put details in `docs/` once and link.

## Testing

- `python3 tests/smoke.py` builds small books from a drawn test picture in every language
  and paper size. Run it locally on the Mac before pushing; GitHub Actions runs it on
  Windows only (not for changes to `.md` files). Linux is not supported.
- By eye: build a book from existing images with `python3 -m kpg book <book.json>`
  for `zh`, `en`, `fr`, `bilingual`, `letter` and `a4`, and look at the pages.
- End-to-end: clone the repo into a fresh directory, run a clean Codex (separate
  `CODEX_HOME` with only auth and a minimal config, no user memories or skills), and
  ask for a small book (2 pages) as a parent would.

## Roadmap

Planned activities, other ideas and settled decisions: `docs/ROADMAP.md`.
Dot-to-dot is in progress since 2026-12-16; other new work is on hold.
