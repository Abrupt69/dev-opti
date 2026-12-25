---
name: dev-rapide
description: Shortens the "change, test, repeat" loop of a project without checking anything less. Load it when tests or startup are too slow, when tests are rerun for nothing, when agents wait or get in each other's way, before starting a long test series or a long computation, when a gain must be proven before / after, or when you hear "it takes too long", "speed up development", "speed up tests", "optimize the tests". Works for any language. Has ready-to-use scripts (where the time goes, test already passed, queue, parallel tests, before / after comparison, tool check). On a Godot project, also load it for a slow startup, stuttering frames, a crowd or physics that cost too much, headless tests that are slow or flaky. Has a sheet on modelling buildings, objects, weapons and vehicles from coarse to detailed. Not for tracking down the cause of a bug.
---

# Develop faster, without checking anything less

The loop, in this order:
1. **Measure** where the time goes. No fix before that.
2. **Choose** a single case below: the one for the biggest item.
3. **Change one thing only**, in a copy or a branch.
4. **Prove it**: faster by more than the spread between runs, and same result.
5. **Keep or undo.** No proven gain: undo it and say so.
6. **Measure again**, or stop (see "When to stop").

**Code first, reinforce afterwards.** Before starting a loop of tests, training or agents, write as a rule what is already known. The loop only fixes the rest, with a number of rounds set beforehand. Three rounds without progress: the rule is wrong, revise it (case 7).

## What we never give up
- No test removed, emptied or made more tolerant to save time. Count the checks before and after: same number.
- Whoever writes the fix does not edit the test that judges it. If the test is wrong, say so and fix it separately.
- A test only passes if it really ran: code 0, **and** its end line ("FINI", meaning "done") present, **and** no error displayed.
- After speeding up a test, **put a fault back on purpose**: the test must catch it. Then remove the fault.
- A test counts in steps, not in seconds. "While less than 15 s" checks less on a busy machine, and still says "passed". The time limit is a safety net: reaching it is a failure.
- The **full series** runs once before every delivery, skipping nothing.

## 1. Measure where the time goes
The scripts are in `${CLAUDE_SKILL_DIR}/scripts/` (if that name shows up as is: the `scripts/` folder next to this file). They print their messages in French. Example, with `DOSSIER_DE_TRANSCRIPTIONS` = transcript folder and `nom-du-lanceur` = name of your test launcher:
```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/ou-passe-le-temps.py" DOSSIER_DE_TRANSCRIPTIONS --depuis 24 --essais "nom-du-lanceur"
```
- Claude Code transcripts are `.jsonl` files, usually under `~/.claude/projects/`. Take the project's folder, not everything.
- Without transcripts: run each command through `ou-passe-le-temps.py --note temps.tsv -- COMMANDE` (your command), then read `temps.tsv` with the same script. It flags « dort ou attend » (sleeping or waiting): at least 5 s, with less than a quarter of it spent computing. Then look for the hidden sleep, the fixed delay, the network or the lock. On Godot without a window: [hidden sleep](references/godot-essais.md).
- This flag is not proof: computing done by a detached program, a server, a container or another machine is not seen, and an overloaded machine misleads it. If there is a queue, put `--note` **after** it: `file-places.py -- python3 …/ou-passe-le-temps.py --note temps.tsv -- COMMANDE`.
- Sorting is done by keywords. Look at the list of the longest commands, then correct with `--essais` and `--regle "nom=expression"` (name=expression).
- The « pistes » (leads) it prints carry the numbers of the cases below.
- For **one** slow command: `time COMMANDE`. If "user + sys" is far below "real", it is sleeping or waiting: find out on what before optimizing a computation.

For reference: across 55 agents on a game project, about 75% of the time went to waiting for a test, the queue or a computation, and 18% to thinking and writing (measured by us on 24/12/2026 on their transcripts; hardware not recorded; sorted by keywords, so approximate). This is not a rule: measure your own.

## 2. Choose from the measurement

### Case 1. Startup takes too long
- **Sign**: the useful part of the test is short, the startup or the build is long.
- **Do**: time the startup step by step and only deal with the longest step. Prepare once what does not change, and keep it on disk with the fingerprint of its source. Keep the build caches. Make one startup serve several tests.
- **Game**: one opening of the level plays six tests, with a reset between each.
- **Application**: a test database prepared once, then copied or rolled back by transaction for each test.
- **Pitfall**: one test pollutes the next. Proof needed: play the same test at the start and at the end of the series, then alone; all three results are identical. At the slightest doubt, the test run alone is the one to trust. A program kept open is replaced as soon as the code changes, at the first error, or if it slows down.

### Case 2. Tests are rerun for nothing
- **Sign**: same command run again, no relevant file changed.
- **Do**: run the test through `deja-bon.py`. It only reruns if a tracked file, the command or the program has changed.
- **Game**: a sound was changed; the collision test does not run again.
- **Application**: a help page was changed; the payment test does not run again.
- **Pitfall**: a forgotten dependency gives a false « déjà bon » (already passed). Without `--dep`, the whole git repository is tracked: that is the safe choice, but the smallest changed file triggers a rerun. The two examples above need `--dep`. With it, change on purpose a file the test depends on: the test must run again. A command that contains a fresh folder at each launch is never « déjà bon », and nothing warns you: set that variable **before** `deja-bon.py`, not after `--`. Never for a speed measurement, nor for a test that passes only half the time.

### Case 3. Everything is loaded to test one thing
- **Sign**: most of what is loaded is not looked at by the test.
- **Do**: three levels. First, what can be checked without opening the program (data, syntax, types). Then the thing alone, in an empty scene, without display if a measurement is enough. The whole at the end.
- **Game**: a movement is tested on an empty floor, a street in its own piece of the city.
- **Application**: a calculation rule is tested without server or browser; a screen, with fake data.
- **Pitfall**: right on its own, wrong in the whole (nearby wall, other bodies, real data). One run in the real place is still required before delivering.

### Case 4. Only one test at a time
- **Sign**: the queue is long while cores and memory are free.
- **Do**: `plusieurs.py` for a list of tests, `file-places.py` when several agents share the machine. Give each test its own folder, port and database. The longest ones start first. A series never ends before its longest test: that is the one to split into parts. Together, in this order: `plusieurs.py`, then `deja-bon.py`, then `file-places.py`, then the test. That way, a test that has already passed takes no slot.
- **Game**: one save folder per running game (`ESSAI_DOSSIER`).
- **Application**: one port and one database per test, chosen with `ESSAI_PLACE`.
- **Pitfall**: two tests that write to the same place corrupt each other's results. A test that fails only in parallel has a cause: look for it, do not rerun until it says "passed". A speed measurement always runs alone (`--seul`). The time limit goes inside the queue (`--duree`), never around it: the wait would eat into the test's time.

### Case 5. Waiting and doing nothing
- **Sign**: `sleep` commands, or an agent stopped in front of a test.
- **Do**: run in the background and prepare what comes next: write the next test, review, check what can be checked without running anything. Group several questions into a single launch. Wait for a real end (end of task, process ID), not for a random duration. A long computation is split into independent parts and resumes where it stopped.
- **Game**: while a level is being built, write the test that will check it.
- **Application**: during the build, review the code diff and prepare the report.
- **Pitfall**: changing, during the test, a file that it reads; its result no longer proves anything. Work on something else or in a copy. Always come back to read the exit code and the end line. A script that waits with `pgrep -f` can find itself.

### Case 6. The full series after every small edit
- **Sign**: one line changed, everything is rerun.
- **Do**: the shortest test that shows the fault, then the neighbours affected, then the full series **only once**, just before delivering. While you are still working on it, `plusieurs.py --stop` stops at the first failure.
- **Game**: a stair step changed: that staircase, then the whole route, then the series.
- **Application**: a tax calculation changed: its test, then cart and invoice, then the series.
- **Pitfall**: forgetting a neighbour. Find it by looking at who uses the changed file, not from memory. `--stop` is never used for the delivery series.

### Case 7. Exploring to discover what the data already says
- **Sign**: a long computation tries thousands of cases (passages, drops, holds, combinations) although the shape or the rule is known.
- **Do**: read the data once into a grid, set one **mark** per rule, simulate only a sample to check. Mark, do not erase.
- **Game**: where to walk, fall, hold on, take cover. All the roofs of a district: 143 s, instead of about 2 h 14 (extrapolated).
- **Application**: each person's rights read from the roles table, then a few accounts tried.
- **Pitfall**: a wrong rule is wrong everywhere at once. Compare with a part already explored, put faults back, walk a real body. Method and evidence: [marquer.md](references/marquer.md).

## 3. Prove the gain
```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/avant-apres.py" --avant "COMMANDE" --apres "COMMANDE" --sortie-identique --lancements 200 --minutes 30
```
- At least three runs on each side for a first opinion, five to conclude, alternating, same machine, nothing else running. If there is a queue, it goes **around** `avant-apres.py`, never inside `--avant` (before) or `--apres` (after): the wait would be counted. Three "before" then three "after" also measure the machine's mood. Google Benchmark documents 40% less spread on average when runs are randomly interleaved (`docs/random_interleaving.md`); our script alternates, and its effect has not been measured.
- A gain smaller than the spread between runs is noise. A different result: gain refused, even a huge one.
- `--sortie-identique` (identical output) compares all the text: a duration, a date or a path in the output is enough to make it fail. Filter with `| grep` to keep only the check lines.
- Smoothness or response time is judged on the median, the slowest 1% and the worst case. An average hides stutters.
- The numbers for `--lancements` and `--minutes` are your own: launches still planned, minutes spent optimizing.

Speeding up the program itself follows the same loop: the language's profiler points to the function, you fix only the most expensive one, you measure again without the profiler. To see a slowdown coming: a small fixed run, same machine, result dated and compared with the previous one.

## 4. When to stop
- The item you targeted no longer dominates. An item that takes 10% of the time will never give back more than 10%.
- The time left to gain (gain × planned launches) is smaller than the time it would take.
- Two attempts on the same item without a proven gain: say so and move on.
- No item dominates: go back to the real work. Set how long the optimization may last **before** starting.

## 5. Report, even when disappointing
| What | Before (median, spread) | After (median, spread) | Runs | Same result? | Kept? |
|---|---|---|---|---|---|

Add: machine and date; number of checks before and after; fault put back on purpose, caught or not; what was undone and why; what was not tried. Each number says whether it is **measured**, **documented** (source) or **reported** (source). A zero gain is written "no gain".

## The six scripts
Python 3.8 or later, no dependencies, tried on Linux only. `--help` gives all the options. The command comes after `--`.

Words in capitals are yours to replace: `HEURES` hours, `EXPR` expression, `nom` or `NOM` name, `CHEMIN` path, `MOTIF` pattern, `ERREUR` error text, `MO` megabytes, `S` seconds, `D` folder, `F` or `LISTE.txt` file, `C` file or folder produced, `CMD` command, `N` a number, `M` minutes.

| Script | Usage | Good to know |
|---|---|---|
| `ou-passe-le-temps.py` | `SOURCES... [--depuis HEURES] [--essais EXPR] [--regle "nom=EXPR"] [--longues N]` or `--note F.tsv -- CMD` | Read-only, except `--note`, which runs the command and returns its code. « Dort ou attend »: with `--note` only, not on Windows. The output shows commands: read it before sharing it. |
| `deja-bon.py` | `NOM [--dep CHEMIN]... [--exclut MOTIF] [--env NOM] [--attendu FINI] [--interdit ERREUR] [--perime HEURES] [--exact] [--tout] -- CMD` | `--tout` (or `TOUT=1`) reruns everything: for delivery. Texts are matched to the letter, including case. Does not see databases, network or time. Above 20 MB, size and date only, unless `--exact`. |
| `file-places.py` | `[--groupe NOM] [--places N] [--libre MO] [--ecart S] [--ressource NOM] [--seul] [--patience S] [--duree S] [--dossier D] -- CMD` or `--etat` | Code 75: never started. Code 124: stopped. No Windows without WSL. |
| `plusieurs.py` | `[-j N] [--libre MO] [--duree S] [--attendu FINI] [--interdit ERREUR] [--stop] [--nettoie] [--journaux D] LISTE.txt` or `-- "cmd 1" "cmd 2"` | List: `nom :: commande` (name :: command), one per line. Gives `ESSAI_PLACE` and `ESSAI_DOSSIER` to each. Code 0 if all passed. |
| `avant-apres.py` | `--avant CMD --apres CMD [--passages N] [--chauffe N] [--prepare CMD] [--sortie-identique] [--produit-avant C --produit-apres C] [--lancements N --minutes M] [--journal F]` or `--durees-avant F --durees-apres F` | Code 0: faster. 1: not proven. 3: different result or not comparable. 4: a command failed. |
| `verifie.py` | no option, or the name of a tool | Checks the other five, not `scripts/godot/` nor the workshop (`atelier-objet.py`). Run it on a new machine or after touching a script. |

Separately, `atelier-objet.py` shows an object made of cubes from four angles, without opening an engine. It is the only one that needs NumPy and Pillow; it executes the `.py` file you give it. See the "modeliser" sheet.

## Sheets to read only if needed
- **Godot** project (it has a `project.godot`): read the sheet for your problem, not all four. [Startup](references/godot-ouverture.md), [graphics](references/godot-graphismes.md), [crowds and physics](references/godot-foule-physique.md), [tests](references/godot-essais.md).
- **Building** a building, an object, a weapon or a vehicle: [modeliser.md](references/modeliser.md).
- **Computing** passages, holds, cover: [marquer.md](references/marquer.md).
- **Tuning a movement** that fails depending on the place: [petit-morceau.md](references/petit-morceau.md).
- **Too many copies, or someone tries while you fix**: [en-direct.md](references/en-direct.md). One folder, throwaway copies, files reloaded without closing the program, requests typed in the game.
- **Finding the defects** of an animation, a contact or a cutscene: [plusieurs-cameras.md](references/plusieurs-cameras.md).

## Real gains, on a Godot game that loads a city
Medians, same test results on both sides. Measured by the author of each part, before everything was merged; the last row, on the merged version. The real gain will be measured at the end of development. Another project will gain more or less: measure, do not promise these figures.

| What | Before | After | Runs | Hardware, date |
|---|---|---|---|---|
| Open a whole city, headless: computed data kept on disk | 13.2 s | 3.2 s | 3 | 6-core laptop, 24/12/2026 |
| Open only the useful piece, without what only the eye needs | 14.3 s | 0.96 s | 3 | 6-core laptop, 24/12/2026 |
| The shortest player test: empty arena instead of the city | 16.4 s | 3.3 s | 3 | 6-core laptop, 24/12/2026 |
| Three tests: one opening instead of three, lighter start | 62.7 s | 11.1 s | 3 | 4-core desktop, 24/12/2026 |
| A door test, empty arena instead of the village: **no gain** | 13.9 s | 14.0 s | 3 | 6-core laptop, 24/12/2026 |
| 13 everyday game tests, sum of their durations, lighter start | 298 s | 173 s | 1 | 6-core laptop, 24/12/2026 |
