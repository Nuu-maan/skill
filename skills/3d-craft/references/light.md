# Light

Decide the main direction first. Side or back light shows shape; light from the camera flattens everything.

`mood(c, when)` sets sky, light and exposure in one call: midday, golden, overcast, blue hour, night. The table is for doing it by hand.

| Time | Main light | Sky |
|---|---|---|
| Midday | `sun(c, 40, 55, 5, (1,.95,.88))` | bright blue, soft white near the horizon |
| Golden hour | `sun(c, 25, 12, 6, (1,.56,.28))` | the default `sky(toward=direction(25, 12))` |
| Overcast | `sun(c, 0, 60, 1.5, (.9,.95,1), soft=70)` | even grey |
| Blue hour | `moon(c, -128, 30, 2.2)` | see `scripts/example.py` |

## Contents

- Global illumination
- Ambient occlusion
- Soft shadows
- God rays
- Volumetric light
- Moonlight
- Blackbody color
- Inverse square falloff
- Flicker noise
- Emissive + bloom

## Global illumination
Light bounces: a red wall tints the floor, shade is never black.
- **Blender:** `cycles()` does it. In EEVEE turn on `use_raytracing`.
- **Browser:** bake it in Blender to vertex colors or light maps, then add only the direct sun live. Baking to vertex colors keeps downloads small.
- **Cost:** free once baked. **Mistake:** faces that point the wrong way bake black; check normals first. Turn off "persistent data" while baking.

## Ambient occlusion
Corners and contact points get darker, so things sit on the ground instead of floating.
- **Blender:** Cycles includes it. `pbr(dirt=.7)` also uses it to collect dirt.
- **Browser:** bake it with the light. For moving things, a soft dark disc under them, or `GTAOPass` at half size.
- **Cost:** none baked, 1 to 3 ms live. **Mistake:** dark halos round everything, from too large a distance or too much strength.

## Soft shadows
Sharp where things touch, softer further away.
- **Blender:** the light's size does it: the `soft` value of `sun()` in degrees, `size` of a lamp in metres.
- **Browser:** a shadow map that covers only what the camera sees, with several samples turned by a different angle per pixel.
- **Cost:** 1 to 2 ms. **Mistake:** one map for the whole world, which gives blocky edges. Use still shadows for still things and update only when the sun moves.

```glsl
float softShadow(sampler2D map, vec3 at, float spread, float turn){   // at: shadow-map uv and depth
  float lit = 0.;
  for (int i = 0; i < 12; i++) {
    float r = sqrt((float(i) + .5) / 12.) * spread, a = float(i) * 2.39996 + turn * 6.2832;
    lit += step(at.z - .0015, texture(map, at.xy + vec2(cos(a), sin(a)) * r).r);
  }
  return lit / 12.;
}
```

## God rays
Visible beams where light breaks through leaves, columns or clouds.
- **Blender:** `shaft(c, at, to, watts)` inside `mist()`. For the sun itself, `finish(toward=direction(az, el))` draws beams from the open sky, cut by whatever stands in front.
- **Browser:** smear the bright sky away from the sun's place on screen, in two passes at quarter size.
- **Cost:** under 1 ms at quarter size. **Mistake:** beams with nothing to break them. They need gaps: branches, windows, pillars.

```glsl
vec3 sunSmear(sampler2D scene, sampler2D depth, vec2 uv, vec2 sun, float reach){
  vec2 s = (sun - uv) * reach / 10.; vec3 c = vec3(0.);
  for (int i = 0; i < 10; i++) { vec2 p = uv + s * float(i); c += min(max(texture(scene, p).rgb - .75, 0.), 6.) * step(1., texture(depth, p).r); }
  return c / 10.;
}
```

## Volumetric light
The glow of the air itself round a lamp, a headlight or a window.
- **Blender:** any lamp inside `mist()`. Aim for a mist `amount` of .01 to .05; more turns to milk.
- **Browser:** exact glow of a lamp along the view ray, with no marching. Add it after the scene, stopped at the scene's depth.
- **Cost:** tiny per lamp. **Mistake:** glow drawn over things that stand in front. Always pass in the depth.

```glsl
float lampGlow(vec3 eye, vec3 dir, float depth, vec3 lamp){   // light gathered from 1/d2 along the ray
  vec3 q = eye - lamp; float b = dot(dir, q), s = 1. / sqrt(max(dot(q, q) - b * b, 1e-4));
  return s * (atan((depth + b) * s) - atan(b * s));
}
```

## Moonlight
Weak, slightly blue, with crisp shadows.
- **Blender:** `moon(c, az, el, energy)` with `sky(..., stars=16)`. Put it to the side of or behind the camera when shapes must read, in front for silhouettes. Then set exposure by eye.
- **Browser:** the same light with everything baked again for night, warm lamps kept live.
- **Cost:** none. **Mistake:** a black picture. Film nights are dark blue with visible shapes, and one small warm light makes the blue work.

## Blackbody color
The true color of heat: embers red, candles orange, bulbs yellow, daylight white, lightning blue.
- **Blender:** `fire(name, c, at, kelvin)`: ember 1200, candle 1900, bulb 2700, daylight 6500.
- **Browser:** the function below. Heat falls from the flame's base to its tip, so the color changes along it.
- **Cost:** none. **Mistake:** pure orange for every flame. The hottest part is nearly white-yellow, only the edges are red.

```glsl
vec3 blackbody(float kelvin){
  float t = kelvin / 100.;
  vec3 c = vec3(t <= 66. ? 255. : 329.7 * pow(t - 60., -.1332), t <= 66. ? 99.47 * log(t) - 161.12 : 288.12 * pow(t - 60., -.0755), t >= 66. ? 255. : t <= 19. ? 0. : 138.52 * log(t - 10.) - 305.04);
  return pow(clamp(c / 255., 0., 1.), vec3(2.2));
}
```

## Inverse square falloff
Twice as far, four times darker. It gives small pools of light with darkness between them.
- **Blender:** standard for every lamp. Use real sizes in metres, or it looks wrong.
- **Browser:** three.js lights with `decay = 2`. The function below stays calm close to the lamp and ends exactly at `reach`, so far lamps can be skipped.
- **Cost:** none. **Mistake:** a few huge lamps. Many small ones look richer.

```glsl
float falloff(float d, float reach){ float k = clamp(1. - pow(d / reach, 4.), 0., 1.); return k * k / (d * d + .05); }
```

## Flicker noise
Fire is never steady, and no two flames match.
- **Blender:** `fire(..., flicker=.25, seed=i)`, a different seed for each flame.
- **Browser:** multiply the lamp's strength, and move its position 1 to 2 cm so shadows dance.
- **Cost:** none. **Mistake:** random jumps every frame, which looks like a broken bulb, or lanterns behind paper that flicker as hard as a naked flame. Paper: .06 to .10. Candle: .25. Torch: .4.

```glsl
float flicker(float seed, float amount){
  float t = uTime + seed * 17.3;
  return 1. + amount * ((n1(vec3(t * 1.1, seed, 0.)) - .5) * 1.6 + (n1(vec3(t * 4.3, seed, 5.)) - .5) * .9 - step(.72, n1(vec3(t * .6, seed, 9.))) * .35);
}
```

## Emissive + bloom
Things that shine, and the soft glow a camera sees round them.
- **Blender:** `pbr(..., glow=2, glow_col=...)` with `finish(bloom=.13)`. Put a real `fire()` lamp inside, because a glowing surface alone lights its surroundings weakly.
- **Browser:** `UnrealBloomPass` with a threshold above 1 and light kept in half-float textures, so only really bright things glow.
- **Cost:** 1 to 2 ms. **Mistake:** bloom on everything, like a dirty lens. If white walls glow, raise the threshold.
