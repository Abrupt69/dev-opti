# One folder, and a game that changes while you play it

Read this when several agents or machines work on the same project, when time goes into finding the right version, or when someone tries the program while it is being fixed.

## One folder
**Sign**: you compare checksums to know which copy is right, or an agent restarts from an old version. Real case: 45 copies and 40 GB for a single version of a game.

1. **One source**, on the machine that is always on, tracked by git. Everything else reads it.
2. **A test copy is born for one question and dies with the answer.** Its change goes back the same day as a commit or a small patch script, then the copy is deleted. Never two copies for the same subject.
3. **One file, one agent at a time.** Write down who holds what in a shared table.
4. **Before deleting a copy**: list what exists only there, archive its texts and scripts, check the archive, then delete.
5. Two branches only: "live" to try, "stable" to deliver. Stable moves only after the full series.

## Changing while it runs

| What changes | Without closing? |
|---|---|
| Setting read from a file, color, light | yes, if the program reads the file again |
| Godot shader | **seen**: give the new text to `shader.code` |
| GDScript script | **seen**: `script.source_code = text ; script.reload(true)` |
| Scenery built at load time | reload the piece concerned |
| New class, engine, compiled extension | restart |

**Tried in a real game** (whole city, 6-core laptop, no rendering, 2026-12-25): bodies, player, blood, scene and pavement changed in 17 to 291 ms each; a broken script refused, the game still alive. From the other machine to the open game, syntax check included: 13 s. A sentence typed in the game reaches the agent in 2 s.

**Limits seen**: an **added** variable is `null` on objects already born, despite its default value: fill it after the reload. A heavy change freezes the picture for up to 0.3 s. **Not tried yet**: an exported program, textures and sounds.

## The player talks to the agent from inside the game
One key pauses the game and opens a box. The player types a sentence, Enter sends it. The same place says "in progress", "changed", "refused", with the time.
1. **The sentence leaves with its evidence**: a picture of the view (taken before the box opens), position, direction, the object aimed at and its script, frames per second. "This wall is ugly" is then enough.
2. **The agent waits**, it does not poll every minute: `attends-demande.sh <last number>` returns at the next request.
3. **It answers "in progress" at once**, then changes, runs a short test, sends, commits.
4. **What the box allows**: changing the program being tried. Never deleting, publishing, buying or delivering.

Scripts in `scripts/en-direct/`: `envoie.sh` (send), `dit.sh` (say), `attends-demande.sh` (wait for a request) on the source side; `recoit.sh` (receive), `lance.sh` (launch) on the player's side. They are examples to adapt: the names of the machine and folders are at the top. One ssh link, no port to open. **Try the launcher with a space in its path**: ours broke there, and nowhere else.

## A test map for the beta
- One straight alley, one numbered station per feature, all open on the same side, the same sign everywhere.
- The list of tests is **in the box**: one click takes you to the station with the equipment, then "Good" or "Redo" goes to the agent.
- Measure the size of every piece before drawing the plan, then photograph **every arrival**: on two stations out of eleven the player faced a wall, which no test without a picture will tell.
- One button puts everything back. Keep the old map if automatic tests know its positions.

## Safety rules
- The short test of the subject runs **before** sending.
- Automatic save before each change, one key to go back.
- One change at a time, announced on screen by its name.
- A file is written beside, then renamed: the program never reads a half-written file.
- Smoothness is measured on the player's machine, not on the one that serves the files.
