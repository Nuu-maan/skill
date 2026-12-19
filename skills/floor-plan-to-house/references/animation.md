# Animation

How the presentation works and what to change in it.

## Contents

- One rule: everything is a function of time
- Timeline
- How things grow
- Holograms and cut walls
- Camera
- On-screen text
- Light and glow
- Reduced motion
- Adding an effect

---

## One rule: everything is a function of time

`show(t)` draws the presentation at second `t`. It keeps no running state that later frames need, so it can be paused, skipped, tested at any moment and recorded frame by frame. Keep it that way: compute from `t` and `lt` (seconds since this part began). Never add a counter that grows each frame, `Math.random()` or `Date.now()`.

One-time work for a part, such as building its text, goes in `enter(ph)`.

## Timeline

`TL` is built from your data:

| Part | Length | What happens |
|---|---|---|
| `plan` | 7.9 s | Spaces pop in one after another, a ring of light runs over the grid, areas and counts add up, dimension lines draw, walls rise (from `RAISE`, 4.9 s) while the camera tips from straight down into 3D |
| `room`, once per step | 5 s with two shots, 3.5 s with one | Floor and walls become real from the centre outwards, furniture grows, charts draw, the camera swings to the second shot |
| `house` | 5.6 s | Everything lit, all air paths, the radar chart, then the closing title |
| `view`, once per entry in `VIEWS` | 1 s | Cuts between interiors with a short zoom blur |

`POP` and `GAP` set when spaces appear. `GAP` shrinks by itself when a plan has more than 16 spaces, so they finish before the walls rise.

If you change a length, keep room for reading. A chart needs about 2 seconds after it has drawn.

## How things grow

Every vertex carries `aG`: the centre of its object, when it grows, and whether it hangs on a wall. The vertex shader does the rest, so hundreds of pieces grow at no cost to the CPU.

- A piece rises from the floor and widens from 93% to 100%, in .62 s, with a small overshoot (about 5%).
- Higher parts of a piece start up to .32 s later, so a lamp grows from its foot to its shade.
- Pieces start between .25 and 2 s into the step. Gaps shrink as the room fills, which reads as one movement instead of a queue. Wall pieces come last.

The order is the order of your `k.at` calls within a step. Place the big pieces first.

## Holograms and cut walls

Rooms that are not built yet are drawn in additive blue, with bright top edges and a fresnel edge glow. `shown()` is the front that turns them into real materials: a circle growing from the room's centre, with an edge in the step's color.

`blocks()` removes walls between the camera and the current `box`, and leaves a glowing stub. It tests the walls on the camera's side first. If a wall still blocks the view, change the shot's turn or enlarge the `box`. Don't delete the wall.

## Camera

- Moves use a strong ease-in-out; arrivals use a strong ease-out. Nothing uses linear motion except the slow drift.
- Parts are joined by a zoom blur: the camera dives in for .26 s, cuts, and settles for .7 s. The blur hides the cut.
- Distances scale with the house (`BIG`) and with narrow windows (`narrow`). On tall screens, `far()` fits the whole house between the text above and the panel below.

## On-screen text

Text is HTML over the canvas. Entrances are CSS animations, so they stay smooth while the GPU is busy. Each part has one entrance: number, name, subtitle, figures, each about .1 s after the last.

- Numbers count up with the chart next to them.
- Labels in the scene are placed by projecting a 3D point every frame. They move with `transform` only. `settle()` puts each one in the first free place (above, above left, below, below left), clear of the text, the panel and the other labels.
- Charts are drawn on a small canvas by `chart()`, with a progress value from 0 to 1.

Keep text short enough to read in its part: a name, a subtitle of two or three words, at most three figures.

## Light and glow

The presentation has its own exposure, bloom and color levels. Real materials are darkened there and capped below the glow level, so sunlit white surfaces keep their detail and only lamps, edges and holograms glow. If finished rooms look hazy or white, lower that style's exposure in `show()` or the room's lamps. Don't raise the bloom threshold first.

## Reduced motion

With `prefers-reduced-motion`, the page opens in the dollhouse. Present still works, but without camera swings, growth or blur: rooms appear finished and text fades in. `calm` is the flag. Give every new movement a still version.

## Adding an effect

1. Build its geometry once in `fxScene()` and add it to the group `g`.
2. Drive it from `show(t)` through a uniform or a transform.
3. Hide it outside its part.
4. Give it a still version for `calm`.
5. Jump to the start, middle and end with `dbg.show(t)`, and backwards too. It must look the same from either direction.
