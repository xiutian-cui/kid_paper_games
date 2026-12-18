# Dot-to-dot workflow

All paths are relative to the repository root. Run every command from the root.

How it works: the image tool draws one picture per page. A second image, the mask,
marks which part is the subject. The script erases the subject's outer outline, puts
numbered dots on its corners, and prints everything else (inner details, decorations
around it) as normal lines. The child connects the dots with straight lines, so the
outline must be drawn as straight segments with sharp corners.

## 1. Check the environment

Same as step 1 of `docs/coloring/book.md`.

## 2. Ask the parent (once)

Page language and saved preferences: same rules as step 2 of `docs/coloring/book.md`.

Ask everything that is still unknown in ONE message, in the parent's language, with
the default in brackets. Then **end your turn and wait for the answer**. If the parent
says "you decide" or skips a question, use the default.

1. The pictures, one per page: what is in each? [the subject they mentioned, otherwise
   ideas from the theme files in `docs/coloring/themes/`]
2. About how many dots per picture; it may differ per page [50]. Within 10 of the
   number is fine. The parent decides this, not the child's age.
3. Decorations around the subject (stars, snowflakes, flowers), or the subject alone
   [a few that fit the picture]
4. Number of pages [as many as pictures]
5. Title on every page; one book per title, e.g. "Mia, Merry Christmas!" [a greeting
   in the page language]
6. Paper: US Letter or A4 [Letter in North America, A4 elsewhere]
7. Page language, only when the coloring rules say to ask

## 3. Write the layout template: book.json

Create `work/<book-id>/book.json`:

```json
{
  "mode": "dots",
  "language": "bilingual",
  "paper": "letter",
  "dots": 50,
  "titles": ["Merry Christmas 圣诞快乐"],
  "pages": [
    {"id": "p01", "subject": "a cute baby reindeer wearing a scarf with a bell",
     "decorations": "stars, snowflakes, a small gift box",
     "line": "raw/p01_line.png", "mask": "raw/p01_mask.png"},
    {"id": "p02", "subject": "a rocket", "dots": 30,
     "line": "raw/p02_line.png", "mask": "raw/p02_mask.png"}
  ]
}
```

- `dots`: about how many dots, for the whole book; a page may set its own.
- `subject`, `decorations`: your notes for the prompts; the script does not read them.

Run `python3 -m kpg layout work/<book-id>/book.json`, open `layout_preview.png`, and
note the image shape it prints.

## 4. Generate the two images

For each page:

1. The drawing, with `docs/dots/art-style.md`, saved as the page's `line` file.
2. The mask, with `docs/dots/mask.md` and the drawing as the input image, saved as the
   page's `mask` file.

Saving generated images works as in step 4 of `docs/coloring/book.md`.

Image generation is slow: do one page completely (steps 4 and 5) before the rest.

## 5. Build and check

```
python3 -m kpg page work/<book-id>/book.json p01
```

It prints a `check` line: `PASS`, or `FAIL` with the reasons.

- `FAIL`: generate the drawing again (and then its mask), adding the reason to the
  prompt in plain words, for example "The previous version had a star touching the
  antler; keep every decoration well away from the reindeer." If only the mask fails,
  make the mask again. At most 3 tries per page; keep the best try.
- `PASS`: open `pages/p01.png` and `pages/p01_answer.png` (the finished picture,
  dots in red) next to the drawing. Check by eye; trust your own taste:
  1. Cute. A young child should love it at first sight: friendly face, charming
     proportions, a picture a parent would be happy to print. Stiff, clumsy, crude or
     boxy drawings fail even when the `check` line says `PASS`; say what made it
     ugly in the next prompt.
  2. The answer looks like the drawing; connecting the dots does not cut off antlers,
     ears, legs or tails.
  3. Nothing sticks out of the subject that should not have dots (a hanging scarf end,
     a ribbon, a tool in its hand). If something does, generate the drawing again
     and say what stuck out.
  4. The numbers can be read and each sits next to its own dot.
  5. No stray bits of line are left where the outline was erased.

  If one of these fails, it counts as a try, like a `FAIL`.

## 6. Build the book

```
python3 -m kpg book work/<book-id>/book.json
```

Outputs in `work/<book-id>/`: `book.pdf` (or one per title) and `answers.pdf`. Tell
the parent where the files are, how many pages and dots, and anything you changed
from their request.

## 7. Remember preferences

As in step 7 of `docs/coloring/book.md`; you may also store `dots`.
