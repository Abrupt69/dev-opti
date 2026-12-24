# Modelling from coarse to detailed

For buildings, props, weapons and vehicles. The rule: **fix the shape while it still costs almost nothing, and detail only what has been looked at and kept.**

## Three stages, with a gate between each

| Stage | What you do | What you check before moving on |
|---|---|---|
| 1. Masses | Simple shapes, real size in centimetres, silhouette | One image up close, one from far away, **in its real place**, next to a body at scale |
| 2. Volumes | Openings, moving parts, hand grips, passages | Use: you can walk through, open it, hold it, nothing clips through anything |
| 3. Details | Mouldings, screws, engravings, wear, materials | The look, starting with the places seen from very close |

- See the object without opening the game: `python3 "${CLAUDE_SKILL_DIR}/scripts/atelier-objet.py" OBJET.py --etape 1 --agent NOM` (`OBJET.py` = the object's file, `--etape` = stage, `NOM` = name; four angles on one image; needs NumPy and Pillow; example: `atelier-exemple.py`, next to it).
- Bad image: stay at this stage. A flaw in size or layout never moves on to the next one.
- A shape flaw found at stage 3: go back to stage 1 or 2, do not hide it under detail.
- Keep the file from each stage: you can go back to it without redoing everything.
- In voxels, a starting point for a building: 32 cm cubes, then 16, then 8 and below. This is a choice, not a measurement. Too coarse for a weapon or a small prop: start from the smallest part that matters in the silhouette.

## Depending on what you are building
- **Building**: masses in the street, with its neighbours. Volumes: doors, stairs, balconies, roof; walk a body through it before adding any moulding.
- **Prop**: put it on its shelf or table right away. Volumes: what opens, gets picked up, breaks.
- **Weapon**: put it in the hand and in front of the camera from the masses stage. Volumes: grip, trigger, magazine, bolt, placed as separate parts so that animation can start.
- **Vehicle**: next to a door and a character. Volumes: wheels, doors, seats, legroom.

## For a series
1. A sheet with the masses of the **whole** series on a single image.
2. Throw away and correct on the sheet.
3. Detail only what is left.

The coarse version can be used for the distance if its silhouette is the same as the finished version's. Check this on an image, at the distance where the version switches.

## Pitfalls
- Judging the masses alone on an empty background: the size always looks right. Judge them in place.
- Adding "just a little" detail at stage 1: you no longer dare to throw it away.
- Masses that are too vague for a standalone prop: if the silhouette is not recognizable, the stage is not finished.

## Where the practice comes from
The trade calls it *blockout* or *greybox*. Pages read on 24/12/2026:
- Unreal Engine documentation, Epic Games: first build the space with simple shapes, place a player-sized reference, try out scale and passages before going further; changes are quick, with no art to redo. It is about levels. <https://dev.epicgames.com/documentation/en-us/unreal-engine/designer-01-project-setup-and-level-blockout-in-unreal-engine>
- Matt Mattice, 80 Level: for weapons and props, the blockout is used to check proportions and to see the object in the game early; it can go further than basic shapes, almost up to the low-poly model. One artist's opinion, not a measurement. <https://80.lv/articles/building-weapons-and-props-for-games>

Neither of these two pages gives a gain in numbers. The three stages, the series sheet and the rules per family are our way of applying it.

## Our blind test: a good sign, not proof
24/12/2026, six different props made of cubes, randomly split between two ways of working. The art director, the only judge, scored the images without knowing which way each one came from. Numbers measured on our side, recorded only once.

| | From coarse to detailed | In one go |
|---|---|---|
| Scores | generator 10, floodlight 10, concrete mixer 4 | stretcher 7, hose reel 5, wheelbarrow 4 |
| Average, recalculated | **8.0** | **5.3** |
| Tokens written, per object (recorded once) | 20,700 | 15,400 |
| Corrections after seeing the image, per object (recorded once) | 3.7 | 1.7 |

- Better scores, for about a third more tokens. **This is not a saving**: it is a trade between quality and cost. Time per object was not recorded.
- Three objects on each side, and not the same ones: a single easy object is enough to skew the average. Calculated: when these six scores are split at random into two groups of three, the first group gets 8.0 or more 4 times out of 20.
- The method guarantees nothing: the concrete mixer, made this way, got 4.
- Afterwards, the three lowest-scored objects were redone from coarse to detailed, using the art director's remarks. The art director found them better, without giving a new score. This was no longer blind: it does not count as a second test.

Rule kept for now, to be checked again on another series. To settle it: the **same** objects made both ways.

## What makes people like an object
Remarks from a single art director on these six objects. This is a taste, not a law: write down your own art director's in the same place.
- **Recognized at a glance**, before any detail.
- **Few colours**: three or four, one per large part, a single accent. Criticism of the concrete mixer: too many colours, details too fine.
- **Real parts that do something**: handle, latch, axle. Criticism of the hose reel: large bare surfaces, with no visible purpose.
- **Details present, without excess.**
- **Dirt that tells a story** and reads right away. Criticism of the wheelbarrow: you could not tell whether it was dried concrete or a forgotten colour.

## In the same spirit: six ideas, NONE of them measured
1. **Parts box**: wheels, handles, tubes, locks made once, properly, then reused with other dimensions and colours. Seen in the test files: five objects out of six have wheels, and each one made its own again. The time saved has not been measured.
2. **Several drafts, only one finished**: three or four silhouettes on a sheet, the agent chooses based on the tastes written down, and only that one gets the details. For what matters: weapon, vehicle, key location.
3. **Movements**: key poses first (footing, hands, gaze), then the transition from one to the next, then fingers, weight and breathing.
4. **Missions**: playable in grey volumes first. Scenery, voices and cutscenes once the route is right.
5. **Fix the rule, not the case**: a flaw seen on a building generated by a program is fixed in the program, then everywhere.
6. **A calculation before the eye**: dimensions, floating parts, number of faces, clearance at doors. Only look at what a calculation cannot see.
