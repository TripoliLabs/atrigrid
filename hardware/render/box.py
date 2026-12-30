"""The sensor box as it is built now (v5): renders for the website and the white paper.

The printed parts come from hardware/enclosure/assembly, already in place (millimetres).
The electronics are the detailed models node.py builds, put where the design has them;
the wires and the pole bracket (bracket.py) are drawn here.

  blender -b --python box.py -- <cad> <out> still:<name> | scrub[:first-last] ...
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

ARGV = sys.argv[sys.argv.index('--') + 1:]
HERE = os.path.dirname(os.path.abspath(__file__))
JOBS_ = [a for a in ARGV[2:] if not a.startswith('--')]
STEP = 29 if '--draft' in ARGV else 1
DRAFT = '--draft' in ARGV                     # small and rough, to look at the framing
sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], '--', ARGV[0], ARGV[1]]
exec(open(os.path.join(HERE, 'node.py')).read().split("if __name__ == '__main__':")[0])
import bracket

ASM = os.path.join(HERE, '..', 'enclosure', 'assembly')
SHIFT = Vector((-53.0, -39.3, 0.0))          # the design's corner origin -> the middle of the box

# colours follow the design: light ASA, teal ASA, black TPU
PAL.update({'asa': '#eceeec', 'asa_teal': '#1f7f97', 'tpu': '#1a1c1e', 'joint': '#15171a', 'pframe': '#d5d9da',
            'cells': '#142a5e', 'adapter': '#5b2a86', 'print': '#20262b', 'mask': '#16191c'})
PBR.update({'asa': (0.5, 0, 0.1), 'asa_teal': (0.45, 0, 0.15), 'tpu': (0.7, 0, 0), 'joint': (0.4, 0, 0.2),
            'pframe': (0.35, 0.2, 0), 'cells': (0.18, 0, 1.0), 'adapter': (0.35, 0, 0.3), 'print': (0.6, 0, 0), 'mask': (0.75, 0, 0)})

# where each part goes when the box is pulled apart
OPEN = {'panel': (0, -10, 215), 'cleats': (0, 0, 228), 'lid': (0, 0, 160), 'gasket': (0, 0, 112), 'skirt': (0, 0, 88),
        'tbeam': (0, -22, 42), 'antenna': (0, -22, 42), 'boost': (-26, -26, 52), 'wplug': (0, 0, 62),
        'pms': (4, -72, -66), 'bme': (36, -84, -72), 'door': (4, -72, -112), 'cseal': (0, -10, -26),
        'cplug': (0, -10, -44), 'body': (0, 0, 0)}
PRINTED = {'body': ('body', 'asa'), 'lid': ('lid', 'asa'), 'rain_skirt': ('skirt', 'asa_teal'),
           'sensor_door': ('door', 'asa_teal'), 'cleat_1': ('cleats', 'asa_teal'), 'cleat_2': ('cleats', 'asa_teal'),
           'gasket_tpu': ('gasket', 'tpu'), 'wire_plug_tpu': ('wplug', 'tpu'), 'cable_plug_tpu': ('cplug', 'tpu'),
           'cable_seal_tpu': ('cseal', 'tpu')}
# bounds of the bought parts in the design (mm, its own origin)
SPOT = {'tbeam': ((2.8, 27.0, 2.4), (102.9, 67.3, 32.4)), 'boost': ((3.4, 4.2, 1.9), (14.8, 22.0, 7.0)),
        'pms': ((1.5, 63.8, 2.0), (49.2, 75.5, 38.7)), 'bme': ((30.0, 80.9, 2.0), (45.0, 83.4, 13.5)),
        'adapter': ((2.4, 75.6, 2.3), (24.4, 84.5, 24.4)), 'joint': ((17.8, 2.6, 1.7), (77.8, 19.6, 13.2)),
        'plug': ((45.0, 1.9, 20.5), (56.0, 26.7, 28.5))}
PANEL_MM = (210.0, 140.0, 1.9)               # measured


def spot(name):
    a, b = SPOT[name]
    return Vector(a) + SHIFT, Vector(b) + SHIFT


def mid(name):
    a, b = spot(name)
    return (a + b) / 2


def bounds(obs):
    P = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    return (Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)]))


def descendants(e):
    return [o for o in e.children_recursive if o.type in ('MESH', 'CURVE')]


def build_box(pole=False):
    build(False)                                                    # the earlier box: only its electronics are kept
    keep = {g: descendants(GROUPS[g]) for g in ('tbeam', 'boost', 'pms', 'bme')}
    keep['tbeam'] = [o for o in keep['tbeam'] if o.name.split('.')[0] not in ('box', 'MICRO')]
    keep['boost'] = [o for o in keep['boost'] if not o.name.startswith('shrink')]
    keep['pms'] = [o for o in keep['pms'] if max(o.dimensions) > 5.5 and abs(o.dimensions.x - 20) > 0.2
                   and abs(o.dimensions.x - 9) > 0.2 or abs(o.dimensions.x - 1.2) < 0.05]
    pins = {k: [Vector(p) for p in TB[k]] for k in ('hdr_back', 'hdr_front')}
    flat = [o for g in keep.values() for o in g]
    world = {o: o.matrix_world.copy() for o in flat}
    for o in flat:
        o.parent = None
        o.matrix_world = world[o]
    for o in list(bpy.data.objects):
        if o not in world:
            bpy.data.objects.remove(o)
    GROUPS.clear(); EXPLODE.clear(); WIRES.clear(); TB.clear()
    for g, off in OPEN.items():
        group(g, off)
    group('cables', wire=True)
    group('wires', wire=True)
    group('lead', wire=True)
    group('bracket')
    bpy.context.view_layer.update()

    half, up = Matrix.Rotation(math.pi, 4, 'Z'), Matrix.Rotation(math.pi / 2, 4, 'X')

    def place(g, R):
        obs = keep[g]
        for o in obs:
            o.matrix_world = R @ o.matrix_world
        bpy.context.view_layer.update()
        lo, hi = bounds(obs)
        t = mid(g) - (lo + hi) / 2
        for o in obs:
            w = Matrix.Translation(t) @ o.matrix_world
            o.parent = GROUPS[g]
            o.matrix_world = w
        return Matrix.Translation(t) @ R
    for o in keep['boost']:                                         # matt solder mask, not a mirror
        if o.type == 'MESH' and max(o.dimensions) > 10:
            o.data.materials.clear()
            o.data.materials.append(mat('mask'))
    T_ = place('tbeam', half)
    place('boost', Matrix.Identity(4))
    place('pms', up)
    place('bme', up)
    pins = {k: [T_ @ p for p in v] for k, v in pins.items()}

    for name, (g, m) in PRINTED.items():
        bpy.ops.wm.stl_import(filepath=os.path.join(ASM, f'asm_{name}.stl'))
        o = bpy.context.selected_objects[0]
        o.data.transform(Matrix.Translation(SHIFT) @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.name = name
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        bm.to_mesh(o.data)
        bm.free()
        _finish(o, m, g)
        if name == 'body':                                          # the raised mark, in the brand's teal
            o.data.materials.append(mat('asa_teal'))
            wall = -2.2 + SHIFT.y
            faces = {}
            for p in o.data.polygons:
                if p.normal.y < -0.99:
                    faces[round(p.center.y, 1)] = faces.get(round(p.center.y, 1), 0) + p.area
            wall = max(faces, key=faces.get)
            for p in o.data.polygons:
                vs = [o.data.vertices[i].co for i in p.vertices]
                if (all(abs(v.y - wall) < 2.0 and -52 < v.x < 0 and 3 < v.z < 31 for v in vs)
                        and any(abs(v.y - wall) > 0.05 for v in vs)):
                    p.material_index = 1
        if m.startswith('asa'):                                     # printed edges are never razor sharp
            bv = o.modifiers.new('soft', 'BEVEL')
            bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.35, 2, 'ANGLE', math.radians(40)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        o.select_set(False)

    # antenna: bent up from the SMA jack, inside the lid's tower
    ax, ay = 63.7 + SHIFT.x, 79.3 + SHIFT.y
    zj = 29.4
    cyl('antenna', 5.0, 78, (ax, ay, zj + 44), 'joint', verts=48)
    sphere('antenna', 5.0, (ax, ay, zj + 5), 'joint')
    cyl('antenna', 5.0, 12, (ax, ay - 5, zj), 'joint', rot=(math.radians(90), 0, 0), verts=48)
    sphere('antenna', 5.0, (ax, ay, zj), 'joint')
    cyl('antenna', 5.0, 6, (ax, ay, zj + 3), 'joint', verts=48)
    # panel on the lid's rails, 30 degrees
    C = Vector((52.85, 44.4, 104.8)) + SHIFT
    tilt = math.radians(30)
    R = Euler((tilt, 0, 0)).to_matrix()
    u, v, n = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, 1))
    w_, d_, h_ = PANEL_MM
    box('panel', (w_, d_, h_), C, 'pframe', rot=(tilt, 0, 0), bevel=0.3)
    nx, ny = 7, 4
    cw, ch = (w_ - 11) / nx, (d_ - 11) / ny
    for i in range(nx):
        for j in range(ny):
            p = C + u * (-(w_ - 11) / 2 + cw * (i + .5)) + v * (-(d_ - 11) / 2 + ch * (j + .5)) + n * (h_ / 2 + 0.06)
            box('panel', (cw - 0.8, ch - 0.8, 0.12), p, 'cells', rot=(tilt, 0, 0))
    under = lambda a, b: C + u * a + v * b - n * (h_ / 2)
    # the particle counter's adapter board and label
    a, b = spot('adapter')
    box('pms', (22, 1.6, 22), ((a.x + b.x) / 2, a.y + 0.9, (a.z + b.z) / 2), 'adapter')
    box('pms', (10, 5.5, 4), ((a.x + b.x) / 2, a.y + 4.4, b.z - 5), 'black')
    face = bounds(keep['pms'])[0].y - 0.06
    for txt, size, dz in (('PMS7003', 6.4, 3.0), ('laser dust sensor', 3.2, -4.5)):
        cu = bpy.data.curves.new('label', 'FONT')
        cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = txt, size, 'CENTER', 'CENTER', 0.03
        t = bpy.data.objects.new('label', cu)
        bpy.context.scene.collection.objects.link(t)
        t.data.materials.append(mat('print'))
        t.rotation_euler = (math.pi / 2, 0, 0)
        c = mid('pms')
        t.location = (c.x, face, c.z + dz)
        t.parent = GROUPS['pms']

    # the panel's USB lead: down beside the box, a drip loop, up through the floor plug, the joint, the T-Beam's socket
    px, py = 91.25 + SHIFT.x, 14.25 + SHIFT.y
    s = under(70, -45)
    wire('lead', [s, s + Vector((2, 0, -12)), Vector((74, py - 4, 62)), Vector((74, py - 4, 20)),
                  Vector((66, py, -16)), Vector((px + 8, py, -21)), Vector((px, py, -12)), Vector((px, py, 2))], 'joint', 1.65)
    wire('cables', [Vector((px, py, 1)), Vector((px, py, 6)),
                    Vector((px - 4, py - 3, 10)), Vector((spot('joint')[1].x, mid('joint').y, mid('joint').z))], 'joint', 1.65)
    j0, j1 = spot('joint')
    box('cables', tuple(j1 - j0), (j0 + j1) / 2, 'joint', bevel=2.0)
    q0, q1 = spot('plug')
    box('cables', tuple(q1 - q0), (q0 + q1) / 2, 'joint', bevel=1.2)
    wire('cables', [Vector((j0.x, mid('joint').y, mid('joint').z)), Vector((j0.x - 7, mid('joint').y, 9)),
                    Vector((j0.x - 4, mid('joint').y - 3, 20)), Vector((q0.x - 8, q0.y + 2, 25)),
                    Vector((mid('plug').x, q0.y + 1, mid('plug').z))], 'joint', 1.65)

    # sensor wires: header pins -> plug in the dividing wall -> the open bay
    g_in, g_out = Vector((56.5, 81.1, 33.7)) + SHIFT, Vector((42.0, 81.1, 33.7)) + SHIFT
    bi, bo = mid('boost') + Vector((0, 7.5, 2.8)), mid('boost') + Vector((0, -7.5, 2.8))
    bme = spot('bme')
    bp = [Vector((bme[0].x + 3.7 + i * 2.54, (bme[0].y + bme[1].y) / 2, bme[1].z)) for i in range(4)]
    pc = [Vector((mid('adapter').x - 3.8 + i * 2.54, a.y + 5.0, b.z - 3)) for i in range(4)]
    k = [0]

    def across(start, to, col):
        i = k[0]; k[0] += 1
        o = Vector((0, ((i % 3) - 1) * 1.6, (i // 3 - 1) * 1.6))
        wire('wires', [start, start + Vector((0, 0, 5)), Vector((g_in.x - 22, start.y * 0.35 + (g_in.y - 12) * 0.65, 39.5 - i * 0.25)),
                       Vector((g_in.x + 1.5, g_in.y - 5, 37)) + o * 0.6, g_in + o, g_out + o,
                       Vector((to.x, to.y + 3, 30)) + o * 0.5, to + Vector((0, 0, 4)), to], col, 0.7)
    hb, hf = pins['hdr_back'], pins['hdr_front']
    for start, to, col in ((hb[0], bp[0], 'red'), (hb[1], bp[1], 'black'), (hb[2], bp[2], 'blue'), (hb[3], bp[3], 'yellow'),
                           (hf[1], pc[2], 'green'), (hf[2], pc[3], 'white')):
        across(start, to, col)
    # booster: 3.3 V and ground in from the header, 5 V and ground out to the particle counter
    for a_, b_, col in ((hb[4], bi + Vector((-2, 0, 0)), 'red'), (hf[0], bi + Vector((2, 0, 0)), 'black')):
        wire('wires', [a_, a_ + Vector((0, 0, 5)), Vector((-44, (a_.y + b_.y) / 2, 36)), b_ + Vector((0, 0, 14)), b_], col, 0.7)
    for i, (c_, to) in enumerate((('orange', pc[0]), ('black', pc[1]))):
        s_ = bo + Vector((-2 + 4 * i, 0, 0))
        across(s_, to, c_)
    TB.update(panel_c=C, pins=pins, box_top=42.8)
    for o in bracket.build(mat, pole):
        o.parent = GROUPS['bracket']
    bpy.context.view_layer.update()


ANCHOR = {
    'panel': ('panel', lambda: TB['panel_c']), 'antenna': ('antenna', lambda: Vector((63.7, 79.3, 80)) + SHIFT),
    'lid': ('lid', lambda: Vector((108, -1, 44)) + SHIFT), 'gasket': ('gasket', lambda: Vector((106, 20, 43)) + SHIFT),
    'skirt': ('skirt', lambda: Vector((116.5, 10, 39)) + SHIFT), 'tbeam': ('tbeam', lambda: mid('tbeam') + Vector((22, 0, 10))),
    'boost': ('boost', lambda: mid('boost')), 'wplug': ('wplug', lambda: Vector((49, 81, 34)) + SHIFT),
    'body': ('body', lambda: Vector((108, -2, 20)) + SHIFT), 'pms': ('pms', lambda: Vector((8, 63.8, 28)) + SHIFT),
    'bme': ('bme', lambda: mid('bme')), 'door': ('door', lambda: Vector((8, 62, 0)) + SHIFT),
    'cplug': ('cplug', lambda: Vector((91, 2, 0)) + SHIFT), 'cseal': ('cseal', lambda: Vector((91, 4, 7)) + SHIFT),
}


def show_only(groups):
    for k in GROUPS:
        hide_group(k, k not in groups)


def anchors(names, x):
    return {k: ANCHOR[k][1]() + EXPLODE[ANCHOR[k][0]] * x for k in names}


def cam_open(rig, cam, x):
    rig.location = (0, 0, 72 + 26 * x)
    rig.rotation_euler = (0, 0, math.radians(-14 + 20 * x))
    cam.data.ortho_scale = 300 + 310 * x


def still(name):
    build_box(pole=name in ('pole', 'back'))
    sc = bpy.context.scene
    allg = set(GROUPS)
    if name == 'closed':
        set_explode(0); show_only(allg - {'bracket'})
        setup_cycles((2000, 1700), samples=256, floor_z=-23, light=1.25)
        camera((8, 0, 62), (-1, -1.45, 0.55), 270)
        render('box')
    elif name == 'exploded':
        set_explode(1); show_only(allg - {'bracket', 'cables', 'wires', 'lead'})
        setup_cycles((2000, 3000), samples=256, light=1.25)
        camera((-5, 0, 100), (1, -1.6, 0.62), 620)
        render('exploded', anchors(list(ANCHOR), 1))
    elif name == 'room':
        set_explode(0); show_only({'body', 'tbeam', 'antenna', 'boost', 'wplug', 'cseal', 'cplug', 'cables', 'wires', 'pms', 'bme', 'door'})
        setup_cycles((2400, 1900), samples=256, light=1.25)
        camera((0, 4, 34), (-0.62, -1.0, 1.45), 205)
        render('room', {'antenna': Vector((63.7, 79.3, 95)) + SHIFT, 'tbeam': mid('tbeam') + Vector((26, -4, 9)),
                        'pins': TB['pins']['hdr_back'][2], 'wplug': Vector((52, 79, 38)) + SHIFT, 'boost': mid('boost') + Vector((0, 0, 3)),
                        'joint': mid('joint') + Vector((18, 0, 5)), 'cseal': Vector((97, 10, 7)) + SHIFT, 'pms': Vector((20, 69, 38)) + SHIFT})
    elif name == 'bay':
        # from behind and below: the open bay, with its door and sensors slid down
        set_explode(0); show_only({'body', 'pms', 'bme', 'door', 'skirt', 'lid', 'wplug'})
        for g, z in (('pms', -58), ('bme', -58), ('door', -86)):
            GROUPS[g].location = (0, 0, z)
        setup_cycles((2200, 1900), samples=256, light=1.25)
        camera((-6, 40, -8), (-0.55, 1.0, 0.25), 215)
        d = Vector((0, 0, -58))
        render('bay', {'pms': Vector((47, 75.5, 30)) + SHIFT + d, 'adapter': Vector((8, 78, 20)) + SHIFT + d, 'bme': mid('bme') + d,
                       'louvre': Vector((20, 97, 26)) + SHIFT, 'door': Vector((40, 97, 0)) + SHIFT + Vector((0, 0, -86)),
                       'socket': Vector((88, 97, 20)) + SHIFT})
    elif name == 'section':
        # cut through the antenna tower, seen from the right
        set_explode(0); show_only(allg - {'bracket', 'cables', 'wires', 'lead'})
        for g in ('cplug', 'cseal', 'boost'):
            hide_group(g)
        cut = Vector((63.7, 0, 0)).x + SHIFT.x
        for o in bpy.data.objects:
            if o.type == 'MESH' and not o.hide_render and o.parent and o.parent.name in ('body', 'lid', 'skirt', 'gasket', 'panel'):
                bpy.ops.mesh.primitive_cube_add(size=400, location=(cut + 200.0, 0, 50))
                c = bpy.context.active_object
                c.hide_render = True
                md = o.modifiers.new('cut', 'BOOLEAN')
                md.operation, md.object, md.solver = 'DIFFERENCE', c, 'EXACT'
        setup_cycles((2000, 2000), samples=256, light=1.25)
        camera((0, 5, 66), (1, -0.12, 0.10), 190)
        render('section', {'antenna': Vector((63.7, 79.3, 100)) + SHIFT, 'tower': Vector((63.7, 87, 112)) + SHIFT, 'panel': TB['panel_c'],
                           'skirt': Vector((63.7, -5, 38)) + SHIFT, 'gasket': Vector((63.7, 91, 42)) + SHIFT, 'tbeam': mid('tbeam'),
                           'gap': Vector((63.7, 30, 60)) + SHIFT})
    elif name in ('pole', 'back'):
        set_explode(0)
        setup_cycles((2000, 2400), samples=256, light=1.25)
        camera((8, 60, 40), (-1, 0.42, 0.28), 330)
        render('bracket', {k: bracket.point(k) for k in ('saddle', 'arm', 'clamp', 'socket')})
    elif name.startswith('part_'):
        g = {'part_box': {'body', 'lid', 'skirt', 'door', 'cleats'}, 'part_panel': {'panel'}, 'part_pms': {'pms'}, 'part_bme': {'bme'},
             'part_tbeam': {'tbeam', 'antenna'}, 'part_boost': {'boost'}}[name]
        set_explode(0); show_only(g)
        objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
        mn, mx = bounds(objs)
        setup_cycles((1000, 800), samples=128)
        d = {'part_bme': (-0.6, 1.4, 0.8), 'part_boost': (1, -1.3, -1.6)}.get(name, (-1, -1.45, 0.8))
        camera((mn + mx) / 2, d, max((mx - mn).length, 10) * 1.12)
        render(name)
    print('STILL', name)


def scrub(first, last, frames=60, res=(1600, 1600)):
    build_box()
    show_only(set(GROUPS) - {'bracket'})
    for o in descendants(GROUPS['bracket']):
        bpy.data.objects.remove(o)
    floor = setup_cycles(res, samples=128, floor_z=0, light=1.25)
    sc = bpy.context.scene
    rig = bpy.data.objects.new('rig', None)
    sc.collection.objects.link(rig)
    cam = camera((0, 0, 0), (-1, -1.45, 0.62), 400, rig)
    os.makedirs(os.path.join(OUT, 'scrub'), exist_ok=True)
    names = ('panel', 'antenna', 'tbeam', 'boost', 'skirt', 'pms', 'bme')
    track = {k: [] for k in names}
    for i in range(frames):
        x = i / (frames - 1)
        set_explode(x)
        for w in WIRES:
            hide_group(w, x > 0.02)
        cam_open(rig, cam, x)
        floor.location.z = (-24 if x <= 0.02 else -4) - 118 * x
        bpy.context.view_layer.update()
        for k, p in anchors(names, x).items():
            v = world_to_camera_view(sc, sc.camera, p)
            track[k].append([round(v.x, 4), round(1 - v.y, 4)])
        path = os.path.join(OUT, 'scrub', f'f_{i:03d}.png')
        if first <= i <= last and (i - first) % STEP == 0 and not os.path.exists(path):
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
    json.dump(track, open(os.path.join(OUT, 'scrub', 'labels.json'), 'w'))
    print('SCRUB', first, last)


if DRAFT:
    full = setup_cycles

    def setup_cycles(res, samples=96, **kw):
        return full((res[0] * 2 // 5, res[1] * 2 // 5), 32, **kw)

os.makedirs(OUT, exist_ok=True)
for j in JOBS_:
    if j.startswith('still:'):
        still(j[6:])
    elif j.startswith('scrub'):
        a_, b_ = (int(v) for v in j.split(':')[1].split('-')) if ':' in j else (0, 59)
        scrub(a_, b_)
