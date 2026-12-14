# Color reference prompt (color-by-number only)

The color reference is the SAME drawing, filled with flat colors. The script reads the
color of every area from it, so the drawing must not move.

Give the line drawing to the image tool as the input/reference image, with this prompt:

```
Generate an image: color the attached coloring page.

Rules:
- Keep the exact same drawing: same composition, same black outlines, same position
  and size of every shape. Do not add, remove, or move anything. Same image size and framing.
- Fill every enclosed area with ONE flat solid color. No shading, no gradients,
  no highlights, no texture.
- Use only these colors: {colors from `python3 -m kpg layout`}, white.
  Keep the background pure white.
- {color plan: name every main object and its color, using at least 5 of the colors}
```

Color plan tips:

- Natural colors first (tree green, skin peach if available), then spread the
  remaining colors so the page uses at least 5 different colors. A page in only
  red, green and yellow is boring; give clothes, toys and gifts varied colors.
- Neighbouring areas should get different colors.
- Things that should stay white (snow, clouds, eyes, background) must be said explicitly.

## Check

Open the color reference next to the line drawing. If shapes moved, were added or
removed, regenerate (at most 3 tries). Then look for colors that make no sense for the
object (brown water, a green face). One or two small areas are corrected later with
fixes; if a main object is wrong, regenerate and name its color in the color plan.
