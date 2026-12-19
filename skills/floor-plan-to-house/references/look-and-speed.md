# Look and speed

## Styles

`STYLES` holds three looks. The template expects exactly three, because furniture picks its shape with `by(scandinavian, luxury, family)`. Change a look rather than adding a fourth.

| Field | Meaning |
|---|---|
| `wall`, `cap`, `floor`, `wood`, `door`, `cab`, `counter`, `tile` | Surfaces. `cap` is the cut top of the walls in the dollhouse. |
| `metal` | `[color, metalness, roughness]` |
| `sofa`, `pillow`, `duvet`, `throw`, `rug`, `curtain`, `chair`, `pot`, `art` | Furnishings. `pillow`, `chair` and `art` are lists. |
| `bg` | Background of the dollhouse |
| `sun`, `az`, `el` | Sunlight color and strength, compass direction and height in degrees |
| `sky`, `lamp` | Daylight strength, and how much the lamps are on by day |

If a style is renamed, its recording is looked up as `show-<name-in-lowercase-with-dashes>.mp4`.

Textures (planks, wood grain, marble, tile, fabric, plaster, rugs) are drawn on canvases in `TX`. They are near-white and get their color from the style. Draw new ones the same way, and make them repeat without a seam.

## Light

Bounced light is calculated once per style, time of day and roof setting in a web worker, and stored in a 3D texture. Sunlight is a normal shadow-casting light on top.

- The grid is 20 cm. Light can't show details smaller than that, and thin walls only work because values are pushed into them from the correct side.
- Big furniture joins in through `k.solid(class, …)`. The class picks the color it bounces: 1 wall, 2 wood, 3 sofa, 4 bedding, 5 cabinets, 6 light grey, 0 none.
- Moving furniture needs no extra step. The light is calculated again when the page loads.
- Indoors the exposure adapts to the place you stand in, like an eye. In the dollhouse and the presentation it is fixed for each style.

Evening is the same calculation with a dark sky and stronger lamps. Every room needs at least one lamp, or it is black in the evening.

## Speed

The page times one full-quality frame behind the loading screen. Above 14 ms it turns on light mode: smaller shadow maps updated less often, fewer blur steps, half-size glow, and less sharpness if needed. It also turns on later if frames stay slow. Add `?lite` to the address to force it.

In light mode, Present by day plays `show-<style>.mp4` from the same folder if it exists, and draws itself live if not. Make those files with [recording.md](recording.md). Dollhouse, Walk, Tour and the evening presentation are always live.

To keep it fast:

- Shapes are merged per material into a few draw calls. Add pieces through the kit, never as separate meshes.
- Reuse the existing materials. Each new one adds a draw call and a shader.
- Round corners and lathes cost triangles. Use `n` to lower their segments on small parts.
- Larger houses cost more light calculation, not more time per frame. It runs in the background after the first view.

Light mode on a fast computer shows that it works, not how fast a slow laptop is. Say so if you could not test on one.
