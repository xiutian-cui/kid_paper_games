# Designing the game

The parent wants their child to learn something; the child wants to play with their own
drawing. A good game gives both at once. Plan it yourself from the drawing, the child and
the parent's idea. There is no template; these are the requirements.

## Requirements

- **It teaches something, and the learning is the play.** The answer is a move in the
  game (feed the fish exactly the pearls it still wants, put the right number of shells in each boat), not
  a quiz on top of a cartoon. Take the learning away and there should be no game left.
- **The child's level, as the parent described it.** Start a little below it, so the first
  minute is easy and the child learns how to play. Then step up: after two or three right
  in a row, a little harder; after a miss, a little easier. Never far beyond what the
  parent said.
- **Enough for 10 minutes** without repeating the same question twice in a row. Generate
  questions with code rather than writing a fixed list. How much content (how many words,
  which numbers) comes from the parent: ask, do not guess. A list the child knows by heart
  after one round is too short.
- **It is a game on paper.** This is the whole idea of the project. The child's paper is
  the board: the play happens on it, among the things the child drew. No panels, boards,
  grids of slots or worksheet layouts over it; nothing that hides the drawing. A place to
  drop an answer is a spot on the paper, drawn like the child would draw it.
- **The game is made of this drawing.** Start from what the child drew: every character
  and thing in it, and what is special about it (letters with faces, six friends holding
  hands, a word the child wrote). The play grows out of that, and the child's own
  characters are what the child moves, feeds, sorts, counts or spells with. Test: if
  another child's drawing would give the same game with the characters swapped, plan again.
- **Everything new looks like the same child drew it.** Generate it from the drawing:
  new poses of the characters, missing pieces of a set, scenery, objects for the words, the
  symbols of the play. Same pencil, same line, same kind of faces; scenery and objects
  coloured with loose crayon. No emoji, no polished illustrations. Pictures from a free
  library are the exception when they are needed for meaning; make them fit the paper
  (`workflow.md`, step 6).
- **It moves and it sounds.** Characters are animated with drawn frames, not only moved and
  turned: they blink while they wait, crouch and jump, cheer when right, shake their head
  when wrong. The scenery may move a little (clouds drift, grass sways). Sounds are
  recommended (`workflow.md`, steps 5 and 6).
- **Targets for small fingers.** Make every place the child taps big, and let the area
  around it count too (the whole column above a stepping stone, not only the stone).
- **A wrong answer is never punished.** The character looks puzzled or shakes, and the
  child tries again; after two misses on the same question, show a hint (count the dots
  out loud in a bubble, highlight the right card). Record it as wrong the first time.
- **No words on screen.** The child cannot read instructions, in Chinese or any other
  language. Show, never tell: a quantity is that many things (the fish has eaten two pearls
  and wants five: two pearls in its belly, three empty bubbles beside it), a request is a
  character looking at or reaching for something, and the first move is demonstrated (a
  hand drags a piece once, slowly, then lets the child try). The only symbols are the ones
  being learned: the letters of a spelling game, the digits of a number game, and only if
  the parent said the child knows them. Do not use the browser's synthetic voice
  (speechSynthesis): it sounds creepy to children.
- **It ends as a story.** When the time is up the characters finish the story by
  themselves (the fish swim home, the bird flies to its nest). Write it with `KPG.end`.
- **The parent sees what happened.** Call `KPG.record` for every answer, with a skill name
  the parent understands ("Addition within 10", "两位数减法") and the item
  ("7+?=10"). The report groups by skill.

## Plays that work

Plain counting is too easy for most children who can play a game. These mechanics carry
most of what parents want before and in early primary school. Use them freely, combine
them, or do what the parent asked instead.

| Mechanic | What the child does | Subjects |
|---|---|---|
| Steps | play +3, -2, or "jump by 2 three times" to land exactly on a target, or to make a chain or bridge exactly long enough | addition, subtraction, multiplication as repeated jumps, number line |
| Share | split the drawing's things evenly between characters, with none left over | division, early fractions (half, quarter) |
| Balance | load both pans of a scale until it is level, or choose the heavier side | comparing, greater and less, equal sign, simple equations |
| Shapes | rebuild a part of the drawing from shape pieces, or find the shapes hidden in it | circle, triangle, square and rectangle, symmetry |
| Spell | spell a word and the thing appears and does something | English words, pinyin, Chinese characters from parts |
| Clock | set the hands so a character is on time (the shop opens at 3, the fish wake at half past 7) | telling time |
| Shop | pay for things from the drawing with coins and notes, and get the change right | money, adding and taking away in real use |
| Pattern | continue the row or fill the gap so the parade, the necklace or the fence comes out right | patterns, sequences, early reasoning |

Characters feel alive when they react: a face when picked up, happy when right, puzzled
when wrong, a small movement while they wait. This is required, see above.

If the parent described their own idea ("she mixes up b and d", "times tables for 3"),
build that, under the same requirements.

## Before you write code

Show the parent the plan in a few lines, in their language: which characters from the
drawing play which role, what the child practises, what they do on screen, how it gets
harder, how it ends. Then wait for their answer; they know the child and the drawing.
After they agree, show a quick prototype and wait again (`workflow.md`, steps 3 and 4).
