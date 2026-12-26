# Camera and finish

Place the camera where a person or a drone could be. Eye height is 1.6 m; lower makes things grand. 24 to 35 mm shows a place, 50 to 85 mm shows a thing.

## Depth of field
The subject is sharp, the rest melts.
- **Blender:** `camera(name, c, at, look, lens, focus, fstop)`. It focuses on `look`. For a wide landscape use f/4 or more; a strong blur makes a big place look like a toy.
- **Browser:** blur by the distance from the focus. Use it for menus, close-ups and cut scenes, not while the player must see.
- **Cost:** 1 to 3 ms. **Mistake:** sharp near things leaking into the blur. The function below lets a neighbour in only if it is blurred itself or lies behind.

```glsl
float blurSize(float dist, float focus, float strength){ return clamp(abs(dist - focus) / dist * strength, 0., 1.); }
vec3 lensBlur(sampler2D scene, sampler2D dist, vec2 uv, vec2 px, float focus, float strength, float squeeze){   // squeeze 1 round, .5 anamorphic
  float d0 = texture(dist, uv).r, r0 = blurSize(d0, focus, strength); vec3 c = texture(scene, uv).rgb; float w = 1.;
  for (int i = 1; i < 40; i++) {
    float r = sqrt(float(i) / 40.), a = float(i) * 2.39996; vec2 q = uv + vec2(cos(a) * squeeze, sin(a)) * r * px * 14.;
    float d = texture(dist, q).r, b = blurSize(d, focus, strength); if (d > d0) b = min(b, r0 * 2.);
    float k = sst(b, r - .15, r + .05); c += texture(scene, q).rgb * k; w += k;
  }
  return c / w;
}
```

## Anamorphic lens
The film look: tall oval blur spots, long level streaks from bright lights, a wide frame.
- **Blender:** `camera(..., squeeze=2)` for the ovals and `finish(streak=.2)` for the streaks. A 2.39:1 frame (1920 x 804) completes it.
- **Browser:** `squeeze` .5 above. For streaks, blur only the brightest parts sideways, in 3 passes with growing steps, tinted slightly blue.
- **Cost:** under 1 ms at quarter size. **Mistake:** streaks on everything. Only lamps, sun glints and sparks may have them.

```glsl
vec3 streak(sampler2D bright, vec2 uv, float px, float stepSize){
  vec3 c = vec3(0.); float w = 0.;
  for (int i = -4; i <= 4; i++) { float k = pow(.86, abs(float(i)) * stepSize * .5); c += texture(bright, uv + vec2(float(i) * stepSize * px, 0.)).rgb * k; w += k; }
  return c / w;
}
```

## Eye adaptation
Step from a dark room into the sun and the picture is too bright for a moment, then settles.
- **Blender:** `adapt([(1, 0), (48, 1.2)])` moves the exposure over time, in stops. Getting used to the dark takes about 2 s, to light half a second.
- **Browser:** read the average brightness of a tiny copy of the picture, move toward it slowly, and multiply the picture before the grade.
- **Cost:** almost none, if the average is read on the graphics card; reading it back stalls the frame. **Mistake:** full correction, which makes night look like day. Correct about a third, and limit it to one stop each way.

```glsl
float adaptTo(float now, float average, float dt){       // returns the new exposure
  float want = clamp(pow(.18 / max(average, .001), .35), .5, 2.);
  return mix(now, want, 1. - exp(-dt * (want < now ? 4. : 1.1)));
}
```

## Color grading
One mood across the whole picture.
- **Blender:** `finish(warm=..., cool=..., saturation=...)`. Warm lights over cool shadows suit most scenes. Keep the AgX view; it holds color in bright flames where the old one turned them flat yellow.
- **Browser:** grade in linear light before the tone curve. To match a Blender picture, use the same curve and compare side by side.
- **Cost:** none. **Mistake:** fixing bad light with grading. If it needs more than a small push, go back to the lights.

```glsl
vec3 grade(vec3 c, vec3 shadows, vec3 lights, float saturation, float contrast){
  float l = dot(c, vec3(.2126, .7152, .0722));
  c = mix(vec3(l), c, saturation) * mix(shadows, lights, sst(l, .02, .7));
  return .18 * pow(max(c, 0.) / .18, vec3(contrast));
}
```

## Cinematic finish
The last 5%: soft glow, slightly darker corners, a trace of color fringe, fine grain, slow camera moves.
- **Blender:** `cycles(samples, width, height, exposure)`, then `finish(...)`, then `shoot(path)`.
- **Browser:** do all of it in the one grading pass.
- **Cost:** under half a millisecond. **Mistake:** effects you can point at. If someone notices the vignette, halve it.
- **Motion:** move the camera like something with weight: slow start, slow stop, one move per shot. 4 to 8 seconds each.

```glsl
vec3 lastTouch(sampler2D scene, vec2 uv, vec2 pixel){
  vec2 q = uv - .5; float r2 = dot(q, q);
  vec3 c = vec3(texture(scene, uv + q * r2 * .004).r, texture(scene, uv).g, texture(scene, uv - q * r2 * .004).b);
  c *= 1. - .55 * sst(sqrt(r2), .38, .85);
  return c + (fract(52.9829189 * fract(dot(pixel, vec2(.06711056, .00583715)) + uTime * 3.1)) - .5) * .012;
}
```
