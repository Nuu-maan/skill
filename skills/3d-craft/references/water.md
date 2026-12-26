# Water

Water is mostly what it reflects and what lies under it. Build the bed, the banks and the sky first.

Rain: `wet(name, puddles=.45, pattern=...)` for soaked ground with mirror puddles and drop rings, and `rain(c, lo, hi, count)` for the falling drops. Keep covered places out of the rain's box.

## Contents

- Water refraction
- Caustics
- Screen-space reflections
- Planar reflection
- Animated normals
- Ocean wave spectrum
- Flow maps + mist

## Water refraction
You see the bottom, bent and tinted, clearer near the shore.
- **Blender:** `water(name, tint, wave, bump, rough)`. Light passes straight through for shadows, so the bed is lit without noise. Give it a real bed with stones.
- **Browser:** draw the scene without water into a texture with depth, then read it with a small offset.
- **Cost:** one extra scene texture. **Mistake:** the same color at every depth, and bending things that stand in front of the water.

```glsl
vec3 underwater(sampler2D scene, vec2 uv, vec3 normal, float thickness, vec3 tint){
  vec3 seen = texture(scene, uv + normal.xz * .04 * min(thickness, 1.)).rgb;
  return seen * exp(-(1. - tint) * thickness * 1.6) + tint * .04 * (1. - exp(-thickness));
}
float fresnel(vec3 n, vec3 toEye){ return .02 + .98 * pow(1. - max(dot(n, toEye), 0.), 5.); }   // how much sky wins over bed
```

## Caustics
Moving webs of light on the bed, the banks and the underside of bridges.
- **Blender:** `pbr(..., caustic=k)` paints them fast and without noise: 1 at dusk, 4 to 7 in full sun, only below about 1 m. For physically real ones in Cycles: `light.data.cycles.is_caustics_light`, `water.cycles.is_caustics_caster`, `bed.cycles.is_caustics_receiver`, all True; they need calm water and more samples.
- **Browser:** the function below, added to the lit color of anything under or just above the water.
- **Cost:** small. **Mistake:** an even net everywhere. Fade it with depth and break it with slow noise.

```glsl
float web(vec2 p){
  vec2 w = vec2(n1(vec3(p * .8, uTime * .35)), n1(vec3(p.yx * .8 + 4., uTime * .35))) - .5;
  float a = abs(n1(vec3((p + w) * 1.1, uTime * .22)) - .5), b = abs(n1(vec3((p - w) * 1.3 + 7., uTime * .19)) - .5);
  return pow(1. - sst(min(a, b), 0., .09), 3.);
}
```

## Screen-space reflections
Reflections found by searching the picture you already have. For wet streets and rough or uneven water.
- **Blender:** Cycles reflects everything already. In EEVEE set `scene.eevee.use_raytracing = True`.
- **Browser:** march the reflected ray through the depth texture; when it leaves the screen, fall back to the sky. Fade at the screen's edges.
- **Cost:** high: 24 to 40 depth reads per pixel, so run it at half size. **Mistake:** using it for a flat calm lake, where planar reflection is sharper and cheaper.

```glsl
vec4 screenReflect(sampler2D scene, sampler2D depth, mat4 proj, mat4 invProj, vec3 from, vec3 dir, float jitter){   // view space; a = how sure
  float t = .1 + jitter * .2;
  for (int i = 0; i < 32; i++) {
    vec4 c = proj * vec4(from + dir * t, 1.); vec2 uv = c.xy / c.w * .5 + .5;
    if (c.w <= 0. || any(lessThan(uv, vec2(0.))) || any(greaterThan(uv, vec2(1.)))) break;
    vec4 s = invProj * vec4(vec3(uv, texture(depth, uv).r) * 2. - 1., 1.);
    float gap = s.z / s.w - (from.z + dir.z * t);
    if (gap > 0. && gap < .25 + t * .12) { vec2 e = min(uv, 1. - uv); return vec4(texture(scene, uv).rgb, sst(min(e.x, e.y), 0., .12)); }
    t *= 1.18;
  }
  return vec4(0.);
}
```

## Planar reflection
A true mirror for flat water and polished floors: the scene drawn again from below.
- **Blender:** Cycles does it. In EEVEE add a plane probe: `bpy.ops.object.lightprobe_add(type="PLANE")`, scaled over the water.
- **Browser:** three.js `Reflector`. Draw the mirror with simplified models at half size or less; ripples hide the difference. Leave out hands, interface and tiny plants.
- **Cost:** a second drawing of the scene. **Mistake:** a perfect mirror. Bend the lookup by the water's normal and smear it downwards, as real ripples do.

## Animated normals
Ripples as light only, without moving the surface.
- **Blender:** built into `water()`. `wave` is ripples per metre, `bump` their strength: a pond .1, a river .25.
- **Browser:** the slope of two noise layers moving in different directions.
- **Cost:** 6 noise reads. **Mistake:** one layer sliding along, which looks like moving wallpaper. Also flatten ripples in the distance, or the horizon glitters.

```glsl
float ripples(vec2 p){ return n1(vec3(p * 1.5 + uTime * vec2(.05, .11), uTime * .12)) + n1(vec3(p.yx * 4.1 - uTime * vec2(.13, .04), uTime * .2)) * .3; }
vec3 rippleNormal(vec2 p, float strength, float dist){
  float e = .03, h = ripples(p); strength *= 1. / (1. + dist * .04);
  return normalize(vec3((h - ripples(p + vec2(e, 0.))) / e * strength, 1., (h - ripples(p + vec2(0., e))) / e * strength));
}
```

## Ocean wave spectrum
Many wave sizes added together, in the mix that real wind makes.
- **Blender:** `ocean(name, c, material, size, wind, scale)` with `sea()` as the material. Wind in metres per second: 4 is calm, 11 rough. Foam lands on the crests and around anything standing in the water (`shore`, in metres). `deep` sets the water's color.
- **Browser:** add 20 to 30 Gerstner waves, long ones in the vertex shader and short ones only in the normal. For film quality compute it with an FFT.
- **Cost:** medium. **Mistake:** waves all of one length, or speed that ignores length. Long waves travel faster.

```glsl
vec3 gerstner(vec2 p, vec2 wind, float height, out vec3 n){
  vec3 o = vec3(0.); n = vec3(0., 1., 0.); float len = 28., amp = height;
  for (int i = 0; i < 20; i++) {
    float a = (hash1(vec2(float(i), 3.)) - .5) * 1.9, k = 6.2832 / len, s = sqrt(9.81 * k);
    vec2 d = mat2(cos(a), sin(a), -sin(a), cos(a)) * normalize(wind);
    float f = k * dot(d, p) - s * uTime + hash1(vec2(float(i), 9.)) * 6.28, st = .55;
    o += vec3(d.x * amp * st * cos(f), amp * sin(f), d.y * amp * st * cos(f));
    n -= vec3(d.x * k * amp * cos(f), st * k * amp * sin(f), d.y * k * amp * cos(f));
    len *= .80; amp *= .78;
  }
  n = normalize(n); return o;
}
```

## Flow maps + mist
Water that goes somewhere: faster in the middle, round stones, over a fall into spray.
- **Blender:** `set_flow(obj, lambda x, y: (vx, vy))` on a mesh with enough points, with `water()` on it. `waterfall(c, top, drop, width, out, facing)` makes the falling sheet and its spray. Add `mist()` low over the surface.
- **Browser:** store the direction per vertex or in a small texture. Two copies of the ripples fade into each other, so the flow never jumps back.
- **Cost:** doubles the ripple reads. **Mistake:** one speed across the whole river. Make it slow at the banks and quick in narrow places.

```glsl
float flowing(vec2 p, vec2 flow){
  float a = fract(uTime / 3.), b = fract(uTime / 3. + .5);
  float ha = ripples(p - flow * (a - .5) * 3.), hb = ripples(p - flow * (b - .5) * 3. + vec2(3.5, 1.5));
  return ha * (1. - abs(a * 2. - 1.)) + hb * (1. - abs(b * 2. - 1.));
}
float fallingWater(vec2 uv, float drop){                 // uv.y 0 at the lip, 1 at the foot
  float y = sqrt(uv.y * drop + .4) - uTime * 2.3;
  float s = n1(vec3(uv.x * 9., y * .9, 0.)) * .6 + n1(vec3(uv.x * 34., y * 1.4, 5.)) * .4;
  return sst(s, .34 + uv.y * .08, .60) * (1. - sst(abs(uv.x - .5) * 2. + (s - .5) * 1.4, .6, 1.));
}
```
