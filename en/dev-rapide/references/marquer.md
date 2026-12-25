# Mark instead of exploring

For a long computation that **discovers** by trial what the data already says: where a character can walk, fall, hold on, hide. Read the data once, set one mark per rule, and use simulation only to check a sample.

## When it works
- The shape of the world is known to the program (grid, cubes, plan, database).
- The question fits in a short rule: "solid top, 1.75 m of free space above, step of 45 cm at most".
- The answer is used several times, or changes little.

**Do not mark** what depends on the movement itself (momentum, balance, crowd): simulate it.

## Do
1. **Read the data once**, into a simple grid: top height, ceiling, wall or not.
2. **One program** goes over the grid and writes every mark, in the same format as the old computation, so you can compare.
3. **Cut into tiles**: one file per tile. A broken wall only re-marks the cells around it.
4. **Mark, do not erase.** A dangerous drop stays marked "drop": caution avoids it, panic takes it.
5. **Mark dead ends too.**

| Mark | The rule, roughly |
|---|---|
| passage | solid top, body fits, step can be climbed to the next cell |
| drop | edge without a walkable neighbour; height and landing point; with or without a way out |
| hold | ledge within reach, free space above, width, solid or not |
| cover | obstacle at the right height, direction it protects from, stops bullets or only hides |

## Prove
- **Compare** with a part already explored: cells found, extra cells, broken links. Look at the differences one by one.
- **Put faults back on purpose**: the check must see them.
- **Walk a real body** over a random sample, mostly edges, slopes and doors. Without it, write "not proven".

## Measured, 2026-12-24, 4-core desktop processor
Roofs and balconies of a whole district (8.2 million cells).

| | Explore | Mark |
|---|---|---|
| Time | about 2 h 14, **extrapolated** from 4 measured rounds | **143 s**, 1 run kept, drops included |
| Difference, on the part already explored | reference | 140 cells missing out of 1,279,750; 0.02% of links wrongly cut |
| Extra | | 129,443 cells exploration had not seen |

Three rules were wrong at first and the comparison showed it: a foot holds on an edge even when its middle is over the void; one cell can have two levels; a drop along a wall must also look at the next cell. At the time of the measurement, no body of the game had walked on these marks yet.

## The same order elsewhere: code, leave a little bounded chance, correct
Hands on an object, behaviours, furnishing a flat, movements: write as a rule what is known, draw a little chance within bounds, and let the loop fix only the rest. Our gain is measured for passages only.
