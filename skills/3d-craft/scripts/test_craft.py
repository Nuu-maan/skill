"""Runs every recipe in craft.py and renders one small picture each. About a minute on a GPU.

    blender -b --factory-startup --python test_craft.py -- <output folder> [recipe names]
"""
import math
import os
import random
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector

import craft
from craft import *

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [os.path.join(os.path.dirname(__file__), "test")]
OUT, ONLY = args[0], args[1:]
os.makedirs(OUT, exist_ok=True)
DUSK = direction(25, 14)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24
    return coll("scene")


def ground(c, material="floor", size=30):
    if material not in bpy.data.materials:
        pbr(material, (.24, .22, .19), (.15, .14, .12), .85, bump=.5, pit=.9)
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * size, (v - .5) * size, 0), 1, 1, material)
    return b.obj("ground", c)


def dusk(c, **kw):
    sky(toward=DUSK), sun(c, 25, 14, **kw)


def terrain_strata(c):
    strata("rock", top=(.10, .13, .04))
    o = terrain("hills", c, "rock", 80, 220, 22, 26, 3, layers=8)
    z = [v.co.z for v in o.data.vertices]
    assert max(z) - min(z) > 8 and all(map(math.isfinite, z))
    sky(toward=direction(-60, 20)), sun(c, -60, 20, 7, (1, .7, .45))
    camera("cam", c, (0, -52, 26), (0, 0, 7), 32, fstop=8)


def sdf_boolean_displace(c):
    pbr("stone", (.33, .32, .29), (.2, .195, .18), .93, size=1.1, bump=.7, grain=13, pit=1, cracks=.6, moss=.6)
    ground(c), dusk(c)
    b, r = Build(), random.Random(4)
    for _ in range(7):
        b.ball((r.gauss(-2.2, .5), r.gauss(0, .4), r.uniform(.2, 1.2)), r.uniform(.45, .8), "stone", r.uniform(.8, 1.4))
    sdf_blend(b.obj("rock", c), .06, 2, .14, 1.8)
    b = Build()
    b.box((2, 0, 1.1), (2.6, .7, 2.2), "stone", .08)
    wall = b.obj("wall", c)
    b = Build()
    b.lathe([(.001, -1), (.75, -1), (.75, 1), (.001, 1)], "stone", T((2, 0, 1.15)) @ Rx(math.pi / 2), 40)
    n = len(wall.data.polygons)
    assert len(cut(wall, b.obj("cutter", c)).data.polygons) != n
    b = Build()
    b.ball((0, -1.2, .4), .45, "stone", 1, 48)
    o = b.obj("bump", c)
    a = o.data.vertices[30].co.copy()
    displace(o, .1, 3)
    assert (o.data.vertices[30].co - a).length > 0
    camera("cam", c, (0, -7.5, 2.2), (0, 0, .9), 38)


def city_rooms(c):
    pbr("brick", (.34, .13, .08), (.22, .08, .05), .85, pattern=blocks(.42, .14, "wall"), streak=.5, bump=.5)
    pbr("plaster", (.62, .56, .46), (.48, .42, .34), .92, streak=.7, cracks=.8, chips=.3, bump=.4)
    pbr("trim", (.10, .085, .07), (.06, .05, .04), .6, chips=.5, bump=.3)
    pbr("road", (.10, .10, .11), (.06, .06, .065), .5, bump=.4, pit=.9)
    rooms("rooms")
    ground(c, "road", 160)
    assert len(city(c, 3, 5, wall=("brick", "plaster"))) == 15
    sky(((0, (.30, .20, .22)), (.12, (.12, .13, .24)), (1, (.01, .015, .05))), power=.8)
    camera("cam", c, (9, -9, 4.4), (4.5, 0, 4.2), 24, fstop=8)
    return dict(exposure=.6)


def tree_wind(c):
    pbr("bark", (.12, .08, .05), (.06, .042, .028), .9, size=5, bump=.9)
    pbr("blade", (.09, .15, .025), (.05, .09, .016), .6, bump=0, dirt=0, trans=.4)
    pbr("soil", (.10, .085, .05), (.06, .05, .03), .95, bump=.7)
    leaf("leaf", (.10, .20, .02), (.22, .24, .03))
    g = ground(c, "soil", 16)
    o, tips = tree("tree", c, "bark", seed=5)
    assert len(tips) > 200
    r = random.Random(1)
    pts = [(p, tuple(Vector(d).to_track_quat("Z", "Y").to_euler()), r.uniform(.7, 1.2)) for p, d in tips]
    group = scatter_group("leaves", twig("twig", c, "leaf"), .12)
    leaves = scatter("leaves", pts, group, c)
    scatter("grass", ground_points(g, 9000, 2), scatter_group("grass", blades("tuft", c, "blade"), .15), c)

    def where(f):
        bpy.context.scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        return [i.matrix_world.to_euler().x for i in dg.object_instances if i.is_instance and i.parent.original == leaves][:50]
    a, b = where(1), where(30)
    assert len(a) == 50 and max(abs(x - y) for x, y in zip(a, b)) > .005, "wind does not move the leaves"
    dusk(c, energy=8), camera("cam", c, (0, -11, 2.2), (0, 0, 3.2), 32)


def firs_waterfall(c):
    strata("cliff", ((.30, .27, .24), (.40, .36, .31), (.22, .20, .18)), 1.6, top=(.09, .13, .04))
    pbr("bark", (.12, .08, .05), (.06, .042, .028), .9, size=5, bump=.9)
    needles("needle", (.030, .075, .022), (.075, .125, .035)), water()

    def shape(x, y, h):
        k = min(1, max(0, (y - 4 - noise.noise(Vector((x * .3, 0, 1))) * 1.5) / 1.6))
        return -1.5 + k * (10 + h * .25 - 1.0 * max(0, 1 - abs(x) / 1.6))
    land = displace(terrain("land", c, "cliff", 60, 240, 10, 20, 2, 7, shape), .7, .45, 6, 2.6)
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * 60, v * 36 - 30, 0), 1, 1, "water")
    b.obj("pool", c)
    waterfall(c, (0, 4.6, 8.6), 8.7, 2.4, 1.5)
    g = scatter_group("firs", fir("fir", c, "bark", "needle"), .02)
    pts = ground_points(land, 900, 1, .6, lambda p: p.y > 7 and p.z > 5, (.6, 1.2))
    assert len(pts) > 60
    scatter("forest", pts, g, c)
    sky(toward=direction(-130, 24)), sun(c, -130, 24, 5, (1, .72, .5)), camera("cam", c, (-3, -15, 2.4), (0, 4, 6), 24, fstop=8)


def cliff_surf(c):
    strata("cliff", ((.30, .25, .20), (.40, .34, .27), (.20, .165, .135)), 2.5, top=(.08, .12, .04))
    sea()

    w = Build()
    w.sheet(lambda u, v: ((u - .5) * 44, 3 + math.sin((u - .5) * 14) * 1.6 + (1.5 * v if v < .8 else 1.2 + (v - .8) * 90), -2 + 12 * min(1, v / .8)), 380, 170, "cliff")
    land = w.obj("land", c)
    before = np.array([v.co for v in land.data.vertices])
    fracture(land)
    assert .05 < np.abs(np.array([v.co for v in land.data.vertices]) - before).max() < 3
    for i, x in enumerate((-6, -2.5, 3, 7)):
        b = Build()
        b.ball((x, -1.2 + i % 2, 0), 1.1 + .3 * (i % 3), "cliff", .7, 5)
        fracture(sdf_blend(b.obj(f"rock {i}", c), .10, 1, .3, .8), ((.9, .3), (.35, .08)), 1, i)
    ocean("sea", c, "sea", 40, 6, .5, 3, 10)
    toward = direction(-140, 16)
    sky(toward=toward, clouds=.6), sun(c, -140, 16, 5, (1, .62, .38)), camera("cam", c, (-5, -19, 4.5), (0, 3, 4.2), 26, fstop=8)


def framing(c):
    """A tall subject and a camera that would cut it off: fit() and mood() must give a picture that review() accepts, for every mood."""
    pbr("paint", (.8, .76, .68), (.6, .55, .48), .8, streak=.6), pbr("land", (.16, .2, .08), (.12, .12, .07), .95)
    b = Build()
    b.lathe([(1.6, 0), (1.1, 12), (1.5, 12.1), (.9, 14), (.001, 15)], "paint", n=32)
    tower = b.obj("tower", c)
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * 200, (v - .5) * 200, 0), 2, 2, "land")
    b.obj("land", c)
    cam = camera("cam", c, (0, -9, 1.7), (0, 0, 4), 35, fstop=8)
    s, p = bpy.context.scene, os.path.join(OUT, "framing-check.png")
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples = 180, 320, 24
    mood(c, "golden"), shoot(p)
    b = Build()
    b.box((0, 60, 1), (2, 2, 2), "paint")
    behind = b.obj("behind", c)
    b = Build()
    b.box((0, 0, 0), (1, 1, 1), "paint")
    lump = b.obj("lump", c, T(bpy.context.scene.camera.location))
    bpy.context.view_layer.update()
    assert any("CAMERA BLOCKED" in x for x in review(p, tower))
    bpy.data.objects.remove(lump)
    bpy.context.view_layer.update()
    said = review(p, tower, also=[behind, bpy.data.objects["land"]])
    assert any("CUT OFF" in x for x in said) and [x for x in said if "NOT SEEN" in x][0].startswith("NOT SEEN: behind") and sum("NOT SEEN" in x for x in said) == 1, said
    fit(cam, tower)
    for when in MOODS:
        for o in [o for o in c.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(o)
        mood(c, when), shoot(p)
        found = review(p, tower)
        assert not found, (when, found)
    os.remove(p)
    mood(c, "golden")


def rainy_street(c):
    wet("asphalt"), wet("paving", (.085, .082, .08), (.055, .054, .055), .3, blocks(.6, .3, "floor"))
    pbr("wood", (.16, .07, .03), (.08, .035, .016), .7, wood=1), pbr("sign", (.9, .3, .2), (.8, .2, .12), .6, glow=3, glow_col=(1, .2, .1))
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * 16, v * 7 - 5, 0), 1, 1, "asphalt"), b.box((0, 3, .06), (16, 2, .12), "paving", .02), b.box((0, 4.2, 2), (7, .3, 4), "wood", .02)
    b.obj("street", c)
    letters("OPEN LATE", c, "sign", T((0, 3.95, 2.6)), .8)
    fire("lamp", c, (2.6, 3, 2.6), 2200, 220, .15, 0)
    a, d = vapor(c, (-2, 3, .2), 1.6, .15), vapor(c, (1, 3, .2), 1.6, .15)
    assert a.data.materials[0] != d.data.materials[0] and d.data.materials[0] is not None and a.data.materials[0] is not None
    drops = rain(c, (-6, -4, 0), (6, 2, 5), 2500)
    s, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()

    def low():
        return sorted(i.matrix_world.translation.z for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.parent and i.parent.original == drops)
    s.frame_set(1)
    one = low()
    s.frame_set(5)
    two = low()
    assert len(one) == 2500 and one != two and one[0] >= 0 and two[-1] <= 5
    camera("cam", c, (0, -7, 1.5), (0, 3, 1.7), 30, fstop=8), mood(c, "night")


def materials_worn(c):
    ground(c)
    kinds = [pbr("paint", (.42, .022, .014), (.27, .014, .01), .6, chips=.8, wood=.6, streak=.4, coat=.1, bump=.4),
             pbr("oak", (.20, .095, .042), (.10, .045, .02), .75, wood=1, bump=.45),
             pbr("granite", (.33, .32, .29), (.2, .195, .18), .9, pit=1, cracks=.6, moss=.7, bump=.6),
             pbr("bronze", (.75, .42, .16), (.45, .24, .09), .4, metal=1, chips=.5, under=(.05, .16, .12), bump=.3),
             pbr("jade", (.10, .42, .26), (.20, .50, .34), .25, sss=.8, coat=.5, bump=.05, pit=.2, dirt=.4),
             pbr("paper", (.86, .74, .5), (.78, .62, .38), .9, trans=.4, fibre=.7, bump=.2)]
    for i, m in enumerate(kinds):
        b = Build()
        x = (i - 2.5) * 1.25
        b.ball((x, 0, .62), .52, m.name, 1, 48), b.box((x, 0, .06), (.8, .8, .12), m.name, .03)
        b.obj(m.name, c)
    dusk(c, energy=5), aim(lamp("fill", "AREA", c, (-3, -5, 4), 260, (.85, .9, 1), 3), (3, 5, -3.5))
    camera("cam", c, (0, -8.5, 2.2), (0, 0, .55), 42)


def water_flow(c):
    pbr("bed", (.20, .19, .13), (.10, .11, .08), .9, size=1.2, bump=.8, caustic=7)
    pbr("bank", (.32, .30, .27), (.2, .19, .17), .85, moss=.8, bump=.7, pattern=blocks(1.1, .4, "wall"), caustic=4)
    water()
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * 6, v * 24 - 6, -.9), 1, 1, "bed")
    for s in (-1, 1):
        b.box((s * 3.6, 6, -.2), (1.2, 24, 2), "bank", .06)
    r = random.Random(1)
    for _ in range(60):
        b.ball((r.uniform(-2.7, 2.7), r.uniform(-5, 14), -.85), r.uniform(.08, .3), "bank", .6)
    b.obj("canal", c)
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * 6, v * 24 - 6, 0), 20, 60, "water")
    o = b.obj("water", c)
    set_flow(o, lambda x, y: (0, -.5 * (1 - (x / 3) ** 2)))
    s = sun(c, 35, 32, 6)
    s.data.cycles.is_caustics_light = True
    bpy.data.objects["canal"].cycles.is_caustics_receiver = o.cycles.is_caustics_caster = True
    sky(toward=direction(35, 32)), camera("cam", c, (0, -5.5, 1.9), (0, 3, -.2), 26, fstop=8)


def ocean_waves(c):
    sea()
    o = ocean("ocean", c, "sea", 40, 11, 1.6)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    assert "foam" in me.attributes and len(me.vertices) > 5000
    dusk(c), camera("cam", c, (20, -4, 4.2), (24, 30, .5), 30, fstop=8)


def fire_moon(c):
    pbr("wall", (.55, .50, .42), (.42, .37, .30), .92, cracks=.7, streak=.6, bump=.5)
    pbr("wax", (.9, .8, .6), (.8, .7, .5), .5, sss=.6, bump=.05, glow=.6, glow_col=(1, .4, .1))
    ground(c)
    b = Build()
    b.box((0, 1.6, 1.5), (12, .4, 3), "wall", .05)
    b.obj("wall", c)
    ls = []
    for i, k in enumerate((1500, 1900, 2700, 4000, 6500)):
        b = Build()
        x = (i - 2) * 1.7
        b.lathe([(.001, 0), (.09, 0), (.09, .5), (.001, .5)], "wax", T((x, .6, 0)))
        b.obj("candle", c)
        ls.append(fire(f"fire {k}", c, (x, .6, .68), k, 28, .05, seed=i))
    e = []
    for f in range(1, 40):
        bpy.context.scene.frame_set(f)
        e.append(ls[0].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.energy)
    assert 20 < min(e) < max(e) < 37 and max(e) - min(e) > 5, "no flicker"
    sky(((0, (.03, .05, .10)), (1, (.004, .008, .03))), stars=30, power=.6), moon(c)
    camera("cam", c, (0, -7.5, 1.8), (0, 1, 1.0), 34)
    return dict(exposure=.5)


def fog_godrays(c):
    pbr("pillar", (.34, .30, .25), (.22, .19, .16), .9, cracks=.5, bump=.6, pit=.9)
    ground(c, size=60)
    b = Build()
    for i in range(5):
        for s in (-1, 1):
            b.lathe([(.5, 0), (.5, .3), (.34, .4), (.3, 5), (.5, 5.3), (.5, 5.6)], "pillar", T((s * 2.6, i * 3.4, 0)), 24)
    b.obj("pillars", c)
    sky(((0, (.20, .15, .14)), (1, (.03, .04, .08))), power=.35)
    mist(c, (-20, -9, 0), (20, 30, 12), .05, 5)
    shaft(c, (10, 26, 15), (-1, 5, 0), 3e5, 40)
    camera("cam", c, (0, -8, 1.7), (0, 6, 2.6), 28, fstop=8)
    return dict(exposure=.8)


def cloud_bank(c):
    d = direction(50, 16)
    sky(toward=d), sun(c, 50, 16, 9)
    clouds(c, (-420, 200, 60), (420, 560, 178))
    camera("cam", c, (0, 0, 2), (0, 300, 105), 28, fstop=16)


def vapor_haze_embers(c):
    pbr("iron", (.06, .055, .05), (.03, .028, .026), .6, metal=.8, chips=.6, under=(.16, .06, .025), bump=.4)
    pbr("tiles", (.5, .16, .08), (.36, .1, .05), .8, pattern=blocks(.6, .3, "wall"), bump=.5)
    pbr("ember", (1, .4, .1), (1, .3, .05), .5, bump=0, dirt=0, glow=30, glow_col=(1, .35, .08))
    ground(c)
    b = Build()
    b.box((0, 2.5, 2), (9, .3, 4), "tiles", .04)
    for x in (-1.4, 1.4):
        b.lathe([(.2, 0), (.42, .3), (.5, .7), (.46, .75), (.4, .5), (.001, .45)], "iron", T((x, 0, 0)), 28)
    b.ball((1.4, 0, .55), .3, "ember", .4)
    b.obj("pots", c)
    vapor(c, (-1.4, 0, .6), 2.4, .3)
    haze(c, (1.4, -.6, .7), 1.6, 2.4)
    fire("fire", c, (1.4, 0, 1.0), 1900, 120, .2)
    b = Build()
    b.ball((0, 0, 0), .014, "ember", 1, 6)
    e = b.obj("spark", c, T((0, -50, 0)))
    o = embers("embers", c, (1.4, 0, .75), e)
    for f in range(1, 31):
        bpy.context.scene.frame_set(f)
    live = [p for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).particle_systems[0].particles if p.alive_state == "ALIVE"]
    assert len(live) > 40 and max(p.location.z for p in live) > 1.2, "sparks do not rise"
    dusk(c, energy=2), camera("cam", c, (0, -6.5, 1.7), (0, 0, 1.35), 36)


def lens_finish(c):
    pbr("brass", (.85, .55, .2), (.6, .36, .12), .35, metal=1, chips=.4, under=(.06, .04, .02), bump=.3)
    pbr("glow", (1, .6, .2), (1, .5, .15), .5, bump=0, dirt=0, glow=60, glow_col=(1, .5, .16))
    ground(c, size=80)
    b, r = Build(), random.Random(2)
    b.lathe([(.3, 0), (.34, .06), (.1, .16), (.08, .7), (.22, .85), (.26, 1.1), (.001, 1.2)], "brass", n=36)
    for _ in range(45):
        b.ball((r.uniform(-7, 7), r.uniform(6, 22), r.uniform(.3, 5)), .05, "glow", 1, 8)
    b.obj("props", c)
    sky(((0, (.05, .06, .12)), (1, (.006, .01, .03)))), aim(lamp("key", "AREA", c, (-2, -2, 3), 120, (1, .75, .5), 1), (2, 2, -2.3))
    camera("cam", c, (0, -3.4, 1.1), (0, 0, .75), 60, fstop=.8, squeeze=2)
    adapt([(1, 0), (48, 1)])
    s = bpy.context.scene
    s.frame_set(48)
    assert abs(s.view_settings.exposure - 1) < .01
    s.frame_set(12)
    return dict(streak=.5)


def eevee_reflections(c):
    """Screen-space ray tracing and a planar probe: EEVEE needs both asked for."""
    materials_worn(c)
    pbr("wet", (.05, .05, .055), (.03, .03, .035), .22, bump=.05, dirt=0)
    bpy.data.objects["ground"].data.materials[0] = bpy.data.materials["wet"]
    s = bpy.context.scene
    names = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for n in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            s.render.engine = n
            break
        except TypeError:
            continue
    assert "EEVEE" in s.render.engine, names
    s.eevee.use_raytracing = True
    bpy.ops.object.lightprobe_add(type="PLANE", location=(0, 0, .01))
    bpy.context.object.scale = (6, 6, 1)
    return dict(eevee=True)


def main():
    todo = [terrain_strata, sdf_boolean_displace, city_rooms, tree_wind, firs_waterfall, cliff_surf, framing, rainy_street, materials_worn, water_flow, ocean_waves, fire_moon, fog_godrays, cloud_bank, vapor_haze_embers, lens_finish, eevee_reflections]
    bad = []
    for f in todo:
        if ONLY and f.__name__ not in ONLY:
            continue
        t = time.time()
        try:
            c = fresh()
            kw = f(c) or {}
            s = bpy.context.scene
            if kw.pop("eevee", False):
                s.render.resolution_x, s.render.resolution_y = 640, 360
                s.view_settings.view_transform = "AgX"
            else:
                streak = kw.pop("streak", 0)
                cycles(48, 640, 360, **kw)
                finish(DUSK if f in (sdf_boolean_displace, tree_wind) else None, streak=streak)
            path = shoot(os.path.join(OUT, f.__name__ + ".png"))
            im = bpy.data.images.load(path)
            px = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(px)
            lum = px.reshape(-1, 4)[:, :3].mean(1)
            assert .01 < lum.mean() < .95 and lum.std() > .01, f"picture is empty: mean {lum.mean():.3f}"
            print(f"PASS {f.__name__} {time.time() - t:.1f}s")
        except Exception:
            bad.append(f.__name__)
            print(f"FAIL {f.__name__}\n{traceback.format_exc()}")
    print("ALL PASSED" if not bad else f"FAILED: {bad}")
    sys.stdout.flush()
    os._exit(1 if bad else 0)


main()
