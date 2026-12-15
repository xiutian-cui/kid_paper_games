# Line art prompt

Every coloring page starts as one generated line drawing. Write one prompt per page
from this template. Replace the `{...}` parts; keep the rules unchanged.

```
Generate an image: a coloring book page, black and white line art only.

Scene ({theme}): {scene: who is in it, what they are doing, where, 2-4 sentences.
Name the main subject first. Say how it fills the page.}

Style rules:
- Pure white background, pure black outlines only. No gray, no shading, no hatching,
  no texture, no filled black areas (only small dot eyes may be solid).
- Very thick, bold, uniform outlines (like a marker), every shape fully closed.
- {age style}
- Uncluttered composition; the main subject fills most of the picture.
- No text, no letters, no numbers, no border frame.
- {shape} image.
```

`{shape}` comes from `python3 -m kpg layout` (for example "Square (1:1)" or
"Portrait (2:3)"). Use the same shape for every page of the book.

## Age style

| age | `{age style}` |
|-----|---------------|
| 3-4 | Cute chibi style: big heads, small bodies, round friendly shapes, happy faces. Only big simple areas, big enough for a 3-year-old with crayons. At most 3 small details in the whole picture. No patterns, no snowflakes, no background objects. |
| 5-6 | Simple cartoon style, friendly faces. Mostly large areas with a few small details. No patterns on clothes, no stripes, at most 3 small decorations (stars, buttons, snowflakes) in the whole picture. |
| 7+  | Detailed cartoon style. Many areas of different sizes, patterns on clothes and objects are fine, still all closed shapes. |

The number of areas matters most: aim for about 25-40 areas at 3-4, 40-60 at 5-6.
Too many small areas makes tiny numbers that a child cannot read or color.

## Content rules

- Original characters only. If the parent asks for a famous character (Disney, Peppa
  Pig, Pokémon...), draw an original character with a similar theme instead
  (for example "a snow princess" instead of a named one) and tell the parent why.
  The replacement must not be a lookalike either: change the species, colors and outfit,
  not just the name (a blue cartoon dog family is still the famous one).
- No realistic children, nothing scary, no weapons, no brand logos.
- Vary the pages: different main subjects, mix animals, toys, vehicles and people.

## Check before using

Open the generated image and check:

1. Only black lines on white; no gray fill, no shading.
2. No text or letters anywhere.
3. Outlines are closed (no big gaps that would merge two areas).
4. Matches the scene and age style.
5. Nothing on the page looks like a known character or brand.

If it fails, regenerate once with the problem named in the prompt
("the previous version had gray shading; use outlines only"). At most 3 tries per page.
