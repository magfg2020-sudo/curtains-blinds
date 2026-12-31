"""Contact sheet of styles for the eye. blender -b --factory-startup -P look.py -- out.png [detail]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mathutils import Vector
import curtains_blinds as A; A.register()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene; S = sc.curtains
bpy.ops.mesh.primitive_plane_add(size=60); 
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .15, 3)); w = C.object; w.scale = (40, .3, 8)
def win(x, z, st, **k):
    S.style = st
    for a, b in k.items(): setattr(S, a, b)
    q = bpy.data.objects.new('w', None)
    return A.make(C, Vector((x, 0, z)), A.frame(Vector((0, -1, 0))), 1.3, 1.3, S)
L = [('PLEATED', dict(open=.35)), ('PLEATED', dict(open=.0, tie=True, sheers=True)), ('EYELET', dict(open=.5)), ('SHEER', {}), ('PLEATED', dict(open=1.0, pattern='STRIPES')),
     ('ROLLER', {}), ('ROMAN', dict(pattern='PLAIN')), ('VENETIAN', dict(open=.4)), ('VERTICAL', {}), ('VERTICAL', dict(open=.7, sides='LEFT'))]
for i, (st, k) in enumerate(L):
    S.tie = S.sheers = False; S.sides = 'BOTH'
    o = win((i % 5 - 2) * 2.4, .95 if i < 5 else 3.6, st, **k); print(st, len(o.data.polygons), 'below', round(o.curtains.below, 3))
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = (3, -12, 3); c.rotation_euler = (Vector((0, 0, 2.6)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 36
l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); l.data.energy = 3; l.rotation_euler = (.8, 0, -.7); sc.collection.objects.link(l)
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[1].default_value = .6
sc.render.resolution_x, sc.render.resolution_y = 1800, 900; sc.eevee.taa_render_samples = 24; sc.render.filepath = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); bpy.ops.render.render(write_still=True)
