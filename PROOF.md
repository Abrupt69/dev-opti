# The proof

*[Français](PREUVES.md)*

What we checked, how, and what failed. It all comes from a real voxel game in Godot 4.7.2 that loads an entire city. The full story is in [EXPERIENCE.en.md](EXPERIENCE.en.md).

## 1. Run it yourself
The tools check themselves, without Godot and without Claude, in one to two minutes:
```bash
python3 en/dev-rapide/scripts/verifie.py
```
On our side, on 24 December 2026: **121 checks passed, 0 failed**. They do not only cover what works. They kill commands midway, fill the disk, and compare two identical commands twenty times to see whether the tool invents a gain. The scripts print in French; `bon` means passed, `raté` means failed. Excerpt:
```text
bon  file : l'attente ne compte pas dans --duree
bon  plusieurs : erreur cachée par un tube, vue
bon  avant-apres : plus rapide mais faux, refusé
bon  avant-apres : 20 fois deux commandes identiques, presque aucun faux gain (1 toléré)
121 bons, 0 ratés
```
In order: time spent queuing does not count toward the time limit; an error hidden by a pipe is caught; faster but wrong is refused; twenty comparisons of identical commands give almost no false gain, with one allowed.

## 2. Time saved
![Before and after for six tests. Five take 1.7 to 15 times less time, the sixth gains nothing.](images/before-after.svg)

Measured by the author of each part, before everything was merged; the 13 everyday tests were measured on the merged version, in a single run. To be updated at the end of the game's development, with the real gain. The last one gained nothing, and we left it in. Conditions, and the other tests that gained nothing, are in [EXPERIENCE.en.md](EXPERIENCE.en.md).

## 3. Does the game still give the same answers?
A second machine replayed the game's tests on a fresh copy, with the old version and the new one.

| What we replayed | Result |
|---|---|
| Install, reinstall, then remove the speed-up | all 25 written files restored byte for byte |
| 12 everyday tests, compared line by line | same answers, apart from compute times and added checks |
| A test whose console showed 24 script errors | 0 errors once fixed |
| The same batch of tests in the empty set, twice | same figures |
| Every street, in 16 parts | 16 passed |
| Every building, climbed on foot, in 16 parts | 11 passed, 5 with a failure |
| Those 5 parts on the old version | **same failures, same lines**: they are bugs in the game |

So our game still has failures, and we show them. The speed-up did not create them; it helped us find them sooner: buildings and streets needed 29 minutes one after the other, and 11 minutes with three tests at a time.

## 4. Do the tests really catch faults?
A test that always says "passed" is worthless. So we broke the game on purpose, one fault at a time, each in its own copy.

| Fault put in on purpose | Caught? | What the test said |
|---|---|---|
| You can no longer hang from a roof edge | yes | the grab at the edge is no longer offered |
| Footing is 10% too low | yes | 6 failed checks |
| A reserved key is no longer reserved | yes | the key check fails |
| Walls no longer push the body back | yes | 49 steps inside solid matter in one place, 52 in another |
| The highest climbable step drops from 32 to 10 cm | yes | stuck in the staircase |
| The fast courtyard test loads the city in another order (a real flaw of the option, found by the review) | **not 7 times out of 8** | "all good"; fixed, then caught 4 times out of 4 |
| A closed door lets you through | **not at first** | everything "passed" |

The last row is the most useful one: **no test checked that a closed door stops the player.** We added one. With a normal door, the body stops at 1.06 m for a door at 1.12 m. With the broken door, it moves 3.44 m and the test fails.

## 5. Does the picture stay the same?
![Three outdoor views, before and after: a street by day, the same one at night, the city from above. No visible difference.](images/meme-image-dehors.jpg)

![Three views before and after: a living room, a hallway, a door seen up close. No visible difference.](images/meme-image-dedans.jpg)

Same places, same time of day, old version on the left, new one on the right, at 1920 × 1080. **Five of these six views are identical to the pixel.** In the view from above, 0.002% of the pixels change, by 12 levels out of 255 at most.

*Credits for the city views: IGN BD TOPO, City of Paris (ODbL), © OpenStreetMap contributors*

## 6. From rough to detailed
![A work light in three stages: a rough draft in large cubes, the volumes, then the details.](images/grossier-puis-detail.jpg)

The same object at its three stages: 391 cubes of 4 cm, 2,454 of 2 cm, then 16,919 of 1 cm. Proportions get fixed while it costs almost nothing, and details come only afterwards.

![Six voxel objects, each with its score.](images/six-objets.jpg)

Top row, three objects made from rough to detailed: 10, 10 and 4. Bottom row, three objects made in one go: 7, 5 and 4. One person scored them without knowing which method was used. The objects are all different: a good sign, not proof.

## What this page does not prove
- That the game runs more smoothly on screen: we have not measured it.
- That you will gain as much: it depends on what makes you wait. Start by measuring that.
- That the tools work everywhere: they were tried on Linux only.
