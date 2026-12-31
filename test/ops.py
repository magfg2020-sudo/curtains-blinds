"""Installs the zip and uses every button. blender -b -P ops.py -- zip"""
import bpy, sys, math, os, traceback, hashlib, time
from mathutils import Vector, Matrix
def main():
    z = sys.argv[-1]; bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True); A = sys.modules['bl_ext.user_default.curtains_blinds']; B = A.build
    C = bpy.context; sc = C.scene; S = sc.curtains; F = A.frame(Vector((0, -1, 0)))
    def wipe():
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    def pick(*O):
        for o in C.selected_objects: o.select_set(False)
        for o in O: o.select_set(True)
        if O: C.view_layer.objects.active = O[0]
        C.view_layer.update()
    ours = lambda: [o for o in bpy.data.objects if o.type == 'MESH' and o.curtains.on]
    look = lambda o: hashlib.md5(str([tuple(round(c, 5) for c in v.co) for v in o.data.vertices]).encode()).hexdigest()
    def span(o, mat=None):
        V = o.data.vertices; I = {i for p in o.data.polygons if mat is None or p.material_index == mat for i in p.vertices}; return [(min(V[i].co[k] for i in I), max(V[i].co[k] for i in I)) for k in range(3)]
    assert all((F[0] - Vector((1, 0, 0))).length < 1e-6 for _ in [0]) and F[1].y > .99 and F[2].z > .99
    # every style, every detail, open 0 to 1, small and large windows
    def sane(o, what):
        me = o.data; assert len(me.polygons), what; assert all(math.isfinite(c) for v in me.vertices for c in v.co), what; assert set(p.material_index for p in me.polygons) <= {0, 1, 2}
        m = me.copy(); assert not m.validate(), (what, 'broken mesh'); bpy.data.meshes.remove(m); assert min(p.area for p in me.polygons) > 0, (what, 'empty face')
    n = 0; t0 = time.time()
    for st in B.STYLES:
        wipe(); S.style = st; o = A.make(C, Vector((0, 0, 1)), F, 1.2, 1.3, S); s = o.curtains; assert s.style == st and s.floor == 0
        for q in (1, 2, 3):
            s.detail = q
            for op in (0, .01, .3, .77, 1): s.open = op; sane(o, (st, q, op)); n += 1
        s.detail = 1
        for w, h in ((.05, .05), (.2, 2), (3, .3), (12, 5)):
            s.width, s.height = w, h
            for op in (0, .5, 1): s.open = op; sane(o, (st, w, h, op)); n += 1
        s.width, s.height, s.open = 1.2, 1.3, 0
        # size: covers the window, hangs where it should, stays in front of the wall
        X, Y, Zs = span(o, 0 if st != 'VENETIAN' else None); half = .6 + s.side
        assert X[0] < -.6 and X[1] > .6 and X[0] > -half - .06 and X[1] < half + .06, (st, X); lo = min(o.data.vertices[i].co.z for p in o.data.polygons if p.material_index < 2 for i in p.vertices); assert abs(lo + s.below) < .012, (st, lo, s.below); assert span(o)[1][1] < 1e-4, (st, 'in the wall', Y); assert Zs[1] > 1.3, (st, Zs)
        low = [span(o, None if st == 'VENETIAN' else 0)]
        if st in ('ROLLER', 'ROMAN', 'VENETIAN'):
            was = -9
            for op in (0, .25, .5, .75, 1):
                s.open = op; z0 = min(o.data.vertices[i].co.z for p in o.data.polygons if p.material_index == 1 for i in p.vertices) ; assert z0 >= was - 1e-5, (st, op, z0, was); was = z0
            assert was > .75, (st, was)
        else:
            s.sides = 'LEFT'; s.open = 1; X = span(o, 0)[0]; assert X[0] < -.6 and X[1] < 0, (st, X); s.sides = 'RIGHT'; X = span(o, 0)[0]; assert X[0] > 0, (st, X); s.sides = 'BOTH'
            s.open = 0; me = o.data; xs = sorted(v.co.x for v in me.vertices if abs(v.co.z - .5) < .2 or st == 'VERTICAL'); assert max(b - a for a, b in zip(xs, xs[1:])) < .1, (st, 'hole in the closed curtain')
    print('styles', n, 'meshes', round(time.time() - t0, 1), 's')
    # settings of cloth: tie, sheers, holds, patterns
    wipe(); S.style = 'PLEATED'; o = A.make(C, Vector((0, 0, 1)), F, 1.2, 1.3, S); s = o.curtains; f0 = len(o.data.polygons)
    for k, v in (('tie', True), ('sheers', True), ('hold', 'TRACK'), ('hold', 'NONE'), ('pattern', 'STRIPES'), ('gap', .2), ('gap', -.05), ('fold', .3), ('fullness', 1.02), ('fullness', 5), ('mess', 1), ('side', -.2), ('top', -.1)): setattr(s, k, v); sane(o, (k, v))
    s.tie = False; s.hold = 'ROD'; s.gap = .09; s.fullness = 2; s.fold = .13; s.side = .18; s.top = .12
    # the sheer cloth stays between the wall and the curtain
    for op in (0, .5, 1):
        s.open = op; T = [x.value for x in o.data.attributes[B.SHEER].data]; I = {i for p in o.data.polygons if p.material_index == 0 for i in p.vertices}; a = min(o.data.vertices[i].co.y for i in I if T[i] > 0); b = max(o.data.vertices[i].co.y for i in I if T[i] == 0); assert a > b, ('sheers', op, a, b); assert max(o.data.vertices[i].co.y for i in I) < .003, 'sheers in the wall'
    print('cloth settings')
    # own colour stays when the style changes; default colour changes
    assert tuple(round(c, 2) for c in s.color) == (.42, .11, .07); s.style = 'EYELET'; assert tuple(round(c, 2) for c in s.color) == (.13, .20, .27); s.color = (0, 1, 0); s.style = 'ROLLER'; assert tuple(s.color) == (0, 1, 0); assert (0, 1, 0) in {tuple(round(k, 2) for k in x.color[:3]) for x in o.data.attributes[B.COLOR].data}; print('colours')
    # floor: hangs just above it, not lower; blinds do not
    wipe(); bpy.ops.mesh.primitive_plane_add(size=20); C.view_layer.update(); S.style = 'PLEATED'
    o = A.make(C, Vector((0, 0, .9)), F, 1.2, 1.3, S); assert abs(span(o, 0)[2][0] + .9 - .012) < .01, span(o, 0); o.curtains.to_floor = False; assert abs(o.curtains.below - .15) < 1e-6; o.curtains.to_floor = True; assert abs(o.curtains.below - .888) < 1e-3; o.curtains.style = 'ROMAN'; assert o.curtains.below < .05; o.curtains.style = 'EYELET'; assert abs(o.curtains.below - .888) < 1e-3; print('floor')
    # windows as objects: turned walls, both sides, window deeper in the wall, slanted, many
    for deg in (0, 37, 90, 200):
        for flip in (False, True):
            wipe(); m = Matrix.Rotation(math.radians(deg), 4, 'Z')
            bpy.ops.mesh.primitive_plane_add(size=30); bpy.ops.mesh.primitive_cube_add(size=1); w = C.object
            wall = []
            for x0, x1, z0, z1 in ((-3, -.6, 0, 3), (.6, 3, 0, 3), (-.6, .6, 0, .9), (-.6, .6, 2.2, 3)):
                bpy.ops.mesh.primitive_cube_add(size=1); q = C.object; q.matrix_world = m @ Matrix.Translation(((x0 + x1) / 2, 0, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, .3, z1 - z0, 1))
            w.matrix_world = m @ Matrix.Translation((0, .04, 1.55)) @ Matrix.Diagonal((1.2, .06, 1.3, 1)); S.style = 'PLEATED'; pick(w)
            eye = m @ Vector((.5, -5, 1.6)); o = A.on_window(C, w, eye, flip, S); C.view_layer.update(); assert o
            out = o.matrix_world.to_3x3() @ Vector((0, -1, 0)); want = (m.to_3x3() @ Vector((0, 1 if flip else -1, 0))); assert out.dot(want) > .999, (deg, flip, out); foot = m.inverted() @ o.matrix_world.translation; assert (foot - Vector((0, .15 if flip else -.15, .9))).length < 1e-3, (deg, flip, foot)
            assert abs(o.curtains.width - 1.2) < 1e-3 and abs(o.curtains.height - 1.3) < 1e-3 and abs(o.curtains.floor - .9) < 1e-3, (o.curtains.width, o.curtains.floor)
            p = o.matrix_world.translation.copy(); w.location.x += 1; C.view_layer.update(); assert abs(o.matrix_world.translation.x - p.x - 1) < 1e-4
    pick(w); assert bpy.ops.curtains.windows() == {'FINISHED'}; a = C.object; pick(w); assert bpy.ops.curtains.windows(flip=True) == {'FINISHED'}; b = C.object; assert (a.matrix_world.to_3x3() @ Vector((0, 1, 0))).dot(b.matrix_world.to_3x3() @ Vector((0, 1, 0))) < -.99
    bpy.ops.mesh.primitive_plane_add(size=1); assert A.on_window(C, C.object, Vector((0, -5, 1)), False, S) is None; e = bpy.data.objects.new('e', None); sc.collection.objects.link(e); assert A.on_window(C, e, Vector((0, -5, 1)), False, S) is None; print('window objects: walls at 4 angles, both sides, follows')
    # same, folds, own material, save, plain
    wipe(); S.style = 'PLEATED'; o = A.make(C, Vector((0, 0, 1)), F, 1.2, 1.3, S); p = A.make(C, Vector((4, 0, 1)), F, 2.2, .8, S); pick(o, p); o.curtains.style = 'VENETIAN'; o.curtains.tilt = .5; bpy.ops.curtains.same(); assert p.curtains.style == 'VENETIAN' and abs(p.curtains.tilt - .5) < 1e-6 and abs(p.curtains.width - 2.2) < 1e-6
    o.curtains.style = 'PLEATED'; pick(o); n = look(o); bpy.ops.curtains.shuffle(); assert look(o) != n; m = bpy.data.materials.new('mine'); o.data.materials[0] = m; o.curtains.open = .6; assert o.data.materials[0] == m
    f = os.path.join(bpy.app.tempdir, 'x.blend'); n = look(o); name = o.name; bpy.ops.wm.save_as_mainfile(filepath=f); bpy.ops.wm.open_mainfile(filepath=f); o = bpy.data.objects[name]; assert o.curtains.on and look(o) == n; o.curtains.open = .2; assert look(o) != n; print('same, folds, own material, saved and opened')
    C2 = bpy.context
    for x in C2.selected_objects: x.select_set(False)
    o.select_set(True); C2.view_layer.objects.active = o; bpy.ops.curtains.plain(); n = look(o); o.curtains.open = .9; assert look(o) == n and not o.curtains.on
    S2 = C2.scene.curtains; S2.style = 'PLEATED'; o = A.make(C2, Vector((0, 0, 1)), F, 2.4, 2.4, S2); s = o.curtains
    for d in (1, 2, 3): s.detail = d; t = time.time(); s.open = .1 * d; print('2.4 m curtain, detail', d, round(time.time() - t, 3), 's', len(o.data.polygons), 'faces')
    bpy.ops.preferences.addon_disable(module='bl_ext.user_default.curtains_blinds'); print('ALL OK')
try: main()
except Exception: traceback.print_exc(); sys.stdout.flush(); os._exit(1)
