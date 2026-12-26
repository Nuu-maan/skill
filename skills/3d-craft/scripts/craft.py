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


IDX = [(i, j, k) for i in range(4) for j in range(4) for k in range(4) if 0 in (i, j, k) or 3 in (i, j, k)]
NUM = {p: n for n, p in enumerate(IDX)}
BOXF = []
for ax in range(3):
    for side in (0, 3):
        for a in range(3):
            for b in range(3):
                q = []
                for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = [0, 0, 0]
                    p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = side, a + da, b + db
                    q.append(NUM[tuple(p)])
                BOXF.append(tuple(q if side else q[::-1]))
GRID = np.array(IDX)


class Build:
    """Collects parts into one mesh. self.M is the current transform."""

    def __init__(self):
        self.v, self.f, self.mi, self.names, self.n = [], [], [], [], 0
        self.M = Matrix()

    def add(self, verts, faces, material, M=Matrix()):
        m = np.array(self.M @ M)
        v = np.asarray(verts, float).reshape(-1, 3)
        self.v.append(v @ m[:3, :3].T + m[:3, 3])
        if material not in self.names:
            self.names.append(material)
        self.f += [tuple(i + self.n for i in q) for q in faces]
        self.mi += [self.names.index(material)] * len(faces)
        self.n += len(v)

    def box(self, c, s, material, r=.03, M=Matrix()):
        """Box with rounded edges."""
        h = np.array(s, float) / 2
        r = min(r, h.min() * .9)
        ax = np.stack([-h, -h + r, h - r, h])
        p = np.stack([ax[GRID[:, i], i] for i in range(3)], 1)
        inner = np.clip(p, -h + r, h - r)
        o = p - inner
        o *= r / np.linalg.norm(o, axis=1, keepdims=True)
        self.add(inner + o, BOXF, material, M @ T(c))

    def lathe(self, prof, material, M=Matrix(), n=20, rib=0):
        a = np.arange(n) * math.tau / n
        k = 1 + rib * (np.arange(n) % 2 * 2 - 1)
        v = [np.stack([r * np.cos(a) * k, r * np.sin(a) * k, np.full(n, z)], 1) for r, z in prof]
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
        self.add(np.concatenate(v), f, material, M)

    def ball(self, c, r, material, sq=1, n=14, M=Matrix()):
        self.lathe([(max(1e-3, r * math.sin(t * math.pi / 8)), -r * sq * math.cos(t * math.pi / 8)) for t in range(9)], material, M @ T(c), n)

    def tube(self, path, rad, material, n=8, M=Matrix()):
        P = [Vector(p) for p in path]
        R = rad if hasattr(rad, "__len__") else [rad] * len(P)
        v, side = [], None
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if side is None:
                side = d.orthogonal().normalized()
            side = (side - d * side.dot(d)).normalized()
            up = d.cross(side)
            v += [p + (side * math.cos(a * math.tau / n) + up * math.sin(a * math.tau / n)) * R[i] for a in range(n)]
        f = [(i * n + a, i * n + (a + 1) % n, (i + 1) * n + (a + 1) % n, (i + 1) * n + a) for i in range(len(P) - 1) for a in range(n)]
        f += [tuple(range(n))[::-1], tuple(range(len(v) - n, len(v)))]
        self.add([tuple(q) for q in v], f, material, M)

    def sheet(self, fn, nu, nv, material, M=Matrix(), flip=False):
        v = [fn(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]
        f = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
        self.add(v, [q[::-1] for q in f] if flip else f, material, M)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(self.v).tolist(), [], self.f)
        for n in self.names:
            me.materials.append(bpy.data.materials[n])
        me.polygons.foreach_set("material_index", self.mi)
        weight_normals(me)
        return me

    def obj(self, name, c, M=Matrix()):
        return place(self.mesh(name), name, c, M)


def weight_normals(me):
    """Area-weighted normals: rounded edges shade smooth, flat faces stay flat."""
    me.shade_smooth()
    n, L = len(me.polygons), len(me.loops)
    no, ar, tot, vi = np.empty(n * 3), np.empty(n), np.empty(n, int), np.empty(L, int)
    me.polygons.foreach_get("normal", no)
    me.polygons.foreach_get("area", ar)
    me.polygons.foreach_get("loop_total", tot)
    me.loops.foreach_get("vertex_index", vi)
    w = np.repeat(no.reshape(-1, 3) * ar[:, None], tot, 0)
    acc = np.zeros((len(me.vertices), 3))
    np.add.at(acc, vi, w)
    acc /= np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12)
    me.normals_split_custom_set_from_vertices(acc.tolist())


def place(me, name, coll, M=Matrix()):
    o = bpy.data.objects.new(name, me)
    o.matrix_world = M
    coll.objects.link(o)
    return o


def scatter_group(name, source, sway=0.0):
    """Instance `source` on points using their rot/size attributes. sway adds a travelling wind field."""
    g = bpy.data.node_groups.get(name)
    if g:
        bpy.data.node_groups.remove(g)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    rot = nd(g, "GeometryNodeInputNamedAttribute", {"Name": "rot"}, data_type="FLOAT_VECTOR").outputs[0]
    size = nd(g, "GeometryNodeInputNamedAttribute", {"Name": "size"}, data_type="FLOAT").outputs[0]
    pts = nd(g, "GeometryNodeMeshToPoints", {0: gi.outputs[0]}).outputs[0]
    if sway:
        t = g.nodes.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        pos = g.nodes.new("GeometryNodeInputPosition").outputs[0]
        drift = nd(g, "ShaderNodeCombineXYZ", {0: ma(g, "MULTIPLY", t, -1.7), 1: ma(g, "MULTIPLY", t, .5)}).outputs[0]
        gust = nd(g, "ShaderNodeTexNoise", {"Vector": vm(g, "ADD", pos, drift), "Scale": .45, "Detail": 3}).outputs[1]
        rot = vm(g, "ADD", rot, scale(g, vm(g, "SUBTRACT", gust, (.5, .5, .5)), sway * 4))
    inst = nd(g, "GeometryNodeInstanceOnPoints", {
        "Points": pts, "Instance": nd(g, "GeometryNodeObjectInfo", {0: source}).outputs["Geometry"],
        "Rotation": nd(g, "FunctionNodeEulerToRotation", {0: rot}).outputs[0], "Scale": size})
    g.links.new(inst.outputs[0], go.inputs[0])
    return g


def scatter(name, points, group, coll, M=Matrix()):
    """points: list of (location, euler, size)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p[0]) for p in points], [], [])
    me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for p in points for c in p[1]])
    me.attributes.new("size", "FLOAT", "POINT").data.foreach_set("value", [p[2] for p in points])
    o = place(me, name, coll, M)
    o.modifiers.new("scatter", "NODES").node_group = group
    return o


def sdf_blend(src, voxel, smooth=2, displace=0.0, freq=1.0):
    """Melt overlapping shapes into one surface through an SDF grid, then noise-displace it.
    Voxels under about .03 can come out empty: build small things ten times larger and scale the object down."""
    g = bpy.data.node_groups.new("sdf", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    grid = nd(g, "GeometryNodeMeshToSDFGrid", {"Mesh": gi.outputs[0], "Voxel Size": voxel, "Band Width": 4}).outputs[0]
    if smooth:
        grid = nd(g, "GeometryNodeSDFGridFillet", {0: grid, "Iterations": smooth}).outputs[0]
        grid = nd(g, "GeometryNodeSDFGridMean", {0: grid, "Iterations": smooth}).outputs[0]
    out = nd(g, "GeometryNodeGridToMesh", {0: grid}).outputs[0]
    g.links.new(out, go.inputs[0])
    src.modifiers.new("sdf", "NODES").node_group = g
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(src.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    assert len(me.vertices), f"SDF came out empty: {src.name}"
    mats = list(src.data.materials)
    old = src.data
    src.modifiers.clear()
    src.data = me
    bpy.data.meshes.remove(old)
    bpy.data.node_groups.remove(g)
    me.materials.clear()
    for m in mats[:1]:
        me.materials.append(m)
    if displace:
        n = len(me.vertices)
        co, no = np.empty(n * 3), np.empty(n * 3)
        me.vertices.foreach_get("co", co)
        me.vertices.foreach_get("normal", no)
        co, no = co.reshape(-1, 3), no.reshape(-1, 3)
        d = np.array([noise.fractal(Vector(p) * freq, .9, 2, 5) for p in co])
        me.vertices.foreach_set("co", (co + no * d[:, None] * displace).ravel())
    me.shade_smooth()
    me.update()
    return src


def displace(o, strength, freq=1.0, octaves=5, squash=1.0):
    """Noise displacement along the normals. The mesh needs enough vertices to show it.
    On a terrain it also breaks up cliffs, which a height field alone leaves as smooth folds; squash > 1 makes level ledges."""
    me = o.data
    n = len(me.vertices)
    co, no = np.empty(n * 3), np.empty(n * 3)
    me.vertices.foreach_get("co", co), me.vertices.foreach_get("normal", no)
    co, no = co.reshape(-1, 3), no.reshape(-1, 3)
    d = np.array([noise.fractal(Vector((p[0], p[1], p[2] * squash)) * freq, .9, 2, octaves) for p in co])
    me.vertices.foreach_set("co", (co + no * d[:, None] * strength).ravel())
    me.update()
    return o


def fracture(o, sizes=((2.2, .5), (.8, .18)), squash=1.5, seed=0):
    """Breaks a smooth face into angular blocks: every cell steps in or out and tilts on its own. sizes: (block in metres, how far it moves)."""
    me = o.data
    n = len(me.vertices)
    no = np.empty(n * 3)
    me.vertices.foreach_get("normal", no)
    no, out = no.reshape(-1, 3), np.empty((n, 3))
    for i, v in enumerate(me.vertices):
        p = v.co + noise.noise_vector(v.co * .9) * .25
        push = 0
        for size, far in sizes:
            q = Vector((p.x, p.y, p.z * squash)) / size + Vector((seed, seed * 2, 0))
            d, pts = noise.voronoi(q)
            r = noise.cell_vector(pts[0] * 7.3)
            push += far * ((r.x - .5) * 1.4 + (q - pts[0]).dot(r - Vector((.5, .5, .5))) * 1.1 - max(0, 1 - (d[1] - d[0]) / .10) * .35)
        out[i] = v.co + Vector(no[i]) * push
    me.vertices.foreach_set("co", out.ravel())
    me.update()
    return o


def ridged(x, y, seed=0):
    """Ridged fractal height, about 0..1: sharp crests, soft valleys. x and y in ridge widths."""
    warp = noise.noise_vector(Vector((x * .7, y * .7, seed + 9))) * .35
    return min(1.2, noise.ridged_multi_fractal(Vector((x + warp.x, y + warp.y, seed)), .95, 2.1, 7, 1, 2) / 2.4)


def terrace(h, layers=9, hard=.7, wobble=0.0):
    """Strata shape: turns a smooth height into ledges and cliffs."""
    k = h * layers + wobble
    f = k - math.floor(k)
    s = min(1, f / (1 - hard * .85))
    return (math.floor(k) + (s * s * (3 - 2 * s)) * hard + f * (1 - hard) - wobble) / layers


def terrain(name, c, material, size=60, n=200, height=14, ridge=22, seed=0, layers=0, shape=None):
    """Ridged terrain, with layers > 0 for strata ledges. shape(x, y, h) can carve paths, lakes and flat plots."""
    def f(u, v):
        x, y = (u - .5) * size, (v - .5) * size
        h = ridged(x / ridge, y / ridge, seed)
        if layers:
            h = terrace(h, layers, .7, .5 * noise.noise(Vector((x, y, seed)) * .12))
        h = h * height + .25 * noise.fractal(Vector((x, y, seed)) * .5, 1, 2, 4)
        return x, y, shape(x, y, h) if shape else h
    b = Build()
    b.sheet(f, n, n, material)
    return b.obj(name, c)


def strata(name, colors=((.42, .22, .12), (.62, .40, .24), (.30, .15, .09), (.70, .52, .36)), band=1.1, top=None):
    """Layered rock: warped colour bands on steep faces, `top` (grass, snow, sand) on flat ones."""
    m, nt = new_mat(name)
    geo = nd(nt, "ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    z = nd(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs[2]
    w = ma(nt, "ADD", ma(nt, "DIVIDE", z, band), ma(nt, "MULTIPLY", tex(nt, P, .18, 4), 2.2))
    fine = tex(nt, vm(nt, "MULTIPLY", P, (1.2, 1.2, 9)), 1.0, 6, .7)
    r = nd(nt, "ShaderNodeValToRGB", {0: ma(nt, "FRACT", ma(nt, "ADD", ma(nt, "MULTIPLY", w, .37), ma(nt, "MULTIPLY", fine, .25)))})
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0, (*colors[0], 1)
    e[1].position, e[1].color = 1, (*colors[0], 1)
    for i, col in enumerate(colors[1:], 1):
        e.new(i / len(colors)).color = (*col, 1)
    k = ma(nt, "ADD", ma(nt, "MULTIPLY", fine, .9), .5)
    col = mix(nt, 1, r.outputs[0], nd(nt, "ShaderNodeCombineColor", {0: k, 1: k, 2: k}).outputs[0], "MULTIPLY")
    if top:
        up = nd(nt, "ShaderNodeSeparateXYZ", {0: geo.outputs["Normal"]}).outputs[2]
        flat = rng(nt, ma(nt, "ADD", up, ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", tex(nt, P, 1.7, 5), .5), .35)), .70, .86)
        col = mix(nt, flat, col, mix(nt, tex(nt, P, 3, 4), top, tuple(c * .55 for c in top)))
    h = ma(nt, "ADD", ma(nt, "MULTIPLY", fine, 1.2), ma(nt, "MULTIPLY", tex(nt, P, 6, 8, .7), .8))
    b = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .92, "Normal": nd(nt, "ShaderNodeBump", {"Strength": .8, "Distance": .12, "Height": h}).outputs[0]})
    nt.links.new(b.outputs[0], nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def cut(o, cutter):
    """Boolean cut, applied. The cutter is removed."""
    m = o.modifiers.new("cut", "BOOLEAN")
    m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", cutter
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old, o.data = o.data, me
    o.modifiers.remove(m)
    bpy.data.meshes.remove(old), bpy.data.objects.remove(cutter)
    assert len(me.polygons), f"nothing left of {o.name}: turn the cutter's faces outward"
    return o


def rooms(name, w=2.4, h=3.0, d=3.2, lit=.6, warm=(1, .62, .30), power=2.2):
    """Interior mapping: one flat pane shows a room behind every w x h cell. The pane faces local -Y and starts at x = z = 0."""
    m, nt = new_mat(name)
    P = nd(nt, "ShaderNodeTexCoord").outputs["Object"]
    r = nd(nt, "ShaderNodeVectorTransform", {0: scale(nt, nd(nt, "ShaderNodeNewGeometry").outputs["Incoming"], -1)}, vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT").outputs[0]
    p, q = (nd(nt, "ShaderNodeSeparateXYZ", {0: v}).outputs for v in (P, r))
    x, z = ma(nt, "FLOORED_MODULO", p[0], w), ma(nt, "FLOORED_MODULO", p[2], h)
    rx, ry, rz = ma(nt, "ADD", q[0], 1e-5), ma(nt, "MAXIMUM", q[1], 1e-3), ma(nt, "ADD", q[2], 1e-5)
    tx = ma(nt, "DIVIDE", ma(nt, "SUBTRACT", ma(nt, "MULTIPLY", ma(nt, "GREATER_THAN", rx, 0), w), x), rx)
    tz = ma(nt, "DIVIDE", ma(nt, "SUBTRACT", ma(nt, "MULTIPLY", ma(nt, "GREATER_THAN", rz, 0), h), z), rz)
    ty = ma(nt, "DIVIDE", d, ry)
    t = ma(nt, "MINIMUM", ma(nt, "MINIMUM", tx, tz), ty)
    hx, hy, hz = ma(nt, "ADD", x, ma(nt, "MULTIPLY", rx, t)), ma(nt, "MULTIPLY", ry, t), ma(nt, "ADD", z, ma(nt, "MULTIPLY", rz, t))
    cell = nd(nt, "ShaderNodeCombineXYZ", {0: ma(nt, "FLOOR", ma(nt, "DIVIDE", p[0], w)), 1: ma(nt, "FLOOR", ma(nt, "DIVIDE", p[2], h))}).outputs[0]
    rnd = nd(nt, "ShaderNodeTexWhiteNoise", {"Vector": cell})
    wall = mix(nt, .45, (.62, .50, .36), rnd.outputs["Color"], "MULTIPLY")
    H = nd(nt, "ShaderNodeCombineXYZ", {0: ma(nt, "ADD", hx, ma(nt, "MULTIPLY", rnd.outputs["Value"], 40)), 1: hy, 2: hz}).outputs[0]
    shelf = nd(nt, "ShaderNodeTexBrick", {"Vector": nd(nt, "ShaderNodeCombineXYZ", {0: hx, 1: hz, 2: 0}).outputs[0], "Color1": (.10, .05, .03, 1), "Color2": (.55, .30, .16, 1), "Mortar": (.03, .015, .01, 1), "Scale": 1, "Brick Width": .16, "Row Height": .5, "Mortar Size": .035}).outputs[0]
    back = mix(nt, ma(nt, "MULTIPLY", ma(nt, "LESS_THAN", hz, h * .55), ma(nt, "GREATER_THAN", rnd.outputs["Value"], .4)), wall, shelf)
    col = mix(nt, ma(nt, "LESS_THAN", ty, ma(nt, "ADD", ma(nt, "MINIMUM", tx, tz), 1e-4)), wall, back)
    ground = ma(nt, "MULTIPLY", ma(nt, "LESS_THAN", tz, ma(nt, "MINIMUM", tx, ty)), ma(nt, "LESS_THAN", rz, 0))
    col = mix(nt, ground, col, mix(nt, tex(nt, vm(nt, "MULTIPLY", H, (9, 1, 1)), 1, 4), (.20, .10, .05), (.09, .045, .02)))
    side = ma(nt, "LESS_THAN", tx, ma(nt, "MINIMUM", tz, ty))
    corner = 1
    for a, b in ((hx, w), (hy, d), (hz, h)):
        e = ma(nt, "MINIMUM", a, ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", b, a)))
        e = ma(nt, "MAXIMUM", ma(nt, "LESS_THAN", e, .004), rng(nt, e, 0, .55, .30, 1))
        corner = ma(nt, "MULTIPLY", corner, e)
    k = ma(nt, "MULTIPLY", corner, ma(nt, "SUBTRACT", 1, ma(nt, "MULTIPLY", side, .5)))
    col = mix(nt, 1, col, nd(nt, "ShaderNodeCombineColor", {0: k, 1: k, 2: k}).outputs[0], "MULTIPLY")
    lamp = nd(nt, "ShaderNodeVectorMath", {0: nd(nt, "ShaderNodeCombineXYZ", {0: hx, 1: hy, 2: hz}).outputs[0], 1: (w / 2, d * .55, h * .8)}, operation="DISTANCE").outputs["Value"]
    fall = ma(nt, "DIVIDE", 1, ma(nt, "ADD", .35, ma(nt, "MULTIPLY", lamp, lamp)))
    on = mix(nt, ma(nt, "LESS_THAN", nd(nt, "ShaderNodeTexWhiteNoise", {"Vector": vm(nt, "ADD", cell, (7, 3, 0))}).outputs["Value"], lit), (.035, .05, .09), warm)
    glow = nd(nt, "ShaderNodeEmission", {0: mix(nt, 1, col, on, "MULTIPLY"), 1: ma(nt, "MULTIPLY", fall, power)}).outputs[0]
    glass = nd(nt, "ShaderNodeBsdfGlossy", {0: (1, 1, 1, 1), 1: .04}).outputs[0]
    f = nd(nt, "ShaderNodeFresnel", {0: 1.45}).outputs[0]
    nt.links.new(nd(nt, "ShaderNodeMixShader", {0: f, 1: glow, 2: glass}).outputs[0], nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def building(name, c, bays=4, floors=3, wall="wall", trim="trim", glass="rooms", bay=2.4, floor=3.0, depth=7, M=Matrix(), seed=0):
    """Parametric facade: piers, sills, lintels, shutters and a cornice around one interior-mapped pane."""
    r, b = random.Random(seed), Build()
    W, H = bays * bay, floors * floor
    b.box((W / 2, depth / 2 + .25, H / 2), (W, depth - .02, H), wall, .04)
    b.sheet(lambda u, v: (u * W, 0, v * H), 1, 1, glass)
    for i in range(bays + 1):
        b.box((i * bay, -.10, H / 2), (.75, .7, H), wall, .04)
    for j in range(floors):
        z = j * floor
        b.box((W / 2, -.10, z + .40), (W, .68, .80), wall, .03)
        b.box((W / 2, -.10, z + floor - .22), (W, .68, .44), wall, .03)
        for i in range(bays):
            x = (i + .5) * bay
            b.box((x, -.38, z + .84), (bay - .55, .34, .10), trim, .02)
            for k in (-1, 1):
                b.box((x + k * (bay / 2 - .42), -.42, z + 1.72), (.10, .10, 1.72), trim, .015)
            b.box((x, -.12, z + 1.72), (.06, .08, 1.72), trim, .01), b.box((x, -.12, z + 1.95), (bay - .7, .08, .06), trim, .01)
            if r.random() < .35:
                b.box((x + bay * .30, -.66, z + 1.72), (.05, .52, 1.6), trim, .015)
    b.box((W / 2, depth / 2 - .15, H + .15), (W + .5, depth + .9, .30), trim, .05)
    b.box((W / 2, depth / 2, H + .55), (W + .2, depth + .3, .5), wall, .05)
    return b.obj(name, c, M)


def city(c, rows=4, cols=5, street=7, wall=("wall",), seed=1, **kw):
    """Blocks along a street grid. Heights follow noise, so the skyline has a centre instead of random spikes."""
    r, out = random.Random(seed), []
    kinds = {}
    for j in range(rows):
        x = 0
        for i in range(cols):
            tall = noise.noise(Vector((i * .45, j * .45, seed))) * .5 + .5
            key = (r.choice((3, 4, 5)), 2 + int(tall * 6), r.choice(wall))
            if key not in kinds:
                kinds[key] = building(f"house {key}", c, key[0], key[1], key[2], seed=len(kinds), **kw).data
                bpy.data.objects.remove(bpy.data.objects[f"house {key}"])
            out.append(place(kinds[key], "house", c, T((x + r.uniform(0, .6), j * (9 + street) + r.uniform(-.3, .3), 0))))
            x += key[0] * 2.4 + r.choice((.9, .9, street))
    return out


def tree(name, c, bark, M=Matrix(), seed=0, height=2.2, levels=4, spread=.62, droop=.0, thick=.2):
    """Fractal branching. Returns the object and its twig tips [(point, direction)] for leaves."""
    r, b, tips = random.Random(seed), Build(), []

    def grow(p, d, length, rad, left):
        pts, rs, n = [p.copy()], [rad], 5
        for i in range(n):
            d = (d + Vector((r.gauss(0, .13), r.gauss(0, .13), r.gauss(0, .06) - droop * (levels - left)))).normalized()
            p = p + d * length / n
            pts.append(p.copy()), rs.append(rad * (1 - .42 * (i + 1) / n))
        b.tube(pts, rs, bark, max(4, 4 + left * 2))
        if not left:
            tips.extend((q, d.copy()) for q in pts[1:])
            return
        k, a0 = r.choice((2, 3, 3)), r.random() * 6.28
        side = d.orthogonal().normalized()
        for i in range(k):
            a = a0 + i * math.tau / k + r.gauss(0, .3)
            out = Matrix.Rotation(a, 3, d) @ side
            grow(p, (d + out * spread * r.uniform(.7, 1.3)).normalized(), length * r.uniform(.66, .84), rs[-1] * .74, left - 1)
        if left > 1:
            tips.extend((q, d.copy()) for q in pts[3:])
    grow(Vector((0, 0, -.15)), Vector((r.gauss(0, .08), r.gauss(0, .08), 1)).normalized(), height, thick, levels)
    o = b.obj(name, c, M)
    return o, tips


def leaf(name, a, b, tooth=.05):
    """Alpha-cut leaf: the outline is cut in the shader, so each leaf is only a bent card. Light passes through."""
    m, nt = new_mat(name)
    uv = nd(nt, "ShaderNodeSeparateXYZ", {0: nd(nt, "ShaderNodeUVMap").outputs[0]}).outputs
    u, v = ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", uv[0], .5)), uv[1]
    wide = ma(nt, "MULTIPLY", ma(nt, "POWER", ma(nt, "SINE", ma(nt, "MULTIPLY", ma(nt, "POWER", v, .8), math.pi)), .9), .47)
    wide = ma(nt, "SUBTRACT", wide, ma(nt, "MULTIPLY", ma(nt, "FRACT", ma(nt, "MULTIPLY", v, 11)), tooth))
    inside = ma(nt, "MAXIMUM", ma(nt, "LESS_THAN", u, wide), ma(nt, "MULTIPLY", ma(nt, "LESS_THAN", u, .02), ma(nt, "LESS_THAN", v, .2)))
    vein = ma(nt, "FRACT", ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", v, ma(nt, "MULTIPLY", u, .7)), 8))
    vein = ma(nt, "MAXIMUM", rng(nt, vein, .14, .0), rng(nt, u, .03, .01))
    rnd = nd(nt, "ShaderNodeObjectInfo").outputs["Random"]
    col = mix(nt, vein, mix(nt, rnd, a, b), tuple(min(1, x * 1.7) for x in a))
    s = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .5}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: .45, 1: s, 2: nd(nt, "ShaderNodeBsdfTranslucent", {0: col}).outputs[0]}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: inside, 1: nd(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: s}).outputs[0]
    nt.links.new(s, nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def twig(name, c, material, leaves=6, size=.16, seed=0):
    """A few bent leaf cards round a stem. Instance this, not single leaves."""
    r, vs, fs, uvs = random.Random(seed), [], [], []
    for i in range(leaves):
        M = T((0, 0, i * size * .35)) @ Rz(i * 2.4 + r.gauss(0, .2)) @ Rx(-r.uniform(.6, 1.15))
        L, W = size * r.uniform(1.5, 2.1), size * r.uniform(.42, .55)
        k = len(vs)
        for j in range(4):
            t = j / 3
            for s in (-1, 1):
                vs.append(tuple(M @ Vector((s * W, -.28 * L * t * t, L * t)))), uvs.append(((s + 1) / 2, t))
        fs += [(k + j * 2, k + j * 2 + 1, k + j * 2 + 3, k + j * 2 + 2) for j in range(3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    lay = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        lay.data[lp.index].uv = uvs[lp.vertex_index]
    me.materials.append(bpy.data.materials[material]), me.shade_smooth()
    o = place(me, name, c)
    o.hide_render = True
    return o


def needles(name, a, b):
    """Alpha-cut fir branch: rows of needles along a rib, drawn in the shader on one card."""
    m, nt = new_mat(name)
    uv = nd(nt, "ShaderNodeSeparateXYZ", {0: nd(nt, "ShaderNodeUVMap").outputs[0]}).outputs
    u, v = ma(nt, "MULTIPLY", ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", uv[0], .5)), 2), uv[1]
    side = ma(nt, "FRACT", ma(nt, "MULTIPLY", v, 7))
    wide = ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", 1.03, v), rng(nt, v, 0, .22, .35, 1)), ma(nt, "SUBTRACT", 1, ma(nt, "MULTIPLY", side, .42)))
    comb = ma(nt, "LESS_THAN", ma(nt, "FRACT", ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", v, ma(nt, "MULTIPLY", u, .32)), 46)), .62)
    inside = ma(nt, "MAXIMUM", ma(nt, "MULTIPLY", ma(nt, "LESS_THAN", u, wide), comb), ma(nt, "LESS_THAN", u, .035))
    k = ma(nt, "ADD", ma(nt, "MULTIPLY", nd(nt, "ShaderNodeObjectInfo").outputs["Random"], .6), ma(nt, "MULTIPLY", u, .4))
    col = mix(nt, k, a, b)
    s = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .6}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: .25, 1: s, 2: nd(nt, "ShaderNodeBsdfTranslucent", {0: col}).outputs[0]}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: inside, 1: nd(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: s}).outputs[0]
    nt.links.new(s, nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def fir(name, c, bark, needle, height=9.0, whorls=26, seed=0):
    """A conifer of drooping cards round a trunk, hidden and ready to scatter as a forest."""
    r, b = random.Random(seed), Build()
    b.tube([(0, 0, -.3), (0, 0, height * .5), (0, 0, height * .97)], [height * .022, height * .013, .01], bark, 7)
    uvs = [(0, 0)] * b.n
    for i in range(whorls):
        t = (i + r.random() * .5) / whorls
        z, L = height * (.10 + .88 * t), height * .235 * (1 - t) ** .85 * r.uniform(.8, 1.12) + .12
        for k in range(7 if t < .7 else 5):
            M = T((0, 0, z)) @ Rz(k * math.tau / 7 + i * .9 + r.gauss(0, .2)) @ Rx(-r.uniform(.05, .22) + .30 * t)
            for roll in (.35, -.5):
                b.sheet(lambda u, v: ((v - .5) * L * .52, L * u, -.20 * L * u * u + .06 * L), 3, 1, needle, M @ Ry(roll))
                uvs += [(j, i2 / 3) for i2 in range(4) for j in (0, 1)]
    o = b.obj(name, c)
    lay = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        lay.data[lp.index].uv = uvs[lp.vertex_index]
    o.hide_render = True
    return o


def blades(name, c, material, n=9, h=.32, seed=0):
    """One tuft of grass, for scattering."""
    r, b = random.Random(seed), Build()
    for i in range(n):
        a, L, w, bend = r.random() * 6.28, h * r.uniform(.6, 1.2), .007, r.uniform(.1, .5)
        d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        o = d * r.random() * .06
        b.sheet(lambda u, v: o + d * bend * L * u * u + Vector((0, 0, L * u)) + s * (v - .5) * 2 * w * (1 - u * .95), 4, 1, material)
    x = b.obj(name, c)
    x.hide_render = True
    return x


def ground_points(o, count, seed=0, steep=.75, keep=None, size=(.7, 1.3)):
    """Random points on a mesh for scatter(): skips slopes steeper than `steep`; keep(p) filters."""
    r, me, out = random.Random(seed), o.data, []
    area = np.empty(len(me.polygons))
    me.polygons.foreach_get("area", area)
    for i in np.random.default_rng(seed).choice(len(area), count, p=area / area.sum()):
        f = me.polygons[int(i)]
        if f.normal.z < steep:
            continue
        v = [me.vertices[k].co for k in f.vertices]
        a, b = r.random(), r.random()
        p = o.matrix_world @ (v[0].lerp(v[1], a).lerp(v[-1].lerp(v[2], a), b))
        if keep is None or keep(p):
            out.append((p, (0, 0, r.random() * 6.28), r.uniform(*size)))
    return out


def water(name="water", tint=(.55, .78, .74), wave=1.5, bump=.22, rough=.035, speed=1.0):
    """Refractive water. An optional "flow" vector attribute on the mesh carries ripples downstream; still water works without it."""
    m, nt = new_mat(name)
    t = ma(nt, "MULTIPLY", seconds(nt), speed)
    P = nd(nt, "ShaderNodeNewGeometry").outputs["Position"]
    flow = vm(nt, "ADD", nd(nt, "ShaderNodeAttribute", attribute_name="flow").outputs["Vector"], (.03, .05, 0))
    period, hs = 3.0, []
    for phase in (0, .5):                                 # two offset copies cross-fade so the flow never resets visibly
        k = ma(nt, "FRACT", ma(nt, "ADD", ma(nt, "DIVIDE", t, period), phase))
        q = vm(nt, "ADD", vm(nt, "SUBTRACT", P, scale(nt, flow, ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", k, .5), period))), (phase * 7, phase * 3, 0))
        h = ma(nt, "ADD", tex(nt, vm(nt, "MULTIPLY", q, (1, .55, 1)), wave, 3, .5, .4), ma(nt, "MULTIPLY", tex(nt, q, wave * 4, 2), .22))
        hs.append(ma(nt, "MULTIPLY", h, ma(nt, "SUBTRACT", 1, ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", ma(nt, "MULTIPLY", k, 2), 1)))))
    n = nd(nt, "ShaderNodeBump", {"Strength": bump, "Distance": .12, "Height": ma(nt, "ADD", *hs)}).outputs[0]
    b = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*tint, 1), "Roughness": rough, "IOR": 1.333, "Transmission Weight": 1, "Normal": n}).outputs[0]
    clear = nd(nt, "ShaderNodeBsdfTransparent", {0: (*(min(1, c * 1.08) for c in tint), 1)}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: nd(nt, "ShaderNodeLightPath").outputs["Is Shadow Ray"], 1: b, 2: clear}).outputs[0]
    nt.links.new(s, nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def set_flow(o, fn):
    """fn(x, y) -> (vx, vy) in metres per second, stored as the flow map."""
    d = [k for v in o.data.vertices for k in (*fn(v.co.x, v.co.y), 0)]
    o.data.attributes.new("flow", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", d)


def waterfall(c, top, drop, width=2.0, out=1.2, speed=5.0, spray=1.0, facing=0.0, name="waterfall"):
    """Falling water: streaks that stretch and speed up as they drop, breaking into white, with spray at the foot. `facing` turns it about Z; 0 faces -Y."""
    m, nt = new_mat(unused(name))
    uv = nd(nt, "ShaderNodeSeparateXYZ", {0: nd(nt, "ShaderNodeUVMap").outputs[0]}).outputs
    x = ma(nt, "MULTIPLY", uv[0], width)
    fall = ma(nt, "SUBTRACT", ma(nt, "SQRT", ma(nt, "ADD", ma(nt, "MULTIPLY", uv[1], drop), .4)), ma(nt, "MULTIPLY", seconds(nt), speed / 2.2))
    q = nd(nt, "ShaderNodeCombineXYZ", {0: x, 1: ma(nt, "MULTIPLY", fall, .55), 2: 0}).outputs[0]
    n = ma(nt, "ADD", ma(nt, "MULTIPLY", tex(nt, vm(nt, "MULTIPLY", q, (3.2, 1, 1)), 1.6, 6, .62, .4), .6), ma(nt, "MULTIPLY", tex(nt, vm(nt, "MULTIPLY", q, (13, 1.6, 1)), 1.5, 4), .4))
    ragged = ma(nt, "ADD", ma(nt, "MULTIPLY", ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", uv[0], .5)), 2), ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", n, .5), 1.6))
    body = ma(nt, "MULTIPLY", rng(nt, ragged, 1.0, .55), rng(nt, n, ma(nt, "ADD", .30, ma(nt, "MULTIPLY", uv[1], .10)), .56, .30, 1))
    col = mix(nt, rng(nt, n, .40, .62), (.30, .42, .46), (.93, .96, .97))
    s = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .35, "Normal": nd(nt, "ShaderNodeBump", {"Strength": .6, "Distance": .15, "Height": n}).outputs[0]}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: .4, 1: s, 2: nd(nt, "ShaderNodeBsdfTranslucent", {0: col}).outputs[0]}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: body, 1: nd(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: s}).outputs[0]
    nt.links.new(s, nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    b, nu, nv = Build(), 40, 12

    def f(u, v):
        t = max(0, u * 1.12 - .12)
        return (v - .5) * width * (1 + .35 * t), -out * math.sqrt(t) + (.12 - u) * 8 * (u < .12), -drop * t + .05 * math.sin(v * 9)
    b.sheet(f, nu, nv, m.name)
    o = b.obj(name, c, T(top) @ Rz(facing))
    lay = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        lay.data[lp.index].uv = ((lp.vertex_index % (nv + 1)) / nv, max(0, lp.vertex_index // (nv + 1) / nu * 1.12 - .12))
    if spray:
        foot = o.matrix_world @ Vector((0, -out, -drop))
        R = width * 1.5

        def d(nt, P, t):
            p = nd(nt, "ShaderNodeSeparateXYZ", {0: vm(nt, "SUBTRACT", P, foot)}).outputs
            r = ma(nt, "DIVIDE", nd(nt, "ShaderNodeVectorMath", {0: nd(nt, "ShaderNodeCombineXYZ", {0: p[0], 1: p[1], 2: ma(nt, "MULTIPLY", p[2], 1.3)}).outputs[0]}, operation="LENGTH").outputs["Value"], R)
            k = rng(nt, tex(nt, drift(nt, P, t, (0, -.5, 1.1)), 1.7 / width, 6, .6, .5), .34, .66)
            return ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", rng(nt, r, 1, .05), k), .9 * spray)
        volume(name + " spray", c, foot - Vector((R, R, .05)), foot + Vector((R, R, R)), d, (.96, .97, 1), .3)
    return o


def ocean(name, c, material, size=50, wind=9, scale=1.0, repeat=2, resolution=12, frames=240):
    """Ocean wave spectrum (Phillips): real wave statistics from a wind speed in m/s. Foam is written to the "foam" attribute."""
    o = place(bpy.data.meshes.new(name), name, c)
    o.data.materials.append(bpy.data.materials[material])
    m = o.modifiers.new("ocean", "OCEAN")
    m.geometry_mode, m.repeat_x, m.repeat_y, m.spatial_size = "GENERATE", repeat, repeat, int(size)
    m.viewport_resolution = m.resolution = resolution
    m.wind_velocity, m.wave_scale, m.choppiness, m.wave_scale_min, m.wave_alignment = wind, scale, 1.2, .01, .3
    m.use_foam, m.foam_layer_name, m.foam_coverage = True, "foam", .05
    for f in (1, frames):
        m.time = f / 24
        m.keyframe_insert("time", frame=f)
    linear(o)
    return o


def sea(name="sea", deep=(.010, .045, .055), shore=1.6):
    """Material for ocean(): dark body, foam on the crests and, within `shore` metres, around whatever stands in the water."""
    m, nt = new_mat(name)
    P = nd(nt, "ShaderNodeNewGeometry").outputs["Position"]
    foam = nd(nt, "ShaderNodeAttribute", attribute_name="foam").outputs["Fac"]
    near = rng(nt, nd(nt, "ShaderNodeAmbientOcclusion", {"Distance": shore}).outputs["AO"], 1, .45)
    lace = rng(nt, nd(nt, "ShaderNodeTexVoronoi", {"Vector": vm(nt, "ADD", P, scale(nt, nd(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": .9, "Detail": 3}).outputs[1], .9)), "Scale": 1.1}, feature="DISTANCE_TO_EDGE").outputs[0], .16, .0)
    k = ma(nt, "MULTIPLY", rng(nt, foam, .02, .5), rng(nt, tex(nt, P, 2.2, 8, .75), .38, .62))
    k = ma(nt, "MAXIMUM", k, ma(nt, "MULTIPLY", rng(nt, near, .02, .5), ma(nt, "MAXIMUM", lace, rng(nt, ma(nt, "ADD", near, tex(nt, P, 1.7, 6, .7)), .85, 1.15))))
    n = nd(nt, "ShaderNodeBump", {"Strength": .25, "Distance": .05, "Height": tex(nt, P, 3, 6)}).outputs[0]
    b = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": mix(nt, k, deep, (.75, .8, .8)), "Roughness": ma(nt, "ADD", .06, ma(nt, "MULTIPLY", k, .7)), "IOR": 1.333, "Normal": n})
    nt.links.new(b.outputs[0], nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def wet(name, a=(.022, .023, .026), b=(.036, .037, .040), puddles=.45, pattern=None):
    """Rain-soaked ground: flat mirror puddles with rings from the drops, the rest dark and glossy. Use it on level surfaces."""
    m, nt = new_mat(name)
    geo = nd(nt, "ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    grit = nd(nt, "ShaderNodeTexVoronoi", {"Vector": P, "Scale": 95}).outputs["Distance"]
    fine, big = tex(nt, P, 38, 4, .7), tex(nt, vm(nt, "MULTIPLY", P, (.8, 1.5, 1)), .75, 5, .55, .4)
    height = ma(nt, "ADD", ma(nt, "MULTIPLY", grit, -.55), ma(nt, "MULTIPLY", fine, .6))
    col = mix(nt, rng(nt, tex(nt, P, 1.3, 6), .3, .7), a, b)
    if pattern:
        gap, shade = pattern(nt, P, geo)
        col = mix(nt, gap, tuple(x * .25 for x in a), mix(nt, ma(nt, "MULTIPLY", shade, .6), col, tuple(x * .5 for x in a)))
        height = ma(nt, "ADD", height, ma(nt, "MULTIPLY", gap, 1.6))
    pool = rng(nt, big, .95 - puddles, 1.0 - puddles)
    t, rings = seconds(nt), 0.0
    for s, off in ((3.1, 0), (5.3, 4.7)):
        v = nd(nt, "ShaderNodeTexVoronoi", {"Vector": vm(nt, "ADD", vm(nt, "MULTIPLY", P, (1, 1, 0)), (off, off * .6, 0)), "Scale": s, "Randomness": .9})
        age = ma(nt, "FRACT", ma(nt, "ADD", nd(nt, "ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs[0], ma(nt, "MULTIPLY", t, 1.1)))
        d = ma(nt, "SUBTRACT", v.outputs["Distance"], ma(nt, "MULTIPLY", age, .42))
        wave = ma(nt, "MULTIPLY", ma(nt, "SINE", ma(nt, "MULTIPLY", d, 75)), rng(nt, ma(nt, "ABSOLUTE", d), .11, 0))
        rings = ma(nt, "ADD", rings, ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", wave, .1 * s), ma(nt, "SUBTRACT", 1, age)))
    dry = ma(nt, "SUBTRACT", 1, pool)
    n1 = nd(nt, "ShaderNodeBump", {"Strength": ma(nt, "MULTIPLY", dry, .55), "Distance": .006, "Height": height}).outputs[0]
    n2 = nd(nt, "ShaderNodeBump", {"Strength": ma(nt, "ADD", ma(nt, "MULTIPLY", pool, .3), .04), "Distance": .006, "Height": rings, "Normal": n1}).outputs[0]
    bs = nd(nt, "ShaderNodeBsdfPrincipled", {"Base Color": mix(nt, pool, col, tuple(x * .35 for x in a)), "Roughness": ma(nt, "ADD", ma(nt, "MULTIPLY", dry, ma(nt, "ADD", .17, ma(nt, "MULTIPLY", fine, .22))), .035),
                                             "IOR": 1.5, "Coat Weight": .7, "Coat Roughness": .05, "Normal": n2, "Coat Normal": n2})
    nt.links.new(bs.outputs[0], nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    return m


def rain(c, lo, hi, count=4000, wind=(.09, .02), speed=7.0, length=.28, seed=0):
    """Falling rain that catches nearby lamps, looping inside a box. Leave covered places out of the box."""
    m, nt = new_mat(unused("rain"))
    s = nd(nt, "ShaderNodeAddShader", {0: nd(nt, "ShaderNodeBsdfTranslucent", {0: (.9, .95, 1, 1)}).outputs[0], 1: nd(nt, "ShaderNodeEmission", {0: (.45, .62, 1, 1), 1: .05}).outputs[0]}).outputs[0]
    nt.links.new(nd(nt, "ShaderNodeMixShader", {0: .3, 1: nd(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: s}).outputs[0], nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    r, H = random.Random(seed), hi[2] - lo[2]
    me = bpy.data.meshes.new("rain")
    me.from_pydata([(r.uniform(lo[0], hi[0]), r.uniform(lo[1], hi[1]), r.uniform(0, H)) for _ in range(count)], [], [])
    b = Build()
    b.tube([(-wind[0] * length, -wind[1] * length, length), (0, 0, 0)], [.0008, .0016], m.name, 3)
    drop = b.obj("raindrop", c)
    drop.hide_render = True
    o = place(me, "rain", c)
    g = bpy.data.node_groups.new("rain", "GeometryNodeTree")
    for way in ("INPUT", "OUTPUT"):
        g.interface.new_socket("Geometry", in_out=way, socket_type="NodeSocketGeometry")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    p = nd(g, "ShaderNodeSeparateXYZ", {0: nd(g, "GeometryNodeInputPosition").outputs[0]}).outputs
    z = ma(g, "FLOORED_MODULO", ma(g, "SUBTRACT", p[2], ma(g, "MULTIPLY", nd(g, "GeometryNodeInputSceneTime").outputs["Seconds"], speed)), H)
    down = ma(g, "SUBTRACT", H, z)
    q = nd(g, "ShaderNodeCombineXYZ", {0: ma(g, "ADD", p[0], ma(g, "MULTIPLY", down, wind[0])), 1: ma(g, "ADD", p[1], ma(g, "MULTIPLY", down, wind[1])), 2: ma(g, "ADD", z, lo[2])}).outputs[0]
    pts = nd(g, "GeometryNodeSetPosition", {"Geometry": gi.outputs[0], "Position": q}).outputs[0]
    src = nd(g, "GeometryNodeObjectInfo", {"Object": drop, "As Instance": True}).outputs["Geometry"]
    g.links.new(nd(g, "GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": src, "Scale": (1, 1, 1)}).outputs[0], go.inputs[0])
    o.modifiers.new("rain", "NODES").node_group = g
    o.visible_shadow = False
    return o


def letters(text, c, material, M=Matrix(), size=.4, depth=.01, font=None):
    """Words for signs, centred and facing -Y. `font` is a font file; other scripts need one that has them (a Japanese font for Japanese signs)."""
    cu = bpy.data.curves.new(text, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = text, size, depth, "CENTER", "CENTER"
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(bpy.data.materials[material])
    return place(cu, text, c, M @ Rx(math.pi / 2))


def curves(o):
    a = o.animation_data.action
    return a.fcurves if hasattr(a, "fcurves") else a.layers[0].strips[0].channelbags[0].fcurves


def linear(o):
    for f in curves(o):
        for k in f.keyframe_points:
            k.interpolation = "LINEAR"


def aim(o, d):
    """Point a light or camera along d."""
    o.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
    return o


def direction(az, el):
    """Unit vector toward the sun or moon. Degrees, az 0 = +Y."""
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def lamp(name, kind, c, at=(0, 0, 0), energy=100, color=(1, 1, 1), size=.1):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    if kind == "SUN":
        d.angle = size
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    o.location = at
    o.visible_camera, o.visible_glossy = False, kind == "SUN" or size < .1    # a bare lamp shows as a glowing ball: model the bulb or shade instead
    c.objects.link(o)
    return o


def sun(c, az=20, el=12, energy=6, color=(1, .56, .28), soft=.7):
    """soft is the disc in degrees: .53 is the real sun, 3 a hazy one, 70 an overcast sky."""
    return aim(lamp("sun", "SUN", c, energy=energy, color=color, size=math.radians(soft)), -direction(az, el))


def moon(c, az=-35, el=38, energy=.32):
    """Moonlight is reflected sunlight. It reads as night because it is dim, slightly blue and hard-edged, next to warm lamps."""
    return aim(lamp("moon", "SUN", c, energy=energy, color=(.60, .74, 1), size=math.radians(.6)), -direction(az, el))


def fire(name, c, at, kelvin=1900, watts=40, size=.08, flicker=.25, seed=0):
    """A flame: blackbody colour, inverse square falloff (Blender's default) and uneven flicker with its own rhythm."""
    o = lamp(name, "POINT", c, at, watts, size=size)
    o.data.use_temperature, o.data.temperature = True, kelvin
    if flicker:
        p = seed * 7.31 + 1
        f = o.data.driver_add("energy").driver
        f.expression = f"{watts}*(1+{flicker}*(.5*sin(frame*.31+{p:.2f})+.3*sin(frame*.83+{p * 2:.2f})+.2*sin(frame*2.1+{p * 3:.2f})))"
    return o


def shaft(c, at, to, watts=3e5, angle=38, color=(1, .62, .34), holes=11):
    """God ray: a spot broken into beams by a noise pattern. It only shows inside mist()."""
    o = aim(lamp("god ray", "SPOT", c, at, watts, color, .15), Vector(to) - Vector(at))
    o.data.spot_size, o.data.spot_blend, o.data.use_nodes = math.radians(angle), .6, True
    nt = o.data.node_tree
    nt.nodes.clear()
    k = rng(nt, tex(nt, nd(nt, "ShaderNodeTexCoord").outputs["Normal"], holes, 1.5), .53, .60)
    nt.links.new(nd(nt, "ShaderNodeEmission", {"Strength": k}).outputs[0], nd(nt, "ShaderNodeOutputLight").inputs[0])
    return o


def sky(stops=((0, (.62, .27, .16)), (.07, (.66, .32, .22)), (.17, (.27, .25, .34)), (.36, (.10, .14, .29)), (1, (.018, .035, .11))),
        toward=None, glow=(1, .42, .15), power=1.1, stars=0.0, disc=0.0, clouds=0.0, cloud=((.95, .62, .50), (.30, .27, .36))):
    """Gradient sky by height, with a halo and a disc of light around `toward`, and stars for night.
    `clouds` 0..1 paints thin far clouds, lit and shaded in the two `cloud` colors. They cost nothing; use clouds() to fly through them."""
    s = bpy.context.scene
    w = s.world = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    D = nd(nt, "ShaderNodeTexCoord").outputs["Generated"]
    z = nd(nt, "ShaderNodeSeparateXYZ", {0: D}).outputs[2]
    r = nd(nt, "ShaderNodeValToRGB", {0: z})
    e = r.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = stops[0][0], (*stops[0][1], 1), stops[-1][0], (*stops[-1][1], 1)
    for p, col in stops[1:-1]:
        e.new(p).color = (*col, 1)
    col = r.outputs[0]

    def plus(k, tint):
        return mix(nt, 1, col, nd(nt, "ShaderNodeMix", {0: k, 6: (0, 0, 0, 1), 7: (*tint, 1)}, data_type="RGBA", clamp_factor=False).outputs[2], "ADD")
    if toward is not None:
        dot = nd(nt, "ShaderNodeVectorMath", {0: D, 1: Vector(toward).normalized()}, operation="DOT_PRODUCT").outputs["Value"]
        k = ma(nt, "MULTIPLY", ma(nt, "POWER", ma(nt, "MAXIMUM", dot, 0), 28), .75)
        if disc:
            k = ma(nt, "ADD", k, ma(nt, "MULTIPLY", rng(nt, dot, .99955, .9998), disc))
        col = plus(k, glow)
    if clouds:
        s3 = nd(nt, "ShaderNodeSeparateXYZ", {0: D}).outputs
        far = ma(nt, "ADD", ma(nt, "MAXIMUM", s3[2], 0), .16)
        q = nd(nt, "ShaderNodeCombineXYZ", {0: ma(nt, "DIVIDE", s3[0], far), 1: ma(nt, "MULTIPLY", ma(nt, "DIVIDE", s3[1], far), 1.7), 2: ma(nt, "MULTIPLY", seconds(nt), .004)}).outputs[0]
        lit = vm(nt, "ADD", q, tuple(Vector(toward or (0, 0, 1)) * .10))
        n1, n2 = (tex(nt, v, 1.15, 8, .60, .5) for v in (q, lit))
        k = ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", rng(nt, n1, .66 - .26 * clouds, .86 - .26 * clouds), rng(nt, s3[2], .02, .10)), .85)
        col = mix(nt, k, col, mix(nt, rng(nt, ma(nt, "SUBTRACT", n1, n2), -.05, .07), cloud[1], cloud[0]))
    if stars:
        v = nd(nt, "ShaderNodeTexVoronoi", {"Vector": D, "Scale": 130})
        b = nd(nt, "ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs[0]
        k = ma(nt, "MULTIPLY", rng(nt, v.outputs["Distance"], .05, .012), ma(nt, "MULTIPLY", ma(nt, "POWER", b, 9), rng(nt, z, .0, .25)))
        col = plus(ma(nt, "MULTIPLY", k, stars), (.85, .92, 1))
    nt.links.new(nd(nt, "ShaderNodeBackground", {0: col, 1: power}).outputs[0], nd(nt, "ShaderNodeOutputWorld").inputs[0])
    return w


MOODS = {   # sky stops, sun or moon (energy, color, softness), height of the light, exposure, painted clouds, stars
    "midday": (((0, (.72, .80, .88)), (.12, (.42, .60, .85)), (.5, (.16, .33, .68)), (1, (.07, .18, .48))), (5, (1, .95, .87), 1), 48, -.35, .5, 0),
    "golden": (((0, (.86, .52, .30)), (.07, (.80, .50, .36)), (.20, (.46, .42, .50)), (.45, (.20, .29, .48)), (1, (.07, .13, .32))), (6, (1, .62, .34), 1.5), 17, 0, .5, 0),
    "overcast": (((0, (.62, .66, .70)), (.3, (.52, .57, .63)), (1, (.38, .44, .52))), (1.3, (.92, .96, 1), 50), 55, 0, 0, 0),
    "blue hour": (((0, (.42, .29, .29)), (.06, (.30, .26, .35)), (.20, (.115, .15, .29)), (.5, (.036, .06, .155)), (1, (.014, .026, .08))), (1.3, (.42, .58, 1), 1), 32, .55, .35, 10),
    "night": (((0, (.10, .12, .20)), (.15, (.05, .075, .16)), (.5, (.020, .036, .10)), (1, (.010, .018, .055))), (1.6, (.42, .58, 1), .8), 38, .9, .3, 18),
}


def mood(c, when="golden", side=-50):
    """Sky, main light and exposure that belong together: midday, golden, overcast, blue hour or night.
    `side` is where the light stands seen from the active camera, in degrees: -50 front left (shows shape), 90 right, 150 behind the subject.
    Call it after camera() and cycles()."""
    stops, (energy, color, soft), el, exposure, far, stars = MOODS[when]
    cam = bpy.context.scene.camera
    bpy.context.view_layer.update()
    ahead = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    az = math.degrees(math.atan2(ahead.x, ahead.y)) + 180 - side
    o = sun(c, az, el, energy, color, soft)
    sky(stops, toward=direction(az, el), glow=tuple(k * (.5 if when in ("overcast", "blue hour", "night") else 1) for k in color), power=1.0, stars=stars, clouds=far)
    bpy.context.scene.view_settings.exposure = exposure
    return o


def volume(name, c, lo, hi, density, color=(.93, .92, .95), aniso=.5):
    """A box of air. density(nt, P, t) returns a node socket or number."""
    m, nt = new_mat(unused(name))
    P = nd(nt, "ShaderNodeNewGeometry").outputs["Position"]
    v = nd(nt, "ShaderNodeVolumePrincipled", {"Color": (*color, 1), "Density": density(nt, P, seconds(nt)), "Anisotropy": aniso}).outputs[0]
    nt.links.new(v, nd(nt, "ShaderNodeOutputMaterial").inputs["Volume"])
    q = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    me = bpy.data.meshes.new(name)
    me.from_pydata(q, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(m)
    o = place(me, name, c)
    o.display_type = "BOUNDS"
    return o


def z_of(nt, P): return nd(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs[2]


def drift(nt, P, t, v): return vm(nt, "ADD", P, scale(nt, nd(nt, "ShaderNodeCombineXYZ", {0: v[0], 1: v[1], 2: v[2]}).outputs[0], ma(nt, "MULTIPLY", t, -1)))


def mist(c, lo, hi, amount=.03, height=2.4, wind=(.25, .6, 0), puff=.13, floor=0.0):
    """Volumetric fog in drifting puffs, thickest at `floor`."""
    def d(nt, P, t):
        k = rng(nt, tex(nt, vm(nt, "MULTIPLY", drift(nt, P, t, wind), (1, .7, 2.2)), puff, 4, .55, .6), .40, .68)
        low = ma(nt, "EXPONENT", ma(nt, "DIVIDE", ma(nt, "SUBTRACT", floor, z_of(nt, P)), height))
        return ma(nt, "MULTIPLY", ma(nt, "ADD", ma(nt, "MULTIPLY", k, low), ma(nt, "MULTIPLY", low, .15)), amount)
    return volume("mist", c, lo, hi, d, aniso=.55)


def clouds(c, lo, hi, amount=.05, puff=.0135, cover=.56, wind=(1.5, 0, 0)):
    """Volumetric cloud bank: flat base, billowing top."""
    a, b = lo[2], hi[2]

    def d(nt, P, t):
        z = z_of(nt, P)
        n = tex(nt, vm(nt, "MULTIPLY", drift(nt, P, t, wind), (1, 1, 2.3)), puff, 8, .58, .25)
        shape = ma(nt, "MULTIPLY", rng(nt, z, a, a + (b - a) * .2), rng(nt, z, b, a + (b - a) * .45))
        return ma(nt, "MULTIPLY", rng(nt, ma(nt, "ADD", n, ma(nt, "MULTIPLY", ma(nt, "SUBTRACT", shape, 1), .3)), 1 - cover + .06, 1 - cover + .2), amount)
    o = volume("clouds", c, lo, hi, d, (1, .97, .95), .4)
    o.visible_shadow = False
    return o


def vapor(c, at, height=2.0, radius=.25, amount=14.0, rise=.6):
    """Steam or smoke marched through a rising, twisting column of noise. No simulation to bake."""
    x, y, z0 = at
    R = radius * 3.2

    def d(nt, P, t):
        p = vm(nt, "SUBTRACT", P, at)
        s = nd(nt, "ShaderNodeSeparateXYZ", {0: p}).outputs
        up = ma(nt, "DIVIDE", s[2], height)
        q = drift(nt, p, t, (0, 0, rise))
        sway = scale(nt, vm(nt, "SUBTRACT", nd(nt, "ShaderNodeTexNoise", {"Vector": q, "Scale": 1.1 / radius * .35, "Detail": 2}).outputs[1], (.5, .5, .5)), ma(nt, "MULTIPLY", up, radius * 5))
        b = nd(nt, "ShaderNodeSeparateXYZ", {0: vm(nt, "ADD", p, sway)}).outputs
        r = ma(nt, "SQRT", ma(nt, "ADD", ma(nt, "MULTIPLY", b[0], b[0]), ma(nt, "MULTIPLY", b[1], b[1])))
        wide = ma(nt, "MULTIPLY", ma(nt, "ADD", .35, ma(nt, "MULTIPLY", up, 1.5)), radius)
        body = rng(nt, ma(nt, "DIVIDE", r, wide), 1, .1)
        n = rng(nt, tex(nt, vm(nt, "MULTIPLY", q, (1, 1, .6)), .9 / radius, 6, .62, .8), .42, .66)
        return ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", ma(nt, "MULTIPLY", body, n), rng(nt, up, 1, .15)), amount)
    return volume("vapor", c, (x - R, y - R, z0), (x + R, y + R, z0 + height), d, (.95, .95, .97), .3)


def haze(c, at, width=1.2, height=1.6, amount=1.0, facing=(0, -1, 0)):
    """Heat haze: a clear pane that bends what is behind it with rising noise. Put it between the fire and the camera."""
    m, nt = new_mat(unused("heat haze"))
    P = nd(nt, "ShaderNodeNewGeometry").outputs["Position"]
    uv = nd(nt, "ShaderNodeSeparateXYZ", {0: nd(nt, "ShaderNodeTexCoord").outputs["Generated"]}).outputs
    soft = ma(nt, "MULTIPLY", rng(nt, ma(nt, "ABSOLUTE", ma(nt, "SUBTRACT", uv[0], .5)), .5, .15), ma(nt, "MULTIPLY", rng(nt, uv[2], 0, .15), rng(nt, uv[2], 1, .3)))
    h = tex(nt, vm(nt, "MULTIPLY", drift(nt, P, seconds(nt), (0, 0, 1.4)), (1, 1, .45)), 7, 2)
    n = nd(nt, "ShaderNodeBump", {"Strength": ma(nt, "MULTIPLY", soft, amount), "Distance": .9, "Height": h}).outputs[0]
    b = nd(nt, "ShaderNodeBsdfRefraction", {"Color": (1, 1, 1, 1), "Roughness": 0, "IOR": 1.02, "Normal": n}).outputs[0]
    s = nd(nt, "ShaderNodeMixShader", {0: nd(nt, "ShaderNodeLightPath").outputs["Is Camera Ray"], 1: nd(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: b}).outputs[0]
    nt.links.new(s, nd(nt, "ShaderNodeOutputMaterial").inputs[0])
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * width, 0, v * height), 1, 1, m.name)
    return b.obj("heat haze", c, T(at) @ Vector(facing).to_track_quat("-Y", "Z").to_matrix().to_4x4())


def embers(name, c, at, source, count=400, life=70, speed=1.2, spread=.3, gravity=-.06, frames=240, seed=0):
    """Particle simulation: sparks, petals, snow, dust. `source` is the object to copy; negative gravity rises."""
    b = Build()
    b.sheet(lambda u, v: ((u - .5) * spread, (v - .5) * spread, 0), 2, 2, source.data.materials[0].name)
    o = b.obj(name, c, T(at))
    o.modifiers.new("particles", "PARTICLE_SYSTEM")
    s = o.particle_systems[0]
    s.seed = seed
    p = s.settings
    p.count, p.frame_start, p.frame_end, p.lifetime, p.lifetime_random = count, -life, frames, life, .5
    p.normal_factor, p.factor_random, p.brownian_factor, p.drag_factor = speed, speed * .35, 1.6, .12
    p.effector_weights.gravity = gravity
    p.render_type, p.instance_object, p.particle_size, p.size_random = "OBJECT", source, 1, .6
    p.use_rotations, p.rotation_factor_random, p.angular_velocity_factor = True, 1, 2
    o.show_instancer_for_render = o.show_instancer_for_viewport = False
    return o


def camera(name, c, at, look, lens=35, focus=None, fstop=2.0, squeeze=1.0):
    """Depth of field focused on `look` unless a distance is given. squeeze 2 makes anamorphic oval blur."""
    d = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, d)
    d.lens, d.clip_end = lens, 3000
    d.dof.use_dof, d.dof.aperture_fstop, d.dof.aperture_ratio = True, fstop, squeeze
    d.dof.focus_distance = focus or (Vector(look) - Vector(at)).length
    o.location = at
    c.objects.link(o)
    bpy.context.scene.camera = aim(o, Vector(look) - Vector(at))
    return o


def corners(objects):
    bpy.context.view_layer.update()
    return [o.matrix_world @ Vector(p) for o in objects for p in o.bound_box]


def fit(cam, *objects, margin=1.18):
    """Moves the camera along its own view until all of the objects are inside the picture, whatever its shape. Set the picture size first."""
    pts = corners(objects)
    mid = sum(pts, Vector()) / len(pts)
    flat = [k for p in pts for k in (mid + (p - mid) * margin)]
    was = cam.location.copy()
    cam.location = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat)[0]
    cam.data.dof.focus_distance = max(.1, cam.data.dof.focus_distance + (cam.location - was).dot(cam.matrix_world.to_3x3() @ Vector((0, 0, 1))))
    bpy.context.view_layer.update()
    return cam


def seen(columns=36, rows=64):
    """What the camera looks at: the share of the picture each object fills. Air boxes are looked through."""
    s = bpy.context.scene
    dg, cam = bpy.context.evaluated_depsgraph_get(), s.camera
    a, b, _, d = cam.data.view_frame(scene=s)
    M, eye, share = cam.matrix_world, cam.matrix_world.translation, {}
    for i in range(columns):
        for j in range(rows):
            to = (M @ (d + (a - d) * ((i + .5) / columns) + (b - a) * ((j + .5) / rows)) - eye).normalized()
            at = eye
            for _ in range(12):
                hit, p, _, _, o, _ = s.ray_cast(dg, at, to)
                if not hit:
                    break
                if o.display_type != "BOUNDS" and not o.original.hide_render:
                    share[o.name] = share.get(o.name, 0) + 1 / columns / rows
                    break
                at = p + to * .01
    return share


def review(path, *subject, also=()):
    """Looks at a finished picture and says what is wrong: too dark, burnt out, flat, or the subject cut off, tiny or hidden in shade.
    `also`: other things the request names, such as the sea; they need not fit, only be seen."""
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    g = px.reshape(h, w, 4)[..., :3] @ np.array((.2126, .7152, .0722), np.float32)
    say = []
    if np.median(g) < .16:
        say.append(f"TOO DARK: half of the picture is under {np.median(g):.2f}. Raise the light or the exposure")
    if (g > .97).mean() > .10:
        say.append(f"BURNT OUT: {(g > .97).mean():.0%} is pure white. Lower the light or the exposure")
    if np.percentile(g, 95) - np.percentile(g, 5) < .22:
        say.append("FLAT: dark and light parts are too close. Give the light one direction and move it to the side")
    M = s.camera.matrix_world
    ahead = M.to_3x3() @ Vector((0, 0, -1))
    hit, p, face, _, o, _ = s.ray_cast(bpy.context.evaluated_depsgraph_get(), M.translation, ahead)
    if hit and o.display_type != "BOUNDS" and (p - M.translation).length < (1 if face.dot(ahead) > 0 else .25):   # a face seen from its back: inside a rock
        say.append(f"CAMERA BLOCKED: {o.name} is {(p - M.translation).length:.2f} m in front of the lens, or the camera is inside it. Move the camera")
    share = seen() if subject or also else {}
    for o in (*subject, *also):
        if share.get(o.name, 0) < .015:
            say.append(f"NOT SEEN: {o.name} fills {share.get(o.name, 0):.1%} of the picture. Raise or move the camera, or clear what stands in front")
    if subject:
        q = [world_to_camera_view(s, s.camera, p) for p in corners(subject)]
        x0, x1, y0, y1 = min(p.x for p in q), max(p.x for p in q), min(p.y for p in q), max(p.y for p in q)
        if min(x0, y0) < 0 or max(x1, y1) > 1 or min(p.z for p in q) < 0:
            say.append(f"CUT OFF: the subject reaches x {x0:.2f} to {x1:.2f}, y {y0:.2f} to {y1:.2f}; the picture is 0 to 1. Use fit()")
        elif max(x1 - x0, y1 - y0) < .35:
            say.append(f"SMALL: the subject fills only {max(x1 - x0, y1 - y0):.0%} of the picture. Go closer or use fit()")
        a = g[int(max(0, y0) * h):max(int(min(1, y1) * h), 1), int(max(0, x0) * w):max(int(min(1, x1) * w), 1)]
        if a.size and np.percentile(a, 85) < .25:
            say.append("SUBJECT IN SHADE: light it from the camera's side, for example mood(side=-50)")
    print("REVIEW", "; ".join(say) or "nothing measurable is wrong. Now look at it yourself")
    return say


def adapt(keys):
    """Eye adaptation: [(frame, stops)]. Going dark takes the eye longer (2 s) than going bright (half a second)."""
    v = bpy.context.scene.view_settings
    for f, e in keys:
        v.exposure = e
        v.keyframe_insert("exposure", frame=f)


def finish(toward=None, rays=.35, bloom=.13, streak=0.0, warm=(1.07, 1.0, .93), cool=(.985, .995, 1.02), vignette=1.0, saturation=1.03, fringe=.002):
    """Cinematic finish: sun beams (toward), bloom, anamorphic streaks, warm lights over cool shadows, vignette, lens fringe."""
    s = bpy.context.scene
    g = bpy.data.node_groups.new("cinematic finish", "CompositorNodeTree")
    g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = g.nodes.new("CompositorNodeRLayers")
    img = layers.outputs["Image"]
    if toward is not None and rays:                       # only open sky feeds the beams, so trees and roofs cut shafts into them
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.use_pass_z = True
        bpy.context.view_layer.update()
        p = world_to_camera_view(s, s.camera, s.camera.matrix_world.translation + Vector(toward) * 1000)
        if p.z > 0:
            far = nd(g, "CompositorNodeBlur", {0: ma(g, "GREATER_THAN", layers.outputs["Depth"], 5000), "Size": (9, 9)}).outputs[0]
            beams = nd(g, "CompositorNodeGlare", {"Image": mix(g, ma(g, "GREATER_THAN", far, .93), (0, 0, 0, 1), img), "Type": "Sun Beams", "Threshold": .75, "Smoothness": .3, "Strength": 1, "Size": .55, "Tint": (1, .74, .48, 1), "Sun Position": (p.x, p.y)})
            img = mix(g, 1, img, nd(g, "CompositorNodeExposure", {0: beams.outputs["Glare"], 1: math.log2(rays)}).outputs[0], "ADD")
    if bloom:
        img = nd(g, "CompositorNodeGlare", {"Image": img, "Type": "Bloom", "Threshold": 1.2, "Strength": bloom, "Size": .45}).outputs[0]
    if streak:
        img = nd(g, "CompositorNodeGlare", {"Image": img, "Type": "Streaks", "Threshold": 4, "Strength": streak, "Streaks": 2, "Streaks Angle": 0, "Fade": .94, "Tint": (.55, .75, 1, 1)}).outputs[0]
    img = nd(g, "CompositorNodeColorBalance", {0: img, 4: (*cool, 1), 8: (*warm, 1)}).outputs[0]
    img = nd(g, "CompositorNodeHueSat", {0: img, "Saturation": saturation}).outputs[0]
    if vignette:
        w = s.render.resolution_x * s.render.resolution_percentage / 100
        mask = nd(g, "CompositorNodeBlur", {0: nd(g, "CompositorNodeEllipseMask", {"Size": (.92, .86)}).outputs[0], "Size": (w * .22, w * .22), "Type": "Fast Gaussian"}).outputs[0]
        img = mix(g, mask, nd(g, "CompositorNodeExposure", {0: img, 1: -vignette}).outputs[0], img)
    if fringe:
        img = nd(g, "CompositorNodeLensdist", {0: img, "Distortion": fringe, "Dispersion": fringe, "Fit": True}).outputs[0]
    g.links.new(img, g.nodes.new("NodeGroupOutput").inputs[0])
    s.compositing_node_group, s.render.use_compositing = g, True
    return g


def cycles(samples=192, width=1920, height=1080, exposure=0.0, look="AgX - Medium High Contrast", keep=False):
    """GPU path tracing: real global illumination and ambient occlusion. Low samples and a small size for previews."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    s.cycles.device = "CPU"
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices_for_type(kind)
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            s.cycles.device = "GPU"
            break
    y = s.cycles
    y.samples, y.use_adaptive_sampling, y.adaptive_threshold, y.use_denoising = samples, True, .02, True
    y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.volume_bounces, y.transparent_max_bounces = 8, 3, 4, 6, 2, 16
    s.cycles.volume_biased = s.cycles.denoising_use_gpu = True
    y.sample_clamp_indirect, y.blur_glossy = 6, .5
    s.render.use_persistent_data = keep                    # faster animation, but keep it off when baking
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, height, 100
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", look, exposure
    return s


def shoot(path):
    s = bpy.context.scene
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path
