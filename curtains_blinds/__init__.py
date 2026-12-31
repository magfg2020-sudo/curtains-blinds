# SPDX-License-Identifier: GPL-3.0-or-later
"""Curtains and Blinds: click two corners of a window and the curtain hangs."""
import math

import bpy
import gpu
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector

from . import build as B

STYLE = [("PLEATED", "Curtains", "Cloth in folds, on rings or a rail"), ("EYELET", "Eyelet curtains", "The rod goes through metal rings in the cloth"), ("SHEER", "Sheer curtains", "Thin cloth that lets the light in"),
         ("ROLLER", "Roller blind", "Flat cloth on a tube"), ("ROMAN", "Roman blind", "Cloth that lifts in soft loops"),
         ("VENETIAN", "Venetian blind", "Level slats that turn and lift"), ("VERTICAL", "Vertical blind", "Hanging strips that turn and slide")]
SIDES = [("BOTH", "Both sides", ""), ("LEFT", "Left", "One piece that slides to the left"), ("RIGHT", "Right", "One piece that slides to the right")]
HOLD = [("ROD", "Rod and rings", ""), ("TRACK", "Rail", ""), ("NONE", "Nothing", "Only the cloth")]
PATTERN = [("PLAIN", "Plain", ""), ("STRIPES", "Stripes", "Upright stripes"), ("BANDS", "Bands", "Level stripes"), ("CHECKS", "Checks", "")]
SKIP = {"rna_type", "name", "on", "seed", "width", "height", "floor", "below"}
UP = Vector((0, 0, 1))
_quiet = False


def _changed(self, _context):
    if not _quiet and isinstance(self.id_data, bpy.types.Object) and self.on:
        B.rebuild(self.id_data)


def _hem(s):
    """How far it hangs below the opening."""
    if s.style not in B.CURTAINS:
        s.below = .03
    elif s.to_floor and s.floor > 0:
        s.below = max(0, s.floor - .012)
    else:
        s.below = .15


def _quietly(what):
    def update(self, context):
        global _quiet
        if _quiet:
            return
        _quiet = True
        try:
            what(self)
        finally:
            _quiet = False
        _changed(self, context)
    return update


def _style(s):
    own = all(max(abs(a - b) for a, b in zip(s.color, d["color"])) > .002 for d in B.STYLES.values())
    for k, v in B.STYLES[s.style].items():
        if not (k == "color" and own):
            setattr(s, k, v)
    _hem(s)


class CURTAINS_settings(bpy.types.PropertyGroup):
    on: BoolProperty()
    floor: FloatProperty()
    style: EnumProperty(name="Style", items=STYLE, update=_quietly(_style))
    width: FloatProperty(name="Window width", default=1.2, min=.05, soft_max=6, max=200, unit="LENGTH", update=_changed)
    height: FloatProperty(name="Window height", default=1.2, min=.05, soft_max=4, max=200, unit="LENGTH", update=_changed)
    side: FloatProperty(name="Wider by", default=.18, min=-1, soft_min=0, soft_max=.6, max=20, unit="LENGTH", update=_changed, description="How far it reaches past the window on each side")
    top: FloatProperty(name="Higher by", default=.12, min=-1, soft_min=0, soft_max=.6, max=20, unit="LENGTH", update=_changed, description="How far above the window it hangs")
    below: FloatProperty(name="Longer by", default=.15, min=-20, soft_min=0, soft_max=2, max=50, unit="LENGTH", update=_changed, description="How far it reaches below the window")
    to_floor: BoolProperty(name="Down to the floor", default=True, update=_quietly(_hem), description="If there was a floor under the window when it was hung")
    gap: FloatProperty(name="From the wall", default=.09, min=-1, soft_min=0, soft_max=.3, max=5, unit="LENGTH", update=_changed, description="Below 0 it hangs inside the recess of the window")
    open: FloatProperty(name="Open", default=.35, min=0, max=1, subtype="FACTOR", update=_changed)
    sides: EnumProperty(name="Opens to", items=SIDES, update=_changed)
    hold: EnumProperty(name="Hangs on", items=HOLD, update=_changed)
    tie: BoolProperty(name="Tied back", update=_changed, description="A band gathers the cloth at the side")
    sheers: BoolProperty(name="Sheers behind", update=_changed, description="A second, thin curtain between the first one and the window")
    fold: FloatProperty(name="Fold", default=.13, min=.03, soft_max=.4, max=3, unit="LENGTH", update=_changed, description="From one fold to the next. For a Roman blind: the size of the loops")
    fullness: FloatProperty(name="Fullness", default=2, min=1.02, soft_max=3, max=5, update=_changed, description="Width of the cloth: 2 is twice as wide as the closed curtain")
    mess: FloatProperty(name="Untidy", default=.5, min=0, max=1, subtype="FACTOR", update=_changed, description="How uneven the folds are")
    slat: FloatProperty(name="Slats", default=.05, min=.008, soft_max=.15, max=1, unit="LENGTH", update=_changed, description="Width of one slat")
    tilt: FloatProperty(name="Turn", default=math.radians(25), min=math.radians(-85), max=math.radians(85), subtype="ANGLE", update=_changed)
    cord: BoolProperty(name="Cord", default=True, update=_changed)
    color: FloatVectorProperty(name="Colour", subtype="COLOR", size=3, default=B.STYLES["PLEATED"]["color"], min=0, max=1, update=_changed)
    pattern: EnumProperty(name="Pattern", items=PATTERN, update=_changed)
    color2: FloatVectorProperty(name="Second colour", subtype="COLOR", size=3, default=(.78, .74, .66), min=0, max=1, update=_changed)
    sheer: FloatProperty(name="See-through", default=0, min=0, max=.95, subtype="FACTOR", update=_changed)
    rod_color: FloatVectorProperty(name="Rod and rail", subtype="COLOR", size=3, default=(.35, .30, .24), min=0, max=1, update=_changed)
    seed: IntProperty(name="Seed", default=1, min=0, update=_changed)
    detail: IntProperty(name="Detail", default=2, min=1, max=3, update=_changed, description="1 for the background, 3 for close-ups")


def current(context):
    ob = context.object
    return ob if ob and ob.type == "MESH" and ob.curtains.on else None


def ours(ob):
    return ob.type == "MESH" and ob.original.curtains.on


def picked(context):
    return [o for o in context.selected_objects if ours(o)]


def _object_mode(context):
    if context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def _select(context, obs):
    for o in context.selected_objects:
        o.select_set(False)
    for o in obs:
        if o.visible_get():
            o.select_set(True)
            context.view_layer.objects.active = o


def copy_settings(src, s):
    global _quiet
    _quiet = True
    try:
        for k in s.bl_rna.properties.keys():
            if k not in SKIP:
                setattr(s, k, getattr(src, k))
        _hem(s)
    finally:
        _quiet = False


def frame(normal):
    """(right, into the wall, up) for a wall whose front looks along normal. None for floors and ceilings."""
    y = -normal.normalized()
    z = UP - y * UP.dot(y)
    if z.length < .2:
        return None
    z.normalize()
    return y.cross(z), y, z


def cast(context, start, direction, far):
    """First surface that is not a curtain: (point, normal) or None."""
    deps = context.evaluated_depsgraph_get()
    start = Vector(start)
    for _ in range(100):
        ok, p, n, _, ob, _ = context.scene.ray_cast(deps, start, direction, distance=far)
        if not ok:
            return None
        if not ours(ob):
            return p, n
        far -= (p - start).length + 1e-3
        start = p + direction * 1e-3
        if far <= 0:
            return None
    return None


def make(context, foot, axes, width, height, src=None, parent=None):
    """foot: middle of the bottom edge of the window, on the wall."""
    global _quiet
    src = src or (current(context) or context.scene).curtains
    ob = bpy.data.objects.new("Curtain", bpy.data.meshes.new("Curtain"))
    context.collection.objects.link(ob)
    s = ob.curtains
    x, y, z = axes
    floor = cast(context, foot - y * max(.05, src.gap) + z * .01, -UP, 3.0) if z.z > .99 else None
    _quiet = True
    try:
        s.seed = context.scene.curtains.seed
        context.scene.curtains.seed += 1
        s.width, s.height = width, height
        s.floor = max(0, foot.z - floor[0].z) if floor else 0
    finally:
        _quiet = False
    copy_settings(src, s)
    s.on = True
    for name in B.MATS:
        ob.data.materials.append(B.material(name))
    ob.matrix_world = Matrix.Translation(foot) @ Matrix((x, y, z)).transposed().to_4x4()
    if parent:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    B.rebuild(ob)
    return ob


def on_window(context, win, eye, flip=False, src=None):
    """Hangs one in front of a window object, on the side of the eye."""
    deps = context.evaluated_depsgraph_get()
    m = win.matrix_world
    C = [Vector(c) for c in win.evaluated_get(deps).bound_box]
    lo, hi = [Vector([f(c[i] for c in C) for i in range(3)]) for f in (min, max)]
    mid = m @ ((lo + hi) / 2)
    rows = [(m.to_3x3() @ Vector([hi[i] - lo[i] if i == k else 0 for i in range(3)]), k) for k in range(3)]
    # The thinnest direction that is not upright looks through the window
    flat = [r for r, k in rows if abs(r.z) <= .71 * r.length or r.length < 1e-9]
    if len(flat) < 2:
        return None
    n = min(flat, key=lambda r: r.length)
    if n.length < 1e-6:
        a = max(flat, key=lambda r: r.length)
        n = a.cross(UP)
    n = n.normalized()
    if (n.dot(eye - mid) < 0) != flip:
        n = -n
    axes = frame(n)
    if axes is None:
        return None
    x, y, z = axes
    P = [m @ c - mid for c in C]
    wx, wz = max(p.dot(x) for p in P) * 2, max(p.dot(z) for p in P) * 2
    front = min(p.dot(y) for p in P)
    if wx < .05 or wz < .05:
        return None
    # The wall beside the window decides how far out it hangs
    found = []
    for q in (-1, 1):
        a = mid + x * q * (wx / 2 + .1)
        hit = cast(context, a + y * (front - .7), y, 1.6)
        if hit and abs(hit[1].dot(y)) > .8:
            found.append((hit[0] - mid).dot(y))
    if found:
        front = min(found, key=lambda d: abs(d - front))
    return make(context, mid + y * front - z * wz / 2, axes, wx, wz, src, win)


class CURTAINS_OT_hang(bpy.types.Operator):
    bl_idname = "curtains.hang"
    bl_label = "Hang by Two Clicks"
    bl_description = "Click two opposite corners of a window. The curtain hangs over it"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == "VIEW_3D"

    def invoke(self, context, _event):
        _object_mode(context)
        self.area = context.area
        scene = context.scene.curtains
        if current(context):
            copy_settings(current(context).curtains, scene)
        self.src = scene
        self.first, self.axes, self.hover, self.made = None, None, None, []
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self._draw, (context,), "WINDOW", "POST_PIXEL")
        context.window.cursor_modal_set("CROSSHAIR")
        self._text()
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _text(self):
        step = "Click the opposite corner" if self.first else "Click a corner of a window"
        self.area.header_text_set(step + "   |   Backspace: one step back   |   Enter or right click: done   |   Esc: cancel")

    def _box(self, q):
        """(foot, width, height) of the rectangle between the first corner and q."""
        x, _, z = self.axes
        d = q - self.first
        a, b = d.dot(x), d.dot(z)
        return self.first + x * a / 2 + z * min(0, b), abs(a), abs(b)

    def _draw(self, context):
        if context.area != self.area or self.hover is None:
            return
        pts = [self.hover]
        if self.first:
            x, _, z = self.axes
            foot, w, h = self._box(self.hover)
            pts = [foot - x * w / 2, foot + x * w / 2, foot + x * w / 2 + z * h, foot - x * w / 2 + z * h]
        flat = [view3d_utils.location_3d_to_region_2d(context.region, context.region_data, p) for p in pts]
        if not all(flat):
            return
        flat = [(q.x, q.y, 0) for q in flat]
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        shader.bind()
        if len(flat) == 4:
            shader.uniform_float("color", (1, .55, .1, .25))
            batch_for_shader(shader, "TRIS", {"pos": [flat[i] for i in (0, 1, 2, 0, 2, 3)]}).draw(shader)
            gpu.state.line_width_set(2)
            shader.uniform_float("color", (1, .55, .1, 1))
            batch_for_shader(shader, "LINES", {"pos": [flat[i] for i in (0, 1, 1, 2, 2, 3, 3, 0)]}).draw(shader)
            gpu.state.line_width_set(1)
        else:
            c = flat[0]
            ring = [(c[0] + 5 * math.cos(math.tau * i / 16), c[1] + 5 * math.sin(math.tau * i / 16), 0) for i in range(16)]
            shader.uniform_float("color", (1, 1, 1, .9))
            batch_for_shader(shader, "TRIS", {"pos": [q for i in range(16) for q in (c, ring[i], ring[(i + 1) % 16])]}).draw(shader)
        gpu.state.blend_set("NONE")

    def _hit(self, context, region, rv3d, xy):
        """(point, normal, corners of the face), curtains are looked through."""
        d = view3d_utils.region_2d_to_vector_3d(region, rv3d, xy)
        start = view3d_utils.region_2d_to_origin_3d(region, rv3d, xy)
        deps = context.evaluated_depsgraph_get()
        for _ in range(100):
            ok, p, n, face, ob, m = context.scene.ray_cast(deps, start, d)
            if not ok:
                return None
            if not ours(ob):
                n = n.normalized() if n.dot(d) < 0 else -n.normalized()
                me = ob.evaluated_get(deps).data if ob.type == "MESH" else None
                return p, n, [m @ me.vertices[i].co for i in me.polygons[face].vertices] if me and 0 <= face < len(me.polygons) else []
            start = p + d * .001
        return None

    def _spot(self, context, region, rv3d, xy):
        """(point, normal) for the first corner, (point, None) for the second."""
        near, hits = [], [self._hit(context, region, rv3d, xy + Vector((8 * a, 8 * b))) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        for h in hits:
            for v in h[2] if h else ():
                q = view3d_utils.location_3d_to_region_2d(region, rv3d, v)
                if q and (q - xy).length < 10:
                    near.append(((q - xy).length + (0 if frame(h[1]) else 5), v, h[1]))
        if self.first is None:
            if near:
                # At a corner of a hole, the wall itself counts, not the inside of the hole
                look = view3d_utils.region_2d_to_vector_3d(region, rv3d, xy)
                best = min(q[0] for q in near)
                _, v, n = min((q for q in near if q[0] < best + 1 and frame(q[2])), key=lambda q: q[2].dot(look), default=(0, None, None))
                if v is not None:
                    return v, n
            h = next((h for h in hits if h and frame(h[1])), None)
            return (h[0], h[1]) if h else None
        _, y, _ = self.axes
        if near:
            v = min(near, key=lambda q: q[0])[1]
            if abs((v - self.first).dot(y)) < .05:
                return v - y * (v - self.first).dot(y), None
        d = view3d_utils.region_2d_to_vector_3d(region, rv3d, xy)
        o = view3d_utils.region_2d_to_origin_3d(region, rv3d, xy)
        if abs(d.dot(y)) < .02:
            return None
        t = (self.first - o).dot(y) / d.dot(y)
        return (o + d * t, None) if t > 0 else None

    def cancel(self, context):
        self._end(context, False)

    def _end(self, context, keep):
        bpy.types.SpaceView3D.draw_handler_remove(self.handle, "WINDOW")
        context.window.cursor_modal_restore()
        self.area.header_text_set(None)
        self.area.tag_redraw()
        if not keep:
            while self.made:
                self._drop()
        if not self.made:
            return {"CANCELLED"}
        _select(context, [self.made[-1]])
        return {"FINISHED"}

    def _drop(self):
        ob = self.made.pop()
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)

    def modal(self, context, event):
        press = event.value in {"PRESS", "DOUBLE_CLICK"}
        if press and event.type == "ESC":
            return self._end(context, False)
        if press and event.type in {"RIGHTMOUSE", "RET", "NUMPAD_ENTER"}:
            return self._end(context, True)
        if press and (event.type == "BACK_SPACE" or (event.type == "Z" and (event.ctrl or event.oskey))):
            if self.first:
                self.first = None
            elif self.made:
                self._drop()
            self._text()
            self.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type not in {"LEFTMOUSE", "MOUSEMOVE"} or self.area.spaces.active.type != "VIEW_3D":
            return {"PASS_THROUGH"}
        x, y = event.mouse_x, event.mouse_y
        region = next(r for r in self.area.regions if r.type == "WINDOW")
        rv3d = self.area.spaces.active.region_3d
        inside = [r.type for r in self.area.regions if r.width > 1 and r.height > 1 and r.x <= x < r.x + r.width and r.y <= y < r.y + r.height] == ["WINDOW"]
        spot = self._spot(context, region, rv3d, Vector((x - region.x, y - region.y))) if inside else None
        self.area.tag_redraw()
        self.hover = spot[0] if spot else None
        if event.type == "MOUSEMOVE" or not press or not inside:
            return {"PASS_THROUGH"}
        if spot is None:
            self.report({"WARNING"}, "Click on a wall")
        elif self.first is None:
            self.first, self.axes = spot[0].copy(), frame(spot[1])
        else:
            foot, w, h = self._box(spot[0])
            if w > .05 and h > .05:
                self.made.append(make(context, foot, self.axes, w, h, self.src))
                self.first = None
            else:
                self.report({"WARNING"}, "Too small. Click the opposite corner")
        self._text()
        return {"RUNNING_MODAL"}


class CURTAINS_OT_windows(bpy.types.Operator):
    bl_idname = "curtains.windows"
    bl_label = "Hang on Selected Windows"
    bl_description = "One for each selected window object, on the side you look from. It moves with the window"
    bl_options = {"REGISTER", "UNDO"}
    flip: BoolProperty(name="Other side of the wall", options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and any(o.type in {"MESH", "CURVE", "EMPTY"} and not ours(o) for o in context.selected_objects)

    def execute(self, context):
        rv = context.region_data
        src = context.scene.curtains
        made, bad = [], 0
        for win in [o for o in context.selected_objects if o.type in {"MESH", "CURVE", "EMPTY"} and not ours(o)]:
            eye = win.matrix_world.translation - Vector((0, 1000, 0))
            if rv:
                back = rv.view_rotation @ UP
                eye = rv.view_location + back * rv.view_distance if rv.is_perspective else win.matrix_world.translation + back * 1000
            ob = on_window(context, win, eye, self.flip, src)
            if ob:
                made.append(ob)
            else:
                bad += 1
        if bad:
            self.report({"WARNING"}, f"{bad} of the selected objects have no upright side to hang it on")
        if not made:
            return {"CANCELLED"}
        _select(context, made)
        return {"FINISHED"}


class CURTAINS_OT_shuffle(bpy.types.Operator):
    bl_idname = "curtains.shuffle"
    bl_label = "Other Folds"
    bl_description = "New folds for all selected curtains"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(picked(context))

    def execute(self, context):
        for ob in picked(context):
            ob.curtains.seed += 101
        return {"FINISHED"}


class CURTAINS_OT_same(bpy.types.Operator):
    bl_idname = "curtains.same"
    bl_label = "Same for All Selected"
    bl_description = "Gives the settings of the active one to the others. Each keeps the size of its window"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and current(context) is not None and len(picked(context)) > 1

    def execute(self, context):
        src = current(context)
        for ob in picked(context):
            if ob != src:
                copy_settings(src.curtains, ob.curtains)
                B.rebuild(ob)
        return {"FINISHED"}


class CURTAINS_OT_plain(bpy.types.Operator):
    bl_idname = "curtains.plain"
    bl_label = "Make Plain Mesh"
    bl_description = "Ends the settings, so that you can model on by hand"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(picked(context))

    def execute(self, context):
        for ob in picked(context):
            ob.curtains.on = False
        return {"FINISHED"}


class CURTAINS_PT_main(bpy.types.Panel):
    bl_label = "Curtains and Blinds"
    bl_idname = "CURTAINS_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Curtains"

    def draw(self, context):
        lay = self.layout
        ob = current(context)
        col = lay.column(align=True)
        col.scale_y = 1.3
        col.operator("curtains.hang", icon="ADD")
        col.operator("curtains.windows", icon="MOD_LATTICE")
        s = (ob or context.scene).curtains
        cloth = s.style in B.CURTAINS
        lay.label(text=f"Settings of {ob.name}" if ob else "Settings for the next one", icon="OBJECT_DATA" if ob else "SETTINGS")

        def group():
            c = lay.column()
            c.use_property_split = True
            c.use_property_decorate = False
            return c
        col = group()
        col.prop(s, "style")
        col.prop(s, "open")
        if cloth or s.style == "VERTICAL":
            col.prop(s, "sides")
        if s.style in {"VENETIAN", "VERTICAL"}:
            col.prop(s, "tilt")
            col.prop(s, "slat")
        if cloth:
            col.prop(s, "tie")
            col.prop(s, "sheers")
            if s.style != "EYELET":
                col.prop(s, "hold")
            col.prop(s, "fold")
            col.prop(s, "fullness")
        elif s.style == "ROMAN":
            col.prop(s, "fold")
        if cloth or s.style == "ROMAN":
            col.prop(s, "mess")
        if not cloth:
            col.prop(s, "cord")
        col = group()
        col.prop(s, "color")
        if s.style != "VENETIAN":
            col.prop(s, "pattern")
            if s.pattern != "PLAIN":
                col.prop(s, "color2")
            col.prop(s, "sheer")
        col.prop(s, "rod_color")
        col = group()
        if ob:
            col.prop(s, "width")
            col.prop(s, "height")
        col.prop(s, "side")
        col.prop(s, "top")
        if cloth and (not ob or s.floor > 0):
            col.prop(s, "to_floor")
        if ob:
            col.prop(s, "below")
        col.prop(s, "gap")
        col.prop(s, "detail")
        if ob:
            col = lay.column(align=True)
            col.operator("curtains.shuffle", icon="FILE_REFRESH")
            col.operator("curtains.same", icon="DUPLICATE")
            col.operator("curtains.plain", icon="MESH_DATA")


CLASSES = (CURTAINS_settings, CURTAINS_OT_hang, CURTAINS_OT_windows, CURTAINS_OT_shuffle, CURTAINS_OT_same, CURTAINS_OT_plain, CURTAINS_PT_main)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Object.curtains = PointerProperty(type=CURTAINS_settings)
    bpy.types.Scene.curtains = PointerProperty(type=CURTAINS_settings)


def unregister():
    del bpy.types.Scene.curtains
    del bpy.types.Object.curtains
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
