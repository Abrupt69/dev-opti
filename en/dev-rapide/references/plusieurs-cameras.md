# Find the defects: one scene, six cameras

Read this when fixing an animation, a contact between two bodies or a cutscene. It is a control tool: it never goes into the delivered game or the final video.

The scene plays **once**. Six cameras film it at the same time, side by side in one picture. Time, chance and physics are the same in every view: a defect seen in one is checked in the others at the same second.

| View | What it shows best |
|---|---|
| The player's eyes | what will really be seen: it says whether a defect matters |
| From behind | a camera going through a wall, a table, a body |
| Front | face, gaze, hands, symmetry |
| Side | bodies going through each other, split clothes, stiff back |
| Top | bodies spinning on the spot, circular paths, distances |
| Feet | feet that slide, float or sink |

## Do
1. Copy `scripts/godot/six_vues.gd` into the project, `add_child`, then `pose(camera)`. Put the characters in the "vues" group, or give `cible` (target).
2. Record with Godot: `--fixed-fps 30 --write-movie out.avi --resolution 1920x1080`.
3. Make a contact sheet, one picture every 2 to 4 s, and look at all of it.
4. For each suspect moment, extract 3 pictures per second from the best view.
5. Note second, view, defect, supposed cause. Fix **all** the defects of the scene, then film again once.

## Pitfalls
- **A defect the player cannot see is not urgent.**
- What is tuned on the player's camera (face detail, distance detail) stays tuned on it.
- Frames per second measured during this control are worthless: the scene is drawn six times.

## Seen with it (a Godot game, 2026-12-25)
A 33 s struggle, already watched several times through the player's eyes: on the first pass, the side view showed a coat stuck to each thigh and split at the back. Six views rendered in about 3 minutes, 1920 x 1080, 30 frames per second, RTX 3070 Ti. Time saved against six separate renders **not measured**.
