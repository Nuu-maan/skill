"""3d-craft: a Blender toolkit. Every function was run in Blender 5.3.1 by test_craft.py.

    import sys; sys.path.insert(0, r"<this folder>"); import craft; from craft import *

Metres, Z up. Materials are looked up by name, so make them (pbr and friends) before the meshes that use them.
Shader noise reads world position by default: one material fits any object without UVs.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

T = Matrix.Translation


def Rx(a): return Matrix.Rotation(a, 4, "X")
def Ry(a): return Matrix.Rotation(a, 4, "Y")
def Rz(a): return Matrix.Rotation(a, 4, "Z")


def coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def nd(nt, kind, ins=None, **props):
    n = nt.nodes.new(kind)
    for k, v in props.items():
        setattr(n, k, v)
    for k, v in (ins or {}).items():
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, n.inputs[k])
        else:
            n.inputs[k].default_value = v
    return n


def ma(nt, op, a, b=0.0, c=0.0, clamp=False):
    return nd(nt, "ShaderNodeMath", {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]


def vm(nt, op, a, b=(0, 0, 0)):
    return nd(nt, "ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[0]


def scale(nt, v, s):
    n = nd(nt, "ShaderNodeVectorMath", {0: v}, operation="SCALE")
    k = n.inputs["Scale"]
    if isinstance(s, bpy.types.NodeSocket):
        nt.links.new(s, k)
    else:
        k.default_value = s
    return n.outputs[0]


def mix(nt, f, a, b, blend="MIX"):
    n = nd(nt, "ShaderNodeMix", data_type="RGBA", blend_type=blend)
    for i, v in ((0, f), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v if i == 0 or len(v) == 4 else (*v, 1)
    return n.outputs[2]


def tex(nt, vec, s, detail=5, rough=.55, dist=0.0):
    return nd(nt, "ShaderNodeTexNoise", {"Vector": vec, "Scale": s, "Detail": detail, "Roughness": rough, "Distortion": dist}).outputs[0]


def rng(nt, v, a, b, c=0.0, d=1.0):
    return nd(nt, "ShaderNodeMapRange", {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type="SMOOTHSTEP").outputs[0]


def seconds(nt):
    """Scene time in seconds, inside a shader."""
    n = nt.nodes.new("ShaderNodeValue")
    n.outputs[0].driver_add("default_value").driver.expression = "frame/24"
    return n.outputs[0]


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt


def unused(name):
    """A free material name, so a second mist, steam or haze never replaces the first."""
    n, k = name, 1
    while n in bpy.data.materials:
        k += 1
        n = f"{name} {k}"
    return n


def pbr(name, a, b, rough=.6, metal=0, size=1.5, bump=.25, grain=9, dirt=.7, streak=0, moss=0,
        local=False, pattern=None, sss=0, coat=0, glow=0, glow_col=None, trans=0, caustic=0,
        pit=.5, chips=0, under=(.10, .062, .04), cracks=0, wood=0, fibre=0):
    """Weathered PBR material: two-tone noise, rain streaks, moss, dirt from ambient occlusion, bump.
    pit: fine tooth of the surface. chips: paint worn off down to `under`. cracks: hairlines. wood: grain. fibre: paper strands.
    caustic: strength of the moving light webs, 1 at dusk, about 12 in full sun."""
    m, nt = new_mat(name)
    geo = nd(nt, "ShaderNodeNewGeometry")
    P = nd(nt, "ShaderNodeTexCoord").outputs["Object"] if local else geo.outputs["Position"]
    big = tex(nt, P, size)
    col = mix(nt, rng(nt, big, .35, .65), a, b)
    fine = tex(nt, P, 5.2 * grain, 3, .7)
    stain = tex(nt, P, size * .43 + .2, 5, .65, 1.1)
    if pit:
        tone = ma(nt, "ADD", ma(nt, "MULTIPLY", rng(nt, stain, .3, .7, .62, 1.22), 1), ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", fine, .5), 1.1 * pit))
        col = mix(nt, 1, col, nd(nt, "ShaderNodeCombineColor", {0: tone, 1: tone, 2: tone}).outputs[0], "MULTIPLY")
    height = ma(nt, "ADD", ma(nt, "MULTIPLY", tex(nt, P, grain, 6), .5), big)
    height = ma(nt, "ADD", height, ma(nt, "MULTIPLY", fine, .55 * pit))
    roughness = ma(nt, "ADD", rough - .16, ma(nt, "ADD", ma(nt, "MULTIPLY", stain, .34), ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", fine, .5), .5 * pit)))
    if wood:
        g = tex(nt, vm(nt, "MULTIPLY", P, (17, 17, .8)), 1.0, 5, .62, .5)
        line = rng(nt, ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", g, .5)), .075, .0)
        col = mix(nt, ma(nt, "MULTIPLY", line, .62 * wood), col, tuple(c * .28 for c in b))
        height = ma(nt, "SUBTRACT", height, ma(nt, "MULTIPLY", line, .7 * wood))
        roughness = ma(nt, "ADD", roughness, ma(nt, "MULTIPLY", line, .22))
    if pattern:
        gap, shade = pattern(nt, P, geo)
        col = mix(nt, ma(nt, "MULTIPLY", shade, .55), col, tuple(c * .45 for c in a))
        col = mix(nt, gap, tuple(c * .22 for c in a), col)
        height = ma(nt, "ADD", ma(nt, "MULTIPLY", gap, 1.6), ma(nt, "MULTIPLY", height, .8))
    z = nd(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs[2]
    if cracks:
        w = vm(nt, "ADD", P, scale(nt, nd(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": 3.5, "Detail": 4}).outputs[1], .35))
        e = nd(nt, "ShaderNodeTexVoronoi", {"Vector": w, "Scale": 1.15}, feature="DISTANCE_TO_EDGE").outputs[0]
        k = ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", rng(nt, e, .016, .0), rng(nt, tex(nt, P, .8, 3), .46, .60)), cracks)
        col = mix(nt, ma(nt, "MULTIPLY", k, .8), col, tuple(c * .2 for c in b))
        height = ma(nt, "SUBTRACT", height, ma(nt, "MULTIPLY", k, 1.4))
    if streak:
        s = tex(nt, vm(nt, "MULTIPLY", P, (2.6, 2.6, .22)), 1.6, 6)
        col = mix(nt, ma(nt, "MULTIPLY", rng(nt, s, .5, .72), streak), col, (.12, .115, .1))
    if moss:
        g = ma(nt, "MULTIPLY", rng(nt, tex(nt, P, 1.9, 7, .65), .42, .62), rng(nt, z, 2.6, .1))
        col = mix(nt, ma(nt, "MULTIPLY", g, moss), col, (.045, .085, .02))
        roughness = ma(nt, "ADD", roughness, ma(nt, "MULTIPLY", g, .3 * moss))
    metalness, coated = metal, coat
    if chips:
        n = ma(nt, "ADD", ma(nt, "MULTIPLY", tex(nt, P, 5.5, 8, .72), .7), ma(nt, "MULTIPLY", tex(nt, P, 1.3, 2), .3))
        k = rng(nt, n, .60 - .09 * chips, .63 - .09 * chips)
        col = mix(nt, ma(nt, "MULTIPLY", k, .9), col, under)
        height = ma(nt, "SUBTRACT", height, ma(nt, "MULTIPLY", k, .8))
        roughness = ma(nt, "ADD", roughness, ma(nt, "MULTIPLY", k, .4))
        keep = ma(nt, "SUBTRACT", 1, k)
        metalness, coated = ma(nt, "MULTIPLY", keep, metal), ma(nt, "MULTIPLY", keep, coat)
    if fibre:
        f = tex(nt, vm(nt, "MULTIPLY", P, (22, 22, 5)), 1.4, 5, .7, .9)
        col = mix(nt, ma(nt, "MULTIPLY", rng(nt, f, .42, .62), .55 * fibre), col, tuple(c * .38 for c in a))
        height = ma(nt, "ADD", height, ma(nt, "MULTIPLY", f, .8 * fibre))
    if dirt:
        ao = nd(nt, "ShaderNodeAmbientOcclusion", {"Distance": .5}, samples=4).outputs["AO"]
        col = mix(nt, ma(nt, "MULTIPLY", rng(nt, ma(nt, "ADD", ao, ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", stain, .5), .5)), .92, .25), dirt), col, tuple(c * .14 for c in b))
    bs = nd(nt, "ShaderNodeBsdfPrincipled", {
        "Base Color": col, "Metallic": metalness, "Roughness": ma(nt, "MAXIMUM", roughness, .08, clamp=True),
        "Subsurface Weight": sss, "Coat Weight": coated, "Coat Roughness": .3,
        "Normal": nd(nt, "ShaderNodeBump", {"Strength": bump, "Distance": .03, "Height": height}).outputs[0]})
    if sss:
        bs.inputs["Subsurface Radius"].default_value = (.12, .05, .03)
    if glow:
        bs.inputs["Emission Color"].default_value = (*(glow_col or a), 1)
        bs.inputs["Emission Strength"].default_value = glow
        if fibre:
            f2 = nd(nt, "ShaderNodeLayerWeight").outputs["Facing"]
            e = ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", 1.42, ma(nt, "MULTIPLY", f2, 1.36)), glow) if fibre == 1 else glow
            nt.links.new(ma(nt, "MULTIPLY", rng(nt, f, .30, .68, 1.18, .60), e), bs.inputs["Emission Strength"])
    if caustic:
        t = seconds(nt)
        w = vm(nt, "ADD", P, scale(nt, nd(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": .8, "W": ma(nt, "MULTIPLY", t, .35)}, noise_dimensions="4D").outputs[1], .7))
        web = nd(nt, "ShaderNodeTexVoronoi", {"Vector": w, "W": ma(nt, "MULTIPLY", t, .5), "Scale": 4.2},
                 voronoi_dimensions="4D", feature="DISTANCE_TO_EDGE").outputs[0]
        web = ma(nt, "MULTIPLY", ma(nt, "POWER", rng(nt, web, .3, 0), 2), rng(nt, tex(nt, P, .55, 2), .42, .68))
        k = ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", web, rng(nt, z, 1.15, .0)), .045 * caustic)
        nt.links.new(k, bs.inputs["Emission Strength"])
        bs.inputs["Emission Color"].default_value = (1, .62, .33, 1)
    sh = bs.outputs[0]
    if trans:
        tr = nd(nt, "ShaderNodeBsdfTranslucent", {0: col}).outputs[0]
        sh = nd(nt, "ShaderNodeMixShader", {0: trans, 1: sh, 2: tr}).outputs[0]
    nt.links.new(sh, nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    m.diffuse_color = (*a, 1)
    return m

def blocks(w, h, plane):
    """Stone courses. plane 'wall' maps along the canal and up, 'floor' maps flat."""
    def f(nt, P, geo):
        s = nd(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs
        if plane == "wall":
            v = nd(nt, "ShaderNodeCombineXYZ", {0: ma(nt, "ADD", s[0], s[1]), 1: s[2]}).outputs[0]
        else:
            v = P
        v = vm(nt, "ADD", v, scale(nt, nd(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": 2.5}).outputs[1], .06))
        n = nd(nt, "ShaderNodeTexBrick", {"Vector": v, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (0, 0, 0, 1),
                                          "Scale": 1, "Mortar Size": .025, "Mortar Smooth": .7, "Brick Width": w, "Row Height": h})
        return ma(nt, "SUBTRACT", 1, n.outputs[1]), n.outputs[0]
    return f


def cobbles(nt, P, geo):
    v = vm(nt, "MULTIPLY", P, (1, 1, 0))
    e = nd(nt, "ShaderNodeTexVoronoi", {"Vector": v, "Scale": 2.6, "Randomness": .75}, feature="DISTANCE_TO_EDGE").outputs[0]
    c = nd(nt, "ShaderNodeTexVoronoi", {"Vector": v, "Scale": 2.6, "Randomness": .75}).outputs[1]
    return rng(nt, e, .01, .13), nd(nt, "ShaderNodeSeparateColor", {0: c}).outputs[0]
