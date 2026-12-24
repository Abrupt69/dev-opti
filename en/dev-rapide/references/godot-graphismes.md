# Godot 4.7: slow rendering

Sheet for the Forward+ renderer. The other renderers follow other rules.
Where the numbers come from: **measured** = on our side, Godot 4.7.2, taken in December 2026 on a city made of cubes; "laptop" = mid-range mobile graphics card, "desktop" = fast desktop graphics card. **Counted** = counted in our files. **Documented** = official 4.7 documentation. **Code** = read in the 4.7.2 code, may change in other versions. The tools are in `scripts/godot/`.
**Good to know**: for several of the sections below, the gain in milliseconds has not been measured. We say so each time. Measure before you keep a change.

## Where to start

| Symptom | Measure | Do |
|---|---|---|
| It is slow and you don't know why | GPU or CPU? (section 1) | work on the slower side, and only that one |
| Lowering the resolution changes nothing | triangles and draw calls | sections 2, 3, 4, 6 |
| Lowering the resolution changes everything | GPU time at scales 1, 0.77 and 0.5 | sections 5, 8, 9, 10 |
| Facing a wall, the whole neighbourhood is drawn | draw calls with and without occlusion | section 3 |
| Outdoors, turning off the sun's shadow helps | shadow triangles (`RENDER_INFO_TYPE_SHADOW`) | sections 4 and 7 |
| Turning off one screen effect gains nothing | GPU time with all four off together | section 5 |
| Thousands of draw calls, busy CPU | batches of one or two objects | section 6 |
| Good average, stutters while walking | 99% and worst frame | section 11 |
| Stutter the first time only | `PIPELINE_COMPILATIONS_*` counters | [godot-ouverture.md](godot-ouverture.md), section 6 |
| A test waits for a pretty image it does not need | duration of the test series | section 12 |

## What to do, best payoff first

### 1. Find out what costs time before touching a setting
- **Record** with `mesure_images.gd`: frame times (median, 99%, worst), GPU time, draw preparation, triangles and draw calls, with image and shadows kept apart. Conditions: real resolution, `--disable-vsync`, no `--fixed-fps`, nothing else running on the machine. The tool has only been run without a window: on first use, check that "carte" (GPU) is not 0.
- **GPU or CPU**: only the slower of the two matters. Cross-check: the same view in a tiny window. If the time drops, it is the pixels. If it barely moves, it is geometry, shadows or the CPU (documented).
- **Geometry**: about twenty fixed views, GPU time against triangles displayed. A clear straight line points to geometry. Example: laptop ≈ 9.9 ms + 1.25 ms per million triangles (25 views, R² 0.98); desktop ≈ 2.9 ms + 0.18 ms (9 views, R² 0.85) (measured). This is a correlation: busy views also have more shadows and objects.
- **Which stage**: `--gpu-profile` prints the cost of the drawing stages every second. The stages are averages, the total is that of the last frame: do not add them up (code). It needs a real display; we have not tried it. Otherwise, hide one family of objects at a time and read the GPU time again.
- **A GPU with little to do lowers its clock** and looks slow: no frame rate cap while measuring. Draw no conclusion from a gap under 0.5 to 1 ms.

### 2. Fewer triangles in the distance
- **Do**: switch to the coarse version when the smallest detail becomes smaller than a pixel. Distance = detail size × height in pixels ÷ (2 × tan(vertical half-angle)). For 1080 lines and 74°: 8 cm at about 57 m, 16 cm at about 115 m, 32 cm at about 229 m. Multiply by the render scale. Keep a margin between switching out and switching back.
- **Gain**: about 3.7 then 4 times fewer triangles, level after level, on our city tiles (counted: 949,000, 254,000, 64,000). In time: at most what the line in section 1 gives.
- **Engine tools**: `visibility_range_begin`, `visibility_range_end` and their margins. Keep `VISIBILITY_RANGE_FADE_DISABLED`: the other two modes make the object transparent during the fade (documented).
- **Automatic levels**: created when 3D scenes are imported, not for an `ArrayMesh` built in code. You can ask for them in code: `ImporterMesh.add_surface`, `generate_lods(60, 25, [])`, `get_mesh()` (measured: 9 levels on a sphere, in the editor; not checked in an exported game). They round things off: avoid them on cubes, and prefer versions you rebuild yourself. In a MultiMesh, a single level applies to the whole batch (documented).
- **Merge neighbouring faces** of the same material into large rectangles. A per-vertex colour or shadow prevents it. Time gain not measured.
- **Same result?** Images side by side at the switching distance, then a filmed walk: the switch must not show. A scope magnifies: work out the distance again for it.

### 3. Occlusion: do not draw what is behind a wall
- **Do**: `rendering/occlusion_culling/use_occlusion_culling` (or `Viewport.use_occlusion_culling`), plus simple `OccluderInstance3D` nodes derived from the walls and set back slightly. In code: `ArrayOccluder3D.set_arrays(vertices, indices)`.
- **Gain**: one indoor view, 5.5 → 3.1 ms, 2,262 → 211 draw calls, 11.3 → 4.0 million triangles (measured, desktop).
- **Limits** (documented): an object is hidden only if its whole bounding box is, so keep batches compact. A MultiMesh is not picked up as an occluder by the automatic bake. Do not move an occluder during play. Not much use in open terrain. The work is done on the CPU: measure that too.
- **Same result?** An occluder that sticks out erases visible objects. Same path with and without, images compared, especially at corners and doors.

### 4. Fewer objects casting a shadow
- **Good to know**: occlusion removes nothing from the sun's shadows (code: the test is only done for the camera).
- **Do**, one lever at a time: a shorter `directional_shadow_max_distance`; `cast_shadow` off on small furniture and distant levels; detailed objects doubled with a coarse version in `SHADOW_CASTING_SETTING_SHADOWS_ONLY` (our own idea, not tried on building fronts).
- **Gain**: one indoor view goes from 4.02 to 2.06 million triangles without the sun's shadow, but only 0.1 ms on the fast GPU, so nothing is proven (measured, desktop). Laptop: not measured.
- **Same result?** Images with the sun high **and** low: long shadows cut off, a shadow that jumps when the level changes.

### 5. Screen effects: turn off the whole group, not just one
- **Good to know**: SSAO, SSIL, SSR or SDFGI: a single one turned on is enough to make the prepass also write normals and roughness. So does a material that reads the screen normals (code). VoxelGI adds its own prepass.
- **Do**: in the "light" quality preset, turn them all off together. Make up for it with corner shading painted into the vertices.
- **Gain**: one by one, on a view at 3.1 ms: without SSR 2.6, without SSAO 2.6, without SSIL 3.6, which mostly shows the noise (measured, desktop). All four together: not measured.
- **Same result?** No, the image changes: it is a choice to show before / after.

### 6. Fewer draw calls: group things
- **MultiMesh** per area of a few tens of metres: it is drawn or hidden as a whole (documented). Fill it in one go with `MultiMesh.buffer` rather than object by object: the array goes out in one upload (code). Setting `custom_aabb` saves a computation (code). An ordering mistake in the array makes objects invisible or stretched.
- **Batches of one or two objects**: merge them into a shared mesh of the same material at build time, or make them disappear sooner. For us this is a third of the batches (11 out of 34 per tile, counted); time gain not measured. Do not merge things that can be picked up or broken.
- **Few materials, shared**: differences go through colour, instance data or `set_instance_shader_parameter`, not through a copy of the material. Check that none is being duplicated in a loop.
- **Same result?** Count the displayed objects before and after, then compare the images.

### 7. Cheaper shadows at close to the same quality
- **Shadow mesh**: scene import creates one (`meshes/create_shadow_meshes`), code does not. `maillage_ombre.gd` builds it: same triangles, merged positions. It is only used if the material keeps the engine's shared shadow material (section 8). 3.3 times fewer vertices on our models (counted); time gain not measured, the number of triangles does not change. Slow in GDScript (90,000 vertices: 20 to 28 ms, measured): do it at build time. Check: `maillage_ombre_controle.gd`.
- **Sun splits**: compare `SHADOW_PARALLEL_4_SPLITS` and `SHADOW_PARALLEL_2_SPLITS` on your own project. An object present in all four is drawn five times in total, main image included (documented). 4.7 culls each split better, at the price of more CPU work (reported by the author, godot PR 114678, no benchmark): old advice needs measuring again. Not measured on our side.
- `directional_shadow_blend_splits` has a cost: leave it at `false`, its default value, if the seam does not show (documented).
- `light_angular_distance` above 0 on the sun: expensive (documented), and in our case light leaked through a closed corridor when the sun was low, even at 0.1. At 0, the value is identical to the one with the sun off at the centre of 5 passages (measured). Soften with `shadow_blur`.
- Lamps: a few real lights that follow the player, the others done with emissive material. `distance_fade_enabled` on each one; fade it out before moving it. A spotlight shadow costs far less than an omni light shadow (documented). Torch with shadow: +0.3 to 0.9 ms (measured, GPU not recorded). `AreaLight3D`: a single visible one makes every displayed object more expensive (documented).

### 8. Shaders: stay on the fast path
- **Avoid in the common material**: `discard`, alpha scissor, writing to `VERTEX` or `POSITION`, world coordinates, visible back faces. Just one of these loses the shared shadow material (code). Put the holes in a variant used only on the objects that need it.
- Expensive noise in the roughness is computed again by the prepass when an effect from section 5 is on (deduced from the code).
- **Measure**: replace the material with a flat colour on the same view. Gain not measured material by material.
- **Randomness**: `fract(sin(dot(…)) * 43758.5)` gave different patterns on NVIDIA and on AMD (measured, clouds broken on one of the two). Do randomness with integers, and look at every render once on each brand of GPU.

### 9. Fewer pixels
- **Scale**: `Viewport.scaling_3d_mode` and `scaling_3d_scale`. The scale applies per side: 0.5 = a quarter of the pixels. In order of increasing cost: bilinear, FSR 1, FSR 2. FSR 1 goes with MSAA or TAA; FSR 2 has its own antialiasing (documented). Tighten the detail distances too, otherwise the triangles stay. Gain not measured on its own.
- **Antialiasing**: MSAA smooths edges, not what a shader draws: there, fade out the fine patterns with `fwidth`. MSAA off: 3.1 → 2.5 ms on an indoor view, barely more than the noise (measured, desktop).
- **Transparency**: rare and small. Every layer is paid for again, sorted from back to front (documented). In the distance, use opaque glass with a painted reflection. Measure the worst case: the camera inside the smoke.
- **Same result?** A sequence in motion: that is where edges shimmer.

### 10. Light and fog
- Baked global lighting rather than SDFGI or VoxelGI when the walls do not move. Our daylight in small 3D volumes: +0.3 ms (measured, GPU not recorded). SDFGI not tried. Limit: a broken wall does not change the light.
- Simple fog first: it also hides the edge of the world. Volumetric: lowering `volume_size` and `volume_depth` (in `rendering/environment/volumetric_fog/`) makes it cheaper; shortening `volumetric_fog_length` improves quality but saves nothing (documented).
- Textures: VRAM compression for images placed on 3D objects, not for pixel art (documented). No effect if your materials are computed.

### 11. Stutters while moving: send in small doses
- **Do**: read and decode in a task, place things with a budget in microseconds (`Time.get_ticks_usec()`), checked after **each** batch, volume, ground or occluder, not after a whole tile. Keep the old level displayed until the end. Do not create GPU resources from several tasks (documented).
- **What we saw**: for a budget of 2.5 ms, placing a whole tile took 3.2 to 7.5 ms (measured, desktop). Gain from splitting it up: not measured yet.
- **Same result?** Same path at a fixed speed: worst frame and 99%, then no visible hole.

### 12. The test image, from cheapest to most expensive
0. A measurement is enough: `--headless`.
1. See a movement, look for a hole: `--resolution 640x360` and `profil_essai.gd` (no shadows, no effects, plain background). Apply it before loading the world.
2. Judge the look: real settings, a few images.
3. Judge smoothness: full settings, real resolution, nothing else running on the machine.
- Draw only the images you want: `--disable-render-loop` or `RenderingServer.render_loop_enabled = false`, then `RenderingServer.force_draw()`.
- `profil_essai.gd` was checked without a window: the settings are applied correctly. The image itself has not been checked, nor the time saved.
- **Never** draw a conclusion about beauty or smoothness at levels 0 and 1. Without shadows, a floating object is harder to spot.

## Sources
4.7 documentation (docs.godotengine.org/en/4.7, CC BY 3.0): gpu_optimization, optimizing_3d_performance, using_multimesh, occlusion_culling, visibility_ranges, mesh_lod, lights_and_shadows, resolution_scaling, volumetric_fog, thread_safe_apis. 4.7.2 code (github.com/godotengine/godot, MIT): render_forward_clustered.cpp, scene_shader_forward_clustered.h, renderer_scene_cull.cpp, mesh_storage.cpp. Names and default values checked against `--doctool` and `--help` from 4.7.2.
