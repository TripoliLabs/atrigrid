"""What holds the box to its pole: a printed bracket whose dovetail tongue slides up into the
socket on the back of the box, a stand-off arm (the panel must stay clear of the pole) and a
saddle that hugs the pole, held by two stainless worm-screw clamps.

The socket is in the box's CAD. The bracket is only drawn here so far: it has no printable file yet.
Millimetres, in the frame box.py uses (x right, y towards the pole, z up)."""
import bpy, bmesh, math
from mathutils import Vector

SOCKET_X, MOUTH_Y = 34.7, 58.0                    # middle of the socket and the plane of its mouth
GAP, R = 65.0, 70.0                               # box to pole; radius of the pole
POLE = (SOCKET_X, MOUTH_Y + GAP + R)              # the pole's axis
BANDS, BAND_W, BAND_T = (24.0, -24.0), 12.7, 0.75
SCREW_AT = {24.0: 222.0, -24.0: 222.0}            # degrees round the pole where the worm housings sit


MAT = None                                       # set by build(): node.py's material lookup
COLOURS = {'mount_asa': 'shell_d', 'mount_steel': 'silver', 'mount_dark': 'black', 'pole': 'pole'}


def solid(name, parts, mat, root, bevel=0.0, smooth=35, segments=3):
    """One object out of prisms: each part is (outline, how to place a point (u, v) at depth t, from, to)."""
    bm = bmesh.new()
    for ring, at, t0, t1 in parts:
        a = [bm.verts.new(at(u, v, t0)) for u, v in ring]
        b = [bm.verts.new(at(u, v, t1)) for u, v in ring]
        n = len(ring)
        bm.faces.new(a[::-1])
        bm.faces.new(b)
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT(COLOURS[mat]))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if bevel:
        md = o.modifiers.new('soft', 'BEVEL')
        md.width, md.segments, md.limit_method, md.angle_limit = bevel, segments, 'ANGLE', math.radians(40)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    if bevel:
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


def up(u, v, t):                                  # outline seen from above, extruded upwards
    return (u, v, t)


def side(u, v, t):                                # outline (y, z) seen from the side, extruded across
    return (SOCKET_X + t, u, v)


def on_pole(r, deg):
    a = math.radians(deg)
    return (POLE[0] + r * math.cos(a), POLE[1] + r * math.sin(a))


def hull(P):
    P = sorted(set((round(x, 4), round(y, 4)) for x, y in P))
    out = []
    for Q in (P, P[::-1]):
        h = []
        for p in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        out += h[:-1]
    return out


def build(mat, pole=True):
    global MAT
    MAT, root, made = mat, None, []
    X, Y = SOCKET_X, MOUTH_Y
    ys = POLE[1] - R - 7.0                        # the front of the saddle, where the arm ends
    # tongue, and the plate that seats against the socket
    tongue = [(X - 10.6, Y - 4.7), (X + 10.6, Y - 4.7), (X + 7.7, Y), (X + 7.7, Y + 2), (X - 7.7, Y + 2), (X - 7.7, Y)]
    c, w = 3.5, 16.0
    plate = [(X - w + a, Y + 0.3 + b) for a, b in ((0, 0), (2 * w, 0), (2 * w, 5.2), (0, 5.2))]
    made.append(solid('mount_plate', [(plate, up, -15.0, 21.5)], 'mount_asa', root, 1.2))
    made.append(solid('mount_tongue', [(tongue, up, -15.0, 20.5)], 'mount_asa', root, 0.4))
    # arm: a web with a flange along its upper and lower edge, deeper towards the pole, with slots for the bands
    y0, y1, zt0, zb0, z1 = Y + 5.0, ys + 1.5, 21.5, -15.0, 38.0
    b0, b1 = BANDS[0] - 7.6, BANDS[0] + 7.6
    s = ys - 4.0
    web = [(y0, zb0 + 1), (y1, -z1 + 1), (y1, -b1), (s, -b1), (s, -b0), (y1, -b0), (y1, b0), (s, b0), (s, b1), (y1, b1), (y1, z1 - 1), (y0, zt0 - 1)]
    made.append(solid('mount_web', [(web, side, -3.2, 3.2)], 'mount_asa', root, 0.8))
    for nm, za, zb, d in (('top', zt0, z1, -4.0), ('low', zb0, -z1, 4.0)):
        made.append(solid('mount_' + nm, [([(y0 - 1, za), (y1, zb), (y1, zb + d), (y0 - 1, za + d)], side, -9.0, 9.0)], 'mount_asa', root, 1.0))
    # saddle
    n, half = 40, 42.0
    arc = [on_pole(R + 0.25, 270 - half + 2 * half * i / n) for i in range(n + 1)] + [on_pole(R + 7.0, 270 + half - 2 * half * i / n) for i in range(n + 1)]
    made.append(solid('mount_saddle', [(arc, up, -43.0, 43.0)], 'mount_asa', root, 1.2))
    # bands: tight round the pole and over the saddle
    body = [on_pole(R + 0.15, a) for a in range(0, 360, 3)] + [on_pole(R + 7.1, 270 - half + 2 * half * i / n) for i in range(n + 1)]
    line = [Vector(p) for p in hull(body)]
    k = len(line)
    nrm = []
    for i in range(k):
        e = (line[(i + 1) % k] - line[i - 1]).normalized()
        nrm.append(Vector((e.y, -e.x)))
    lens = [(line[(i + 1) % k] - line[i]).length for i in range(k)]
    total = sum(lens)

    def along(d):
        d %= total
        for i in range(k):
            if d <= lens[i]:
                t = d / max(lens[i], 1e-6)
                return line[i].lerp(line[(i + 1) % k], t), nrm[i].lerp(nrm[(i + 1) % k], t).normalized()
            d -= lens[i]
        return line[0], nrm[0]

    for z in BANDS:
        bm = bmesh.new()
        rings = []
        for p, q in zip(line, nrm):
            o_ = p + q * BAND_T
            rings.append([bm.verts.new((a.x, a.y, z + h)) for a, h in ((p, -BAND_W / 2), (o_, -BAND_W / 2), (o_, BAND_W / 2), (p, BAND_W / 2))])
        for i in range(k):
            a, b = rings[i], rings[(i + 1) % k]
            for j in range(4):
                bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('clamp_band')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(MAT(COLOURS['mount_steel']))
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
        o = bpy.data.objects.new('clamp_band', me)
        bpy.context.scene.collection.objects.link(o)
        made.append(o)
        # where the housing sits: the distance along the band nearest to its angle
        want = Vector(on_pole(R, SCREW_AT[z]))
        d0 = min((i * total / 720 for i in range(720)), key=lambda d: (along(d)[0] - want).length)
        p, q = along(d0)
        t = Vector((-q.y, q.x))
        def at(u, v, w_, p=p, q=q, t=t, z=z):      # u along the band, v outwards, w_ up
            a = p + t * u + q * v
            return (a.x, a.y, z + w_)
        oct_ = lambda cx, cy, r, m, ph=0.0: [(cx + r * math.cos(2 * math.pi * i / m + ph), cy + r * math.sin(2 * math.pi * i / m + ph)) for i in range(m)]
        # housing: a pressed saddle over the band with the screw's barrel on top
        barrel = [(-7.2, 0.6), (7.2, 0.6), (7.2, 3.2)] + [(6.0 * math.cos(a), 5.4 + 5.2 * math.sin(a)) for a in [math.pi * i / 14 for i in range(15)]] + [(-7.2, 3.2)]
        made.append(solid('clamp_house', [(barrel, lambda u, v, d: at(d, v, u), -8.0, 8.0)], 'mount_steel', root, 0.5))
        made.append(solid('clamp_foot', [([(-11.0, 0.5), (11.0, 0.5), (11.0, 1.5), (-11.0, 1.5)], lambda u, v, d: at(u, v, d), -7.4, 7.4)], 'mount_steel', root, 0.3))
        # screw: shank, collar, hexagonal head with a slot
        made.append(solid('clamp_screw', [(oct_(0, 5.4, 3.3, 24), lambda u, v, d: at(d, v, u), -12.5, 10.0),
                                          (oct_(0, 5.4, 5.6, 28), lambda u, v, d: at(d, v, u), 9.4, 10.8)], 'mount_steel', root, 0.25))
        made.append(solid('clamp_head', [(oct_(0, 5.4, 4.6, 6), lambda u, v, d: at(d, v, u), 10.6, 15.6)], 'mount_steel', root, 0.5))
        made.append(solid('clamp_slot', [([(-3.4, 4.9), (3.4, 4.9), (3.4, 5.9), (-3.4, 5.9)], lambda u, v, d: at(d, v, u), 15.0, 15.65)], 'mount_dark', root))
        # the slits the worm bites into, and the free end of the band, standing off a little
        parts = []
        for i in range(-19, 20):
            u = i * 2.6
            if abs(u) < 11.5:
                continue
            pp, qq = along(d0 + u)
            tt = Vector((-qq.y, qq.x))
            def slit(a, h, d, pp=pp, qq=qq, tt=tt):
                v = pp + tt * (a + h * 0.12) + qq * d
                return (v.x, v.y, z + h)
            parts.append(([(-0.45, -3.6), (0.45, -3.6), (0.45, 3.6), (-0.45, 3.6)], slit, BAND_T - 0.3, BAND_T + 0.04))
        made.append(solid('clamp_slits', parts, 'mount_dark', root))
        tail = []
        for i in range(13):
            u = -8.0 - i * 2.4
            pp, qq = along(d0 + u)
            tail.append(pp + qq * (BAND_T + 0.15 + 0.010 * (i * 2.4) ** 1.7))
        ring = [(v.x, v.y) for v in tail] + [(v.x + along(d0 - 8 - i * 2.4)[1].x * BAND_T, v.y + along(d0 - 8 - i * 2.4)[1].y * BAND_T) for i, v in reversed(list(enumerate(tail)))]
        made.append(solid('clamp_tail', [(ring, up, z - BAND_W / 2, z + BAND_W / 2)], 'mount_steel', root))
    if pole:
        ring = [on_pole(R, a) for a in range(0, 360, 2)]
        made.append(solid('pole', [(ring, up, -900.0, 900.0)], 'pole', root))
    return made


def point(name):
    """Where a label on the bracket points."""
    return {'saddle': Vector((*on_pole(R + 7, 235), 0)), 'arm': Vector((SOCKET_X, MOUTH_Y + 30, 26)),
            'clamp': Vector((*on_pole(R + 8, SCREW_AT[24.0]), 24)), 'socket': Vector((SOCKET_X, MOUTH_Y, 12))}[name]
