# One night spent shortening the tests of a large Godot game

*[Français](EXPERIENCE.md)*

Night of 23 to 24 December 2026. This account says what we tried, what worked, what gave nothing, and the mistakes made along the way.

**How to read the numbers.** Unless stated, they were **measured** by us. Each figure comes from whoever did the work, measured on their own part, before everything was merged. The final review checked the answers and the pictures, not the speeds. **This page will be updated at the end of the game's development, with the real gain.** "Laptop": 6 cores, mid-range mobile graphics card. "Desktop": 4 cores, fast desktop graphics card. Godot 4.7.2, on Linux.

## Where we started
The game is made of cubes and loads a whole city every time it starts. Several Claude agents work on it at once, on two machines. Every edit needed a test, and every test reopened the city.

Before fixing anything, we measured where the time of 55 agents went, from their transcripts:
- about **three quarters waiting** for a test, the queue or a computation;
- about 18% thinking and writing.

The sorting relies on keywords, so these shares are approximate. They still changed the plan: the problem was not how fast the agents were, it was the waiting.

## What worked

| What we did | Measurement | Before | After | Machine, runs |
|---|---|---|---|---|
| Keep on disk the geometry recomputed at every start | opening the city, headless | 13.2 s | 3.2 s | laptop, 3 |
| Same, with rendering | until the first frame | 19.6 s | 6.2 s | desktop, 3 |
| Skip what only the eye needs, and load only a piece of the city | opening the city, headless | 14.3 s | 0.96 s | laptop, 3 |
| The same change | memory used | 1,530 MB | 227 MB | laptop |
| Try a movement in an empty arena: a floor and four walls | the shortest player test | 16.4 s | 3.3 s | laptop, 3 |
| Load one building instead of the city | climbing it on foot, same figures on both sides | 19.2 s | 5.8 s | laptop, 3 |
| One opening for several tests, with the lighter start | three city tests | 62.7 s | 11.1 s | desktop, 3 |
| The lighter start, in the game | 13 everyday tests, sum of their durations, three at a time on both sides | 298 s | 173 s | laptop, 1 |
| Remember known answers, reduce the candidates | one walking step | 116 µs | 60 µs | laptop, average over all places |
| Rewrite in C only the tool that explores paths, never loaded by the game | exploring a large building of 146,441 cells | 73 to 79 s | 5.1 to 5.5 s | laptop, several |
| Keep one game open and run a throwaway copy of it for each test (the only part not reviewed yet) | 10 tests in the empty arena | 35.5 s | 12.5 s | laptop, 3 |

Time spent in the queue is not counted. An earlier version of this table claimed 301 s, then 75 s for the everyday tests. That was misleading: it mixed the speed-up with running three tests at a time. The row is corrected.

**A gain was kept only if the answer stayed the same.** For walking, 2,442,440 answers were compared before and after, identical bit for bit. The review replayed all of it: same result. The author had put back six faults on purpose; the review put back seven more, across the city tests. All were caught.

## What gave nothing, or almost

| Attempt | Before | After | Verdict |
|---|---|---|---|
| A door test bench, moved from the village to the empty arena (laptop, 3) | 13.9 s | 14.0 s | no gain: opening was not the costly part |
| One of the movement tests, without what only the eye needs (laptop, 1 before, 3 after) | 30.1 s | 31.5 s | no gain |
| The game kept open, for a single test (laptop, 3) | 3.2 s | 3.7 s | **slower**: it pays for the opening |
| The game kept open, for a single city test (desktop, 3) | 25 to 50 s | 22 to 36 s | nothing proven, runs too far apart |
| The path test, with the faster walking (laptop, 2) | 29.7 s | 24.9 s | small gain: the rest of the cost is elsewhere |

- Five game tests that were already short (4 to 6 s) gained nothing on their own.
- Turning off GDScript warnings does not change compile time.
- Movement training already ran in an empty scene. The empty arena does not speed it up.

**The target was not met.** We aimed for 1 to 2 s to open the empty arena with the real player. We are at 3.3 s. The engine is ready in 0.15 s, but about 2.3 s go into compiling the game's scripts. Until we find better, we group the cases: one more player in the same opening costs about 0.05 s.

## The mistakes that taught us the most

### The test that judged itself
The player test counted steps taken inside a wall: always zero. We disabled the function that pushes the player out of walls, on purpose. The test still answered zero. It was measuring walls with the very function it was meant to check.

We gave it an independent measurement. With the same fault put back, it now counts about fifty steps inside walls and fails: the review checked this. **Without the deliberate fault, we would have seen nothing.** The flaw was there before that night.

The review found another gap the same way: no test noticed a closed door that lets the player through. A check has been written.

### "0 failures", with 24 script errors
Another test ended with "0 failures" while the console showed 24 script errors on every run. Its result said nothing about them. Now a test passes only if the exit code is 0, its closing line is there, and no error is printed.

### The proof that did not prove everything
The first comparison between a piece of the city and the whole city missed an object raised by 5 cm and a door moved by 30 cm. We found out by planting those faults on purpose. The proof was fixed, then replayed. It then found a real defect: some boundary walls were missing at the edge of a piece.

### The fast test that hid real bugs
The review found a misleading fast option. The test of the building courtyards said "all good" 7 times out of 8, in front of places where you really do get stuck. Without rendering, the pieces of city arrive in another order, and the faulty corner was not always loaded when the test walked through. The option now forces a fixed order. Replayed four times, the test sees every known bug again, plus one the old method did not always show. **A faster test is also judged on what it still sees.**

### The alarm that came from the measuring tool
A full proof ended with "FAILED". The code was fine: the tool had rebuilt the reference without one option. Once the tool was fixed, the area was identical twice in a row. A failure needs checking just like a pass.

### The test cut off before it started
Seen the day before, and fixed since. The time limit was placed around the queue. Waiting used up the test's time, so the test was cut off before it had started, with exit code 0. The limit belongs inside the queue, around the test alone.

### The queue that kept some waiting forever
We had given priority to that night's tests. The others could then wait forever. Now, at equal rank, first come is first served, and after a few minutes an ordinary test has the same rank as a priority one. Another flaw, seen the same night: the queue mistook some tests without rendering for tests with rendering, and ran them one at a time for nothing.

### Reviews that overlapped
We had planned a check for each part, in parallel, then a general review. The same things would have been reviewed several times. We stopped that along the way: each author proves their work once, then there is a single overall review, split into parts that do not overlap.

## Two engine failures

### A rare crash with several threads
To open faster, we computed the geometry on all cores. Godot 4.7.2 crashed at least once. From our tests, a script line **without a type**, run for the first time by several threads at once, is enough. A small program made for this crashes two times out of two. It never crashes in 48,000 tries if a first pass is done on a single thread.

- The game's code was already exposed to it. It is fixed: a first dry pass on a single thread.
- Computing on all cores was not kept: up to 2.5 GB of memory, and the geometry kept on disk makes it pointless.

### A shutdown that hangs
With rendering, under Wayland, on the desktop's virtual screen, Godot does not always close after the test ends.

| Case | Hung shutdowns |
|---|---|
| Geometry kept on disk, Wayland | 6 out of 12 |
| Without that geometry, Wayland | 0 out of 9 |
| Geometry kept on disk, X11 | 0 out of 8 |
| Empty project, Wayland | 2 out of 20 |

An empty project hangs too, so our files are not the only cause. But they make the failure more frequent, and **we do not know why**. The gain is real, yet the geometry kept on disk stays off as soon as there is rendering. It is only used for headless tests.

## On the side: modelling from rough shapes to details
Six objects from the game, drawn at random between two methods. A single person scored the images out of 10, without knowing which came from where.

| Per object, on average | From rough to detailed | In one go |
|---|---|---|
| Score | 8.0 (10, 10 and 4) | 5.3 (7, 5 and 4) |
| Tokens written | 20,700 | 15,400 |
| Corrections after seeing the image | 3.7 | 1.7 |

Better scores, for about a third more tokens. Three objects on each side, all different, and a single person to judge: it is a good sign, not a proof.

## What we would do differently
1. **Measure the waiting first of all.** That measurement guided the rest of the night.
2. **Plant a fault in every test before speeding it up.** A blind test that runs faster is still blind.
3. **Measure "before" three times too.** For the game tests, most "before" figures have a single run: we do not know their spread, so the gain is less certain.
4. **Reserve the machine during a measurement.** Many of our numbers were taken with other tests running alongside. The spread between runs shows it.
5. **Plan a single review, at the end, with separate parts.**
6. **Look first for what the test does not need.** Not loading paid off more than computing faster, with less risk.
7. **Count in steps, never in seconds.** One of our tests stops on the clock: it does not check the same number of things twice, so it cannot be compared.

## What we do not know
- Whether the game is smoother on screen: not measured.
- Whether these gains hold on Windows, on macOS, or with Godot 4.8.
- Why the shutdown hangs.
- How much waiting the agents have left now. The same measurement will have to be redone.

The method drawn from that night is in the `dev-rapide` skill: see [README.md](README.md).
