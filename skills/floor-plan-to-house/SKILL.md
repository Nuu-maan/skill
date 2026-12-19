---
name: floor-plan-to-house
description: Turns a floor plan into a furnished 3D house in one HTML file made with three.js. The plan draws itself as a glowing blueprint, walls rise as holograms, furniture grows in room by room with measured figures and charts, then you can orbit a dollhouse, walk around inside, take a tour, switch between three interior styles and turn on evening light. Can also record it as a 1080p or 4K 60 fps video. Use whenever the user shares a floor plan, house plan, apartment layout or room sketch and wants it in 3D, or asks for a 3D house tour, walkthrough, dollhouse view, interior or architecture visualization, real estate presentation, blueprint-to-3D animation, or a house that builds itself on screen.
license: MIT
compatibility: The page needs a browser with WebGL 2 and an internet connection (it loads three.js 0.170.0 from jsdelivr). Recording video also needs Node 22+, ffmpeg and a recent Google Chrome.
metadata:
  version: 1.1.0
  author: nuu-maan
  homepage: https://github.com/Nuu-maan/skill
---

# floor-plan-to-house

Start from [templates/house.html](templates/house.html). It is a finished, working house: the engine is done and only the parts marked `PLAN:` describe one home. Replace those parts with the user's plan. Don't rewrite the engine, and don't start from an empty file.

## What the page does

| Part | What the user gets |
|---|---|
| **Present** | The plan draws itself space by space on a grid, with areas and dimension lines. Glowing walls rise. Each room then builds: floor spreads, furniture grows piece by piece, near walls are cut away, figures count up, charts draw. Then the whole house, a title and quick interior views. It ends in Walk. |
| **Dollhouse** | The house without a roof. Drag to orbit, scroll to zoom. |
| **Walk** | Arrow keys or WASD, mouse or drag to look. Walls and furniture are solid. The room name shows on screen. |
| **Tour** | A 30-second camera path through every room. |
| **Styles** | Scandinavian, Modern Luxury, Family Friendly. Furniture shapes, materials and light change, not only colors. |
| **Evening** | Night sky and lamplight, in every style. |
| **Light mode** | Slow computers are detected while loading and get simpler shadows, glow and sharpness. |

Furniture, textures and light are made in code. There are no model or image files.

## Rules

- **The plan wins.** Keep every room, door and window where the plan has it. Never move a wall to make something fit.
- **Say what you estimated.** If the plan has no dimensions, get the scale from doors and beds, and tell the user the sizes are estimates.
- **Figures must be measured.** Every number on screen comes from the model (areas, window glass, clear floor). Label anything else "Estimate". Never type in a number because it looks good.
- **Leave out what isn't the house.** Logos, watermarks and sales text on the plan are not modeled.
- **Decide the gaps yourself.** Pick furniture, window heights and lamp positions from common sense, then list those choices at the end. Ask only if the plan can't be read.

## Workflow

Copy this checklist and tick it off:

```
- [ ] 1. Read the plan: scale, outer walls, rooms, doors, windows, fixed furniture
- [ ] 2. Copy the template and replace the structure (walls, doors, rooms, floors, lamps)
- [ ] 3. Check the empty shell against the plan
- [ ] 4. Place the furniture
- [ ] 5. Write the presentation, views, tour and charts
- [ ] 6. Run the self-check until nothing fails
- [ ] 7. Look at every room in every style, day and evening
- [ ] 8. Record the video, if wanted
```

### 1–2. Structure

Read [references/plan-data.md](references/plan-data.md) first. Work in plan units: **24 units = 1 ft** (1 m = 78.74 units), x to the right, y down, nothing closer than 60 to zero. Then search the copy for `PLAN:` and fill in `HOME`, `WALLS`, `LEAVES`, `ROOMS`, `OAK`, `TILE`, `PORCH`, `RAILS`, `RUGS`, `START`, `LAMPS` and `STEPS`.

The light grid, cameras, shadows, garden, dimension lines and space list size themselves from this data.

### 3. Check the shell

Delete the old furniture placements, open the page and compare the dollhouse from above with the plan. Fix walls now. Every later step depends on them.

### 4–5. Furniture and presentation

Furniture pieces and their sizes are in [references/plan-data.md](references/plan-data.md). Rewrite everything below the placements marker, then `TOUR`, `VIEWS`, `AIR`, `TRI`, `panels()` and `ZONES`. `panels()` needs one entry per step, in the same order as `STEPS`.

### 6. Self-check

Serve the folder or open the file with `?test` at the end of the address, and read the browser console. Nothing may say `FAIL`:

- you can walk to every room, and can't leave the house
- the tour touches no wall or furniture and enters every room
- every door and window fits inside its wall
- every indoor room has a lamp, and no interior view starts in front of a door, wall or tall cabinet
- the baked light has no broken values
- every step has a panel

A "can't walk to" failure is usually a door that overlaps a crossing wall, or furniture in a doorway.

### 7. Look at it

The self-check can't see. With `?test` the page exposes `dbg`:

```js
dbg.FX.still = true; dbg.setMode('present');  // freeze the presentation
dbg.show(12.3);                               // jump to any second; dbg.TL lists the parts
dbg.setMode('walk'); dbg.face(850, 697, 1000, 1010, .95); // stand at x, y and look at x, y, height
dbg.setStyle(1);                              // 0, 1 or 2
```

Take a screenshot of each part of `dbg.TL` after its camera move has settled, each entry in `VIEWS`, and the dollhouse in all three styles by day and in the evening. Look for:

- a door or cabinet filling the view, or furniture inside a wall
- white, burnt-out rooms (lower that room's lamp strength) and black corners (add a lamp)
- dimension lines that disagree with the plan. They measure the outer walls, without porches and terraces
- a phone-sized window (390 × 844), where the panel sits at the bottom. Labels move out of the way by themselves; check that none hides what it names

### 8. Video

`node scripts/record.cjs house.html house.mp4 --full`. Run a quick preview first. See [references/recording.md](references/recording.md).

## Reference files

| Load this | When |
|---|---|
| [references/plan-data.md](references/plan-data.md) | Always: reading a plan, every data format, furniture list, charts |
| [references/animation.md](references/animation.md) | Changing how the presentation moves, its timing, colors or on-screen text |
| [references/look-and-speed.md](references/look-and-speed.md) | Changing styles, materials or light, or fixing a slow page |
| [references/recording.md](references/recording.md) | Making a video, or recordings for slow laptops |

## Handing over

Give the user the file and say in a few lines: how to open it (double-click, internet needed), which sizes are estimates, what you chose where the plan was silent, and what you did not test, such as a real phone or a slow laptop.
