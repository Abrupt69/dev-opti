# Godot 4.7: startup takes too long

For a Godot 4.7 project that is slow to start, slow to import, or that hitches in its first seconds.
Where the numbers come from: **measured** = on our machines, on 24/12/2026, Godot 4.7.2, without rendering unless stated. "Laptop" = 6-core mobile processor and mid-range mobile graphics card; "desktop" = 4-core desktop processor and fast desktop graphics card. **Documented** = official 4.7 documentation. **Code** = read in the 4.7.2 engine code, may differ in other versions. **Reported** = said by others. The tools are in `scripts/godot/`.

## Where to start

| Symptom | Measure | Do |
|---|---|---|
| Seconds of waiting, always the same computations | a timer around each step, or `profil.py --sauter 0` | section 1 |
| The test takes 2 s, startup takes 13 s | total time against useful time | section 2 |
| Nothing on screen before the first `_ready` | `duree_scripts.gd` | sections 3 and 4 |
| Everything is built in one go, frozen screen | the longest frame during loading | section 5 |
| Hitch the first time an object or an effect appears | `PIPELINE_COMPILATIONS_*` counters | section 6 |
| Slow on the first launch only | two launches, with caches cleared, then not | section 7 |
| "Identifier not declared" on a fresh copy | is there a `.godot` folder? | section 8 |
| Duration changes from one day to the next | peak memory (`/usr/bin/time -f "%es %MKo"`) | section 9 |

**First, rule out the engine.** An empty project opens and closes in 0.20 to 0.22 s, 100 MB (measured, desktop, 3 runs). Anything beyond that is time spent in the project. For the engine's own breakdown: `--benchmark` or `--benchmark-file /chemin/absolu.json` (an absolute path; editor build only). It does not see what your scripts do. For those, `python3 profil.py --sauter 0 -- godot --headless --fixed-fps 60 --path P --quit-after 200` names the function that fills the loading time. Read the line "dans la pire image" (in the worst frame), not the frame times at the top, which do not count `_ready` (measured, desktop).

## What to do, best payoff first

### 1. Keep on disk what gets recomputed at every start
- **Do**: build it once, write it with `ResourceSaver.save(ressource, "user://cache/….res")`, read it back with `ResourceLoader.load`. The `ResourceSaver.FLAG_COMPRESS` option shrinks the file. The file name contains the hash of the data **and** of the code that builds it.
- **Gain**: a city of 1,600 tiles, 13.2 → 3.2 s without rendering (measured, laptop, median of 3); first frame 19.6 → 6.2 s (measured, desktop, with rendering). Small benchmark of 100 meshes: build 336 ms, read back 6 to 14 ms (20.9 MB), read back compressed 29 to 47 ms (4.1 MB) (measured, desktop, file already in the system's memory: from cold, it will take longer).
- **Risk**: a key that covers too little shows an old world. A file cut off halfway must be rebuilt, not read: write under another name, then rename. That name must end in `.res` (`….tmp.res`): with `….res.tmp`, `ResourceSaver.save` refuses and returns 15 (measured). The first start takes longer.
- **Same result?** Compare each mesh read back with the mesh that was built: `var_to_bytes(a.surface_get_arrays(0)) == var_to_bytes(b.surface_get_arrays(0))`. Then change one piece of data: the cache must be rebuilt.
- Many meshes in a single file: an array attached with `set_meta` to an empty `Resource` is enough (measured: 1,024 meshes, 71 MB, identical when read back).
- Also works for dressed characters, collisions, item images. A cache that lives only in memory is paid for again at every launch.

### 2. Load only what the test looks at
- **Do**: an option of your own, read with `OS.get_cmdline_user_args()` (after `--`), with three levels: empty scene; one piece of the world; the world without its meshes (walls, floors and rules kept). The full world is for the final check.
- **Gain**: whole city 13.2 s and 1.53 GB; without meshes 1.6 s and 0.41 GB; one piece of street 0.76 s and 0.21 GB (measured, laptop, median of 3).
- **Risk**: right in the piece, wrong in the world. A mesh defect becomes invisible.
- **Same result?** The test's check lines are identical with and without the option; a bug put back on purpose is caught in both cases.
- Several tests in one startup: see [godot-essais.md](godot-essais.md).

### 3. Compile the scripts behind a lightweight screen
- **Measure**: `godot --headless --path P -s /chemin/duree_scripts.gd -- res://main.gd` (`/chemin/` = path to the file). Run it again with a suspect in first place: the one that takes all the time is pulling in all the others.
- **Do**: a first scene that names no class from the game (no type, no `preload`), then `ResourceLoader.load_threaded_request("res://main.tscn")`, `load_threaded_get_status` every frame, and `load_threaded_get` only at the end.
- **Gain**: the total does not go down, but the screen no longer freezes. Scripts of a real game: 2.0 s of compilation, 136 frames displayed in the meantime, the longest 17 ms (measured, laptop). Benchmark of 150 scripts: 1,281 frames over 8.8 s, the longest 8 ms (measured, desktop).
- **Risk**: calling `load_threaded_get` too early blocks just like `load` (documented). A single game class name in the splash screen cancels the whole benefit.
- **Same result?** The game reaches the same state; the longest frame stays under your limit.

### 4. A pack of tokenized scripts, for long test series or the shipped version
- **Do**: `script_export_mode=2` in the preset in `export_presets.cfg` (0 text, 1 tokens, 2 compressed tokens; 2 is also the value used if the line is missing, checked), then `godot --headless --path P --export-pack "NOM DU PRÉRÉGLAGE" /chemin/jeu.pck` (`NOM DU PRÉRÉGLAGE` = the preset name) and `godot --main-pack /chemin/jeu.pck`. No installed export template was needed for a `.pck` (measured). Raw files (`.json`, `.bin`…) are missing unless they are listed in `include_filter`.
- **Gain**: scripts of a real game 2.0 → 1.25 s (measured, laptop, 3 runs each, spread under 0.1 s). Benchmark of 150 scripts: 12.1 → 7.0 s, but with a large spread between runs, on a shared machine (measured, desktop).
- **Risk**: the pack is stale as soon as a script changes. No use while you are coding.
- **Same result?** Run the test series again on the pack, not only on the folder.

### 5. Hand over control as soon as the surroundings are ready
- **Do**: build what is around the player, let them play, place the rest with a budget per frame. Arrays and meshes in a background task, nodes added on the main thread (`call_deferred`). Also split up the placing of one large element: a budget checked only between two elements overruns.
- **Gain**: a 60 m piece shows up in 2.6 s, the whole city in 19.6 s (measured, desktop, with rendering). Finishing the loading during play: not tried on our side.
- **Risk**: missing collisions if the player moves too fast. Close off the area until it is ready.
- **Same result?** Once everything is loaded, same number of nodes and collisions as when loading in one go.

### 6. Hitches in the first frames: pipelines
We measured nothing with rendering on this point: check it with the counters. `mesure_images.gd` records them.
- **Read the counters** (documented): `MESH` goes up during loading, that is normal. `SURFACE` goes up when an object enters the scene. `DRAW` should never go up. `CANVAS`: 2D is not prepared in advance. `SPECIALIZATION` happens in the background.
- **Same anti-aliasing everywhere**: the preparation reads the project setting `rendering/anti_aliasing/quality/msaa_3d`, not `Viewport.msaa_3d` (code). Only one level is tracked at a time; viewports with different levels hitch (documented). Give the same value to the project, the viewport and any small secondary viewports.
- **Set the quality before loading the world.** SSAO, SSIL, SSR, SDFGI, TAA, FSR2 and shadow precision change the pipelines (documented). Turning them on afterwards forces more pipelines to be prepared.
- **One hidden copy of each effect** (gunshot, smoke, debris) in the scene during loading (documented). A material set through `material_override` is not prepared at the `MESH` stage (documented).
- **No shader text rewritten during play** (`shader.code = …replace(…)`): each different text is another shader. Prefer `uniform` and `#include`.
- **Same result?** Same images before and after, `DRAW` at 0 during one minute of play.

### 7. First launch: protect and prepare the caches
- The shader cache lives in `user://`. Changing `application/config/name` changes that folder: cold cache **and** save files that can no longer be found. To pin it: `application/config/use_custom_user_dir` and `custom_user_dir_name`.
- Do not clear the caches "to clean up". To act as a new player, use a fresh folder (`XDG_DATA_HOME` on Linux); the driver's cache remains separate.
- Version to distribute: the **Shader Baker** option in the export preset. It does not work with a `--headless` export, does not replace pipeline preparation, and does not see shaders written during play (documented). Gain: more than a minute → about 2 s on Direct3D 12, much less clear-cut on Vulkan (reported by its author, godot PR 102552). Not tried on our side.

### 8. Import: once, then never again
- Fresh copy without `.godot`: the `class_name` names are unknown, scripts that use them fail, **and the exit code is 0** (measured). Run `godot --headless --path P --import` once, then copy the `.godot` folder along with the project.
- `--import` returns 0 and shows no error even if some of the project's scripts are broken (measured). To check all scripts in a single startup: the recipe in [godot-essais.md](godot-essais.md), section 2.
- An empty `.gdignore` file keeps a folder of raw data out of the import (documented). Read from it with `FileAccess`, not with `load()`. A `.tscn` in there can still be read by `load()` from the project folder (measured), but the documentation says otherwise: do not rely on it.
- Gain from an avoided import: not measured on our side.

### 9. Memory at startup
- **Do**: empty the working arrays as soon as the mesh exists; do not launch three whole worlds together.
- **Gain**: peak 1.53 GB → 0.21 GB with section 2 (measured, laptop). The same startup went from 11.5 to 14.3 s while other work was running (measured, laptop); the link with memory has not been isolated.

## Ideas that sound good but are not
- **Computing on all cores at every start**: 12.5 → 6.5 s, but 2 to 2.5 GB, and an engine crash (signal 11) after a node was accessed from a task (measured, laptop). Section 1 makes this computation unnecessary. If you keep tasks to build the cache: no nodes, and no shared array that changes size; 20 starts without a crash before you trust it.
- **Converting the JSON files to binary**: 33 → 15 ms for a 1.4 MB file, which grows to 2.3 MB (measured, laptop).
- **Turning off GDScript warnings**: no difference over 3 runs (measured, laptop).
- **Recompiling the engine, hunting down `preload` and autoloads**: at best a share of 0.2 s. Only if `duree_scripts.gd` points to one.
- **Rendering on a separate thread** (`rendering/driver/threads/thread_model`): known defects (documented).

## Sources
4.7 documentation (docs.godotengine.org/en/4.7, CC BY 3.0): pipeline_compilations, background_loading, thread_safe_apis, exporting_projects, project_organization, command_line_tutorial. 4.7.2 code (github.com/godotengine/godot, MIT): render_forward_clustered.cpp. Names and default values checked against `--doctool` and `--help` from 4.7.2.
