# Godot 4.7: crowds and physics that cost too much

Sheet for many characters, ragdolls or debris, with Jolt.
Where the numbers come from: **measured** = on our side, on 24/12/2026, Godot 4.7.2, with no rendering. "Laptop" = 6-core mobile processor; "desktop" = 4-core desktop processor, 8 threads. **Documented** = official 4.7 documentation. **Code** = read in the 4.7.2 code. **Reported** = said by others. **Calculated** = derived from our measurements, not tried. The tools are in `scripts/godot/`. Empty scene: in a real level, with walls and rendering, everything costs more.

## Where to start

| Symptom | Measure | Do |
|---|---|---|
| Many bodies, and physics gets the blame | `banc_jolt.gd` against the real game | section 1 |
| Characters far away or hidden, busy CPU | script time per body | sections 2 and 3 |
| Few bodies, all active, already heavy | `profil.py`, self time per function | section 4 |
| A full street does not hold up | cost of an active body and of a slowed-down body | section 5 |
| Regular stutter every 0.5 s | worst step over 10 s, not the average | section 6 |
| Cost that grows faster than the crowd | the same scene at 30, 60, 120, 240 | section 7 |
| Performance does not recover after a fight | number of bodies whose `sleeping` is false | section 8 |
| Stutter when a wall breaks | the longest frame at the impact | section 10 |
| Dashboard showing zero active bodies | which physics engine is selected | "Three measuring traps", below |

## Three measuring traps
- **A `project.godot` written by hand does not use Jolt** until you write, under `[physics]`, `3d/physics_engine="Jolt Physics"` (measured: with the value `DEFAULT`, the counters are live and the timings change). A small test project must carry the same line as the game.
- **With Jolt, three counters always return 0**: `PHYSICS_3D_ACTIVE_OBJECTS`, `PHYSICS_3D_COLLISION_PAIRS`, `PHYSICS_3D_ISLAND_COUNT` (measured with 100 awake bodies; godot issue 123514, open). Count the bodies whose `sleeping` is false yourself.
- **`TIME_PROCESS` and `TIME_PHYSICS_PROCESS` give the worst frame of the last second**, not an average; `TIME_PROCESS` includes the draw call (code). Measured: true average 0.50 ms, displayed value 30.10 ms. Put two `Time.get_ticks_usec()` markers and take the median.

## What to do, best payoff first

### 1. Separate physics from your scripts
- **Do**: `godot --headless --fixed-fps 60 --path P -s /chemin/banc_jolt.gd -- corps=30 pieces=24` (`/chemin` = the path to the script, `corps` = bodies, `pieces` = parts per body). This is the floor for physics alone. The gap with the game comes from the scripts, the skin and the contacts.
- **Reference points**: 30 bodies of 24 parts, physics alone: 0.8 ms per step; 60 bodies: 1.6 ms (measured, desktop, 2 runs). Thirty real bodies from a game: 10.3 ms, of which scripts 5.75, skin 2.81, Jolt 0.98, returning positions to the nodes 0.73 (measured, laptop). So Jolt accounted for 10%.
- **Same result?** Nothing changes: this is a measurement.

### 2. Slow down the bodies nobody is looking at
- **Do**: one step in four, accumulated time, one offset per body. Keep every step near the player and for any body that is hit or fighting.
```gdscript
func _physics_process(delta: float) -> void:
	accumulated += delta
	if not nearby and (Engine.get_physics_frames() + index) % 4 != 0: return
	var dt := accumulated
	accumulated = 0.0
	advance(dt)      # everything that depends on time gets dt, not delta
```
- **Gain**: 30 idle bodies, 7.35 → 2.36 ms per step if the skin follows the same rate, 4.11 ms if it does not (measured, laptop, cost prototype). The pattern above, 32 bodies: 0.85 → 0.22 ms, 99% at 0.60 ms, same distance travelled to within 0.1 mm, pending time included (measured, desktop).
- **Risk**: visible jerkiness without smoothing. The ray against walls must cover the whole four-step path, otherwise the body goes through a door. Shots hit the position from the last step. Smoothness to the eye and behaviour against walls: not checked on our side.
- **Same result?** Same path at full and reduced rate: same end point, no wall crossed.

### 3. The skin and the body's display: only if you can see them
- **Do**: do not recompute the pose of a body that is hidden by a wall or not moving; one step in four beyond about ten metres; catch up as soon as it becomes visible again.
- **Gain**: the function alone takes 77 to 89 µs per body at each step; the skin of thirty bodies, timed separately, 2.5 to 3.1 ms, and 0.70 ms at one in four (measured, laptop). Sending all the transforms in a single array: an idea, not tried.
- **Risk**: skin lagging behind the body during a fast movement.
- **Same result?** Images of a body coming out from behind a wall: the pose is right from the very first one.

### 4. Rewrite the function that dominates, without changing its answer
- **Order**: measure with `profil.py`; keep the answers you already know; reduce the number of candidates; reused, compact arrays; native code last.
- **What GDScript habits cost**, per loop iteration, empty loop included (11 ns) (measured, desktop, median of 5):

| Habit | ns | Instead | ns |
|---|---|---|---|
| dictionary with a text key `d["main"]` | 73 | integer key / array / `PackedFloat32Array` | 52 / 38 / 25 |
| a new array of 24 every time | 174 | the same one, kept and filled with `fill` | 30 |
| new ray parameters for every ray | 1,534 | the same object reused | 1,340 |
| untyped variable | 27 | typed variable | 26 |

- So: typing helps you find mistakes, but gained almost nothing here; the documentation promises a gain, and it depends on the code. Arrays matter far more. A shared ray object keeps its mask and its exclusions: set them again on every use.
- **Gain on real code**: one walking step 116 → 60 µs in GDScript, mostly from the kept answers; the same calls in C, 39.88 → 0.81 s (measured, laptop). That factor does not carry over to code that calls the engine a lot.
- **Risk**: a kept answer becomes wrong when a door opens. Native code adds one file per operating system: keep the GDScript version as the judge and as the fallback.
- **Same result?** Record thousands of calls and their answers, replay them, require exact equality. Then put a mistake back in: it must be caught.
- The version of rays that allocates no memory (`intersect_ray_into`) is planned for 4.8: it **does not exist** in 4.7 (checked in the engine).

### 5. A cap on real bodies, silhouettes beyond it
- **Do**: set three numbers (full bodies, characters that think, silhouettes). Swap them out of sight. Reuse bodies that are already built: creating thirty took 243 to 314 ms (measured, laptop).
- **Gain**: an active body ≈ 0.34 ms per step, a slowed-down body ≈ 0.08 ms (measured, laptop). Eight active and twenty-two slowed down: about 4.5 ms (calculated). One big crowd game announced 40 real AIs and 120 detailed models for 10,000 extras (reported, public summary gdcvault 1022141).
- **Risk**: the swap is visible if the player turns around. Injuries and state must survive the swap.
- **Same result?** Injure, walk away, come back: same injury, same place.

### 6. Spread out the decisions
- **Do**: a random start for every thinking and pathfinding timer; at most N decisions per frame, nearest first. Keep the immediate reaction for a hit, a loud noise, a contact.
- **Gain**: the average does not move, the peak goes down (advised by the documentation for paths; peak not measured on our side).
- **Same result?** A fixed random seed in tests, otherwise they can no longer be compared.

### 7. Look for a neighbour or a path without redoing everything
- **Distance first, ray second**: `if d < best and can_see(g):`, not the other way round. Sixty characters looking for their nearest visible neighbour: 3,540 → 392 rays per step; 600 steps in 6.26 → 1.70 s, same targets and same positions (measured, desktop, medians of 5, shared machine). Sorting the whole list with `sort_custom` to stop at the first visible one gains far less: 7.40 → 6.00 s (another series, busier machine), because the sort has a cost of its own. A ray costs more than a microsecond, a distance comparison a few tens of nanoseconds (measured, desktop).
- **8 m grid cells only pay off from about 120 characters**: at 60, scanning everything 0.20 ms, cells 0.31 ms; at 120, a tie (0.78 and 0.77); at 240, 3.26 against 1.39; at 480, 12.2 against 3.7 (measured, desktop, identical answers, distances only). Below that, keep the simple loop.
- **A single distance field towards the player**, read by everyone, instead of one path per character; computed in small batches in a background task, without waiting for it. 52 pursuers: 0.17 to 0.30 ms per frame, 99% under 0.85 ms, a worst case of 14 ms seen once; done in one go, 23.6 ms on average and 74.8 at worst (measured, hardware not recorded).
- With no route ready, keep the last heading: do not go straight ahead. With the engine's agents, only ask for a new path if the target has really moved; a target that cannot be reached is the most expensive case (documented).
- **Same result?** Compare the answer with that of the simple version over hundreds of random draws.

### 8. Put the dead and the debris to sleep
- **Do**: `can_sleep = true` as soon as the muscles are released, then `set_physics_process(false)`. A group in contact sleeps or stays awake together: a living character leaning on a pile wakes it up. After a few seconds without sleep, freeze by force (`freeze`), with a way to wake up planned.
- **Gain**: 720 parts awake 0.8 ms, asleep 0.00 ms (measured, desktop). Thirty dead bodies in a real game still cost 0.46 to 0.77 ms after seven seconds (measured, laptop); piles keeping each other awake are the likely explanation, not verified.
- **Freezing is not enough**: with Jolt, 720 parts frozen and motionless in kinematic mode still cost 0.29 ms (measured, desktop).
- **Same result?** Shoot a sleeping dead body, open a door against it: it must react.

### 9. Fewer parts per body
- **Do**: fingers and jaw welded to their parent for a distant or dead body. The documentation also advises removing the small bones.
- **Gain**: physics alone, 24 → 17 parts: 0.57 → 0.42 ms (measured, laptop); 24 → 16: 0.79 → 0.67 ms (measured, desktop). The scripts loop over the parts too: a gain is likely, not measured.
- **Risk**: shots, dismemberment and grabbing objects rely on these parts. Not at close range.

### 10. Breakable walls and bodies with many shapes
- **Good to know**: adding or changing shapes on a body that is already in the scene is slow with Jolt; improved in 4.4, not eliminated (reported, godot PR 101189). One user mentions 8 ms for 64 shapes with the old module (reported, godot-jolt issue 660).
- **Do**: medium-sized static blocks, a few boxes each; on impact, rebuild only the block that was hit, computed in a background task, put in place in one go before it enters the scene. Convex debris, capped in number, put to sleep and then removed. Notify pathfinding. Gain not measured on our side.
- **Same result?** Go through the hole on foot and by shooting, then walk along the wall that is still standing.

### 11. Safety net and small settings
- `physics/common/max_physics_steps_per_frame`: 8 by default. At 3, a frame that takes too long slows the game down instead of setting off an avalanche of steps. Effect not measured.
- 60 steps per second: keep it for a first-person game (documented). 30 steps with `physics/common/physics_interpolation` halves the cost (calculated), but aiming, muscles and bullets have to be tuned again.
- **Voices**: a maximum number of voices, nearest first, one shared background sound for the others, reused players. The cost no longer depends on the crowd (not measured).

## Leave these alone
- **Jolt iterations** (`physics/jolt_physics_3d/simulation/velocity_steps` 10, `position_steps` 2): at 5 and 1, 0.57 → 0.50 ms (measured, laptop), softer joints. The `physics/3d/solver/*` and `physics/3d/sleep_*` settings do not apply to Jolt (code).
- **`generate_all_kinematic_contacts`**: leave it at `false`, unless you have a specific need.
- **Number of threads**: 30 bodies, 3.0 ms with 1 thread, 1.6 with 2, 1.0 with 4, 0.9 with 8 (measured, desktop, 4 cores, `threading/worker_pool/max_threads`). The default is already good, and the pool is shared by all tasks.
- **`physics/3d/run_on_separate_thread`**: experimental with Jolt (documented). All it can win back is the Jolt step, a small item here.
- **Direct servers** (`PhysicsServer3D`, `RenderingServer`): for thousands of simple objects. Keep a reference to the resources, free every RID, do not read the state back every frame (documented). For characters, the item this targets is only 0.6 to 0.8 ms (measured, laptop).
- **Muscles handed over to Jolt's motors** (`HingeJoint3D` `motor/*`, `Generic6DOFJoint3D`): not tried, the whole feel would have to be redone. Jolt ignores `bias`, `softness` and `relaxation` on hinges, and `softness`, `restitution`, `damping` and `erp` on six-axis limits (documented).

## Background tasks without crashes
- Copy the data, compute with `WorkerThreadPool.add_task`, return a result, apply it on the main thread.
- Never a scene node or a ray in a task. A shared array or dictionary that changes size needs a `Mutex` (documented).
- Low priority for whatever can wait: these tasks only take up 30% of the threads by default (`threading/worker_pool/low_priority_thread_ratio`). A high-priority task competes with Jolt for threads.
- Always finish with `wait_for_task_completion`, once `is_task_completed` is true, and on shutdown: otherwise the task stays in memory (code). Waiting right after launching blocks the frame.
- **Gain**: fewer stutters, not less work.

## Sources
4.7 documentation (docs.godotengine.org/en/4.7, CC BY 3.0): using_jolt_physics, ragdoll_system, cpu_optimization, thread_safe_apis, using_servers, navigation_optimizing_performance, static_typing. 4.7.2 code (github.com/godotengine/godot, MIT): main.cpp, jolt_project_settings.cpp, worker_thread_pool.cpp. Names and default values checked against `--doctool` from 4.7.2.
