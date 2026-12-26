# Plants and copies

## Fractal branching
Each branch splits into smaller ones, like real trees, rivers, cracks and lightning.
- **Blender:** `obj, tips = tree(name, c, bark, M, seed, height, levels, spread, droop, thick)`. `droop` above 0 makes willows. `tips` holds points and directions for leaves.
- **Browser:** export the mesh. For cracks and lightning, build the lines once and light them up from start to end.
- **Cost:** each level multiplies branches by about 3; 4 levels are enough, leaves hide the rest. **Mistake:** perfectly even splits, and leaves only at the very ends.

## Procedural foliage
A whole forest from a few rules: where plants may grow, how big, how close.
- **Blender:** `fir(name, c, bark, needle, height)` for conifers, `tree` + `twig` for broad leaves, `blades` for grass. Place with `ground_points(land, count, steep=.6, keep=lambda p: ...)`: no trees on cliffs, in water or on paths.
- **Browser:** the same points saved as an instance buffer.
- **Cost:** set by the number of different plants, not copies. **Mistake:** one kind and one size. Use 2 or 3 kinds, sizes from 0.55 to 1.25, and small plants under big ones.

## Alpha-cut foliage
Leaves and needles drawn on flat cards, with the outline cut out in the shader.
- **Blender:** `leaf(name, a, b)` with `twig()`, and `needles(name, a, b)` with `fir()`. The outline is computed, so no image is needed. Keep `transparent_max_bounces` at 16 or thick trees turn black.
- **Browser:** `discard` below the threshold, never blending, so no sorting is needed. With multisampling, `alphaToCoverage` smooths the edge.
- **Cost:** layers of cards over each other cost most. Fewer, fuller cards beat many small ones. **Mistake:** flat cards facing one way. Bend them, cross them, and let light through.

```glsl
float needleMask(vec2 uv){                               // 1 inside a fir branch, 0 outside
  float u = abs(uv.x - .5) * 2., v = uv.y, twig = fract(v * 7.);
  float wide = (1.03 - v) * mix(.35, 1., sst(v, 0., .22)) * (1. - twig * .42);
  float comb = step(fract((v - u * .32) * 46.), .62);
  return max(step(u, wide) * comb, step(u, .035));
}
```

## Instancing
One model in memory, drawn thousands of times: leaves, tiles, candles, stones, windows.
- **Blender:** `scatter(name, points, group, c)`, where points are `(location, rotation, size)` and `group = scatter_group(name, object, sway)`.
- **Browser:** `InstancedMesh`, one draw call for all copies. Add a per-copy attribute for tint and baked light. Lower `count` with distance.
- **Cost:** tiny per copy, but triangles still add up: 10,000 copies of 200 triangles is 2 million. **Mistake:** identical copies. Always vary turn, size and tint.

## Instanced foliage
Grass, flowers, ivy and forests as instances.
- **Blender:** instance a twig or a tuft, never single leaves or blades. In `scripts/example.py` a dense patch sits near the camera and a sparse one covers the far bank.
- **Browser:** 3 rings: full tufts to 15 m, simpler ones to 40 m, ground color beyond. Match the ground color to the grass so the edge disappears.
- **Cost:** the usual frame-rate killer. Cut density with distance first. **Mistake:** grass everywhere at one height. Leave bare soil on paths and under trees.

## Wind simulation
A gust that travels across the scene, so plants, cloth, smoke and water agree on one wind.
- **Blender:** the `sway` number in `scatter_group` (0.02 firs, 0.12 leaves, 0.15 grass). For flags and laundry use a Cloth modifier pinned along the top edge plus a Wind force field whose strength changes over time.
- **Browser:** bend in the vertex shader. More at the tip, none at the root.
- **Cost:** very small. **Mistake:** everything swaying together. The phase must depend on position, and small leaves flutter faster than branches move.

```glsl
vec3 windBend(vec3 p, vec3 root, float height01, float sway){
  float gust = sin(uTime * 1.3 + root.x * .35 + root.z * .22) * .6 + sin(uTime * 2.7 + root.x * .9 - root.z * .5) * .25 + .35;
  float flutter = sin(uTime * 5. + dot(root + p, vec3(3.1, 7.7, 5.3))) * .012;
  float k = height01 * height01;
  return p + vec3(gust, -gust * gust * .15, gust * .45) * sway * k + flutter * k;
}
```
