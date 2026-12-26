# 3d-craft

**Ask your agent for a 3D scene. Get one with worn materials, wet streets, mist and proper light.**

![A ramen shop and a treasure chest, each made by the same model from the same prompt, first without the skill and then with it](preview.jpg)

Both pairs: the same small model (Claude Haiku) and the same one-line prompt, with a line added to use
the skill on the right.

A plain request gives plain 3D: smooth shapes, flat colors, one light, empty air. This skill adds the
missing layers, in order, with code that has already been run.

## What you get

| | |
| :--- | :--- |
| **47 techniques** | From noise displacement, strata and signed distance fields to caustics, flow maps, god rays, volumetric clouds, heat haze and color grading. Each has a short recipe. |
| **A Blender toolkit** | `scripts/craft.py`: terrain, cliffs, buildings, city blocks, trees, grass, water, waterfalls, rain, fog, smoke, fire, lamps, cameras and the final grade, each as one function. |
| **Browser recipes** | Shader pieces for three.js and WebGL 2, with a page that checks they compile. |
| **Framing and light in one call** | `fit()` keeps the whole subject in the picture. `mood()` sets sky, main light and exposure together: midday, golden, overcast, blue hour or night. |
| **A picture check** | `review()` measures a render and says when it is too dark, burnt out, flat or cut off, when the camera is blocked, or when something you asked for can't be seen. |
| **A worked example** | `scripts/example.py`: a fishing hut on a mountain lake, from bare land to finished picture. |

## Install

```bash
npx skills add Nuu-maan/skill --skill 3d-craft
```

Works in any agent that supports the [Agent Skills standard](https://agentskills.io) and can run
Blender from the command line. In Claude Code you can install the whole collection as a plugin:

```
/plugin marketplace add Nuu-maan/skill
/plugin install qala@qala
```

**Manual install:** copy the `3d-craft` folder into your agent's skills folder
(`~/.claude/skills/` for Claude Code, or `.claude/skills/` in a project).

## Use

- "Make a small ramen shop on a rainy night street in Blender"
- "This render looks like plastic, fix it"
- "Add mist and god rays to my forest"
- "Make the water in my three.js scene look real"

Or call it directly in Claude Code with `/3d-craft`.

## Needs

- **Blender part:** Blender 5. Tested in 5.3.1 on Windows. It uses only what ships with Blender.
- **Browser part:** WebGL 2. The recipes assume three.js.

Everything runs on your computer. No paid generators, no cloud renders, no downloaded models.

## Limits

- The gain is largest with smaller models. Stronger models already make good pictures without it.
- It doesn't win every time. In a lighthouse test the result with the skill was not clearly better.
- Not tested on macOS, Linux or Blender 4.
- The browser recipes are checked to compile. How they look in your scene still needs your eye.
- No character modeling or rigging.

## Check it

```bash
blender -b --factory-startup --python-exit-code 3 --python scripts/test_craft.py -- <output folder>
```

Renders one small picture per recipe in about a minute.

## Files

```
3d-craft/
├── SKILL.md                    # entry point: order of work, which technique for which scene
├── references/                 # loaded only when needed
│   ├── shape.md                # terrain, rock, buildings, cities
│   ├── plants.md               # trees, grass, copies, wind
│   ├── materials.md            # surfaces, wear, fake rooms
│   ├── water.md                # lakes, sea, waterfalls, wet ground
│   ├── light.md                # sun, moon, fire, glow, beams
│   ├── air.md                  # clouds, fog, smoke, heat haze
│   └── camera.md               # focus, exposure, grade
├── scripts/
│   ├── craft.py                # the Blender toolkit
│   ├── example.py              # a finished scene to learn from
│   ├── test_craft.py           # runs every recipe
│   └── check_glsl.html         # compiles the browser recipes
└── preview.jpg
```

## License

MIT
