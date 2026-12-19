# Plan data

How to read a plan and write it into `house.html`. Names in capitals are constants in the template.

## Contents

- Reading the plan
- Structure: walls, openings, doors, rooms, floors
- Lamps
- Steps
- Placing furniture
- Furniture list
- Views, tour, air paths, kitchen triangle
- Charts
- Common mistakes

---

## Reading the plan

1. **Find the scale.** Use a printed dimension if there is one. If not, measure a door (about 0.8–0.9 m, 63–71 units) and a double bed (about 1.5–1.8 × 2 m), and check that both agree. Tell the user it's an estimate.
2. **Convert to plan units.** 24 units = 1 ft, 1 m = 78.74 units. If the image happens to be 24 pixels per foot, pixel positions are already plan units.
3. **Shift it** so the smallest x and y are at least 60. Labels and dimension lines use that margin.
4. **List outer walls first**, then inner walls, then openings, then rooms. Outer walls are usually 17–18 units thick, inner walls 14–17.
5. **Zoom in on every corner and opening** of the image before writing its numbers. Wrong openings cost the most time later.

## Structure

```js
const HOME = { title: 'Two-bedroom flat', facts: '2 bed · 1 bath · 1 kitchen', layout: '2 bed · 1 bath',
  kind: 'apartment', level: 2 }; // "Whole Apartment", two floors above the garden

const WALLS = [ // x0, y0, x1, y1, openings
  [100,100,916,117,[win(200,420,.6,2.2,1,1)]],   // top wall, window from x 200 to 420
  [540,100,557,724,[door(390,460)]],             // inner wall, door from y 390 to 460
  [100,707,916,724,[door(300,384,-1)]],          // bottom wall, front door
  [540,470,916,487],                             // no openings
];
```

A wall is a rectangle. Its long side decides the direction. Openings use the same coordinates as the plan, along the long side, in rising order.

| Helper | Meaning |
|---|---|
| `win(a, b, sill, head, ins, cur)` | Window from a to b. `sill` and `head` are heights in metres. `cur` 1 adds curtains. A window wider than 100 units without curtains gets a blind. |
| `door(a, b, ins)` | Door, 2.1 m high. Give `ins` only for doors to the outside. |
| `gap(a, b)` | Open passage, 2.35 m high |

`ins` points indoors: `1` when the inside is to the right of or below the wall, `-1` when it is to the left or above. Daylight comes in through every opening that has `ins`, so a wrong sign makes a dark room.

| Constant | Format |
|---|---|
| `LEAVES` | Open door leaves: `[hinge x, hinge y, 'n'/'e'/'s'/'w', width in metres]`. The letter is the way the open leaf points. Width is .85 if left out. |
| `ROOMS` | `['Name', x0, y0, x1, y1]`, inside the walls. Use two entries with the same name for an L-shaped room. Outdoor areas need porch, terrace, balcony, patio, deck, veranda or loggia in the name, so they don't count as floor area. |
| `OAK`, `TILE` | Floor rectangles: wood and tile. Run them under the walls and leave no gaps in doorways. |
| `PORCH` | Outdoor floors: porches, terraces, balconies. Can be `[]`. |
| `RAILS` | Invisible barriers: around porches, and just outside an open front door |
| `RUGS` | Large rugs, so their color reaches the bounced light. Can be `[]`. |
| `START` | Where Walk begins: `[x, y, look x, look y, look height]`. Must be on free floor, well inside one room. |

## Lamps

`LAMPS` entries are `[x, height in metres, y, strength, 1 for a ceiling spot]`. The light is baked, so a lamp here only lights the room. Place the matching lamp furniture at the same spot.

| Where | Strength |
|---|---|
| Halls, baths, closets | 1.4–2.6 |
| Bedrooms, bedside lamps | 1.8–2 |
| Living, dining, kitchen | 2.6–4.5 |

Small white rooms burn out first. Start low there.

## Steps

`STEPS` is the order in which the presentation builds the house. Every room belongs to exactly one step; the page stops with an error if one is missing.

```js
{ name:'Kitchen', sub:'Work triangle · Counters', acc:'#ff7d5e', rooms:['Kitchen'],
  box:[336,982,697,1398],                     // the area kept clear of walls
  shots:[[2.75,.84,1.06],[2.05,.95,.96]] }    // camera turn, tilt, distance
```

- The first name in `rooms` is the main room. Group small rooms with the room they belong to.
- `acc` is the step's color. Give neighboring steps clearly different ones.
- Two shots make a 5-second step with two charts. One shot makes a 3.5-second step with one chart.
- Turn 0 looks from the bottom of the plan, positive turns go to the right. Tilt is 0 for level and 1.57 for straight down. Good tilts are .72–.95.
- Choose the turn so the camera looks over the wall with the least furniture. That wall is cut away.
- Four to eight steps work best.

## Placing furniture

```js
k.at(x, y, turn, () => sofa(2.4, .9));          // centre of the piece, in plan units
k.at(x, y, turn, () => upper(1, .34), 1);       // 1 = fixed to a wall, appears last and is cut with it
art(x, y, turn, 1.1, .7, 1.45);                 // places itself: width, height, height above the floor
```

Sizes are in metres. Multiply plan units by `P` to get metres: `sofa(188 * P, 66 * P)`.

| Turn | The front faces |
|---|---|
| `0` | down the page |
| `PI` | up the page |
| `PI / 2` | right |
| `-PI / 2` | left |

`railing(x0, y0, x1, y1)` puts a glass railing along one edge of a balcony or terrace, in plan units. It also stops you from walking off, so that edge needs no entry in `RAILS`. Every balcony above the ground needs one.

A piece against the top wall uses turn 0, with its centre half its depth away from the wall.

Everything drawn inside one `k.at` grows as one object. Pieces marked solid in their function can't be walked through. Rugs, art and upper cabinets don't block.

## Furniture list

| Piece | Call | Typical size |
|---|---|---|
| Sofa | `sofa(w, d)` | 2.2–2.4 × .85–.9 |
| Coffee table | `coffee(w, d)` | 1.1–1.4 × .6–.7 |
| TV unit with TV | `tv(w, d, screen width)` | 1.8–2.4 × .35–.4, 1.3–1.6 |
| Rug | `rug(w, d)` | 1.7–3.1 × .8–2.5 |
| Dining table, set for six | `dining(length, depth)` | 2.5 × 1 |
| Chair | `chair(color)` | color from `S.chair` |
| Bed | `bed(w, length)` | 1.5–1.8 × 2; the head is at the back |
| Bedside table with lamp | `night(w, d)` | .48 × .42 |
| Wardrobe | `wardrobe(w, d)` | any width × .6 |
| Walk-in closet rail | `closet(w)` | any width; defined among the placements, keep it if you need it |
| Base cabinets with counter | `base(w, d, { plain: 1 })` | any × .63; `plain` for blind corners |
| Wall cabinets | `upper(w, d)` | any × .34, always fixed |
| Fridge | `fridge(w, d)` | .85–.95 × .7 |
| Bathtub | `tub(w, d)` | .9 × 1.6–2.1, long side front to back |
| Washbasin with mirror | `vanity(w, d)` | .8 × .6 |
| Toilet | `toilet()` | |
| Plant | `plant('tree' / 'palm' / 'blade', height, pot)` | 1.7, 1.1, .9 |

The hob, sink, desk, office chair, floor lamp, pendant lamps, shower and play corner are written out among the original placements. Copy the one you need and move it.

A new piece is built from `k.box`, `k.cyl`, `k.ball` and `k.lathe` with a material name first: `k.box('wood', width, height, depth, x, y, z, { r: .02 })`. Use `by(a, b, c)` to give each style its own value, and change the shape between styles, not only the color. Add `k.solid(light class, w, from height, to height, d)` so it blocks walking and light, and `k.shade(w, d)` for its soft shadow.

Leave at least .6 m of walking space beside beds and tables, .9 m in front of kitchen counters, and keep doorways empty.

## Views, tour, air paths, kitchen triangle

- `VIEWS`: `['Room', [stand x, y], [look x, y, height]]`. Each is on screen for one second. Stand in a corner or doorway, at least 30 units from any door leaf or tall cabinet.
- `TOUR`: `[seconds, path points, look points]`. The seconds add up to 30. Each shot glides in a smooth curve and dissolves into the next. Go through doorways in the middle.
- `AIR`: `[id, [[x, y, height], …]]`. Start outside a window, pass through it, end in the next room or at another window. Can be `[]`.
- `TRI`: where you stand at the fridge, the hob and the sink, in that order.

## Charts

`panels(i)` returns the side panels of step `i`. Helpers read the model:

| Helper | Gives |
|---|---|
| `light(floor, [x0,y0,x1,y1], tags)` | Window glass as a share of the floor, and the baked daylight along that line, window first |
| `air(floor, tags, ['a'])` | Air changes per hour, labelled as an estimate, and shows those air paths |
| `clear([['Left', reach(x, y, -1, 0)], …], tags)` | Free floor in cm around a bed |
| `windows('Room', …)`, `glass(list)`, `areaOf('Room', …)` | Openings, glass area, floor area |

A panel is `{ title, value, unit, dec, cap, chart, foot, tags, fx }`. Chart types: `['line', values, labels]`, `['bars', values from 0 to 1, labels, highlighted index, numbers on top]`, `['seats']` (six seats), `['tri', tri, leg]`, `['radar', zones]`.

`tags` are labels in the 3D scene: `[x, y, height, 'Title', 'Detail']`. Point them at the middle of the thing they name, low down. The list of rooms per step at the top of `panels()` must match your steps. Remove the kitchen triangle or the seating panel if the plan has neither, but keep the `TRI` constant, which the engine reads.

`ZONES` groups the rooms for the radar chart at the end. Use three to eight zones.

## Common mistakes

| You see | Cause |
|---|---|
| `Rooms that are not in exactly one step` | A name in `ROOMS` is missing or misspelled in `STEPS` |
| A room can't be reached | A door overlaps a crossing wall, or a door leaf or cabinet blocks it |
| A room is dark by day | `ins` has the wrong sign, or the opening has none |
| A room is white | Lamp too strong for a small room |
| A wrong room name near a wall | Room rectangles overlap or leave a large gap |
| Furniture grows with the wrong room | Its centre is outside its room's rectangle |
| `view not blocked` fails | The camera in `VIEWS` or `START` stands right in front of a door leaf, wall or tall cabinet |
| `has a lamp` fails | That room would be black in the evening. Add a lamp inside its rectangle. |
| You can walk outside | The front door has no barrier in `RAILS` |
