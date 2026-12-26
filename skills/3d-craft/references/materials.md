# Materials

## PBR materials
Physically based: color, roughness, metalness and bumps that react properly to any light.
- **Blender:** `pbr(name, a, b, rough, metal, ...)`. `a` and `b` are the two tones that mix. Starting points:

| Material | Call |
|---|---|
| Old painted wood | `pbr("paint", (.42,.022,.014), (.27,.014,.01), .6, chips=.8, wood=.6, streak=.4, coat=.1, bump=.4)` |
| Bare wood | `pbr("oak", (.20,.095,.042), (.10,.045,.02), .75, wood=1, bump=.45)` |
| Stone | `pbr("stone", (.33,.32,.29), (.2,.195,.18), .9, pit=1, cracks=.6, moss=.7, bump=.6)` |
| Plaster wall | `pbr("plaster", (.74,.70,.61), (.60,.56,.48), .95, streak=.75, cracks=1, chips=.35, bump=.42)` |
| Bronze with green | `pbr("bronze", (.75,.42,.16), (.45,.24,.09), .4, metal=1, chips=.5, under=(.05,.16,.12), bump=.3)` |
| Jade, wax | `pbr("jade", (.10,.42,.26), (.20,.50,.34), .25, sss=.8, coat=.5, bump=.05, pit=.2)` |
| Paper, silk | `pbr("paper", (.86,.74,.5), (.78,.62,.38), .9, trans=.4, fibre=.7, bump=.2)` |
| Lit lantern | add `glow=2, glow_col=(1,.36,.08), fibre=1` |

- **Gold:** `pbr(name, (1, .68, .24), (.85, .50, .14), .28, metal=1)`. Metal shows only what it reflects: under one orange flame it turns to copper, so give it a pale light as well.
- **Wood grain** runs along Z. For level boards use `local=True`, build the board upright and turn the object.
- **Browser:** `MeshStandardMaterial`, changed through `onBeforeCompile` so three.js still does the light. One shader with settings serves every surface; many separate shaders make loading slow.
- **Cost:** moderate. **Mistake:** one roughness value for the whole surface, and colors too bright. Real paint and stone sit between 0.05 and 0.6; metal is 0 or 1, not in between.

## Procedural textures
Patterns from math: no image files, no seams, sharp at any distance.
- **Blender:** `pattern=blocks(width, height, "wall" or "floor")` for bricks, stones, planks and tiles, `pattern=cobbles` for paving. `tex()` is noise; `vm(nt, "MULTIPLY", P, (17, 17, .8))` stretches it into wood grain.
- **Browser:** read a small tiling 3D noise texture. Fade fine detail out by distance, or it shimmers.
- **Cost:** each noise read counts; stop fine layers past about 20 m. **Mistake:** the pattern's size. Measure real bricks (21 x 6.5 cm) and boards (10 to 20 cm).

```glsl
vec2 bricks(vec2 p, vec2 size, float gap){               // x: 1 on the brick, 0 in the joint. y: random number per brick
  float row = floor(p.y / size.y); p.x += mod(row, 2.) * .5 * size.x;
  vec2 cell = floor(p / size), f = fract(p / size) * size, d = min(f, size - f);
  return vec2(sst(min(d.x, d.y), gap * .3, gap), hash1(cell));
}
float woodGrain(vec3 p){ float g = n1(p * vec3(17., .8, 17.) + n1(p * 1.7) * .8); return 1. - sst(abs(g - .5), 0., .06); }
```

## Weathering
Time made visible: rain streaks, chipped paint, moss, cracks, dirt in corners. This is the strongest cure for the plastic look.
- **Blender:** options of `pbr`: `streak` runs down, `moss` grows low, `chips` shows `under`, `cracks` are hairlines, `dirt` gathers in corners, `pit` is fine tooth.
- **Browser:** same logic; take the corners from baked ambient occlusion.
- **Cost:** 1 or 2 noise reads each. **Mistake:** wear spread evenly. Ask what touches it: hands polish edges, feet wear steps, water runs below sills, sun fades the top.

```glsl
vec3 weather(vec3 col, vec3 p, float occlusion, vec3 under, inout float rough){
  float chip = sst(n1(p * 5.5) * .6 + n1(p * 17.) * .25 + n1(p * 1.3) * .35, .66, .70);
  col = mix(col, under, chip * .9); rough += chip * .35;                                          // paint worn through
  col = mix(col, vec3(.12, .115, .1), sst(n1(p * vec3(4.2, .35, 4.2)), .55, .75) * .5);            // rain streaks, y is up
  float moss = sst(n1(p * 1.9 + 9.), .45, .62) * (1. - sst(p.y, .1, 2.6));
  col = mix(col, vec3(.045, .085, .02), moss * .7); rough += moss * .25;
  return col * mix(.25, 1., sst(occlusion + (n1(p * .7) - .5) * .5, .25, .92));                    // dirt where the air can't reach
}
```

## Interior mapping
A room with depth behind every window, painted on one flat pane.
- **Blender:** `rooms(name, w, h, d, lit, warm, power)`, on a pane that faces its object's -Y, with its lower left corner at the object's origin. `lit` is the share of rooms with the light on.
- **Browser:** the function below. Give it the point on the pane and the view direction, both in the wall's own axes.
- **Cost:** almost none, no extra triangles. **Mistake:** every room the same. Vary wall color, light, and some closed curtains; and set the pane back behind a real frame.

```glsl
vec3 room(vec2 at, vec3 ray, vec3 size, float seed){     // at: metres on the pane. ray: x right, y up, z into the room
  vec2 cell = floor(at / size.xy), p = at - cell * size.xy;
  vec3 r = vec3(ray.xy + 1e-5, max(ray.z, 1e-3));
  vec2 t2 = (step(0., r.xy) * size.xy - p) / r.xy;
  float tz = size.z / r.z, t = min(min(t2.x, t2.y), tz), id = hash1(cell + seed);
  vec3 h = vec3(p, 0.) + r * t;
  vec3 wall = mix(vec3(.62, .50, .36), vec3(.45, .52, .50), id);
  vec3 c = t == tz ? wall * mix(1., .35, step(h.y, size.y * .55) * step(.35, fract(h.x * 5. + id)) * step(.12, fract(h.y * 2.))) : wall * (t == t2.x ? .6 : r.y < 0. ? .45 : .8);
  vec3 e = min(h, size - h); vec2 corner = vec2(min(e.x + e.y, e.y + e.z), e.x + e.z);
  c *= mix(.45, 1., sst(min(corner.x, corner.y), 0., .5));
  vec3 lamp = h - size * vec3(.5, .8, .55);
  return c * mix(vec3(.03, .045, .08), vec3(1., .62, .30) * 1.6, step(.4, hash1(cell + seed + 7.))) / (.35 + dot(lamp, lamp));
}
```

## Subsurface scattering
Light goes in and glows back out: skin, wax, jade, petals, leaves, milk.
- **Blender:** `sss=` for thick things (jade .8, skin .3), `trans=` for thin ones (leaf .45, paper .4). Put the light behind the object, or nothing shows.
- **Browser:** a cheap wrap plus a glow when looking toward the light. `thin` is 1 for leaves and paper, lower for solid things.
- **Cost:** tiny in the browser; more samples in Blender. **Mistake:** too much, so everything looks like soap. Skin and wax need redder shadows, not brighter ones.

```glsl
vec3 throughLight(vec3 albedo, vec3 n, vec3 toLight, vec3 toEye, vec3 light, float thin){
  float wrap = max(dot(n, toLight) * .5 + .5, 0.) * .35;
  float back = pow(max(dot(-toEye, toLight), 0.), 4.) * .5 + max(dot(-n, toLight), 0.) * thin;
  return albedo * light * vec3(1.15, .95, .75) * (wrap + back);
}
```
