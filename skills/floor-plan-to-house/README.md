# floor-plan-to-house

**Give your agent a floor plan. Get back a house you can walk through.**

![Blueprint with rising walls, the living room being built, the dollhouse view, and a walk through the Modern Luxury style](preview.jpg)

One HTML file, made with three.js. The plan draws itself as a blueprint, the walls rise, and every
room furnishes itself piece by piece. Then you can look around it yourself. Furniture, textures and
light are all made in code: there are no 3D models or image files.

## What you get

| | |
| :--- | :--- |
| **A presentation that builds the house** | Spaces pop in on a glowing grid with their areas, dimension lines draw, hologram walls rise, then each room turns real: the floor spreads, furniture grows, near walls are cut away so you can see in. |
| **Figures measured from the model** | Floor areas, window glass, daylight across the room, worktop length, kitchen work triangle, free space around the bed, floor area by zone. Airflow is shown as an estimate. Numbers count up next to charts that draw themselves. |
| **Dollhouse** | The whole house without its roof. Drag to turn it, scroll to zoom. |
| **Walk** | Arrow keys or WASD, mouse or touch to look. You can't walk through walls or furniture. |
| **Tour** | A 30-second camera path through every room. |
| **Three styles** | Scandinavian, Modern Luxury and Family Friendly. The furniture changes shape, not only color. |
| **Day and evening** | Light bounces off walls, floors and furniture, and lamps take over at night. |
| **Slow computers** | The page measures its own speed and simplifies itself when needed. It can play a recorded presentation instead of drawing it live. |
| **Video** | A recorder that saves the page at 1080p or 4K, 60 fps, frame by frame, so it never stutters. |
| **A self-check** | Confirms you can walk to every room, can't leave the house, that the tour hits nothing, that every room has a lamp and that no view is blocked. |

## Install

```bash
npx skills add Nuu-maan/skill --skill floor-plan-to-house
```

Works in any agent that supports the [Agent Skills standard](https://agentskills.io) and can read
images. In Claude Code you can install the whole collection as a plugin:

```
/plugin marketplace add Nuu-maan/skill
/plugin install qala@qala
```

**Manual install:** copy the `floor-plan-to-house` folder into your agent's skills folder
(`~/.claude/skills/` for Claude Code, or `.claude/skills/` in a project).

## Use

Attach a floor plan and ask:

- "Turn this floor plan into a 3D house"
- "Make a walkthrough of this apartment"
- "Animate this blueprint building itself, then record it in 4K"
- "Show this plan in three interior styles"

Or call it directly in Claude Code with `/floor-plan-to-house`.

To see the result before using it, open [templates/house.html](templates/house.html) in a browser.
It is a complete three-bedroom home.

## How it works

The template is a finished house. Everything that describes one home (walls, doors, rooms, lamps,
furniture positions, camera paths, charts) is marked `PLAN:`. The agent replaces those parts with
your plan. The grid, cameras, shadows and light adapt to the new size.

## Needs

- **To view:** a browser with WebGL 2 and an internet connection. The page loads three.js 0.170.0
  from jsdelivr. Nothing is uploaded; your plan stays in the file.
- **To record:** Node 22+, ffmpeg and a recent Google Chrome.

## Limits

- One floor at a time. An upstairs apartment works, but stairs and homes with several floors are not covered.
- Walls must be horizontal or vertical on the plan. No angled or curved walls.
- If the plan has no dimensions, sizes are estimates taken from doors and beds.
- It is a visualization, not a construction drawing. Don't build or buy from its measurements.
- Videos have no sound.

## Files

```
floor-plan-to-house/
├── SKILL.md                    # entry point: features, rules, workflow
├── references/                 # loaded only when needed
│   ├── plan-data.md            # reading a plan, data formats, furniture, charts
│   ├── animation.md            # timeline, growth, holograms, camera
│   ├── look-and-speed.md       # styles, light, light mode
│   └── recording.md            # making videos
├── scripts/record.cjs          # page to video
├── templates/house.html        # the working house to start from
└── preview.jpg
```

## License

MIT
