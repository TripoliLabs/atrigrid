"""Crops the renders into img/ for the white paper, with the place of every label in img/meta.json.

    python figures.py <renders> [<film frames>]

<renders> is the folder hardware/render/box.py wrote its stills to, plus the cover, street and
roof pictures from the film's 3D city. img/ is committed, so the paper can be rebuilt without any of them;
the map was carried over from version 1.0, and the gateway is the first frame of the website animation.
"""
import json
import os
import sys

from PIL import Image

R = sys.argv[1]
META = json.load(open('img/meta.json')) if os.path.exists('img/meta.json') else {}


def save(im, name, anchors=None, q=90):
    # JPEG on the page's own colour: Chrome puts it in the PDF as it is, while a transparent
    # picture is stored uncompressed and makes the paper twice as heavy.
    if im.mode == 'RGBA':
        card = name.startswith('part_') or name == 'bracket_s'
        back = Image.new('RGB', im.size, (238, 244, 248) if card else (255, 255, 255))
        back.paste(im, (0, 0), im)
        im = back
    im.save(f'img/{name}.jpg', quality=q, subsampling=0 if q > 86 else 2, optimize=True)
    META[name] = {'w': im.width, 'h': im.height, 'anchors': anchors or {}}


def lift(im):
    """The renders are lit for a page with colour behind them; on white paper they need to be a little brighter."""
    r, g, b, a = im.split()
    up = [min(255, round(268 * (v / 255) ** 0.8)) for v in range(256)]
    return Image.merge('RGBA', (r.point(up), g.point(up), b.point(up), a))


def cut(im, limit, anchors=None):
    """Trim the empty border, then shrink; the anchors move along."""
    x0, y0, x1, y1 = im.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox()
    pad = 10
    box = (max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height))
    im = im.crop(box)
    s = min(1, limit / max(im.size))
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return im, {k: [(x - box[0]) * s, (y - box[1]) * s] for k, (x, y) in (anchors or {}).items()}


for n, limit in [('exploded', 2000), ('room', 1600), ('bay', 1400), ('section', 1400), ('bracket', 1300), ('box', 1200),
                 *((f'part_{p}', 700) for p in ('box', 'panel', 'pms', 'bme', 'tbeam', 'boost'))]:
    p = os.path.join(R, n)
    im, a = cut(lift(Image.open(p + '.png').convert('RGBA')), limit, json.load(open(p + '.json'))['anchors'])
    save(im, n, a)
    if n == 'bracket':
        save(im, 'bracket_s')          # the same on a card

for n, w in (('cover', 1700), ('roof', 1600), ('street', 1600)):
    im = Image.open(os.path.join(R, n + '.png')).convert('RGB')
    save(im.resize((w, round(im.height * w / im.width)), Image.LANCZOS), n, q=84)

if len(sys.argv) > 2:
    for n, f in (('net_air', 2100), ('net_water', 2450), ('net_power', 2700), ('net_all', 2900)):
        im = Image.open(os.path.join(sys.argv[2], f'f_{f:04d}.png')).convert('RGB').crop((96, 54, 1824, 1026))
        save(im.resize((1280, 720), Image.LANCZOS), n, q=82)

json.dump(META, open('img/meta.json', 'w'), indent=1)
print(sorted(META))
