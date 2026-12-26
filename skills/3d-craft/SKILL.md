---
name: 3d-craft
description: Builds good-looking 3D scenes, models, materials, light, water, air and camera work in Blender (Python) and in the browser (three.js, WebGL), using 47 named techniques with tested recipes, from noise displacement, signed distance fields, strata, foliage, PBR materials and weathering to caustics, flow maps, god rays, volumetric clouds, heat haze, depth of field and color grading. Use whenever the user wants anything 3D made or improved, such as a scene, environment, building, city, landscape, prop, weapon, character set, game look, product shot, render or animation, in Blender or on a web page, or says a 3D result looks plain, plastic, flat, fake, low quality, empty or not realistic, or names any of these techniques.
license: MIT
compatibility: The Blender part needs Blender 5 (tested in 5.3.1 on Windows) and uses only what ships with it. The browser part needs WebGL 2; three.js is recommended.
metadata:
  version: 1.0.0
  author: nuu-maan
  homepage: https://github.com/Nuu-maan/skill
---

# 3d-craft

A plain request gives plain 3D: smooth shapes, flat colors, one light, empty air. Good 3D comes from layers. This skill holds the layers, in order, with code that has been run.

- **Blender:** `scripts/craft.py`. Import it, don't retype it. Every function was run in Blender 5.3.1.
- **Browser:** shader pieces in `references/`, each checked to compile in WebGL 2.
- **Worked example:** `scripts/example.py`, a lake hut at blue hour in about 150 lines. Read it before a first scene.

```python
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, r"<folder of this SKILL.md>/scripts")
import craft; from craft import *
```

## Get the basics right first

A worn, detailed model in a dark or badly cut picture is a failure. These three calls prevent it. Use them in every still, in this order, after the shapes are built:

```python
cam = camera("cam", c, (6, -20, 3), (0, 0, 5), lens=40, fstop=8)   # which side to look from; the distance is fixed below
cycles(160, 1080, 1920)                                          # the picture's size decides the framing, so set it first
fit(cam, tower, cottage)                                         # moves back until these are fully inside, for any shape of picture
mood(c, "golden")                                                # sky, main light and exposure that belong together
finish()
review(shoot(r"...\picture.png"), tower, cottage, also=[sea])     # says TOO DARK, CUT OFF, NOT SEEN... fix what it names, then render again
```

- **Light:** use `golden`, `midday` or `overcast` unless the request says night, evening or rain. Then use `blue hour` or `night`. Don't pick night because it sounds moody.
- **Framing:** in a tall picture the lens covers the long side, so the sides are narrow. That is why `fit()` exists. Give it the whole subject, top to bottom.
- **Everything the request names must be in the picture.** Asked for a cliff by the sea: look from the sea side, from about the height of the cliff top, so the cliff face and the water both show. Pass such things in `also`.
- **Indoors, in a cave or at a table:** skip `mood()`. Use a very dim `sky()`, one `fire()` or window light as the key from the front left, and a weak cool AREA `lamp()` from the other side so the shadows keep their detail. Raise `cycles(..., exposure)` until `review()` stops saying TOO DARK.
- `review()` only measures. When it is satisfied, open the picture and look.

## Order of work

Later steps can't rescue earlier ones. Look at a quick picture after each step.

1. **Idea.** One sentence: place, time of day, and what the eye should land on. Pick keywords from the table below.
2. **Rough layout.** Grey boxes and the real camera. Fix composition now: something near, the subject, something far.
3. **Shapes.** Real outlines, rounded edges, small irregularities. [shape.md](references/shape.md), [plants.md](references/plants.md)
4. **Materials.** Worn from the first version. [materials.md](references/materials.md), [water.md](references/water.md)
5. **Dressing.** Things people left there. Dense near paths and doors, sparse elsewhere.
6. **Light.** One main direction, a weak opposite color in the shadows, small warm lamps as accents. [light.md](references/light.md)
7. **Air.** Mist, dust, steam. It separates near from far. [air.md](references/air.md)
8. **Camera and finish.** Focus, exposure, glow, grade. [camera.md](references/camera.md)

## Which keywords for which scene

Use the ones the scene has a reason for. A desert needs no caustics.

| Scene | Start with | Then |
|---|---|---|
| Mountains, valley, cliffs | ridged fractal terrain, strata noise, noise displacement | procedural foliage, volumetric fog, god rays |
| Forest, garden, meadow | fractal branching, alpha-cut foliage, instanced foliage | wind simulation, subsurface scattering, god rays |
| Lake, river, waterfall | planar reflection, water refraction, animated normals, flow maps + mist | caustics in shallow water, volumetric fog |
| Open sea | ocean wave spectrum, screen-space reflections | volumetric clouds, particle simulation for spray |
| Old town, temple, village | procedural architecture, weathering, world dressing | ambient occlusion, flow maps + mist, god rays |
| Modern city | procedural city, interior mapping, emissive + bloom | screen-space reflections, volumetric fog |
| Rainy street | wet ground (`wet`), falling rain (`rain`), emissive + bloom | interior mapping, volumetric light, signs (`letters`) |
| Night with fire or lamps | moonlight, blackbody color, inverse square falloff, flicker noise | heat haze, eye adaptation, emissive + bloom |
| Sky, flight, space | volumetric clouds, ray-marched vapor | particle simulation, god rays, anamorphic lens |
| Creature, rock, dragon, melted form | signed distance fields, noise displacement | subsurface scattering, boolean cuts |
| Product or prop close-up | PBR materials, procedural textures, soft shadows | depth of field, ambient occlusion |
| Every scene | global illumination, weathering, color grading, cinematic finish | depth of field |

Each keyword's recipe is under its own heading in its group's file. Open only the files you need.

| File | Keywords |
|---|---|
| [shape.md](references/shape.md) | noise displacement, ridged fractal terrain, strata noise, signed distance fields, boolean cuts, procedural modeling, procedural architecture, procedural city, world dressing |
| [plants.md](references/plants.md) | fractal branching, procedural foliage, alpha-cut foliage, instancing, instanced foliage, wind simulation |
| [materials.md](references/materials.md) | PBR materials, procedural textures, weathering, interior mapping, subsurface scattering |
| [water.md](references/water.md) | water refraction, caustics, screen-space reflections, planar reflection, animated normals, ocean wave spectrum, flow maps + mist |
| [light.md](references/light.md) | global illumination, ambient occlusion, soft shadows, god rays, volumetric light, moonlight, blackbody color, inverse square falloff, flicker noise, emissive + bloom |
| [air.md](references/air.md) | volumetric clouds, volumetric fog, ray-marched vapor, particle simulation, heat haze |
| [camera.md](references/camera.md) | depth of field, anamorphic lens, eye adaptation, color grading, cinematic finish |

## Rules

- **Never smooth plastic.** Every surface gets grain, uneven tone, uneven roughness and dirt in its corners. Same material, one flat color, one roughness value: that is what looks fake.
- **No perfect copies.** Vary size, turn and tint of anything repeated. Nudge planks, stones and posts by a few millimetres.
- **Night is blue and dim, not black.** Shapes must still read. Check that the subject stands out in a small grey copy of the picture.
- **Near is rich, far is simple and misty.** Full models and surface detail close by, simpler copies further away, haze over the rest. It looks better and runs faster.
- **Look at your own renders.** After each step, open the picture and name what is wrong before going on. Code that runs is not a picture that works.
- **Quick picture first.** 60% size and 48 samples, a few seconds. Before a long animation, check the first, middle and last frame of every shot.
- **Never lower quality quietly.** If something is too slow, say so and offer the choice.
- **Ask first** before paid generators, cloud renders, or anything made public. Everything here is free and local.
- **The user's Blender is theirs.** In a live session keep the viewport in color (Material Preview or Rendered), save under a new name, and don't delete what you didn't make.

## Blender notes

- `CUEW initialization failed` and `cannot be made relative` are harmless messages.
- Look shader nodes up by type, not name; names change with the interface language.
- Compositing lives in `scene.compositing_node_group` in version 5. `finish()` handles it.
- Run long work without a window: `blender -b --factory-startup --python-exit-code 3 --python scene.py`, with the output path written in the script. Without that exit-code option, a failed script still looks like a success.
- `cycles()` picks the graphics card whatever its brand. Low memory: fewer different meshes, more instances.
- After changing `craft.py` or updating Blender, run `scripts/test_craft.py -- <folder>`. It renders one small picture per recipe in about a minute. Look at them.

## Browser notes

- Aim for 60 frames a second and measure it. Budget per frame: 16 ms in total, about 4 ms of it for full-screen effects.
- The snippets use the small set of helpers in `scripts/check_glsl.html`: `n1` (noise from a small tiling 3D texture, far cheaper than computing it), `sst` (smoothstep that accepts reversed edges) and `uTime`.
- Bake what doesn't move: global illumination and ambient occlusion from Blender into vertex colors or light maps, then ship only the moving parts live.
- Offer levels: full on strong machines; on phones drop fine surface detail and halve fog steps first, because those are missed least.
- Draw everything once behind the loading screen, or the first use of each effect stutters.
- After changing a snippet, serve this folder (`python -m http.server`) and open `scripts/check_glsl.html`.

## Before calling it done

1. Shrink the picture to a thumbnail. Is the subject still clear?
2. Zoom in to three random places. Is any surface flat, smooth or empty?
3. Is there something near, something far, and air between them?
4. For animation: do plants, water, cloth, smoke and flames all move, each at its own rhythm?
5. Tell the user what you didn't check.
