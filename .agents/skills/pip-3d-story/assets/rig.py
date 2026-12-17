"""PIP · Blender 5.3 shot rig and materials. Imported only from the Blender entry points."""

import bpy as B, sys, os, math, random, argparse, json
from math import sin, cos, radians as R, pi as P, tau as T, sqrt, atan2
from mathutils import Vector, Euler
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--save")
ap.add_argument("--out", default="p")
ap.add_argument("--proof", default="")
ap.add_argument("--width", type=int, default=288)
ap.add_argument("--samples", type=int, default=3)
ap.add_argument("--episode")
ap.add_argument("--gpu", action="store_true")
ap.add_argument("--range")
ap.add_argument("--fps", type=int, default=30)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
random.seed(639)
B.ops.wm.read_factory_settings(use_empty=True)
D = B.data
S = B.context.scene
F = a.fps
r = S.render
r.engine = "CYCLES"
r.resolution_percentage = 100
r.fps = F
r.resolution_x = a.width
r.resolution_y = round(a.width * 16 / 9)
r.image_settings.file_format = "JPEG"
r.image_settings.quality = 98
S.cycles.samples = a.samples
S.cycles.use_denoising = True
S.cycles.max_bounces = 4
S.cycles.diffuse_bounces = 2
S.cycles.glossy_bounces = 2
S.cycles.transparent_max_bounces = 12
S.cycles.sample_clamp_indirect = 4
r.use_persistent_data = True
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.world = D.worlds.new("Blue hour")
S.world.use_nodes = True
S.world.node_tree.nodes["Background"].inputs[0].default_value = (0.24, 0.36, 0.57, 1)
S.world.node_tree.nodes["Background"].inputs[1].default_value = 0.49
if a.gpu:
    pref = B.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "OPTIX"
    pref.get_devices()
    available = [d for d in pref.devices if d.type == "OPTIX"]
    assert available, "No OptiX accelerator"
    S.cycles.device = "GPU"
    for d in pref.devices:
        d.use = d.type == "OPTIX"
M = {}
Z = (0, 0, 0)
O = (1, 1, 1)


def color(s):
    return tuple(((int(s[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)) + (1,)


def mat(name, c, rough=0.42, metal=0, glow=0, alpha=1, noise=None):
    m = M[name] = D.materials.new(name)
    m.diffuse_color = color(c)
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = n.get("Principled BSDF")
    i = bs.inputs
    i["Base Color"].default_value = color(c)
    i["Roughness"].default_value = rough
    i["Metallic"].default_value = metal
    if glow:
        i["Emission Color"].default_value = color(c)
        i["Emission Strength"].default_value = glow
    if alpha < 1:
        mix = n.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        t = n.new("ShaderNodeBsdfTransparent")
        link(t.outputs[0], mix.inputs[1])
        link(bs.outputs[0], mix.inputs[2])
        link(mix.outputs[0], n.get("Material Output").inputs[0])
        m.diffuse_color = (*color(c)[:3], alpha)
    if noise:
        tx = n.new("ShaderNodeTexNoise")
        tx.inputs["Scale"].default_value = noise[0]
        tx.inputs["Detail"].default_value = 2
        bp = n.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = noise[1]
        bp.inputs["Distance"].default_value = 0.012
        link(tx.outputs["Fac"], bp.inputs["Height"])
        link(bp.outputs["Normal"], i["Normal"])
    return m


def gradient(name, c1, c2, p=1):
    m = mat(name, c1)
    n = m.node_tree.nodes
    l = m.node_tree.links.new
    t = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l(t.outputs["Generated"], sep.inputs[0])
    g = n.new("ShaderNodeValToRGB")
    g.color_ramp.elements[0].color = color(c1)
    g.color_ramp.elements[1].color = color(c2)
    l(sep.outputs[2], g.inputs[0])
    g.color_ramp.elements[0].position = 0.14
    g.color_ramp.elements[1].position = 0.77
    e = n.new("ShaderNodeEmission")
    l(g.outputs[0], e.inputs[0])
    e.inputs[1].default_value = p
    l(e.outputs[0], n.get("Material Output").inputs[0])
    return name


for name, c in dict(
    eye="fff9e8",
    navy="102244",
    milk="fbecd5",
    red="f63238",
    lip="460e20",
    tongue="ff556a",
    mint="3ffee6",
    pine="005253",
    leaf="57ca50",
    jade="00a080",
    freck="ffed97",
    blush="e94025",
    pool="1174bc",
    stripe="71d9ee",
    black="0a0c20",
    ivory="eee9dd",
    trim="95afc3",
    shadow="204565",
    wall="e6e6de",
    seat="163259",
    icing="fb4881",
    bread="d97d24",
    golden="ffb527",
    cherry="fe5263",
    lilac="907fff",
).items():
    mat(name, c)
mat("peel", "ff770c", 0.47, noise=(85, 0.20))
mat("velvet", "106084", 0.66, noise=(160, 0.23))
mat("cloth", "008c91", 0.73, noise=(125, 0.22))
mat("webbing", "15233c", 0.58, noise=(100, 0.28))
mat("gold", "ffa823", 0.26, 0.42)
mat("steel", "bfd9e3", 0.24, 0.75)
mat("ink", "190e20", 0.34)
mat("shine", "fffdf7", 0.25, 0, 0.65)
mat("light", "fff0c4", 0.25, 0, 3)
mat("aqua", "5de7ff", 0.24, 0.18, 0.45)
mat("frost", "bbebff", 0.23, 0.05, 0.12, 0.149)
mat("glass", "88cdff", 0.17, 0.24, 0.15, 0.115)
mat("glint", "f1fcff", 0.21, 0, 0.46, 0.39)
mat("sun", "ff9912", 0.26, 0.18, 0.5)
mat("lemon", "ffdd43", 0.29, 0, 0.32)
mat("ray", "fff9bc", 0.25, 0, 1.1)
mat("cloud", "fcfaff", 0.75, 0, 0.59)
font = D.fonts.load(str(ROOT / "fonts/Montserrat-ExtraBold.ttf"))
font.pack()


def group(name):
    global C
    C = D.collections.new(name)
    S.collection.children.link(C)


def obj(name, data, loc, m=None, parent=None, rot=Z, sc=O):
    o = D.objects.new(name, data)
    C.objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = sc
    if m is not None:
        data.materials.append(M[m])
    return o


def root(name, loc=Z, parent=None, rot=Z):
    o = obj(name, None, loc, None, parent, rot)
    o.empty_display_size = 0.18
    return o


def mesh(name, v, f, m, parent=None, loc=Z, smooth=False, rot=Z):
    d = D.meshes.new(name)
    d.from_pydata(v, [], f)
    d.update()
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(f))
    return obj(name, d, loc, m, parent, rot)


def bevel(o, r, n=4):
    if r > 0:
        b = o.modifiers.new("Soft mould", "BEVEL")
        b.width = r
        b.segments = n
        b.harden_normals = True
        b.limit_method = "ANGLE"
        b.angle_limit = 0.49
        o.modifiers.new("Highlights", "WEIGHTED_NORMAL")
    return o


def box(name, loc, dims, m, rad=0, pa=None, rot=Z):
    x, y, z = [d / 2 for d in dims]
    v = [(i * x, j * y, k * z) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    return bevel(
        mesh(
            name,
            v,
            [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)],
            m,
            pa,
            loc,
            False,
            rot,
        ),
        rad,
        5,
    )


def lathe(name, rows, m, pa=None, loc=Z, n=36, rot=Z):
    v = [(rx * cos(T * i / n), ry * sin(T * i / n), z) for z, rx, ry in rows for i in range(n)]
    f = [
        (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
        for j in range(len(rows) - 1)
        for i in range(n)
    ]
    f.extend([tuple(reversed(range(n))), tuple(range(len(v) - n, len(v)))])
    return mesh(name, v, f, m, pa, loc, True, rot)


balls = {}


def ball(name, loc, sz, m, pa=None, rot=Z, n=32):
    if isinstance(sz, (int, float)):
        sz = (sz,) * 3
    key = (m, n)
    if key in balls:
        return obj(name, balls[key], loc, None, pa, rot, sz)
    o = lathe(
        name,
        [
            (sin(f), cos(f), cos(f))
            for f in [-1.5707 + 3.1414 * j / (n // 2) for j in range(n // 2 + 1)]
        ],
        m,
        pa,
        loc,
        n,
        rot,
    )
    o.scale = sz
    balls[key] = o.data
    return o


def cyl(name, loc, rad, h, m, pa=None, rot=Z, b=0.012, n=40):
    return bevel(lathe(name, [(-h / 2, rad, rad), (h / 2, rad, rad)], m, pa, loc, n, rot), b, 3)


def tube(name, pts, rad, m, pa=None, loop=False, bezier=True):
    d = D.curves.new(name, "CURVE")
    d.dimensions = "3D"
    d.resolution_u = 10
    d.bevel_resolution = 3
    d.bevel_depth = rad
    d.use_fill_caps = True
    s = d.splines.new("BEZIER" if bezier else "POLY")
    if bezier:
        s.bezier_points.add(len(pts) - 1)
        for b, p in zip(s.bezier_points, pts):
            b.co = p
            b.handle_left_type = b.handle_right_type = "AUTO"
    else:
        s.points.add(len(pts) - 1)
        for b, p in zip(s.points, pts):
            b.co = (*p, 1)
    s.use_cyclic_u = loop
    return obj(name, d, Z, m, pa)


def loop(name, loc, ra, rb, th, m, pa=None, rot=Z):
    o = tube(
        name,
        [(ra * cos(T * j / 48), rb * sin(T * j / 48), 0) for j in range(48)],
        th,
        m,
        pa,
        True,
        False,
    )
    o.location = loc
    o.rotation_euler = rot
    return o


def text(name, words, loc, h, m, pa=None, rot=(P / 2, 0, 0), depth=0.003):
    d = D.curves.new(name, "FONT")
    d.body = words
    d.font = font
    d.size = h
    d.align_x = "CENTER"
    d.align_y = "CENTER"
    d.extrude = depth
    d.bevel_depth = 0.001
    return obj(name, d, loc, m, pa, rot)


def lamp(name, loc, to, p, size, c, pa=None):
    d = D.lights.new(name, "AREA")
    d.energy = p
    d.shape = "DISK"
    d.size = size
    d.color = color(c)[:3]
    o = obj(name, d, loc, None, pa)
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def key(o, path, t, value):
    setattr(o, path, value)
    o.keyframe_insert(data_path=path, frame=round(t * F) + 1)


def scale(o, t, s):
    key(o, "scale", t, (s,) * 3 if isinstance(s, (int, float)) else s)


def move(o, keys):
    for t, loc in keys:
        key(o, "location", t, loc)


def turn(o, keys):
    for t, rot in keys:
        key(o, "rotation_euler", t, tuple(R(j) for j in rot))


def vis(o, start, end=80, s=1, attack=0.16):
    for t, v in [
        (start, 0.00001),
        (start + attack, 1.08),
        (start + 1.6 * attack, 1),
        (end, 1),
        (end + 0.11, 0.00001),
    ]:
        scale(o, t, v * s)


def rim(w, h, y, k=0.69, n=96):
    sp = lambda v: math.copysign(abs(v) ** k, v)
    return [(w * sp(cos(i * T / n)), y, h * sp(sin(i * T / n))) for i in range(n)]


def mould(name, rows, m, pa, k=0.69):
    n = 96
    v = sum([rim(w, h, y, k, n) for w, h, y in rows], [])
    f = [
        (a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i)
        for a in range(len(rows) - 1)
        for i in range(n)
    ]
    return mesh(name, v, f, m, pa, smooth=True)


shots = []


def shot(t, name, keys, base=Z):
    d = D.cameras.new(name)
    o = obj(name, d, Z)
    d.sensor_fit = "HORIZONTAL"
    d.sensor_width = 36
    d.clip_start = 0.004
    d.clip_end = 220
    d.dof.use_dof = True
    d.dof.aperture_fstop = 2.7
    d.dof.aperture_blades = 7
    d.dof.aperture_ratio = 1.11
    if not shots:
        S.camera = o
    shots.append((t, o))
    S.timeline_markers.new(name, frame=round(t * F) + 1).camera = o
    for sec, pos, aim, width, *more in keys:
        pos = Vector(pos) + Vector(base)
        aim = Vector(aim) + Vector(base)
        dl = (aim - pos).length
        rot = (aim - pos).to_track_quat("-Z", "Y").to_euler()
        rot.rotate_axis("Z", R(more[0] if more else 0))
        key(o, "location", sec, pos)
        key(o, "rotation_euler", sec, rot)
        key(d, "lens", sec, 36 * dl / width)
        key(d.dof, "focus_distance", sec, dl + (more[1] if len(more) > 1 else 0))
        key(d.dof, "aperture_fstop", sec, more[2] if len(more) > 2 else 3.8)
    return o


def render():
    if a.save:
        for ar in B.context.screen.areas:
            if ar.type == "VIEW_3D":
                ar.spaces.active.region_3d.view_perspective = "CAMERA"
                ar.spaces.active.overlay.show_overlays = False
        B.context.preferences.filepaths.save_version = 0
        B.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
    out = Path(a.out)
    out.mkdir(exist_ok=True, parents=True)
    if a.proof:
        for t in map(float, a.proof.split(",")):
            S.frame_set(round(t * F) + 1)
            r.filepath = str(out.resolve() / f"{t:05.2f}.jpg")
            B.ops.render.render(write_still=True)
    if a.range:
        start, end = map(int, a.range.split(":"))
        S.frame_start = start
        S.frame_end = end or S.frame_end
        r.filepath = str(out.resolve() / "f_####")
        r.use_overwrite = False
        B.ops.render.render(animation=True)
