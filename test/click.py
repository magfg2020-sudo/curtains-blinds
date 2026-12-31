"""Real mouse clicks. blender --factory-startup --enable-event-simulate -p 50 50 1100 750 -P click.py -- outdir"""
import bpy, sys, traceback, os
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import curtains_blinds as A; A.register()
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.filepaths.temporary_directory = out  # keeps the owner's recovery file
log = open(os.path.join(out, 'click.txt'), 'w'); say = lambda *a: (print(*a, file=log), log.flush())
R = lambda: [o for o in bpy.data.objects if o.curtains.on]
def run():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); r = next(r for r in a.regions if r.type == 'WINDOW')
    from bpy_extras.view3d_utils import location_3d_to_region_2d as L
    ctx = lambda: bpy.context.temp_override(window=w, area=a, region=r)
    def at(p): q = L(r, a.spaces.active.region_3d, Vector(p)); return int(r.x + q.x), int(r.y + q.y)
    def send(t, x, y, **k): w.event_simulate(t, 'PRESS', x=x, y=y, **k); yield; w.event_simulate(t, 'RELEASE', x=x, y=y, **k); yield; yield
    def click(p, dx=0, dy=0): x, y = at(p); x += dx; y += dy; w.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y); yield; yield from send('LEFTMOUSE', x, y)
    with ctx():
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
        bpy.ops.mesh.primitive_plane_add(size=12)
        # one wall with two real holes
        X, Z = [-3, -2, -.8, .6, 1.8, 3], [0, .9, 2.2, 3]; V = [(x, y, z) for y in (0, .3) for z in Z for x in X]; k = len(X) * len(Z); q = lambda i, j, b: b * k + j * len(X) + i; hole = lambda i, j: j == 1 and i in (1, 3); F = []
        for i in range(5):
            for j in range(3):
                if hole(i, j): F += [(q(i, j, 0), q(i, j, 1), q(i + 1, j, 1), q(i + 1, j, 0)), (q(i, j + 1, 0), q(i + 1, j + 1, 0), q(i + 1, j + 1, 1), q(i, j + 1, 1)), (q(i, j, 0), q(i, j + 1, 0), q(i, j + 1, 1), q(i, j, 1)), (q(i + 1, j, 0), q(i + 1, j, 1), q(i + 1, j + 1, 1), q(i + 1, j + 1, 0))]
                else: F += [(q(i, j, 0), q(i + 1, j, 0), q(i + 1, j + 1, 0), q(i, j + 1, 0)), (q(i, j, 1), q(i, j + 1, 1), q(i + 1, j + 1, 1), q(i + 1, j, 1))]
        me = bpy.data.meshes.new('wall'); me.from_pydata(V, [], F); o = bpy.data.objects.new('wall', me); bpy.context.collection.objects.link(o)
        rv = a.spaces.active.region_3d; rv.view_perspective = 'PERSP'; rv.view_location = (-.1, 0, 1.4); rv.view_distance = 8.5; rv.view_rotation = (Vector((0, 0, 0)) - Vector((.9, -3, .5))).to_track_quat('-Z', 'Y'); bpy.ops.ed.undo_push(message='scene')
    yield; yield
    mid = at((-.1, 0, 1.5))
    with ctx(): bpy.ops.curtains.hang('INVOKE_DEFAULT')
    yield; yield from click((-2, 0, 2.2), 4, -3); assert not R(); x, y = at((-.8, 0, .9)); w.event_simulate('MOUSEMOVE', 'NOTHING', x=x - 3, y=y + 4); yield; yield
    with ctx(): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'preview.png'))
    yield from send('LEFTMOUSE', x - 3, y + 4); assert len(R()) == 1; c = R()[0]; s = c.curtains; say([round(v, 3) for v in c.location], round(s.width, 3), round(s.height, 3), round(s.floor, 3))
    assert (c.location - Vector((-1.4, 0, .9))).length < .002 and abs(s.width - 1.2) < .002 and abs(s.height - 1.3) < .002 and abs(s.floor - .9) < .002; assert (c.matrix_world.to_3x3() @ Vector((0, -1, 0))).y < -.99
    yield from click((1.8, 0, .9)); yield from click((.6, 0, 2.2)); assert len(R()) == 2; d = [o for o in R() if o != c][0]; assert (d.location - Vector((1.2, 0, .9))).length < .002, d.location; say('two windows, corners in any order')
    yield from click((-.3, 0, 2.6)); yield from send('BACK_SPACE', *mid); assert len(R()) == 2; yield from send('BACK_SPACE', *mid); assert len(R()) == 1; say('backspace')
    yield from click((-.6, 0, 2.7)); yield from click((.4, 0, 1.2)); assert len(R()) == 2; e = [o for o in R() if o.location.x > -.5][0]; assert abs(e.location.y) < 1e-4 and abs(e.curtains.width - 1) < .03; say('free place on the wall')
    yield from send('LEFTMOUSE', *at((-.1, 0, 4.6))); assert len(R()) == 2; say('empty sky ignored')
    with ctx(): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'click.png'))
    yield; yield from send('RET', *mid); yield; assert bpy.context.object in R()
    with ctx(): bpy.ops.ed.undo()
    yield; yield; assert not R(); say('undo')
    with ctx(): bpy.ops.ed.redo()
    yield; yield; assert len(R()) == 2; say('redo')
    with ctx(): bpy.ops.curtains.hang('INVOKE_DEFAULT')
    yield; yield from click((1.8, 0, .9)); yield from click((.6, 0, 2.2)); assert len(R()) == 3; yield from send('ESC', *mid); assert len(R()) == 2; say('esc'); say('ALL OK')
g = run()
def tick():
    try: next(g); return .1
    except StopIteration: pass
    except Exception: say(traceback.format_exc())
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=1.5)
