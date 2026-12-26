"""Worked example: a fishing hut on a mountain lake at blue hour. The order of the calls is the order of work in SKILL.md.

    blender -b --factory-startup --python example.py -- <picture.png> [plain] [quick]

`plain` builds the same shapes with flat colours, a default sun and no air or finish, to show what the recipes add.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

from craft import *

args = sys.argv[sys.argv.index("--") + 1:]
PLAIN, QUICK = "plain" in args, "quick" in args
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 24
c, r = coll("lake hut"), random.Random(3)


def flat(name, col, *a, **k):
    m, nt = new_mat(name)
    nt.links.new(nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*col, 1), "Roughness": .5}).outputs[0], nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


M = flat if PLAIN else pbr
M("plank", (.17, .10, .055), (.09, .052, .03), .8, wood=1, streak=.6, bump=.5, moss=.3)
M("roof", (.075, .070, .068), (.12, .105, .09), .9, moss=.0, bump=.8, pit=1, pattern=blocks(.34, .22, "floor"))
M("stone", (.30, .29, .27), (.18, .175, .165), .92, moss=.8, pit=1, cracks=.4, bump=.7)
M("bark", (.10, .07, .045), (.05, .036, .024), .9, size=5, bump=.9)
M("blade", (.10, .15, .035), (.05, .085, .02), .6, bump=0, dirt=0, trans=.4)
M("iron", (.05, .046, .042), (.03, .028, .026), .55, metal=.8, chips=.5, under=(.16, .06, .025), bump=.3)
M("paper", (.9, .62, .3), (.8, .5, .2), .9, fibre=1, trans=.4, glow=2.2, glow_col=(1, .36, .08), bump=.1)
if PLAIN:
    flat("land", (.30, .28, .20)), flat("water", (.10, .22, .30)), flat("rooms", (.9, .75, .4)), flat("needle", (.05, .22, .05)), flat("petal", (.6, .25, .6))
else:
    strata("land", ((.125, .112, .10), (.19, .17, .15), (.075, .07, .065), (.23, .20, .17)), 1.4, top=(.075, .10, .035))
    water("water", (.42, .62, .62), 1.1, .16), rooms("rooms", 1.5, 1.25, 3, 1, power=3.2), needles("needle", (.045, .105, .035), (.11, .17, .05)), pbr("petal", (.42, .16, .62), (.78, .34, .62), .6, sss=.4, trans=.4, bump=0, dirt=0)


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def shape(x, y, h):
    d = min(math.hypot(x / 27, (y + 9) / 19), math.hypot((x - 17) / 9, (y - 3) / 8))
    bank = smooth(.80, 1.18, d + .10 * noise.noise(Vector((x * .13, y * .13, 2))))
    z = -2.2 + (2.9 + h * (.05 + 1.0 * smooth(16, 46, y))) * bank
    z = max(z, 1.55 - .55 * max(0, y + 28 + .10 * (x + 3)) ** 2 - .02 * max(0, abs(x + 3) - 4) ** 2 - .4 * max(0, -34 - y))
    face = y - 10 - 1.6 * noise.noise(Vector((x * .28, h * .2, 7))) - .7 * noise.noise(Vector((x * .9, h * .5, 3)))
    cliff = smooth(0, 1.7, face) * smooth(10, 13, x) * smooth(37, 31, x)
    return max(z, -2.2 + cliff * (12.6 + 1.1 * noise.noise(Vector((x * .35, y * .35, 1))) - 1.6 * smooth(1.9, .9, abs(x - 18))))


land = terrain("land", c, "land", 130, 340, 30, 30, 11, layers=9, shape=shape)
displace(land, .75, .42, 6, 2.6)
b = Build()
b.sheet(lambda u, v: ((u - .5) * 70, -34 + v * 54, 0), 1, 1, "water")
b.obj("lake", c)

H = T((5.5, 5.0, 0)) @ Rz(math.radians(-16))
b = Build()
b.M = H
for x in (-2.7, 0, 2.7):
    for y in (-2.4, 0, 2.6):
        b.tube([(x, y, -2.4), (x + r.gauss(0, .03), y, 1.0)], [.12, .10], "plank")
for i in range(24):
    b.box((-2.85 + i * .25, .1, 1.0 + r.gauss(0, .006)), (.23, 5.8, .07), "plank", .012)
for i in range(9):
    z = 1.17 + i * .27
    for y in (-1.3, 2.2):
        b.box((0, y + r.gauss(0, .008), z), (4.5, .10, .255), "plank", .015)
    for x in (-2.2, 2.2):
        b.box((x + r.gauss(0, .008), .45, z), (.10, 3.5, .255), "plank", .015)
for s in (-1, 1):
    b.box((0, 0, 0), (5.5, 2.75, .09), "roof", .02, T((0, .45 + s * 1.12, 4.17)) @ Rx(-s * .62))
    for x in (-2.72, 2.72):
        b.box((0, 0, 0), (.09, 2.8, .17), "plank", .015, T((x, .45 + s * 1.12, 4.19)) @ Rx(-s * .62))
for i in range(6):
    for x in (-2.2, 2.2):
        b.box((x, .45, 3.65 + i * .22), (.09, 3.3 - i * .60, .22), "plank", .01)
b.box((1.3, 1.2, 4.7), (.5, .5, 1.5), "stone", .05)
for x, w in ((-1.0, 1.5),):
    for dx, dz, sx, sz in ((-w / 2, 0, .09, 1.4), (w / 2, 0, .09, 1.4), (0, -.66, w + .1, .09), (0, .66, w + .1, .09), (0, 0, .045, 1.3), (0, .1, w, .045)):
        b.box((x + dx, -1.40, 2.35 + dz), (sx, .10, sz), "plank", .01)
b.box((1.1, -1.37, 2.05), (.95, .07, 1.95), "plank", .015), b.ball((.78, -1.43, 2.05), .04, "iron")
for i in range(26):
    b.box((-1.4 + r.gauss(0, .02), -3.0 - i * .27, .92 + r.gauss(0, .008)), (1.35, .24, .06), "plank", .012)
for i in range(4):
    for s in (-1, 1):
        b.tube([(-1.4 + s * .62, -3.4 - i * 2.1, -2.3), (-1.4 + s * .62, -3.4 - i * 2.1, 1.0 + (.75 if i % 2 else .0))], .075, "plank")
b.obj("hut", c)
b = Build()
b.sheet(lambda u, v: (u * 1.5, 0, v * 1.25), 1, 1, "rooms")
b.obj("window", c, H @ T((-1.75, -1.37, 1.72)))

b = Build()
b.M = H
for x, y, s in ((2.35, -2.2, 1), (1.85, -2.5, .85)):
    b.lathe([(.001, 0), (.22, 0), (.27, .3), (.22, .62), (.19, .62), (.19, .55), (.001, .55)], "plank", T((x, y, 1.04)) @ Matrix.Scale(s, 4))
for i in range(3):
    b.box((-2.4, -2.2 + i * .02, 1.14 + i * .22), (.6 - i * .06, .42, .21), "plank", .02, )
b.tube([(2.0, -1.6, 1.05), (2.35, -1.45, 3.2)], .012, "iron"), b.tube([(2.15, -1.6, 1.05), (2.5, -1.45, 3.1)], .012, "iron")
LAMPS = [(-.05, -1.95, 2.95), (-2.02, -5.5, 1.95), (-.78, -9.7, 1.95)]
for p in LAMPS:
    q = Vector(p)
    b.lathe([(.001, -.17), (.09, -.17), (.125, 0), (.09, .17), (.001, .17)], "paper", T(q), 16)
    b.lathe([(.001, .17), (.10, .17), (.02, .25), (.001, .25)], "iron", T(q), 12)
b.tube([(-.05, -1.4, 3.3), (-.05, -1.95, 3.3), (-.05, -1.95, 3.15)], .015, "iron")
b.obj("dressing", c)
b = Build()
for k, s in ((1, 1), (.93, -1)):
    b.sheet(lambda u, v: ((u - .5) * 3.4, math.sin(math.pi * min(1, max(0, u * .94 + .03))) ** .7 * .62 * k * math.cos(v * math.pi), .42 + .22 * abs(2 * u - 1) ** 2.5 - .55 * k * math.sin(v * math.pi) ** .7 * math.sin(math.pi * (u * .94 + .03)) ** .4), 24, 14, "plank", flip=s < 0)
for x in (-.7, .4):
    b.box((x, 0, .34), (.26, 1.0, .05), "plank", .01)
b.obj("boat", c, H @ T((-3.1, -6.6, .0)) @ Rz(1.35))

forest = scatter_group("firs", fir("fir", c, "bark", "needle", 8.5, seed=2), .015)
pts = ground_points(land, 2600, 6, .55, lambda p: p.z > .8 and 9 < p.y < 50 and not (p.y < 13 and 8 < p.x < 38 and p.z < 8) and abs(p.x - 18) > 2.6, (.55, 1.25))
scatter("forest", pts, forest, c)
tuft = scatter_group("grass", blades("tuft", c, "blade", 10, .34), .13)
scatter("grass", ground_points(land, 26000, 4, .8, lambda p: .04 < p.z < 5 and abs(p.x) < 40 and -20 < p.y < 22, (.9, 2.0)), tuft, c)
scatter("near grass", ground_points(land, 500000, 5, .7, lambda p: p.z > .06 and abs(p.x + 3) < 6 and -30.6 < p.y < -24, (.7, 1.5)), tuft, c)
b = Build()
b.tube([(0, 0, 0), (0, 0, .75)], [.008, .004], "blade", 5)
for i in range(70):
    t, a = i / 70, i * 2.4
    b.ball(((.055 * (1 - t) + .008) * math.cos(a), (.055 * (1 - t) + .008) * math.sin(a), .30 + .5 * t), .020 * (1.1 - .6 * t), "petal", 1.2, 6)
lupin = b.obj("lupin", c)
lupin.hide_render = True
spots = [p for p in ground_points(land, 260000, 8, .7, lambda p: p.z > .1 and -31 < p.y < -24 and (math.hypot(p.x + 5.1, p.y + 28.0) < .7 or math.hypot(p.x + .6, p.y + 27.9) < .9), (.7, 1.1))][::2]
scatter("lupins", spots, scatter_group("lupins", lupin, .06), c)
if not PLAIN:
    waterfall(c, (18, 11.3, 8.6), 8.7, 2.6, 1.7)
b = Build()
for x, y, s in ((-9, 6, 1.1), (-8, 7.2, .6), (10.5, 3.2, 1.0), (-10.5, -25.6, .9), (-9.3, -25.2, .5), (3.6, -25.9, .7), (25.5, 7.5, 1.1), (13.5, 7.2, .8)):
    b.ball((x, y, .05), s, "stone", .65, 20)
sdf_blend(b.obj("rocks", c), .07, 2, .16, 1.5)

eye = Vector((-3.6, -31.6, 0))
eye.z = min((v.co for v in land.data.vertices), key=lambda v: (v.xy - eye.xy).length).z + .95
camera("cam", c, eye, (6.0, 4, 3.4), 33, 34, 2.8 if not PLAIN else 16)
if PLAIN:
    sky(((0, (.5, .5, .5)), (1, (.5, .5, .5))), power=.6)
    lamp("sun", "SUN", c, energy=3).rotation_euler = (.7, .2, .5)
    cycles(96, 1280, 720)
else:
    sky(((0, (.34, .25, .27)), (.06, (.24, .22, .31)), (.20, (.095, .125, .25)), (.5, (.030, .050, .135)), (1, (.012, .022, .07))), power=.85, stars=16)
    moon(c, -128, 30, 2.2)
    for i, p in enumerate(LAMPS):
        fire(f"lantern {i}", c, H @ Vector(p), 1900, (60, 45, 40)[i], .1, .2, i)
    fire("window glow", c, H @ Vector((-1.0, -2.1, 2.3)), 2300, 45, .5, .06, 9)
    mist(c, (-60, -26, -.2), (60, 60, 16), .012, 1.6, puff=.10)
    vapor(c, H @ Vector((1.3, 1.2, 5.4)), 4.2, .34, 2.5)
    cycles(160, 1280, 720, 1.0)
    finish(bloom=.16, streak=.12, vignette=.8)
if QUICK:
    bpy.context.scene.render.resolution_percentage, bpy.context.scene.cycles.samples = 60, 48
print("PICTURE", shoot(args[0]))
