# Air and effects

## Volumetric clouds
Clouds with real depth: bright rims, dark bellies, and you can fly through them.
- **Blender:** `clouds(c, lo, hi, amount, puff, cover)`. `cover` is how much of the sky they fill. Needs a sun from the side or behind. For far clouds use `sky(..., clouds=.5)` instead: painted, and free.
- **Browser:** ray-march at half or quarter size with a changing start offset, and smooth over frames. For clouds that stay far away, paint them on the sky with the lighting trick below; it costs almost nothing.
- **Cost:** the most expensive effect here: 3 to 6 ms at half size. In Blender about 5 times the render time of a clear sky. **Mistake:** even cotton balls. Clouds have flat bases, crisp tops and thin torn edges.

```glsl
float cloudAt(vec3 p){
  float shape = sst(p.y, 0., .2) * (1. - sst(p.y, .45, 1.));
  float n = n1(p * 1.4) * .55 + n1(p * 3.3 + uTime * .02) * .28 + n1(p * 8.) * .17;
  return sst(n + (shape - 1.) * .3, .44, .60);
}
vec4 clouds(vec3 from, vec3 dir, vec3 toSun, vec3 sun, vec3 shade, float start, float end, float jitter){
  float dt = (end - start) / 28., T = 1.; vec3 L = vec3(0.);
  float g = pow(max(dot(dir, toSun), 0.), 8.) * 1.6 + .6;
  for (int i = 0; i < 28 && T > .02; i++) {
    vec3 p = from + dir * (start + (float(i) + jitter) * dt); float d = cloudAt(p); if (d < .01) continue;
    float dark = cloudAt(p + toSun * .12) + cloudAt(p + toSun * .30) * .7;                       // how much cloud the sun crosses
    float a = 1. - exp(-d * dt * 9.);
    L += T * a * (sun * exp(-dark * 1.6) * g + shade); T *= 1. - a;
  }
  return vec4(L, T);
}
```

## Volumetric fog
Mist that lies low and drifts. It separates near from far and carries every beam of light.
- **Blender:** `mist(c, lo, hi, amount, height, wind, puff, floor)`. Start at `amount` .012 for a wide view and .05 for beams in a hall. End the box just in front of the camera, or all of the picture turns grey.
- **Browser:** march 8 to 12 steps through the depth texture, short near the eye and long far away, with a per-pixel offset to hide the steps.
- **Cost:** 1 to 3 ms. **Mistake:** the same grey everywhere. Thicker over water and in hollows, tinted by the sky, brighter toward the sun.

```glsl
vec4 fog(vec3 eye, vec3 dir, float depth, vec3 toSun, vec3 sun, vec3 sky, float amount, float jitter){   // rgb light, a = what still shows
  float cs = dot(dir, toSun), g = .0555 / pow(1.3025 - 1.1 * cs, 1.5), T = 1.; vec3 L = vec3(0.);
  for (int i = 0; i < 12; i++) {
    float a = (float(i) + jitter) / 12., t = depth * a * a, dt = depth * 2. * a / 12.; vec3 p = eye + dir * t;
    float puff = sst(n1((p + uTime * vec3(.25, 0., .6)) * vec3(.13, .29, .09)), .40, .66);
    float s = exp(-(puff + .15) * exp(-.42 * max(p.y, 0.)) * amount * dt);
    L += T * (1. - s) * (sun * g * 6. + sky); T *= s;
  }
  return vec4(L, T);
}
```

## Ray-marched vapor
Steam, smoke, breath, the white cone on a fast jet: thin shapes of air that twist as they move.
- **Blender:** `vapor(c, at, height, radius, amount, rise)`. No simulation to bake, so it works at any frame. For a big explosion use Blender's own smoke simulation.
- **Browser:** march inside a small box round the effect only.
- **Cost:** depends on how much of the screen it covers; keep the box tight. **Mistake:** smoke that rises straight and stays the same width. It leans with the wind, widens and breaks up.

```glsl
float vaporAt(vec3 p, float height, float radius){       // p from the source, y up
  float up = p.y / height; vec3 q = p - vec3(0., uTime * .6, 0.);
  vec2 sway = (vec2(n1(q * 1.5), n1(q * 1.5 + 7.)) - .5) * up * radius * 5.;
  float body = 1. - sst(length(p.xz + sway) / ((.35 + up * 1.5) * radius), .1, 1.);
  return body * sst(n1(q * vec3(1., .6, 1.) * .9 / radius), .42, .66) * (1. - sst(up, .15, 1.)) * step(0., p.y);
}
```

## Particle simulation
Sparks, embers, petals, snow, dust, spray, fireflies.
- **Blender:** `embers(name, c, at, source, count, life, speed, spread, gravity)`, where `source` is a small object to copy. Rising sparks need a gravity of -.06, falling petals .05, stones 1. The simulation runs from frame 1: step through the frames before rendering a later one.
- **Browser:** no simulation for drifting things; compute each position from time, as below. Only things that must bounce need stored speeds. Draw all of them as one instanced mesh.
- **Cost:** big soft particles over each other cost more than count. **Mistake:** all the same size, speed and lifetime. Real sparks shrink, dim and go from yellow to red.

```glsl
vec4 ember(float id, vec3 source, float life){           // xyz place, w = 1 young, 0 dead
  float t = fract(uTime / life + hash1(vec2(id, 1.))), s = hash1(vec2(id, 2.)), a = hash1(vec2(id, 3.)) * 6.2832;
  vec3 p = source + vec3(cos(a) * s * .25, t * (1. + s) * life * .8, sin(a) * s * .25);
  p.xz += (vec2(n1(vec3(id * .37, uTime * .5, t * 2.)), n1(vec3(id * .37 + 5., uTime * .5, t * 2.))) - .5) * t * 1.6;
  return vec4(p, 1. - t);
}
```

## Heat haze
Hot air bends what is behind it: over fire, engines, desert roads.
- **Blender:** `haze(c, at, width, height, amount)`, a clear pane between the fire and the camera, its soft edge hidden by itself.
- **Browser:** shift where the finished picture is read, only inside a soft mask over the heat.
- **Cost:** almost none. **Mistake:** too strong, like water. A few pixels are enough, rising, and gone at the edges. Don't bend things in front of the fire.

```glsl
vec2 hazeShift(vec2 uv, float heat, float aspect){       // heat: 0 to 1 mask on screen
  vec3 p = vec3(uv.x * aspect * 26., uv.y * 14. - uTime * 2.2, uTime * .5);
  return (vec2(n1(p), n1(p + 11.)) - .5) * vec2(.010, .006) * heat;
}
```
