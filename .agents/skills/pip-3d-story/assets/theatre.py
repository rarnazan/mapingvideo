"""Build a reusable reel of physical pocket demonstrations or one custom prop set."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig import *  # Shared material palette, primitive builders, stage, timed cameras.

group("Pocket theatre")
NAMES = ["spectrum", "particles", "rays", "waves", "sunset", "orbit", "balance", "drop"]
N = 3
custom = json.loads(Path(a.episode).read_text()) if a.episode else {}
if custom:
    NAMES = list(custom)
for j, tag in enumerate(NAMES):
    t = j * N
    B0 = (j * 40, 0, 0)
    pa = root(tag, B0)
    p = root("Display", Z, pa)
    gradient(
        "stage" + str(j),
        "ffa361" if tag == "sunset" else "2372a6",
        "61073b" if tag == "sunset" else "061039",
        1.13,
    )
    box("Night", (0, 5, 0), (31, 0.2, 29), "stage" + str(j), 0, pa)
    lamp("Key", (-3, -4, 5), Z, 520, 4, "ffedca", pa)
    lamp("Rim", (3, 2, 3), Z, 482, 3, "8cf5ff", pa)
    for i in range(32):
        ball(
            "Star",
            (random.uniform(-4, 4), 3, random.uniform(-6, 6)),
            random.uniform(0.008, 0.026),
            "shine",
            pa,
            n=10,
        )
    cyl("Base", (0, 0, -1.543), 1.902, 0.31, "navy", pa, b=0.092, n=80)
    loop("Halo", (0, 0, -1.405), 1.773, 1.773, 0.032, "aqua", pa)
    shot(
        t,
        tag,
        [
            (t, (-1.94, -7.76, 1.88), (0, 0, -0.209), 4.395, -5, 0, 10),
            (t + N - 0.035, (0.806, -6.97, 0.506), (0, 0, -0.133), 3.746, 3, 0, 10),
        ],
        B0,
    )
    turn(p, [(t, (0, -4, 8)), (t + 1.84, (0, 1, -9)), (t + 3, (0, 4, -12))])
    move(p, [(t, (0, 0, -0.185)), (t + 1.28, (0, 0, 0.116)), (t + 3, (0, 0, -0.087))])

    def dots(v, k=1):
        return tuple(i * k for i in v)

    if tag in custom:
        for it in custom[tag]:
            kind, loc, dim, m, to, delay = it
            src = root("Act", loc, p)
            move(src, [(t + delay, loc), (t + 1.72 + delay, to), (t + 3, loc)])
            vis(src, t + delay, t + 3)
            if kind == "ball":
                ball("Dot", Z, dim, m, src)
            if kind == "box":
                box("Block", Z, dim, m, min(dim) * 0.15, src)
            if kind == "ring":
                loop("Ring", Z, *dim, m, src, (P / 2, 0, 0))
            if kind == "bar":
                tube("Bar", [Z, dim], 0.036, m, src)
    elif tag == "spectrum":
        v = [
            (x, y, z)
            for y in [-0.46, 0.46]
            for x, z in [(-0.692, -0.61), (0.691, -0.61), (0, 0.794)]
        ]
        mesh(
            "Prism", v, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "glass", p
        )
        for i in range(3):
            for k in [0, 3]:
                tube("Edge", [v[k + i], v[k + (i + 1) % 3]], 0.025, "aqua", p)
            tube("Side", [v[i], v[i + 3]], 0.025, "aqua", p)
        tube("White beam", [(-2, 0, 0.531), (0, 0, 0)], 0.092, "light", p)
        for k, m in enumerate(["red", "sun", "lemon", "leaf", "aqua", "pool", "lilac"]):
            o = tube("Rainbow", [Z, (2, 0, 0.89 - 0.284 * k)], 0.046, m, p)
            vis(o, t + 0.132 * k, t + N)
    elif tag in ["particles", "orbit"]:
        if tag == "particles":
            for i in range(15):
                k = root(
                    "Molecule",
                    (
                        random.uniform(-1.26, 1.26),
                        random.uniform(-0.77, 0.77),
                        random.uniform(-1.11, 1.73),
                    ),
                    p,
                )
                col = "aqua" if i % 3 else "lilac"
                ball("A", (-0.102, 0, 0), 0.159, col, k)
                ball("B", (0.102, 0, 0), 0.159, col, k)
                turn(k, [(t, (0, i * 19, 0)), (t + 3, (0, i * 19 + 225, 80))])
                move(
                    k,
                    [
                        (t, k.location.copy()),
                        (t + 3, k.location + Vector((0.24 * cos(i), 0.19, 0.356 * sin(3 * i)))),
                    ],
                )
        else:
            ball("Star", Z, 0.567, "sun", p)
            for k in range(3):
                o = root("System", Z, p, (R(22 + k * 11), R(22 * k), 0))
                ra = 0.895 + 0.301 * k
                loop("Orbit", Z, ra, ra, 0.012, "glint", o)
                h = root("Pivot", Z, o)
                ball("Satellite", (ra, 0, 0), 0.146, ["stripe", "milk", "leaf"][k], h)
                turn(h, [(t, (0, 0, k * 111)), (t + 3, (0, 0, k * 111 + 350 - k * 57))])
    elif tag in ["rays", "waves"]:
        if tag == "rays":
            ball("Target", Z, 0.309, "pool", p)
            tube("In", [(-2, 0, 0.02), (2, 0, 0.02)], 0.049, "red", p)
            for i in range(10):
                u = (i + 0.55) * T / 10
                d = (cos(u), 0, sin(u))
                tube("Out", [dots(d, 0.25), dots(d, 1.403)], 0.026, "aqua", p)
                q = ball("Photon", Z, 0.086, "shine", p)
                move(q, [(t, (-2, 0, 0)), (t + 0.68, Z), (t + 2.72, dots(d, 1.48))])
        else:
            for k in range(2):
                o = tube(
                    "Wave",
                    [
                        (i / 50, 0, 0.6 - k * 1.12 + 0.312 * sin(i * 0.111 * (k + 1)))
                        for i in range(-145, 146)
                    ],
                    0.063,
                    "aqua" if k else "red",
                    p,
                    False,
                    False,
                )
                move(o, [(t, (-0.74, 0, 0)), (t + 3, (0.681, 0, 0))])
    elif tag == "sunset":
        o = ball("Sun", Z, 0.887, "sun", p)
        move(o, [(t, (0.067, 0, 0.994)), (t + 3, (0, 0, -0.132))])
        for k in range(10):
            ball(
                "Cloud",
                (random.uniform(-2, 2), -0.73, random.uniform(-1.022, -0.492)),
                (0.838, 0.53, 0.251),
                "cherry" if k % 2 else "lilac",
                p,
            )
    elif tag == "balance":
        cyl("Pivot", (0, 0, -0.614), 0.135, 1.54, "gold", p)
        q = root("Scales", Z, p)
        box("Arm", Z, (2.7, 0.13, 0.14), "milk", 0.048, q)
        turn(q, [(t, (0, -19, 0)), (t + 1.28, (0, 12, 0)), (t + 2.3, (0, 0, 0))])
        for k in [-1, 1]:
            ball("Weight", (1.077 * k, 0, 0.391), 0.321, "red" if k < 0 else "aqua", q)
    elif tag == "drop":
        q = ball("Drop", Z, (0.243, 0.243, 0.296), "aqua", p)
        move(q, [(t, (0, 0, 1.839)), (t + 1.136, (0, 0, -0.89)), (t + 1.43, (0, 0, -1.8))])
        for i in range(4):
            o = loop("Ripple", (0, 0, -0.768), 1, 1, 0.029, "aqua", p)
            vis(o, t + 0.924 + 0.254 * i, t + 3, 1.71 - i * 0.311, 0.961)
S.frame_end = len(NAMES) * F * N
S.frame_set(1)
S.camera = shots[0][1]
render()
