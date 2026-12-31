"""Listing pictures. blender -b --factory-startup -P promo.py -- shot outdir"""
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); up = os.path.dirname(here); sys.path[:0] = [here] + [os.path.join(up, k) for k in ('scale-people', 'doors-windows', 'books-shelves')]
from mathutils import Vector
import doors_windows as D, curtains_blinds as G; D.register(); G.register()
from scale_people import figure as F
shot, out = sys.argv[sys.argv.index('--') + 1:][:2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene; OR = (.90, .20, .03, 1); S = sc.curtains
def mat(n, c, r=.85):
    k = bpy.data.materials.new(n); k.use_nodes = True; b = k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return k
WALL, FLOOR, SOFA, WOOD, RUG, SKY = mat('w', (.60, .52, .40) if shot in ('hero', 'cover') else (.72, .69, .62)), mat('f', (.30, .17, .085), .45), mat('s', (.20, .27, .24)), mat('wo', (.22, .12, .06), .5), mat('r', (.62, .55, .45)), mat('sk', (.5, .7, 1))
def box(x0, x1, y0, y1, z0, z1, m, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = C.object; o.scale = (x1-x0, y1-y0, z1-z0); o.data.materials.append(m); C.view_layer.update()
    if bevel: bpy.ops.object.transform_apply(location=False, rotation=False); b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4; bpy.ops.object.shade_smooth()
    return o
def window(wall, p, n, style='WINDOW', **k):
    q = sc.doors_windows; D._apply_style(q, style)
    for a, b in k.items(): setattr(q, a, b)
    C.view_layer.update(); sp = D.find_spot(C, wall, Vector(p), Vector(n), q); assert sp and sp.fits, (style, p); o = D.make(C, q, sp); C.view_layer.update(); return o
def hang(win, st, eye=(0, -5, 1.6), **k):
    S.tie = S.sheers = False; S.sides = 'BOTH'; S.pattern = 'PLAIN'; S.detail = 3; S.mess = .55; S.color = G.B.STYLES['PLEATED']['color']; S.style = st
    for a, b in k.items(): setattr(S, a, b)
    C.view_layer.update(); o = G.on_window(C, win, Vector(eye), False, S); assert o; C.view_layer.update(); return o
def free(x, z, w, h, st, **k):
    S.tie = S.sheers = False; S.sides = 'BOTH'; S.pattern = 'PLAIN'; S.detail = 3; S.mess = .55; S.color = G.B.STYLES['PLEATED']['color']; S.style = st
    for a, b in k.items(): setattr(S, a, b)
    return G.make(C, Vector((x, 0, z)), G.frame(Vector((0, -1, 0))), w, h, S)
def one(x, y, z=0, yaw=0, **k): return F.add(C, location=(x, y, z), turn=math.radians(yaw), **k)
def cam(loc, at, lens=35, ortho=None):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = loc; c.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    if ortho: c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
def area(p, at, size, e, c=(1, 1, 1)):
    l = bpy.data.objects.new('a', bpy.data.lights.new('a', 'AREA')); l.data.energy = e; l.data.size = size; l.data.color = c; l.location = p; l.rotation_euler = (Vector(at) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
def sun(d, e, c=(1, .93, .82)):
    l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); l.data.energy = e; l.data.angle = .02; l.data.color = c; l.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
def world(c, s):
    sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = s
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.eevee.taa_render_samples = 64
try: sc.eevee.use_raytracing = True
except AttributeError: pass
if shot in ('hero', 'cover'):
    box(-4.5, 4.5, -7, .3, -.2, 0, FLOOR); box(-4.5, 4.5, -7, .3, 2.9, 3.1, WALL)
    back = box(-4.5, 4.5, 0, .3, 0, 2.9, WALL); left = box(-4.1, -3.8, -7, 0, 0, 2.9, WALL)
    a = window(back, (-1.55, 0, 1.4), (0, -1, 0), 'BARS', width=1.7, height=1.6, sill=.85); b = window(back, (2.3, 0, 1), (0, -1, 0), 'DOUBLE', width=1.5, height=2.2)
    c = window(left, (-3.8, -1.75, 1.5), (1, 0, 0), 'WINDOW', width=1.2, height=1.3, sill=.95)
    hang(a, 'PLEATED', open=0, tie=True, sheers=True, side=.25, top=.22); hang(b, 'EYELET', open=.55, side=.42, top=.2); hang(c, 'ROMAN', eye=(5, -1.75, 1.5), open=.45, pattern='STRIPES', color=(.62, .55, .42), color2=(.20, .27, .24))
    gl = mat('glow', (1, 1, 1)); q = gl.node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value = (.80, .90, 1, 1); q.inputs['Emission Strength'].default_value = .9; w = box(-9, 9, 6, 6.1, -4, 9, gl); w.visible_shadow = False; w = box(-9, -8.9, -9, 6, -4, 9, gl); w.visible_shadow = False
    if shot == 'hero': box(-2.6, -.5, -1.75, -.85, .12, .45, SOFA, .06); box(-2.6, -.5, -1.05, -.80, .3, .88, SOFA, .07); [box(x, x + .22, -1.78, -.85, .12, .64, SOFA, .06) for x in (-2.75, -.57)]; box(-3.2, .6, -3.6, -1.3, 0, .015, RUG); box(-2.2, -.9, -2.75, -2.15, .36, .40, WOOD, .01); [box(x, x + .05, y, y + .05, 0, .36, WOOD) for x in (-2.15, -1.0) for y in (-2.7, -2.25)]
    one(1.0, -1.2, 0, 200, kind='WOMAN', color=OR) if shot == 'hero' else one(-.15, -.9, 0, 25, kind='WOMAN', color=OR)
    area((1.5, -6.4, 2.6), (-.5, 0, 1.2), 3, 60, (1, .92, .82)); sun((-.45, -1, -.75), 7); world((.80, .85, 1), .42); sc.view_settings.exposure = .95 if shot == 'hero' else 1.15; cam((1.75, -6.4, 1.5), (-.75, 0, 1.34), 26)
    if shot == 'cover': sc.render.resolution_x = 1080; sc.camera.location = (-.5, -4.9, 1.45); sc.camera.rotation_euler = (Vector((-1.3, 0, 1.36)) - sc.camera.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera.data.lens = 41
elif shot in ('styles', 'more'):
    box(-9, 9, 0, .3, -1, 7, WALL); box(-9, 9, -6, 0, -3, 0, FLOOR)
    if shot == 'styles':
        L = [('PLEATED', dict(open=.4)), ('EYELET', dict(open=.45)), ('SHEER', dict(open=0)), ('PLEATED', dict(open=0, tie=True, sheers=True, color=(.20, .27, .24)))]
        for i, (st, k) in enumerate(L): free(-3.0 + 2.0 * i, .9, 1.15, 1.25, st, side=.16, **k)
        cam((0, -8, 1.36), (0, 0, 1.36), ortho=8.1)
    else:
        L = [('ROLLER', dict(open=.35, pattern='BANDS')), ('ROMAN', dict(open=.5)), ('VENETIAN', dict(open=.25)), ('VERTICAL', dict(open=0)), ('VERTICAL', dict(open=.75, sides='LEFT', color=(.42, .11, .07)))]
        for i, (st, k) in enumerate(L): free(-3.0 + 1.5 * i, .75, 1.15, 1.35, st, **k)
        cam((0, -8, 1.42), (0, 0, 1.42), ortho=7.7)
    sc.render.resolution_y = 700 if shot == 'styles' else 560; sun((.75, 1, -.7), 3.2); world((.75, .82, 1), .4)
elif shot == 'icon':
    box(-3, 3, 0, .3, -2, 4, mat('wall', (.06, .13, .16), .9)); free(0, .1, .9, .9, 'PLEATED', open=0, tie=True, fold=.22, side=.05, top=.05); sun((.45, 1, -.7), 4); world((.7, .8, 1), .7); cam((0, -4, .55), (0, 0, .55), ortho=1.3); sc.render.resolution_x = sc.render.resolution_y = 256
sc.render.filepath = os.path.join(os.path.abspath(out), shot + '.png'); bpy.ops.render.render(write_still=True)
