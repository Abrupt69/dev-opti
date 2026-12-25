# Train a movement on a small piece

For a movement that depends on the scenery (hang from a roof, climb, take cover) and fails "sometimes". A picture shows one case; this method judges dozens in one opening.

1. **Open once** a small piece of the real scenery, without rendering. Not an invented one: it would lack the corners and steps that cause trouble.
2. **List every place** where the movement is possible, drawn with a fixed seed: the same each round.
3. **Grade with measurements**: is the hand within 3 cm of an edge that really holds? is the eye outside solid matter? is the arm longer than it should be?
4. **Try several settings in the same opening.** If the grades hardly move, the setting is not the cause: stop tuning.
5. **Print the failures one by one**, with raw positions. Sort them by cause, fix the most frequent one **at its source**, run again.
6. **End with pictures** of a few places, including the worst.

## Pitfalls
- The grade can be wrong: if it refuses a case that looks right, print that case before touching the code.
- Let the movement settle before measuring.
- Keep a second piece, never looked at while tuning, for the end.

## Real example, 2026-12-25, 6-core laptop
A character hanging from a roof edge, arms stretched or hands in the void. 90 holds and 5 settings per round, about 50 s a round, opening included. Tuning the angle of the torso changed almost nothing. The printed failures showed three causes: the edge height was that of the starting feet, the point held was already in the void, and near a corner the body was pushed one metre sideways.
