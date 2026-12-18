# Drawing prompt (dot-to-dot)

Write one prompt per page from this template. Replace the `{...}` parts; keep the rules
unchanged. Tell the model what the drawing is for: it follows the rules better when it
knows why.

```
Generate an image: the original drawing for a children's dot-to-dot puzzle.

What it is for: after you draw it, a program will erase the {subject}'s outer outline
and replace it with numbered dots; the child connects the dots with straight lines to
bring the outline back. Everything else in the picture (the {subject}'s inner details
and the decorations around it) is printed as normal lines. So:
- the {subject}'s outer outline must be made of straight segments with sharp corners,
  so that straight lines between dots give it back exactly;
- the decorations must stay well away from the {subject}, so they are never mistaken
  for part of its outline.

Main subject: {subject: what it is, its pose, its face, what it wears or holds. Keep
thin parts few and short: for example antlers with only ONE side branch each.}

Decorations around it: {decorations, or "none"}. No ground.

Style rules:
- The {subject}'s outer silhouette is made ONLY of straight line segments meeting at
  clear sharp corners, like a polygon or a simple geometric cartoon. No curves on the
  outer outline. About {corners} corners around the outline; keep it simple.
- Anything the {subject} wears or holds stays completely inside its silhouette and never
  sticks out of the outline (a scarf is wrapped tightly with no hanging ends).
- Cute and charming, made for young children: friendly happy face (if it has one), soft
  cheerful proportions. Angular outline does not mean stiff or boxy.
- Inside the {subject}, details can be rich and round: {inner details: eyes, smile,
  patterns, clothes, fur...}.
- Every decoration keeps a clear white gap from the {subject}, at least 5% of the image
  width. Nothing touches or overlaps the {subject}.
- The decorations may be drawn in any style.
- Pure white background, pure black outlines only. No gray, no shading, no filled black
  areas (only small dot eyes may be solid).
- Thick, bold, uniform outlines.
- The {subject} fills most of the picture, centred.
- No text, no letters, no numbers, no border frame.
- {shape} image.
```

- `{corners}`: about 0.8 times the dot count. Image models draw more corners than asked
  for, and the script can only keep as many as there are dots.
- `{shape}` comes from `python3 -m kpg layout`.
- Few dots (under 30) need a very simple shape: a fish, a house, a star, a cat sitting.
  A reindeer with antlers and four legs needs about 50.

## Content rules

Same as the coloring pages (`docs/coloring/art-style.md`, "Content rules"): original
characters only, nothing scary, no brand logos.

## Check before making the mask

Only black lines on white, no text, the subject is one closed shape. If not, generate
again (this counts as a try).
