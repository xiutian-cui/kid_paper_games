---
name: coloring-numbers
description: Make a printable color-by-number book (numbered areas, color key, answer key) for kids, in Chinese, English, French, or Chinese + English, on any theme. Use when a parent asks for color-by-number / 数字涂色 / 按数字填色 pages.
---

# Coloring book (color by number)

Produces a PDF of color-by-number pages: a title, one line drawing per page with a
number in each area, a color key (legend) in the corner, a "Name" line, and a
separate answer-key PDF. Background areas stay white and carry no number.

Read `PERMISSIONS.md` first and stay inside it. Talk to the parent in their language.

Follow `docs/coloring/book.md` step by step, with `"mode": "numbers"` in book.json:

1. `python3 -m kpg doctor` (step 1)
2. Read `work/prefs.json`, settle the page language (step 2 rules: English parent →
   English; French parent → French; Chinese parent → must ask 中文 / English / 双语), ask all open questions
   in one message and wait for the answer. After that, proceed without further
   confirmation.
3. Write `work/<book-id>/book.json` and run `python3 -m kpg layout` (step 3).
   Note the color list it prints.
4. Per page, two images:
   - line drawing: `docs/coloring/art-style.md`
   - color reference: `docs/coloring/colorize.md`, using the line drawing as the
     input image and only the book's colors
5. Build page 1, check `pages/p01_answer_grid.png` against the color reference, add
   fixes where needed, then do the rest (step 5).
6. `python3 -m kpg book` and report `book.pdf` (or one per title) and `answers.pdf`, then save preferences (step 7).

Themes: `docs/coloring/themes/`. For a theme not listed, write 8 scene ideas in the
same style first.
