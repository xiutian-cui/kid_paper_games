---
name: coloring-free
description: Make a printable coloring book (outlines only, free coloring) for kids, in Chinese, English, French, or Chinese + English, on any theme. Use when a parent asks for coloring pages / 涂色页 / 填色本 without numbers.
---

# Coloring book (free coloring)

Produces a PDF of coloring pages: a title, one large line drawing per page, and a
"Name" line to write the child's name. No numbers.

Read `PERMISSIONS.md` first and stay inside it. Talk to the parent in their language.

Follow `docs/coloring/book.md` step by step, with `"mode": "free"` in book.json:

1. `python3 -m kpg doctor` (step 1)
2. Read `work/prefs.json`, settle the page language (step 2 rules: English parent →
   English; French parent → French; Chinese parent → must ask 中文 / English / 双语), ask all open questions
   in one message and wait for the answer. After that, proceed without further
   confirmation.
3. Write `work/<book-id>/book.json` and run `python3 -m kpg layout` (step 3).
4. Line drawings: `docs/coloring/art-style.md`. No color reference is needed.
5. Build page 1, look at it, then the rest (step 5).
6. `python3 -m kpg book` and report the PDF path(s) (step 6), then save preferences (step 7).

Themes: `docs/coloring/themes/`. For a theme not listed, write 8 scene ideas in the
same style first.
