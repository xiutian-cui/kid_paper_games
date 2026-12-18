# Mask prompt (dot-to-dot)

The mask tells the script which part of the drawing is the subject. Give the drawing to
the image tool as the input image, with this prompt:

```
Generate an image from the input image: a silhouette mask of the {subject}, for a
dot-to-dot puzzle program that needs to know exactly which part of the drawing is the
{subject}.

- Fill the whole {subject} solid pure black: its whole body and everything it wears or
  holds, including all inner details.
- Everything that is not the {subject} becomes pure white: {decorations}, and the
  background.
- Where the {subject} touches or overlaps something else, follow the {subject}'s own
  outline.
- Keep the exact same position, size, pose and outline as the input image. Do not move,
  redraw or restyle anything.
- No gray, no outlines, no text. Same image size as the input.
```

The mask does not need to be exact: the script only uses it to decide which areas of
the drawing belong to the subject, and the dots follow the drawing's own lines. If it
is badly off, the `check` line says so.
