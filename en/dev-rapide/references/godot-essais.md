# Godot 4.7: short tests that tell the truth

How to launch, judge and group the tests of a Godot project without opening the editor.
Where the numbers come from: **measured** = on our machines, on 24/12/2026, Godot 4.7.2 on Linux. "Laptop" = 6-core mobile processor; "desktop" = 4-core desktop processor. **Documented** = official 4.7 documentation. **Code** = read in the 4.7.2 code. **Reported** = said by others. The Godot tools are in `scripts/godot/`, the general tools in `scripts/`.

## Where to start

| Symptom | Measure | Do |
|---|---|---|
| Test "passes" although nothing worked | exit code, end line, errors | section 1 |
| Very long test without rendering, idle processor | `time`: "user" much smaller than "real" | section 3 |
| Broken script found late | a single startup for all scripts | section 2 |
| Six tests, six startups | startup time against useful time | section 4 |
| You know it is slow, not which function | `profil.py` | section 5 |
| "80 frames per second" and it stutters | 99% and worst frame | section 5 |
| The same test does not say the same thing twice | what depends on the clock or on chance | section 6 |
| Two tests run together corrupt each other's results | the save folder | section 7 |
| Godot does not close | is the end line there? | section 8 |

## The basic command
```bash
env -u DISPLAY -u WAYLAND_DISPLAY XDG_DATA_HOME="$DOSSIER_NEUF" \
  timeout 60 godot --headless --fixed-fps 60 --path PROJET -s res://essais/mon_essai.gd -- mes options
```
- `--headless` turns off image and sound. Removing `DISPLAY` and `WAYLAND_DISPLAY` avoids the alert box that Godot can open even so, for example when there is no main scene. `DOSSIER_NEUF` = a fresh folder, `PROJET` = your project.
- `-s` expects a script (`mon_essai.gd` = my test) that inherits from `SceneTree` or `MainLoop`. Your options (`mes options`) go after `--` and are read with `OS.get_cmdline_user_args()`.
- With a queue, `timeout` goes **after** the queue, otherwise the wait eats into the test's time.

## What to do, best payoff first

### 1. The exit code is not enough
What 4.7.2 really returns (measured, desktop):

| Case | Exit code |
|---|---|
| `-s` script unreadable or missing, project missing, scene missing, no main scene | 1 |
| `push_error` then `quit()` | **0** |
| Scene whose script is broken, with `--quit-after` | **0** |
| Error during a scene's `_ready`, with `--quit-after` | **0** |
| Unknown `class_name` on a copy that was never imported | **0** |
| `--import` of a project with broken scripts, without a single error line | **0** |
| Error or false `assert` in the `_init` of a `-s` script, before `quit()` | **never ends** (124 from `timeout`) |

- **Do**: the test writes an end line of your choice (`FINI`, "finished"), calls `quit(1)` if it failed, and passes only if three things are true: code 0, line present, no `ERROR` in the output (the word also covers `SCRIPT ERROR`).
- The general tools do this: `plusieurs.py --duree 60 --attendu FINI --interdit ERROR -- "commande 1" "commande 2"`, or `deja-bon.py` with the same options. Tried on four small cases: the good one passes; `push_error`, the missing end line and the hang are rejected (measured).
- A test that prints an expected error filters it out itself. Do not remove `--interdit`.
- **Check the test**: break something on purpose, see it fail, put it back.

### 2. Check all the scripts in one startup
```bash
cd PROJET && godot --headless --path . -s /chemin/duree_scripts.gd -- \
  $(find . -name '*.gd' -not -path './.godot/*' | sed 's|^\./|res://|')
```
- Returns 1 and writes `RATÉ` ("failed") at the end of the line of each script that does not compile (measured: 2 broken ones found out of 10). Names with spaces need a different loop. On a fresh copy, run `--import` first.
- `--check-only -s un_script.gd` does the same for a single script, one startup each. Neither of them sees an error that only happens at run time (measured).

### 3. Remove the hidden sleep from tests without rendering
- **Good to know**: without a window, Godot sleeps 6.9 ms per frame, even with low-processor mode off (code). Measured on both machines: 6.900 ms per empty frame, 0.005 ms without this sleep.
- **Do**: `--fixed-fps 60`, or `OS.low_processor_usage_mode_sleep_usec = 0` at the start of the test if the real clock must stay.
- **Gain**: 10,000 frames, about 69 s less (calculated).
- **Risk**: with `--fixed-fps`, game time is no longer wall-clock time. A test that reads `Time.get_ticks_msec()` changes meaning. Never use it to measure smoothness.
- **Same result?** Same check lines with and without, over the same number of frames.

### 4. One startup for several tests
- **From cheapest to most expensive**: without opening Godot; an empty scene built in memory with only the object under test; one piece of the world; the world without its meshes; the whole world, once before shipping. Loading gains: [godot-ouverture.md](godot-ouverture.md), section 2.
- **Series**: reset doors, objects, settings, keys and random seed between two tests. Gain reported by our logs: six tests in 52 s against 220 s separately, but the options may not have been the same and the sleep counts in there: not proven.
- **Same result?** The same test run at the start of the series, at the end, then alone: three identical answers. At the slightest doubt, the test run alone is the one to trust.
- **Game left open between tests**: saves at most the startup time, not measured yet. Replace it as soon as a script changes, at the first error, or at 1.3 times its best time. A setting you decide to keep is checked again in a fresh game.
- **An empty scene hides problems that come from the surroundings** (nearby wall, stairs, other bodies): run once more in the real place.

### 5. Find the expensive function, without the editor
- **`profil.py`** plays the role of the editor on 127.0.0.1: self time per function, median, 95% and 99%, and what was expensive in the worst frame.
```bash
python3 profil.py --json avant.json -- timeout 60 godot --headless --fixed-fps 60 --path PROJET --quit-after 1200
python3 profil.py --avant avant.json --natif -- (the same command, after the fix)
```
- Keep `--fixed-fps 60`: without it, half of the frames have no physics step and the median drops to 0.01 ms instead of 13.2 (measured, desktop, crowd of 60). Profile a slow startup with `--sauter 0`: otherwise the first 60 frames are ignored.
- Trial: a 20 ms wait hidden in one frame out of sixty, buried under a median of 1.5 ms; the script names the right function, then `OS.delay_msec` with `--natif` (measured, desktop). Tried on small projects only; tied to the 4.7.2 protocol.
- **Without a tool**: `godot -d --profiling …  </dev/null` reports one frame per second; `--profiling` alone writes nothing (measured). A hitch often goes unnoticed there. Add `--ignore-error-breaks`: otherwise a script error opens the debugger prompt; with `-s` and input closed, the engine crashed (code 134, measured).
- The profiler slows the game down: it tells you **what** is expensive, never how many frames per second you get. A function split by `await` is hard to read in it.
- **Smoothness**: `mesure_images.gd`, with rendering, without `--fixed-fps`, nothing else on the machine. Judge on the 99% and the worst frame. `TIME_PROCESS` is the worst frame of the second, not an average (code, and measured: see [godot-foule-physique.md](godot-foule-physique.md)).
- **Budget**: 16.7 ms at 60 frames per second. Give each system a share and fix only the one that goes over. A 60 ms frame does not become smooth by saving 8 ms on a small item.
- Lower than the scripts (Tracy, Perfetto, engine symbols): you have to recompile Godot. Last resort, not tried.

### 6. Same test, same answer
- Count in frames or in actions, never "as long as under 15 s": a busy machine checks less and still says "pass". The time limit is a safety net; reaching it is a failure.
- `seed(…)` at the start, `--fixed-fps` for a constant step. Read a setting's value back **in the running game**, not in a file: another script may change it.
- A test does not judge a function with that same function: measuring the walls does not go through the function that pushes away from walls.
- **Speeding up a function**: two copies, all answers compared bit for bit in many places, then bugs put back one by one. Example: two explorations went from 73.3 to 5.1 s and from 37.0 to 3.2 s, with identical output files; separately, the walking step in GDScript, 2,442,440 identical answers; six bugs out of six caught (measured, laptop).

### 7. Several Godots at once
- **One save folder per launch**: on Linux, `XDG_DATA_HOME` moves `user://` (measured). Without it, two games write to the same files. Other systems: not checked. List for `plusieurs.py`, one line per test (`saut` = jump):
```
saut :: XDG_DATA_HOME="$ESSAI_DOSSIER" timeout 60 godot --headless --fixed-fps 60 --path . -s res://essais/saut.gd
```
- **One passing run does not prove that they do not interfere.** Five tests, two of which wrote the same save file: 5 passes out of 5, by lucky timing. Those two alone, together: one failure, two times out of two. One folder each: 2 passes (measured, desktop). Launch together, on purpose, the ones that write to the same place.
- Do not run two imports in the same project: one copy each, with its own `.godot` folder.
- Only one run with rendering at a time; a smoothness measurement always alone. `file-places.py` and `plusieurs.py` handle slots, memory and order (longest first). A series does not finish before its longest test: split that one into parts.
- A very small test should not wait behind long jobs: give it its own slot. One of ours, one minute at most, waited about twenty minutes (measured, on a busy night).

### 8. Godot hanging on exit
- With real rendering on Wayland, Godot hung on exit 6 times out of 12 with large meshes read back from disk, 0 out of 9 without them, 0 out of 8 on X11, 2 out of 20 for an empty project (measured, hardware not noted). Cause unknown.
- **Do**: write the end line **before** `quit()`, keep a `timeout`, and record "passed but did not close properly" separately. Do not silently count it as a pass.

### 9. Rerun only what changed, and track over time
- `deja-bon.py` with `--dep` on the scripts, the data and `project.godot`. `XDG_DATA_HOME` goes **before** `deja-bon.py`: placed after `--`, it changes at every launch and everything is rerun every time (measured). Template, for a `plusieurs.py` list, the only thing that provides `ESSAI_DOSSIER`; when run by hand, put a fresh folder in its place, otherwise the variable is empty:
```bash
XDG_DATA_HOME="$ESSAI_DOSSIER" python3 deja-bon.py saut --dep jeu --dep essais --dep project.godot --attendu FINI --interdit ERROR \
  -- timeout 60 godot --headless --fixed-fps 60 --path . -s res://essais/saut.gd
```
- To complete it: add the Godot version to the command or to the dependencies. Automatically recording the files a test opens: not done, `FileAccess` would probably escape a log-based record. Rerun everything before shipping. Never for smoothness.
- One small fixed route (a street, an interior, a crowd), same machine, dated result with median and 99%: `MesureImages.garde` writes the JSON. Raise an alert only if the difference exceeds the spread of three identical runs. The godot-benchmarks repository (MIT) follows the same idea.
- Before / after: at least three alternating runs, `avant-apres.py`. A gain smaller than the spread is noise. To compare two ways of launching a series, keep only the check lines, sorted; here `BON` ("good"), to be replaced with your own:
```bash
--prepare "rm -rf J" --apres "python3 plusieurs.py --journaux J LISTE.txt >/dev/null && cat J/passage-*/*.log | grep '^BON' | sort"
```

## The tools in `scripts/godot/`
All of them have run with 4.7.2 on Linux, without rendering. A `.gd` file that carries a `class_name`, copied into a project, needs an `--import` or a `preload`.

| Tool | Purpose | Limit |
|---|---|---|
| `profil.py` | most expensive GDScript function, worst frame explained | 4.7.2 protocol; does not see the graphics card |
| `duree_scripts.gd` | compile time, broken scripts | does not run them |
| `banc_jolt.gd` | floor cost of physics alone | empty ground, boxes, no contact between bodies |
| `mesure_images.gd` | median, 99%, worst frame, graphics card, triangles, pipelines | "carte" (graphics card), triangles and pipelines columns never seen with real rendering |
| `profil_essai.gd` | reduced image for tests | look and time saved not checked on screen |
| `maillage_ombre.gd` and `maillage_ombre_controle.gd` | shadow mesh for models built by code | gain on the graphics card not measured |
| `six_vues.gd` | the same take filmed by six cameras, side by side, to find defects: [plusieurs-cameras.md](plusieurs-cameras.md) | six times more to draw |
| `en_direct.gd` | inside the game: dialog box, reload of scripts and shaders, undo. `load("…/en_direct.gd").pour(self)` in the first scene, off without `--en-direct=<folder>` | tried in a real game; no textures, sounds or exported program |
| `essai_en_direct.gd` | example: change a script and a shader while running ([en-direct.md](en-direct.md)) | small project only |

## Sources
4.7 documentation (docs.godotengine.org/en/4.7, CC BY 3.0): command_line_tutorial, general_optimization. 4.7.2 code (github.com/godotengine/godot, MIT): main.cpp, os.cpp. Ideas for the method: Aureliolo/gdharness (MIT), gamedev-skills/awesome-gamedev-agent-skills (Apache-2.0), google/benchmark (Apache-2.0). Options checked against `--help` from 4.7.2.
