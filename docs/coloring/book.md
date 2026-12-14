# Coloring book workflow (shared by both coloring skills)

All paths are relative to the repository root. Run every command from the root.

## 1. Check the environment

```
python3 -m kpg doctor --language <zh|en|fr|bilingual>
```

If packages are missing, this is the install phase in `PERMISSIONS.md`:
`python3 -m pip install -r requirements.txt` (ask the user first if your sandbox needs
network approval). If no Chinese font is found and the book needs Chinese, tell the
parent to put any Chinese `.ttf/.otf/.ttc` font into `fonts/`, or switch to English.

## 2. Ask the parent (once)

First read `work/prefs.json` if it exists (saved preferences from earlier books, see
step 7). Saved values count as the parent's answers; don't ask for them again.

### Page language (title, color names, name line)

The page language decides every word printed on the page. Supported: `zh` (Chinese),
`en` (English), `fr` (French), `bilingual` (English + Chinese).

```
if the request names a language ("in English", "en français", "中文的", "双语"):
    language = that if supported, else "en"; save it now
elif work/prefs.json has "language":
    language = prefs["language"]
elif the parent writes Chinese (simplified or traditional):
    ask: 中文 / English / 中英双语; save the answer now
elif the parent writes French:
    language = "fr"; save it now
else:  # English or any other language
    language = "en"; save it now
```

"Save it now" means write `language` into `work/prefs.json` right away (create the file
if needed, keep other keys), not at the end. If the parent asked for or writes in a
language that is not supported, tell them in one sentence that pages come in Chinese,
English or French, and that you used English.

### Other questions

Ask everything that is still unknown in ONE message, in the parent's language,
with the default in brackets. Then **end your turn and wait for the answer**: do not
start with defaults on your own. Do not ask again afterwards; if the parent says
"you decide" or skips a question, use the default. Skip this step only if nothing is
left to ask.

1. Theme (see `docs/coloring/themes/`, or anything they want) [the theme they mentioned]
2. Number of pages [6]
3. Child's age [5]
4. Page language, only when rule 4 above applies
5. Title on every page; one book is made per title, so several children can each get
   their own book with their name, e.g. "Mia, Merry Christmas!" [a theme greeting in
   the page language]
6. Paper: US Letter or A4 [Letter in North America, A4 elsewhere]

Color-by-number only: a different number of colors? [by age: 6 up to 4, 8 up to 6, 9 above;
never fewer than 6, or the pages look flat]

## 3. Write the layout template: book.json

Create `work/<book-id>/book.json` (`<book-id>` like `christmas-2026-12-13`). This file
is the single layout template for the whole book; every page is rendered from it.

```json
{
  "mode": "numbers",
  "language": "bilingual",
  "paper": "letter",
  "age": 5,
  "theme": "christmas",
  "titles": ["Merry Christmas 圣诞快乐"],
  "colors": ["red", "green", "yellow", "blue", "brown", "pink", "orange", "peach"],
  "pages": [
    {"id": "p01", "scene": "A reindeer with a kitten on its back looks up at a Christmas tree.",
     "line": "raw/p01_line.png", "color": "raw/p01_color.png", "fixes": []}
  ]
}
```

- `mode`: `free` or `numbers`. `color` and `fixes` are only for `numbers`.
- `language`: `zh`, `en`, `fr` or `bilingual` (decided in step 2).
- `colors`: optional; 6 to 9 of red, green, yellow, orange, brown, peach, blue,
  pink, purple, gray, black. Leave it out to use the age default.
- `scene`: plan all scenes first so the book has variety (see the theme file).

Then render and look at the template:

```
python3 -m kpg layout work/<book-id>/book.json
```

Open `work/<book-id>/layout_preview.png`. Check the title fits and reads correctly.
Note the image shape the command prints; use it for every image of this book.

## 4. Generate images

For each page, generate the line drawing with `docs/coloring/art-style.md` and save it
as the page's `line` file. Numbers mode: then generate the color reference with
`docs/coloring/colorize.md` and save it as the `color` file.

Saving generated images: the image must end up as a file inside `work/<book-id>/raw/`.
If your image tool only shows the picture or saves it elsewhere, find the file it
wrote (Codex CLI: newest PNG under `~/.codex/generated_images/`, or `$CODEX_HOME`)
and copy it in. Never reuse an image from another session.

Image generation is slow; generate one page fully, build it (step 5), and look at it
before doing the rest.

## 5. Build and check pages

```
python3 -m kpg page work/<book-id>/book.json p01
```

Open `work/<book-id>/pages/p01.png`. Numbers mode: also open
`pages/p01_answer_grid.png` (the answer with a 0.1 grid) next to the color reference.

Check two things, going through the named objects in the scene one by one:

- The answer matches the color reference.
- The color makes sense for the thing itself. The reference can be wrong too: water and
  spray must not be brown, skin and faces not green, leaves not pink. Toys, clothes and
  gifts may be any color. Include small parts such as splashes, beaks, hooves, tongues.

Where an area got the wrong color, add a fix to that page in book.json:
`"fixes": ["0.42,0.31=red", "0.80,0.12=none"]` (x,y as fractions read off the grid;
`none` leaves the area white). Rebuild. At most 2 rounds of fixes per page.

## 6. Build the book

```
python3 -m kpg book work/<book-id>/book.json
```

Outputs in `work/<book-id>/`: `book.pdf` (or `book_<title>.pdf`, one per title) and,
in numbers mode, `answers.pdf`. Tell the parent where the files are, how many pages,
and anything you changed from their request.

## 7. Remember preferences

Write the parent's other answers to `work/prefs.json` (update, keep `language`;
`work/` is the only place you may write) so the next book needs fewer questions:

```json
{"language": "bilingual", "paper": "letter", "age": 4, "children": ["Mia", "Leo"]}
```

Only store what the parent actually chose: `language`, `paper`, `age`, and
`children` (names they used in titles). Tell the parent in one sentence that these
were saved and can be changed any time by saying so (then update the file).
