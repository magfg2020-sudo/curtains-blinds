# SPDX-License-Identifier: GPL-3.0-or-later
"""Builds the mesh of a curtain or a blind from its settings.

Local space: the origin is the middle of the bottom edge of the opening, on the wall. x goes to the right as seen from the room,
z goes up, the room is at negative y."""
import math
import random

import bpy
from mathutils import Vector

CLOTH, SLAT, METAL = range(3)
MATS = ["Curtain Cloth", "Blind Slats", "Curtain Rod"]
COLOR, COLOR2, LOOK, SHEER = "cb_color", "cb_color2", "cb_pattern", "cb_sheer"
CURTAINS = {"PLEATED", "EYELET", "SHEER"}
_cloth = dict(side=.18, top=.12, gap=.09, sheer=0.0, sheers=False, tie=False, open=.35, hold="ROD", to_floor=True)
_blind = dict(side=.04, top=.06, gap=.04, sheer=0.0, open=.3, to_floor=False)
STYLES = {
    "PLEATED": dict(_cloth, color=(.42, .11, .07)),
    "EYELET": dict(_cloth, color=(.13, .20, .27)),
    "SHEER": dict(_cloth, color=(.85, .84, .80), sheer=.55, open=0.0, hold="TRACK", top=.08),
    "ROLLER": dict(_blind, color=(.62, .58, .48)),
    "ROMAN": dict(_blind, color=(.55, .47, .36), open=.4),
    "VENETIAN": dict(_blind, color=(.78, .76, .72), open=0.0, slat=.05, tilt=math.radians(25)),
    "VERTICAL": dict(_blind, color=(.70, .68, .62), open=0.0, slat=.1, tilt=math.radians(35), gap=.09),
}
NODES = {1: (6, 12), 2: (10, 26), 3: (18, 56)}  # points per fold, rows


class Mesh:
    def __init__(self, s):
        self.s, self.v, self.f, self.m, self.uv, self.smooth, self.thin = s, [], [], [], [], [], []

    def add(self, verts, faces, mat, uv=None, smooth=True, sheer=0.0):
        n = len(self.v)
        self.v += verts
        self.f += [tuple(i + n for i in f) for f in faces]
        self.m += [mat] * len(faces)
        self.smooth += [smooth] * len(faces)
        self.uv += uv or [(v[0], v[2]) for v in verts]
        self.thin += [sheer] * len(verts)

    def grid(self, rows, mat, uv=None, sheer=0.0, loop=False, smooth=True):
        """Rows of points of the same length."""
        n, k = len(rows[0]), len(rows)
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n if loop else n - 1)]
        self.add([p for r in rows for p in r], F, mat, [q for r in uv for q in r] if uv else None, smooth, sheer)

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        if min(x1 - x0, y1 - y0, z1 - z0) < 1e-5:
            return
        self.add([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat, smooth=False)

    def rod(self, a, b, r, mat, n=12):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = [(u * math.cos(math.tau * i / n) + w * math.sin(math.tau * i / n)) * r for i in range(n)]
        self.add([tuple(p + q) for p in (a, b) for q in ring], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], mat)
        self.add([tuple(a + q) for q in ring] + [tuple(b + q) for q in ring], [tuple(reversed(range(n))), tuple(range(n, 2 * n))], mat, smooth=False)

    def ball(self, c, r, mat, n=12):
        P = [(c[0] + r * math.sin(math.pi * j / 8) * math.cos(math.tau * i / n), c[1] + r * math.sin(math.pi * j / 8) * math.sin(math.tau * i / n), c[2] - r * math.cos(math.pi * j / 8)) for j in range(1, 8) for i in range(n)]
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(6) for i in range(n)]
        P += [(c[0], c[1], c[2] - r), (c[0], c[1], c[2] + r)]
        F += [((i + 1) % n, i, 7 * n) for i in range(n)] + [(6 * n + i, 6 * n + (i + 1) % n, 7 * n + 1) for i in range(n)]
        self.add(P, F, mat)

    def ring(self, c, R, r, mat, n=14, k=6):
        """Round the x axis."""
        P = [(c[0] + r * math.sin(math.tau * j / k), c[1] + (R + r * math.cos(math.tau * j / k)) * math.cos(math.tau * i / n), c[2] + (R + r * math.cos(math.tau * j / k)) * math.sin(math.tau * i / n)) for i in range(n) for j in range(k)]
        self.add(P, [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)], mat)


def smoothstep(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def panel(out, s, rnd, sgn, half, wide, z0, z1, y, opened, fold, neat, tie, sheer, reach):
    """One piece of cloth. sgn -1 hangs at the left end, 1 at the right end. Returns the places where it crosses the middle line at the top."""
    per, rows = NODES[s.detail]
    n = max(2, round(wide / fold))
    cloth = wide * s.fullness / n  # length of the cloth in one fold
    stack = min(wide, n * max(.022, fold * .28))
    now = wide + (stack - wide) * opened
    low_tie = z0 + (z1 - z0) * .40
    w_tie, w_low = min(now, n * .009 + .05), min(now, n * .024 + .05)
    if tie:
        rows = int(rows * 1.7)
    jit = [rnd.uniform(-1, 1) for _ in range(n)]
    amp = [rnd.uniform(-1, 1) for _ in range(n)]
    sway = [rnd.uniform(0, math.tau) for _ in range(3)]
    P, UV, cross = [], [], []
    for j in range(rows + 1):
        f = j / rows
        z = z1 + (z0 - z1) * f
        loose = s.mess * (.25 + .75 * smoothstep(f * 1.4))
        w = now
        if tie:
            if z > low_tie:
                w = w_tie + (now - w_tie) * ((z - low_tie) / (z1 - low_tie)) ** 1.9
            else:
                w = w_tie + (w_low - w_tie) * smoothstep((low_tie - z) / max(1e-6, low_tie - z0) * 1.5)
        cut = [0.0]
        for q in jit:
            cut.append(cut[-1] + 1 + .45 * loose * q)
        k = w / cut[-1]
        row, ruv = [], []
        for i in range(n):
            p = (cut[i + 1] - cut[i]) * k
            a = .25 * math.sqrt(max(0, cloth * cloth - p * p)) * (1 + .35 * loose * amp[i])
            a = min(a, reach) * (neat + (1 - neat) * smoothstep(f * 5))
            if tie:
                a = min(a, .032 + .5 * abs(z - low_tie))
            for g in range(per + (i == n - 1)):
                t = g / per
                x = cut[i] * k + p * (t + .7 * math.sin(4 * math.pi * t) / (4 * math.pi)) + .012 * loose * math.sin(sway[0] + z * 2.3 + i * .7) * min(1, w / .3)
                yy = a * math.cos(math.tau * t) + .010 * loose * math.sin(sway[1] + i * 1.3 + z * 1.7)
                row.append((sgn * (half - x), y + yy, z + (.006 * s.mess * math.sin(sway[2] + i * 2.1) if j == rows else 0)))
                ruv.append(((i + t) * cloth, z - z0))
                if j == 0 and g in (round(per * .25), round(per * .75)):
                    cross.append((sgn * (half - x), g < per / 2))
        P.append(row)
        UV.append(ruv)
    out.grid(P, CLOTH, UV, sheer)
    if tie:
        # A band round the cloth, lower on the inner side, and a cord to the wall
        m, rx, ry = 28, w_tie / 2 + .014, min(reach, .032) + .016
        band = []
        for h, thick in ((-.03, 0), (.03, 0), (.03, .004), (-.03, .004), (-.03, 0)):
            band.append([(sgn * (half - w_tie / 2 - (rx + thick) * math.cos(math.tau * i / m)), y + (ry + thick) * math.sin(math.tau * i / m), low_tie + h - .35 * rx * math.cos(math.tau * i / m)) for i in range(m)])
        out.grid(band, CLOTH, [[(i * .02, j * .02) for i in range(m)] for j in range(5)], 0, True, False)
        end = (sgn * (half + .014), low_tie + .35 * rx)
        out.rod((end[0], y, end[1]), (end[0] + sgn * .012, -.004 if s.gap > 0 else y + .06, end[1] + .02), .004, METAL, 8)
    return cross


def curtains(out, s, rnd, half, z0, z1):
    y, fold = -s.gap, s.fold
    reach = max(.012, abs(s.gap) - .015) if s.gap > 0 else .06
    sheet = s.sheer
    if s.sheers:
        # the thin one hangs near the wall
        deep = min(.028, reach)
        ys = y if s.gap <= 0 else -max(.02, min(s.gap, .045))
        panel(out, s, rnd, -1, half, 2 * half, z0 + .01, z1 - .02, ys, 0, .07, .7, False, .62, deep)
        most = min(reach, .1, .25 * fold * s.fullness * (1 + .35 * s.mess) * 1.3)
        y = ys - deep - most - .02 * s.mess - .004
        out.box(-half, half, ys - .008, ys + .008, z1 - .02, z1 - .005, METAL)
    reach = min(reach, .1)
    r = .0125
    eyes = s.style == "EYELET"
    hold = "ROD" if eyes else s.hold
    ztop = z1 + .035 if eyes else z1 - .032 if hold == "ROD" else z1 - .012
    parts = [(-1, half + .004), (1, half + .004)] if s.sides == "BOTH" else [(-1 if s.sides == "LEFT" else 1, 2 * half)]
    neat = 1 if eyes else .62
    for sgn, wide in parts:
        for x, first in panel(out, s, rnd, sgn, half, wide, z0, ztop, y, s.open, fold, neat, s.tie, sheet, reach):
            if hold == "ROD" and (eyes or first):
                out.ring((x, y, z1), .021, .0042 if eyes else .0028, METAL, *((14, 6) if s.detail > 1 else (8, 4)))
    if hold == "ROD":
        e = half + .07
        out.rod((-e, y, z1), (e, y, z1), r, METAL, 16)
        for q in (-1, 1):
            out.ball((q * (e + .016), y, z1), .026, METAL, 16)
        if s.gap > 0:
            m = max(2, math.ceil(2 * half / 2.2) + 1)
            for i in range(m):
                x = -half - .035 + (2 * half + .07) * i / (m - 1)
                out.rod((x, y, z1), (x, -.004, z1), .007, METAL)
                out.rod((x, -.008, z1), (x, 0, z1), .024, METAL, 16)
    elif hold == "TRACK":
        out.box(-half - .01, half + .01, y - .012, y + .012, z1 - .012, z1 + .008, METAL)


def lift(s, high, least):
    return max(min(least, high), high * (1 - s.open))


def roller(out, s, half, z0, z1):
    high = z1 - z0
    h = lift(s, high, .06)
    r = .014 + .010 * math.sqrt(1 - h / high) if high else .014
    y = -s.gap - .02
    w = half - .018
    out.rod((-w, y, z1 - .03), (w, y, z1 - .03), r, CLOTH, 20)
    for q in (-1, 1):
        a, b = sorted((q * half, q * (half - .014)))
        out.box(a, b, y - .03, y + .03 if s.gap <= 0 else 0, z1 - .06, z1, METAL)
    back = y + r  # the cloth falls behind the tube
    rows = 2
    Z = [z1 - .03 + (z1 - h + .012 - (z1 - .03)) * j / rows for j in range(rows + 1)]
    out.grid([[(x, back, z) for x in (-w, 0, w)] for z in Z], CLOTH, [[(x + w, z1 - z) for x in (-w, 0, w)] for z in Z], s.sheer)
    out.box(-w, w, back - .007, back + .007, z1 - h, z1 - h + .024, SLAT)
    if s.cord:
        for d in (-.012, .012):
            out.rod((half - .007, y + d, z1 - .03), (half - .007, y + d, z1 - .03 - min(high * .7, 1.1)), .0014, METAL, 6)
        a = z1 - .03 - min(high * .7, 1.1)
        out.rod((half - .007, y - .013, a), (half - .007, y + .013, a), .0014, METAL, 6)


def roman(out, s, half, z0, z1):
    high = z1 - z0
    n = max(1, round(high / max(.05, s.fold * 1.8)))
    part = high / n
    y = -s.gap
    step = min(.02, part * .15)
    h = lift(s, high, part + step * (n - 1) if n > 1 else high)
    # from below: whole parts are drawn together, one part is on its way
    gone = (high - h) / max(1e-6, part - step)
    spaces = []
    for i in range(n - 1):
        spaces.append(part - (part - step) * min(1, max(0, gone - (n - 2 - i))))
    spaces.append(part)
    k = 6 if s.detail == 1 else 10 if s.detail == 2 else 16
    t = .009
    prof = [(0.0, z1)]
    z = z1
    lay = [sp < part * .999 for sp in spaces]
    for i, sp in enumerate(spaces):
        nxt = z - sp
        if lay[i]:
            under = sum(lay[i + 1:]) + 1  # layers that lie behind this loop
            a, b = under * 2 * t, (under + 1) * 2 * t
            drop = max(.0, (part - sp) / 2)
            full = smoothstep(drop / (part * .3))
            a, b = a * full, b * full + (1 - full) * drop
            low = nxt - drop + b
            prof += [(b * .55, z - .001), (b * .9, z - .006), (b, z - .016)] if sp > .018 or drop > .03 else [(b, z - sp / 2)]
            mid, r = (a + b) / 2, (b - a) / 2
            prof += [(mid + r * math.cos(math.pi * g / k), low - r * math.sin(math.pi * g / k)) for g in range(k + 1)]
            prof += [(a, nxt + .006), (a * .6, nxt + .002)]
        else:
            belly = .010 * s.mess
            prof += [(belly * math.sin(math.pi * g / 4), z - sp * g / 4) for g in range(1, 4)]
        prof.append((0.0, nxt))
        z = nxt
    d, L = 0, [0.0]
    for p, q in zip(prof, prof[1:]):
        d += math.dist(p, q)
        L.append(d)
    m = 4
    X = [-half + 2 * half * i / m for i in range(m + 1)]
    out.grid([[(x, y - p[0], p[1]) for x in X] for p in prof], CLOTH, [[(x + half, high - q) for x in X] for q in L], s.sheer)
    out.box(-half, half, y + .002, max(y + .03, 0) if s.gap > 0 else y + .03, z1 - .03, z1 + .004, SLAT)
    out.box(-half + .004, half - .004, y + .001, y + .007, z + .004, z + .03, SLAT)
    if s.cord:
        out.rod((half - .03, y + .012, z1 - .02), (half - .03, y + .012, z1 - high * .75), .0014, METAL, 6)


def slat(out, c, wide, half, turn, detail, sheer=0.0, upright=None):
    """A thin arched strip, along x, or hanging between two heights."""
    k = 2 if detail == 1 else 4 if detail == 2 else 8
    arch, t = wide * .07, .0007 if upright else max(.0006, wide * .012)
    line = [(-wide / 2 + wide * i / k, arch * (1 - (2 * i / k - 1) ** 2)) for i in range(k + 1)]
    loop = [(a, b + t) for a, b in line] + [(a, b - t) for a, b in reversed(line)]
    co, si = math.cos(turn), math.sin(turn)
    n = len(loop)
    if upright:
        ends = [[(c[0] + a * co - b * si, c[1] + a * si + b * co, z) for a, b in loop] for z in upright]
        uv = [[(a + wide / 2, z) for a, b in loop] for z in upright]
    else:
        ends = [[(x, c[1] + a * co - b * si, c[2] + a * si + b * co) for a, b in loop] for x in (half, -half)]
        uv = [[(x, a) for a, b in loop] for x in (half, -half)]
    V = ends[0] + ends[1]
    mat = CLOTH if upright else SLAT
    sides = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    out.add(V, sides, mat, uv[0] + uv[1], False, sheer)
    out.smooth[-n:] = [i not in (k, n - 1) for i in range(n)]
    out.add(V, [tuple(reversed(range(n))), tuple(range(n, 2 * n))], mat, uv[0] + uv[1], False, sheer)


def venetian(out, s, half, z0, z1):
    wide = s.slat
    y = -s.gap - wide / 2
    head, rail = .035, .014
    pitch = wide * .84
    n = max(1, int((z1 - z0 - head - rail) / pitch))
    flat = max(.003, wide * .09)
    high = z1 - z0
    h = lift(s, high, head + rail + n * flat)
    # the lowest slats lie on the bottom rail
    room = h - head - rail
    lying = 0 if n * pitch <= room + 1e-6 else min(n, math.ceil((n * pitch - room) / (pitch - flat)))
    bottom = z1 - h
    out.box(-half, half, y - wide / 2 - .004, y + wide / 2 + .004, z1 - head, z1, METAL)
    out.box(-half + .003, half - .003, y - wide / 2, y + wide / 2, bottom, bottom + rail, SLAT)
    top, w = z1 - head, half - .003
    for i in range(n - lying):
        slat(out, (0, y, top - pitch * (i + .5)), wide, w, s.tilt, s.detail)
    for i in range(lying):
        slat(out, (0, y, bottom + rail + flat * (i + .5) - wide * .035), wide, w, 0, s.detail)
    m = max(2, math.ceil(2 * half / .8))
    for i in range(m):
        x = -half + min(.15, half * .4) + (2 * half - 2 * min(.15, half * .4)) * i / (m - 1)
        for q in (-1, 1):
            d = abs(math.cos(s.tilt)) * wide / 2 + .0015
            out.rod((x, y + q * d, top), (x, y + q * d, bottom + rail), .0009, METAL, 5)
    if s.cord:
        out.rod((-half + .05, y - wide / 2 - .01, z1 - head * .5), (-half + .05, y - wide / 2 - .01, z1 - min(high * .6, .9)), .004, METAL, 8)
    return n


def vertical(out, s, half, z0, z1):
    wide = s.slat
    n = max(1, math.ceil(2 * half / (wide * .9)))
    y = -s.gap
    pitch = 2 * half / n
    out.box(-half, half, y - .02, y + .02, z1 - .03, z1, METAL)
    side = {"LEFT": [(-1, n)], "RIGHT": [(1, n)], "BOTH": [(-1, n - n // 2), (1, n // 2)]}[s.sides]
    turn = s.tilt + (math.radians(84) - s.tilt) * smoothstep(s.open * 4)
    if s.open > 0:
        turn = max(turn, math.radians(84) * smoothstep(s.open * 4))
    for sgn, m in side:
        for i in range(m):
            p = pitch + (min(pitch, .014) - pitch) * s.open
            x = sgn * (half - p * (i + .5) - (wide * .06 if s.open else 0))
            slat(out, (x, y, 0), wide, 0, turn, s.detail, s.sheer, (z0, z1 - .034))
            out.box(x - .006, x + .006, y - .002, y + .002, z1 - .036, z1 - .028, METAL)
    if s.cord:
        out.rod((half - .02, y - .024, z1 - .02), (half - .02, y - .024, z1 - (z1 - z0) * .7), .0014, METAL, 6)
    return n


def mesh_of(s):
    out = Mesh(s)
    rnd = random.Random(s.seed)
    half, z0, z1 = s.width / 2 + s.side, -s.below, s.height + s.top
    half, z1 = max(.03, half), max(z0 + .05, z1)
    if s.style in CURTAINS:
        curtains(out, s, rnd, half, z0, z1)
    else:
        {"ROLLER": roller, "ROMAN": roman, "VENETIAN": venetian, "VERTICAL": vertical}[s.style](out, s, half, z0, z1)
    return out


def rebuild(ob):
    s = ob.curtains
    out = mesh_of(s)
    me = ob.data
    me.clear_geometry()
    me.from_pydata(out.v, [], out.f)
    me.polygons.foreach_set("material_index", out.m)
    me.polygons.foreach_set("use_smooth", out.smooth)
    loops = [0] * len(me.loops)
    me.loops.foreach_get("vertex_index", loops)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for i in loops for c in out.uv[i]])
    kind = [METAL] * len(out.v)
    for f, m in zip(out.f, out.m):
        for i in f:
            kind[i] = m
    cols = {CLOTH: (*s.color, 1), SLAT: (*s.color, 1), METAL: (*s.rod_color, 1)}
    me.attributes.new(COLOR, "FLOAT_COLOR", "POINT").data.foreach_set("color", [c for k, t in zip(kind, out.thin) for c in ((.9, .89, .86, 1) if t and t != s.sheer else cols[k])])
    me.attributes.new(COLOR2, "FLOAT_COLOR", "POINT").data.foreach_set("color", [*s.color2, 1] * len(kind))
    look = {"PLAIN": 0, "STRIPES": 1, "CHECKS": 2, "BANDS": 3}[s.pattern]
    me.attributes.new(LOOK, "FLOAT", "POINT").data.foreach_set("value", [0 if t and t != s.sheer else look for t in out.thin])
    me.attributes.new(SHEER, "FLOAT", "POINT").data.foreach_set("value", out.thin)
    me.update()


def material(name):
    ma = bpy.data.materials.get(name)
    if ma:
        return ma
    ma = bpy.data.materials.new(name)
    ma.use_nodes = True
    nt = ma.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    end = next(n for n in N if n.type == "OUTPUT_MATERIAL")

    def attr(n, x, y):
        a = N.new("ShaderNodeAttribute")
        a.attribute_name = n
        a.location = (x, y)
        return a

    def math_(op, a, c, x, y):
        m = N.new("ShaderNodeMath")
        m.operation = op
        m.location = (x, y)
        for i, k in enumerate((a, c)):
            if isinstance(k, (int, float)):
                m.inputs[i].default_value = k
            elif k is not None:
                L.new(k, m.inputs[i])
        return m.outputs[0]
    col = attr(COLOR, -1100, 300)
    if name != MATS[0]:
        L.new(col.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .45 if name == MATS[1] else .32
        b.inputs["Metallic"].default_value = 0 if name == MATS[1] else .85
        return ma
    uv = N.new("ShaderNodeUVMap")
    uv.location = (-1700, -100)
    sep = N.new("ShaderNodeSeparateXYZ")
    sep.location = (-1500, -100)
    L.new(uv.outputs[0], sep.inputs[0])
    size = N.new("ShaderNodeValue")
    size.label = size.name = "Stripe width"
    size.outputs[0].default_value = .12
    size.location = (-1700, -300)
    line = [math_("LESS_THAN", math_("FRACT", math_("DIVIDE", sep.outputs[i], math_("MULTIPLY", size.outputs[0], 2, -1500, -320), -1300, -60 - 180 * i), None, -1120, -60 - 180 * i), .5, -940, -60 - 180 * i) for i in (0, 1)]
    look = attr(LOOK, -1100, -480).outputs["Fac"]
    is_ = [math_("COMPARE", look, k, -760, -300 - 170 * k) for k in (1, 2, 3)]
    for q in is_:
        q.node.inputs[2].default_value = .1
    both = math_("MULTIPLY", math_("ADD", line[0], line[1], -760, 60), .5, -580, 60)
    f = math_("ADD", math_("ADD", math_("MULTIPLY", is_[0], line[0], -400, -100), math_("MULTIPLY", is_[1], both, -400, -270), -220, -160), math_("MULTIPLY", is_[2], line[1], -400, -440), -60, -200)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (120, 300)
    L.new(f, mix.inputs[0])
    L.new(col.outputs["Color"], mix.inputs[6])
    L.new(attr(COLOR2, -1100, 120).outputs["Color"], mix.inputs[7])
    b.location = (400, 300)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    b.inputs["Sheen Weight"].default_value = .25
    tr = N.new("ShaderNodeBsdfTranslucent")
    tr.location = (400, -120)
    L.new(mix.outputs[2], tr.inputs[0])
    glow = N.new("ShaderNodeMixShader")
    glow.name = glow.label = "Light through the cloth"
    glow.inputs[0].default_value = .3
    glow.location = (740, 200)
    L.new(b.outputs[0], glow.inputs[1])
    L.new(tr.outputs[0], glow.inputs[2])
    clear = N.new("ShaderNodeBsdfTransparent")
    clear.location = (740, 0)
    thin = N.new("ShaderNodeMixShader")
    thin.location = (960, 200)
    L.new(attr(SHEER, 740, -120).outputs["Fac"], thin.inputs[0])
    L.new(glow.outputs[0], thin.inputs[1])
    L.new(clear.outputs[0], thin.inputs[2])
    end.location = (1160, 200)
    L.new(thin.outputs[0], end.inputs[0])
    return ma
