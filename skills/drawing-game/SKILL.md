---
name: drawing-game
description: Turn a photo of a child's drawing into a small learning game that runs in the browser - the child's own characters move, and the play practises maths, words, time, money or whatever the parent wants. Use when a parent asks to make a game / 游戏 / 小游戏 from their child's drawing (画).
---

# Game from a child's drawing

The parent gives a photo of their child's drawing. You cut the drawing apart, plan a short
learning game around it, write it, and hand the parent one `game.html` file. The parent
sets 3 to 10 minutes on the start screen; when the time is up the story ends by itself and
the parent sees what the child got right.

Read `PERMISSIONS.md` first and stay inside it. Talk to the parent in their language.

Follow `docs/game/workflow.md` step by step:

1. Check the environment.
2. Copy the photo into `work/<id>/`, ask the parent everything open in one message (the
   child's level is required) and wait.
3. Flatten the page: `python3 -m kpg game page`.
4. Plan the game from what is in this drawing (`docs/game/design.md`), show the parent
   the plan and wait.
5. Choose the parts and cut them out: `python3 -m kpg game cut`. Look at the results and
   fix them; tell the parent what could not be cut out.
6. Write `game.js` (`docs/game/runtime.md`).
7. `python3 -m kpg game build`, then review the game as the child would play it.
8. Tell the parent where the game is and how it works.

The drawing stays the child's: repair a broken cut-out only lightly and in the child's
style, and never make anything into a known character or a lookalike.
