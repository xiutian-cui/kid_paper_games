---
name: dot-to-dot
description: Make a printable dot-to-dot (connect the dots / 连点画 / 连连看数字连线) book for kids, in Chinese, English, French, or Chinese + English. Each page is one picture whose outline is numbered dots; inner details and decorations are printed as lines. Use when a parent asks for dot-to-dot / connect-the-dots / 连点 / 数字连线 pages.
---

# Dot-to-dot book

Produces a PDF of dot-to-dot pages: a title, one picture per page whose big outline is
replaced by numbered dots (inner details and decorations stay as lines), a "Name" line,
and a separate answer PDF showing the finished pictures.

Read `PERMISSIONS.md` first and stay inside it. Talk to the parent in their language.

Follow `docs/dots/book.md` step by step:

1. `python3 -m kpg doctor` (step 1)
2. Read `work/prefs.json`, settle the page language, ask all open questions in one
   message (above all: which pictures and about how many dots) and wait for the
   answer. After that, proceed without further confirmation.
3. Write `work/<book-id>/book.json` with `"mode": "dots"` and run `python3 -m kpg layout`.
4. Per page, two images: the drawing (`docs/dots/art-style.md`) and its silhouette mask
   (`docs/dots/mask.md`, with the drawing as the input image).
5. Build page 1, read the `check` line, look at the page and the answer, retry what
   fails, then do the rest.
6. `python3 -m kpg book` and report `book.pdf` and `answers.pdf`, then save preferences.

The parent chooses the pictures and the dot count. Do not pick a level from the
child's age.
