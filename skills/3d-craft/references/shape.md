# Shape and world

Blender names are functions in `scripts/craft.py`.

## Noise displacement
Smooth shapes become rock, bark, ink edges, hammered metal.
- **Blender:** `displace(obj, strength, freq, octaves, squash)`. Strength is in metres. On a terrain, `squash=2.6` gives level ledges like stacked slabs; 1 to 1.5 suits most cliffs. Then `fracture(obj, sizes)` splits the face into angular blocks, which stops rock from looking like clay.
- **Browser:** move the vertices once when building the mesh. For live motion, in the vertex shader; recompute the normal from neighbours, or the light won't match the shape.
- **Cost:** free once baked. **Mistake:** too few vertices, which gives lumps, or one noise size only, which looks like clay. Mix large and small.

```glsl
vec3 displaced(vec3 p, vec3 n, float amount){
  float h = (n1(p) - .5) + (n1(p * 2.7 + 4.) - .5) * .45 + (n1(p * 7.1 + 9.) - .5) * .18;
  return p + n * h * amount;
}
```

## Ridged fractal terrain
Sharp crests and soft valleys, like real mountains. Plain noise only gives hills.
- **Blender:** `terrain(name, c, material, size, n, height, ridge, seed, layers, shape)`. `ridge` is the distance between ridges in metres. `shape(x, y, h)` returns the final height: use it to carve lakes, paths, flat plots and cliffs. For a tall steep face use `Build().sheet(...)` standing upright instead: a height map stretches there.
- **Browser:** the function below for height, on a grid that is finer near the camera.
- **Cost:** 340 x 340 points build in about 2 s. **Mistake:** the same roughness everywhere. Fade the height to flat where people walk and where the water lies.

```glsl
float ridged(vec2 p){
  float sum = 0., amp = .5, prev = 1.;
  for (int i = 0; i < 6; i++) {
    float r = 1. - abs(n1(vec3(p, float(i) * 3.)) * 2. - 1.);
    r *= r; sum += r * amp * prev; prev = r; p = p * 2.03 + 11.3; amp *= .5;
  }
  return sum;
}
```

## Strata noise
Rock in layers: colored bands, ledges and overhangs.
- **Blender:** `strata(name, colors, band, top)` colors bands by height and puts `top` (grass, snow, sand) on flat faces. `terrain(..., layers=9)` shapes the ledges.
- **Browser:** color from height plus slow noise; `terrace()` for the shape.
- **Cost:** small. **Mistake:** perfectly level, equal bands. Bend them with slow noise and vary their thickness.

```glsl
float terrace(float h, float layers, float hard){
  float k = h * layers, f = fract(k), s = min(1., f / (1. - hard * .85));
  return (floor(k) + s * s * (3. - 2. * s) * hard + f * (1. - hard)) / layers;
}
vec3 strataColor(vec3 p, float up, vec3 a, vec3 b, vec3 top){
  float w = p.y * .9 + n1(p * .18) * 2.2, fine = n1(p * vec3(1.2, 9., 1.2));
  vec3 c = mix(a, b, sst(fract(w * .37 + fine * .25), .25, .6)) * (.5 + .9 * fine);
  return mix(c, top, sst(up + (n1(p * 1.7) - .5) * .35, .70, .86));
}
```

## Signed distance fields
Shapes described by "how far is the surface", so they melt into each other. For rocks, creatures, dragons, roots, liquid.
- **Blender:** build overlapping `ball`, `tube` and `box` parts in one `Build`, then `sdf_blend(obj, voxel, smooth, displace, freq)` melts them into one skin and roughens it.
- **Browser:** ray-march for liquid, smoke and glowing forms; for solid props turn it into a mesh first.
- **Cost:** voxel 0.06 on a 2 m rock is quick; halving it costs 8 times more. In the browser, limit steps to about 64 and march only inside a box. **Mistake:** a voxel larger than the thinnest part, which makes that part vanish. Under about 0.03 the result can be empty: build small things ten times larger and scale the object down.
- **Open sheets:** `Build().sheet()` is a surface without ends or thickness. A lid or a half pipe needs its ends closed, or you see a hole.

```glsl
float sdSphere(vec3 p, float r){ return length(p) - r; }
float sdBox(vec3 p, vec3 b, float r){ vec3 q = abs(p) - b + r; return length(max(q, 0.)) + min(max(q.x, max(q.y, q.z)), 0.) - r; }
float sdTube(vec3 p, vec3 a, vec3 b, float r){ vec3 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0., 1.)) - r; }
float melt(float a, float b, float k){ float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
```

## Boolean cuts
Cut one shape out of another: arches, windows, carved doors, bolt holes.
- **Blender:** `cut(obj, cutter)`. Make the cutter longer than the wall is thick, so no thin skin is left.
- **Browser:** do it in Blender and export. If it must be live, use `three-bvh-csg`. In a distance field, `max(a, -b)` cuts.
- **Cost:** none after it is applied. **Mistake:** razor-sharp cut edges. Round the cutter, or add a small frame around the hole; real openings have both.

## Procedural modeling
Models from rules and numbers, so one function gives a hundred variants.
- **Blender:** the `Build` class: `box` (rounded edges), `lathe` (anything turned: vases, posts, lanterns), `tube` (pipes, branches, ropes), `sheet` (any curved surface), `ball`. Collect parts, then `.obj(name, collection)`.
- **Browser:** the same ideas with `LatheGeometry`, `TubeGeometry` and merged `BufferGeometry`. Merge parts that share a material.
- **Cost:** none at run time. **Mistake:** exact right angles and sharp edges. Every edge needs 1 to 5 cm of rounding to catch light.

## Procedural architecture
Buildings from floors, bays, columns and roofs.
- **Blender:** `building(name, c, bays, floors, wall, trim, glass, ...)` is a plain example with piers, sills, frames, shutters and a cornice. For a style, first list its parts (temple: steps, base, fluted columns, beam, gable, statues), then write one function per part.
- **Browser:** build in Blender and export; repeat the parts with instancing.
- **Cost:** small if parts repeat. **Mistake:** windows painted on a flat wall. Depth sells a facade: set glass 20 cm back and let sills throw shadows.

## Procedural city
Streets, blocks and a skyline.
- **Blender:** `city(c, rows, cols, street, wall, seed)`. Heights follow slow noise, so there is a centre. It reuses a few buildings, so hundreds stay light. Pair it with `rooms()`.
- **Browser:** instanced buildings with `interior mapping`; only the nearest block needs real detail.
- **Cost:** low with instances. **Mistake:** random heights everywhere, and empty streets. Add kerbs, wet asphalt, lamps, cars, signs.

## World dressing
The small things that say someone lives here: jars, crates, laundry, tools, cables, spilled grain.
- **Blender:** `ground_points(obj, count, keep=...)` with `scatter()` for loose things; place story props by hand near doors, corners and paths.
- **Browser:** one merged mesh per area, instances for repeats.
- **Cost:** mostly number of draw calls; merge them. **Mistake:** even spacing. People leave things in clusters of 3 to 5, against walls, with bare ground between.
