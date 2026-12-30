"""Atrigrid white paper: A4, flowing HTML printed to PDF by headless Chrome.

Brand follows the dashboard (apps/dashboard/src/style.css): Readex Pro, deep-sea
ink #0c2231, teal #0a6788, sea-haze #eef4f8, lines #d3dee6.
"""
import json
import os

META = json.load(open('img/meta.json'))
VERSION, DATE = '2.0', '30 December 2026'
# The map picture: 1280 px square, 126 px to the kilometre; example sites from the simulator.
KM = 126
SITES = [('El Mina Corniche', 316, 521), ('Bab al-Tabbaneh', 682, 572), ('Qobbeh Market', 775, 614),
         ('Zahrieh Square', 577, 685), ('Tell Downtown', 655, 731), ('Abou Samra Heights', 649, 880)]

# ------------------------------------------------------------------ helpers
FIG = [0]


def fig(body, caption, wide=False):
    FIG[0] += 1
    return (f'<figure class="{"wide" if wide else ""}">{body}'
            f'<figcaption><b>Figure {FIG[0]}.</b> {caption}</figcaption></figure>')


def ref(n):
    return f'<sup class="ref">[{n}]</sup>'


def img(name, w, style=''):
    m = META[name]
    return f'<img src="img/{name}.jpg" style="width:{w}px;height:{m["h"] * w / m["w"]:.0f}px;{style}">'


def callout_fig(name, W, H, box, labels):
    """Image with leader-line labels; labels with y=None follow their anchors."""
    m = META[name]
    x0, y0, bw = box
    s = bw / m['w']
    for side in ('l', 'r'):
        grp = [L for L in labels if L.get('y') is None and ((L['x'] < x0) == (side == 'l'))]
        grp.sort(key=lambda L: m['anchors'][L['a']][1])
        prev = -1e9
        for L in grp:
            want = y0 + m['anchors'][L['a']][1] * s - 9
            L['y'] = max(want, prev + L.get('gap', 44))
            prev = L['y']
    ih = m['h'] * s
    H = max([y0 + ih] + [L['y'] + 34 for L in labels]) + 6
    out = [f'<div class="cfig" style="width:{W}px;height:{H:.0f}px">',
           f'<img src="img/{name}.jpg" style="left:{x0}px;top:{y0}px;width:{bw}px">']
    svg = []
    for L in labels:
        ax, ay = m['anchors'][L['a']]
        ax, ay = x0 + ax * s, y0 + ay * s
        lx, ly, lw = L['x'], L['y'], L.get('w', 170)
        right = lx > ax
        tx = lx - 5 if right else lx + lw + 5
        ty = ly + 8
        mid = tx - 14 if right else tx + 14
        svg.append(f'<polyline points="{ax:.1f},{ay:.1f} {mid:.1f},{ty:.1f} {tx:.1f},{ty:.1f}" class="ld"/>'
                   f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="2.2" class="dot"/>')
        out.append(f'<div class="lab" style="left:{lx}px;top:{ly:.0f}px;width:{lw}px;text-align:{"left" if right else "right"}">'
                   f'<b>{L["t"]}</b>{L.get("d", "")}</div>')
    out.append(f'<svg class="lead" width="{W}" height="{H}">{"".join(svg)}</svg></div>')
    return ''.join(out)


MARK = ('<svg viewBox="0 0 32 32" class="mark"><rect width="32" height="32" rx="9" fill="#0a6788"/>'
        '<g fill="#fff" opacity="0.42"><circle cx="9" cy="9" r="1.25"/><circle cx="23" cy="9" r="1.25"/>'
        '<circle cx="9" cy="16" r="1.25"/><circle cx="16" cy="16" r="1.25"/><circle cx="23" cy="16" r="1.25"/>'
        '<circle cx="16" cy="23" r="1.25"/></g>'
        '<path d="M9 23 16 9l7 14Z" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>'
        '<g fill="#fff"><circle cx="9" cy="23" r="2.9"/><circle cx="16" cy="9" r="2.9"/>'
        '<circle cx="23" cy="23" r="2.9"/></g></svg>')

# ------------------------------------------------------------------ diagrams
def architecture():
    def node(x, y, w, h, title, sub, cls=''):
        return (f'<g class="nd {cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>'
                f'<text x="{x + 12}" y="{y + 23}" class="t">{title}</text>'
                + ''.join(f'<text x="{x + 12}" y="{y + 41 + i * 15}" class="s">{l}</text>' for i, l in enumerate(sub)) + '</g>')

    def arrow(x1, y1, x2, y2, over='', under=()):
        mx = (x1 + x2) / 2
        return (f'<path d="M{x1},{y1} L{x2},{y2}" class="ar" marker-end="url(#ah)"/>'
                f'<text x="{mx}" y="{y1 - 8}" class="al" text-anchor="middle">{over}</text>'
                + ''.join(f'<text x="{mx}" y="{y1 + 15 + i * 12}" class="as" text-anchor="middle">{l}</text>' for i, l in enumerate(under)))
    rows = [('ChirpStack', 'checks and decrypts'), ('Ingestion', 'decodes, validates'),
            ('TimescaleDB', 'keeps the history'), ('Redis', 'latest value, live feed'), ('API', 'REST + WebSocket')]
    return f'''<svg viewBox="0 0 640 336" class="diag">
<defs><marker id="ah" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0,0 L9,4.5 L0,9z" fill="#0a6788"/></marker></defs>
{node(0, 6, 126, 84, 'Air boxes', ['PM2.5, PM10,', 'temperature, humidity', '<tspan class="b2">the first network</tspan>'])}
{node(0, 104, 126, 54, 'Water', ['planned'], 'pl')}
{node(0, 172, 126, 54, 'Electricity', ['planned'], 'pl')}
<path d="M126,131 H137 M126,199 H137 V48" class="ar dash"/>
{arrow(128, 48, 216, 48, 'LoRaWAN', ('EU868,', 'encrypted'))}
{node(218, 6, 112, 84, 'Gateway', ['Dragino DLOS8N', 'on a high roof', '8 channels'])}
{arrow(332, 48, 392, 48, '4G', ('mobile data',))}
<g class="nd dk"><rect x="394" y="0" width="246" height="230" rx="10"/>
<text x="408" y="24" class="t">Our server</text><text x="626" y="24" class="s" text-anchor="end">one machine, self-hosted</text>
{''.join(f'<rect x="408" y="{36 + i * 37}" width="218" height="31" rx="6" class="in"/><text x="420" y="{56 + i * 37}" class="s"><tspan class="b">{a}</tspan></text><text x="498" y="{56 + i * 37}" class="s">{b}</text>' for i, (a, b) in enumerate(rows))}
</g>
<path d="M517,232 V272" class="ar" marker-end="url(#ah)"/>
{node(394, 274, 246, 56, 'Public website and open data', ['Arabic and English, phone first'], 'br')}
<path d="M392,200 H274 V94" class="ar dash" marker-end="url(#ah)"/>
<text x="282" y="180" class="as">settings go back</text><text x="282" y="192" class="as">the same way</text>
</svg>'''


def payload():
    fields = [('PM2.5', 2, '#0a6788', '×10'), ('PM10', 2, '#0a6788', '×10'), ('Temp.', 2, '#3d8fae', '×100'),
              ('Humidity', 2, '#3d8fae', '×100'), ('Pressure', 2, '#7fb4c9', 'hPa'), ('Battery', 2, '#526b7a', 'mV'),
              ('Flags', 1, '#0c2231', '')]
    x = 0
    cells = ''
    W = 640 / 13
    for name, n, col, unit in fields:
        cells += (f'<rect x="{x * W + 1}" y="0" width="{n * W - 2}" height="46" rx="5" fill="{col}"/>'
                  f'<text x="{x * W + 9}" y="21" class="bt">{name}</text><text x="{x * W + 9}" y="37" class="bs">{unit}</text>')
        x += n
    ticks = ''.join(f'<text x="{i * W + W / 2}" y="62" class="tk" text-anchor="middle">{i}</text>' for i in range(13))
    return f'<svg viewBox="0 0 640 70" class="diag">{cells}{ticks}</svg>'


def particle_scale():
    S = 2.6
    return f'''<svg viewBox="0 0 640 210" class="diag">
<circle cx="110" cy="105" r="{35 * S}" fill="#e3ecf2" stroke="#8ca5b3"/>
<circle cx="110" cy="105" r="{5 * S}" fill="#526b7a"/><circle cx="110" cy="105" r="{1.25 * S}" fill="#0a6788"/>
<path d="M110,105 L300,40" class="ld"/><path d="M123,105 L300,105" class="ld"/><path d="M112,107 L300,170" class="ld"/>
<text x="308" y="36" class="t">Human hair</text><text x="308" y="53" class="s">about 50 to 70 µm across</text>
<text x="308" y="101" class="t">PM10</text><text x="308" y="118" class="s">under 10 µm: dust, road grit, pollen</text>
<text x="308" y="166" class="t">PM2.5</text><text x="308" y="183" class="s">under 2.5 µm: smoke, exhaust; reaches deep into the lungs</text>
</svg>'''


def duty_chart():
    X0, Y0, CW, CH = 46, 20, 570, 190
    X = lambda t: X0 + t * CW / 300
    Y = lambda a: Y0 + CH - a * CH / 250
    pts = [(0, 3), (0, 210), (33, 210), (33, 170), (34.5, 170), (34.5, 3), (300, 3)]
    poly = ' '.join(f'{X(t):.1f},{Y(a):.1f}' for t, a in pts)
    grid = ''.join(f'<line x1="{X0}" x2="{X0 + CW}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/>'
                   f'<text x="{X0 - 6}" y="{Y(v) + 4:.1f}" class="tk" text-anchor="end">{v}</text>' for v in (0, 50, 100, 150, 200, 250))
    xt = ''.join(f'<text x="{X(t):.1f}" y="{Y0 + CH + 16}" class="tk" text-anchor="middle">{t} s</text>' for t in (0, 60, 120, 180, 240, 300))
    return f'''<svg viewBox="0 0 640 240" class="diag">{grid}{xt}
<polygon points="{X(0):.1f},{Y(0):.1f} {poly} {X(300):.1f},{Y(0):.1f}" fill="#63c7e3" opacity=".35"/>
<polyline points="{poly}" fill="none" stroke="#0a6788" stroke-width="2"/>
<text x="{X(3):.1f}" y="{Y(222):.1f}" class="al">Fan on, settle 30 s, read</text>
<text x="{X(40):.1f}" y="{Y(176):.1f}" class="al">Send, about 1 s</text>
<text x="{X(130):.1f}" y="{Y(16):.1f}" class="al">Asleep for the rest: a few mA, to be measured</text>
<text x="{X0}" y="10" class="tk">current drawn from the cell, mA, one 5-minute cycle (estimate)</text></svg>'''


def energy_bars():
    rows = [('Particle counter fan (through the booster)', 1.66), ('ESP32 awake and radio', 0.55), ('Asleep', 0.24)]
    tot = sum(v for _, v in rows)
    out = ''
    x = 0
    cols = ['#0a6788', '#3d8fae', '#a9c6d4']
    for (n, v), c in zip(rows, cols):
        w = v / tot * 640
        out += f'<rect x="{x}" y="0" width="{w - 2}" height="26" fill="{c}" rx="3"/>'
        x += w
    leg = ''.join(f'<rect x="{i * 215}" y="40" width="10" height="10" fill="{c}"/><text x="{i * 215 + 16}" y="49" class="s">{n.split(" (")[0]}: <tspan class="b2">{v:.2f} Wh</tspan></text>'
                  for i, ((n, v), c) in enumerate(zip(rows, cols)))
    return f'<svg viewBox="0 0 640 58" class="diag">{out}{leg}</svg>', tot


def wiring():
    return '''<svg viewBox="0 0 640 312" class="diag wiring">
<defs><marker id="aw" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8z" fill="#0c2231"/></marker></defs>
<rect x="146" y="1" width="226" height="310" rx="12" class="rm"/><text x="160" y="19" class="al">Sealed room</text>
<rect x="424" y="1" width="215" height="310" rx="12" class="rm air"/><text x="438" y="19" class="al">Sensor bay, open to the air</text>
<g class="nd"><rect x="0" y="50" width="96" height="52" rx="8"/><text x="10" y="72" class="t">Solar panel</text><text x="10" y="89" class="s">5 V, USB lead</text></g>
<path d="M96,76 H158" class="ar2" marker-end="url(#aw)"/><text x="101" y="69" class="as">USB, 5 V</text><text x="101" y="92" class="as">through</text><text x="101" y="104" class="as">a floor</text><text x="101" y="116" class="as">plug</text>
<g class="nd dk"><rect x="160" y="28" width="198" height="186" rx="10"/><text x="172" y="50" class="t">LILYGO T-Beam V1.2</text>
<rect x="172" y="60" width="174" height="42" rx="5" class="in"/><text x="181" y="77" class="s">AXP2101: charges the cell,</text><text x="181" y="92" class="s">makes 3.3 V, reads the battery</text>
<rect x="172" y="108" width="174" height="26" rx="5" class="in"/><text x="181" y="125" class="s">18650 cell, 3.7 V, in its holder</text>
<rect x="172" y="140" width="174" height="26" rx="5" class="in"/><text x="181" y="157" class="s">ESP32 + SX1276 LoRa, 868 MHz</text>
<text x="172" y="184" class="s">pins: 3.3V · GND · 22 · 21 · 3.3V</text><text x="172" y="201" class="s">and GND · 13 · 14</text></g>
<g class="nd br"><rect x="160" y="246" width="198" height="54" rx="8"/><text x="172" y="268" class="t">MiniBoost 5 V</text><text x="172" y="286" class="s">3.3 V in, 5 V out, in heat-shrink</text></g>
<path d="M260,214 V244" class="ar2" marker-end="url(#aw)"/><text x="268" y="233" class="as">3.3 V, GND</text>
<g class="nd"><rect x="450" y="40" width="176" height="84" rx="8"/><text x="462" y="62" class="t">BME280</text><text x="462" y="80" class="s">3.3 V and GND</text><text x="462" y="96" class="s">SDA → 21, SCL → 22 (I2C)</text><text x="462" y="112" class="s">heat, humidity, pressure</text></g>
<g class="nd"><rect x="450" y="176" width="176" height="124" rx="8"/><text x="462" y="198" class="t">PMS7003</text><text x="462" y="216" class="s">TX → 13, RX ← 14</text><text x="462" y="232" class="s">3.3 V logic, no shifter</text><text x="462" y="262" class="s">5 V and GND from the</text><text x="462" y="278" class="s">booster run its fan and laser</text></g>
<path d="M358,82 H448" class="ar2" marker-end="url(#aw)"/><path d="M358,196 H448" class="ar2" marker-end="url(#aw)"/><path d="M358,272 H448" class="ar2" marker-end="url(#aw)"/>
<rect x="390" y="28" width="16" height="272" rx="8" fill="#0c2231"/>
<text transform="translate(402,164) rotate(-90)" text-anchor="middle" class="pg">one soft plug, eight wires</text>
<text x="428" y="75" class="as">4</text><text x="428" y="189" class="as">2</text><text x="428" y="265" class="as">2</text>
</svg>'''


# ------------------------------------------------------------------ figures with labels
EXPLODED = callout_fig('exploded', 640, 760, (186, 0, 260), [
    dict(a='panel', x=470, y=None, w=170, t='Solar panel', d='At 30°. Also the box’s sunshade.'),
    dict(a='lid', x=470, y=None, w=170, t='Lid', d='Rails for the panel, and a tower for the antenna.'),
    dict(a='gasket', x=0, y=None, w=165, t='Soft gasket', d='Printed TPU, seals the lid.'),
    dict(a='skirt', x=470, y=None, w=170, t='Rain skirt', d='Covers the seam under the lid.'),
    dict(a='antenna', x=0, y=None, w=165, t='LoRa antenna', d='The T-Beam’s own, indoors.'),
    dict(a='tbeam', x=470, y=None, w=170, t='LILYGO T-Beam V1.2', d='ESP32, LoRa radio, charger, 18650 cell.'),
    dict(a='boost', x=0, y=None, w=165, t='MiniBoost', d='3.3 V in, 5 V out.'),
    dict(a='body', x=470, y=None, w=170, t='Body', d='Sealed room in front, sensor bay behind.'),
    dict(a='pms', x=0, y=None, w=165, t='PMS7003', d='Laser particle counter.'),
    dict(a='cplug', x=470, y=None, w=170, t='Cable plug and seal', d='The panel’s lead comes in here.'),
    dict(a='bme', x=470, y=None, w=170, t='BME280', d='Temperature, humidity, pressure.'),
    dict(a='door', x=0, y=None, w=165, t='Sensor door', d='Two screws; opens downwards.'),
])
ROOM = callout_fig('room', 640, 400, (180, 0, 280), [
    dict(a='antenna', x=0, y=None, w=125, t='Antenna', d='stands inside the lid’s tower'),
    dict(a='wplug', x=0, y=None, w=125, t='Wire plug', d='eight wires, one soft seal'),
    dict(a='pms', x=0, y=None, w=125, t='Sensor bay', d='behind its own wall'),
    dict(a='pins', x=0, y=None, w=125, t='Header pins', d='wires soldered on'),
    dict(a='tbeam', x=515, y=None, w=125, t='T-Beam', d='on four printed posts'),
    dict(a='cseal', x=515, y=None, w=125, t='Cable seal', d='the panel’s lead, up through the floor'),
    dict(a='joint', x=515, y=None, w=125, t='USB joint', d='panel lead to T-Beam'),
    dict(a='boost', x=515, y=None, w=125, t='MiniBoost', d='3.3 → 5 V'),
])
BAY = callout_fig('bay', 640, 380, (208, 0, 224), [
    dict(a='socket', x=0, y=None, w=135, t='Pole socket', d='the bracket slides in here'),
    dict(a='louvre', x=510, y=None, w=130, t='Louvres', d='air in, rain out'),
    dict(a='pms', x=0, y=None, w=135, t='PMS7003', d='stands upright'),
    dict(a='adapter', x=510, y=None, w=130, t='Plug adapter', d='its wires come out here'),
    dict(a='bme', x=0, y=None, w=135, t='BME280', d='beside it, in the same air'),
    dict(a='door', x=510, y=None, w=130, t='Door', d='two screws from below'),
])
SECTION = callout_fig('section', 640, 380, (185, 0, 270), [
    dict(a='panel', x=0, y=None, w=135, t='Panel', d='takes the sun and most of the rain'),
    dict(a='gap', x=0, y=None, w=135, t='Air gap', d='lets the heat out'),
    dict(a='skirt', x=0, y=None, w=135, t='Rain skirt', d='water drips past the seam'),
    dict(a='tower', x=510, y=None, w=130, t='Antenna tower', d='one piece with the lid: no hole to seal'),
    dict(a='gasket', x=510, y=None, w=130, t='Gasket', d='pressed by four screws'),
    dict(a='tbeam', x=510, y=None, w=130, t='T-Beam', d='and its cell below'),
])
BRACKET = callout_fig('bracket', 640, 360, (195, 0, 235), [
    dict(a='clamp', x=0, y=None, w=145, t='Two steel clamps', d='worm-screw hose clamps, any hardware shop'),
    dict(a='saddle', x=0, y=None, w=145, t='Saddle', d='curved to sit on the pole'),
    dict(a='socket', x=495, y=None, w=145, t='Dovetail', d='the box slides on from above'),
    dict(a='arm', x=495, y=None, w=145, t='Arm', d='keeps the louvres clear of the pole'),
])

bars, tot = energy_bars()

# ------------------------------------------------------------------ content
cover = f'''<section class="cover"><img class="cv-photo" src="img/cover.jpg"><div class="cv-shade"></div>
<div class="cv-top">{MARK}<span>Atrigrid</span><span class="ar">أتريغريد</span></div>
<div class="cv-foot"><h1>An open data grid for Tripoli</h1>
<p class="cv-sub">The city lacks data on almost everything that shapes daily life. Atrigrid is the open infrastructure
to fill that gap, wherever a sensor can. Air comes first. Water, electricity and more follow on the same grid.</p>
<div class="cv-meta"><b>White paper</b> · Version {VERSION} · {DATE}<br>Open source, AGPL-3.0</div>
<a class="cv-qr" href="https://atrigrid.com"><img src="img/qr-atrigrid.svg" alt="QR code to atrigrid.com">atrigrid.com</a>
<img class="cv-lab" src="../../assets/tripolilabs-logo-white.svg" alt="TripoliLabs"></div>
</section>'''

CHAPTERS = ['The problem: a city without data', 'What we are building', 'Design goals', 'How the grid works',
            'Atri Air, the first network', 'The air box', 'Power', 'Firmware', 'Server, storage and open data',
            'Data quality and limits', 'Deployment and roadmap', 'Status: verified and still to check', 'Open by design', 'References']
json.dump(CHAPTERS, open('chapters.json', 'w'))          # pages.py looks for these headings
NUM = {c: i + 1 for i, c in enumerate(CHAPTERS)}


def h2(title):
    return f'<h2><i>{NUM[title]}</i>{title}</h2>'


PAGES = json.load(open('pages.json')) if os.path.exists('pages.json') else {}
TOC = ''.join(f'<li><span>{c}</span><i>{PAGES.get(c, "")}</i></li>' for c in CHAPTERS)
summary = f'''<section class="sec">
<div class="abstract"><h2 class="nonum">Summary</h2>
<p>Tripoli decides without data. Nobody keeps a public record of when the electricity is cut or when the water comes, and
nobody can say how clean the air is on a given street at a given hour. <b>Atrigrid</b> is TripoliLabs' answer: not one
sensor, but the infrastructure for many. Long-range radio, a few rooftop gateways and one open platform, built once and
shared by every kind of sensor the city needs.</p>
<p>The first network on it is <b>Atri Air</b>. Small solar-powered boxes measure fine dust (PM2.5 and PM10), temperature
and humidity every five minutes, and a public website shows the result live, in Arabic and English. Water comes next, then
electricity, then anything else a small sensor can measure.</p>
<p>An air box needs neither mains power nor Wi-Fi. It runs on a solar panel and one lithium cell, and sends its 13-byte
reading by LoRaWAN radio to a gateway kilometres away. The gateway passes it over 4G to our own server, which checks it,
stores it and pushes it to every open page within seconds.</p>
<p>This paper sets out the problem, the shared grid, the first network down to its wiring and power budget, what we have
verified on real hardware, and what is still to be checked before the first three boxes go up.</p></div>
<div class="keys">
<div><b>1 grid</b><span>radio, gateways and platform shared by every network</span></div>
<div><b>~$65</b><span>parts per air box, estimate</span></div>
<div><b>5 min</b><span>between readings, changeable remotely</span></div>
<div><b>0</b><span>cables to the box: sun in, radio out</span></div></div>
<h3>Contents</h3>
<ol class="toc">{TOC}</ol>
</section>'''


def net(name, title, when):
    return f'<div><img src="img/{name}.jpg"><b>{title}</b><span>{when}</span></div>'


s1 = f'''<section class="sec brk">
{h2('The problem: a city without data')}
<p>Ask three ordinary questions in Tripoli. When will the water come? Which streets have electricity now? Is the air safe
to breathe today? Each has an answer, and nobody has it. The mains supply is cut for many hours a day{ref(3)}, but there is no
public record of when or for how long. Diesel generators take over beside homes, shops and schools, but how many hours they
run is a guess, and how much of their smoke people breathe is a guess too.</p>
<p>So choices about generators, traffic, water and health are made in the dark: by the municipality, by hospitals and
schools, and by every household deciding whether to open a window or fill a tank. Complaints cannot be backed with
numbers, and nobody can show whether anything is improving. The missing piece is not one measurement. It is a way of
measuring at all.</p>
{h2('What we are building')}
<p>Measuring one thing in one place is a project. Measuring a city, for years, is infrastructure. The costly parts are the
same whatever is being measured: a radio network that reaches every street, gateways on high roofs, a server that stores
and checks, and a public place to read the result. Atrigrid builds those once and lets many networks share them.</p>
<div class="nets">{net('net_air', 'Air', 'First. Fine dust, temperature and humidity, street by street.')}
{net('net_water', 'Water', 'Next. When it comes, tank levels, and later its quality.')}
{net('net_power', 'Electricity', 'Then. Outages by street, and generator hours.')}
{net('net_all', 'And more', 'Noise, heat, flooding: whatever a small sensor can measure.')}</div>
{fig('', 'Four networks, one grid. Stills from our film, on a 3D model of the city; the points and their colours are illustrations, not measurements.')}
<table class="tbl"><tr><th>Shared, built once</th><th>What each new network adds</th></tr>
<tr><td>LoRaWAN radio and its keys</td><td rowspan="4" class="add">Its own sensor and box, its own short message format, and its own page on the
website. Nothing between the box and the page has to be built again.</td></tr>
<tr><td>Rooftop gateways</td></tr><tr><td>Server, storage and backups</td></tr><tr><td>Open website and API</td></tr></table>
<p>Only the air network exists today. Water and electricity are planned, and this paper says so wherever it matters.</p>
</section>'''

s3 = f'''<section class="sec">
{h2('Design goals')}
<p>The design follows from the city it has to work in:</p>
<table class="tbl"><tr><th>Goal</th><th>What it means for the design</th></tr>
<tr><td>One grid, many networks</td><td>Radio, gateways and server know nothing special about air. A new kind of sensor joins without changing them.</td></tr>
<tr><td>Work through power cuts</td><td>Each box runs on its own solar panel and cell. Only the gateway needs power, and it can carry its own backup.</td></tr>
<tr><td>Need no internet at the box</td><td>One gateway hears boxes several kilometres away; the gateway itself uses 4G.</td></tr>
<tr><td>Cheap enough to cover a city</td><td>Off-the-shelf boards and sensors, a 3D-printed box, about $65 in parts per air box.</td></tr>
<tr><td>Easy to build and fix</td><td>Wired by hand straight to the board’s pins, every part replaceable; sensors change without opening the sealed room.</td></tr>
<tr><td>Trustworthy</td><td>Open hardware, firmware and server; every reading public; honest about sensor limits.</td></tr>
<tr><td>For everyone in Tripoli</td><td>Arabic and English, phone first, light on data.</td></tr></table>
</section>
<section class="sec brk">
{h2('How the grid works')}
<p>A reading travels from a box on a pole to a public page in under a minute. Only the server end has a wire.</p>
{fig(architecture(), 'The data path. Solid: the air network, tested with one board so far. Dashed: planned networks, and settings on their way back. The gateway forwards messages it cannot read; only our server holds the keys.', True)}
<h3>One reading on the air</h3>
<p>Every five minutes an air box sends a 13-byte message. Values are scaled to whole numbers so they fit in two bytes each;
the last byte carries a version number and says which sensors answered, so a box with a dead sensor still reports its
battery and stays reachable.{ref(4)} Small messages keep each radio transmission short, which saves energy and leaves room on
the air for other networks.</p>
{fig(payload(), 'The 13-byte uplink, little-endian. Bytes 0 to 12; scaling under each field.', True)}
<h3>Gateways</h3>
<p>One gateway on a high roof hears every box within a few kilometres. Three, placed in a triangle, would overlap and cover
the whole city. Ours is a Dragino DLOS8N{ref(9)}: eight channels, sealed to IP65, with its own 4G modem, so it needs no landline.</p>
{fig(img('roof', 420, 'display:block;margin:0 auto;border-radius:8px'), 'The gateway on a roof above a Tripoli roundabout. Rendered from our 3D models.', True)}
<h3>Security</h3>
<p>Each box joins the network over the air (LoRaWAN OTAA) with its own root key, which never leaves the box and our server.
Every message is encrypted and signed with session keys derived at join time, so a gateway, ours or anyone else's,
can pass messages on but cannot read or forge them. Keys are never stored in the repository.</p>
<h3>Within Lebanon’s radio rules</h3>
<p>The grid uses the 863–870 MHz band. Lebanon’s frequency table assigns 862–870 MHz to short-range devices, and the
regulator’s specification allows 25 mW on the channels our boxes use.{ref(18)} Each box is on the air well under 1% of the time.</p>
</section>'''

s4 = f'''<section class="sec">
{h2('Atri Air, the first network')}
<p>We start with air because the harm is clear, the sensors are cheap and good enough, and almost nobody in the city is
measuring it. Particles under 2.5 micrometres (PM2.5) come mostly from burning: engines, generators, open fires. They are
small enough to pass deep into the lungs. The World Health Organization's 2021 guideline sets their safe yearly average at
just 5 µg/m³, with a 24-hour limit of 15 µg/m³.{ref(1)} Coarser particles (PM10) come from dust, building work and road grit.</p>
{fig(particle_scale(), 'How small fine dust is. Circles drawn to scale; sizes from the US EPA.' + ref(2))}
<p>Atri Air also proves the grid. If a box can survive on a Tripoli pole on sun alone and its readings reach a public page,
then the radio, the gateway and the platform are ready for the next network.</p>
{h2('The air box')}
<p>Every air box is the same: one 3D-printed enclosure on a pole, with two rooms side by side. The room in front is sealed and
holds the electronics and the antenna. The bay behind it is open and louvred: air flows through, sun and rain stay out. The
solar panel lies above both at 30°, facing south, with a gap below it so the sun heats the panel and not the box.</p>
{fig(EXPLODED, 'The air box pulled apart. The box is our design; the T-Beam and the MiniBoost are their makers’ own CAD models.', True)}
</section>
<section class="sec brk">
<h3>Parts</h3>
<p>We have three of each of the main electronic parts, enough for the first three boxes and the gateway. There is no extra
circuit board: the sensors wire straight to the T-Beam.</p>
<div class="parts">
{''.join(f'<div class="pt"><div class="pi">{img(n, w)}</div><b>{t}</b><span>{d}</span></div>' for n, w, t, d in [
    ('part_tbeam', 170, 'LILYGO T-Beam V1.2, 868 MHz', 'ESP32, SX1276 LoRa radio, AXP2101 charger, one antenna, and a holder for one 3,000 mAh 18650 cell.' + ref(5)),
    ('part_pms', 130, 'Plantower PMS7003', 'Laser particle counter, 48 × 37 × 12 mm. 5 V supply, 3.3 V serial data.' + ref(6)),
    ('part_bme', 110, 'BME280 breakout', 'Bosch sensor for temperature, humidity and pressure, over I2C.' + ref(7)),
    ('part_boost', 120, 'MiniBoost 5 V', '11 × 18 mm, in heat-shrink. Makes the 5 V the particle counter needs.' + ref(8)),
    ('part_panel', 150, 'Solar panel, 5 V 2 W', '210 × 140 × 1.9 mm. USB lead straight into the T-Beam.'),
    ('part_box', 130, 'Printed enclosure', 'Body 124 × 100 × 43 mm; 210 × 139 × 148 mm with the panel. ASA, with soft TPU seals.'),
    ('bracket_s', 100, 'Pole bracket', 'A printed arm and two steel hose clamps. Fits the socket on the back of the box.'),
    ('part_gateway', 60, 'Dragino DLOS8N gateway', '260 × 91 × 82 mm, IP65, 8 channels, 4G. One serves many boxes, of every network.' + ref(9)),
])}
</div>
<table class="tbl cost"><tr><th>Cost per air box (parts)</th><th>US$</th></tr>
<tr><td>LILYGO T-Beam V1.2</td><td>29 – 32</td></tr><tr><td>Plantower PMS7003 and adapter</td><td>13 – 15</td></tr>
<tr><td>BME280 breakout</td><td>2.5 – 3</td></tr><tr><td>Solar panel, cell, MiniBoost</td><td>about 15</td></tr>
<tr><td>Plugs, wire, heat-shrink, seals, filament</td><td>about 5</td></tr>
<tr class="tot"><td>Total, estimate</td><td>about 65 – 70</td></tr></table>
<p class="small">An estimate from November 2026. The new box’s metal inserts, screws, clamps and vent patch are not priced
separately yet.</p>
</section>
<section class="sec brk">
<h3>The sealed room</h3>
<p>The T-Beam lies on four printed posts. Its antenna screws onto the gold SMA jack, bends up, and stands inside a tower that
is part of the lid, so the radio needs no hole in the wall. The 5 V booster sits beside the board. The panel’s USB lead comes
up through a soft plug in the floor, with a loop outside for water to drip from, and joins the T-Beam’s lead in front of
the board. Eight wires leave for the sensors through one soft plug in the dividing wall.</p>
{fig(ROOM, 'The sealed room with the lid off. The path of the wires is illustrative.', True)}
<h3>The sensor bay</h3>
<p>Both sensors stand in open air behind the louvres. They slide up from below and a small door holds them, so a worn-out
particle counter can be changed on the pole without touching the sealed room.</p>
{fig(BAY, 'The bay from behind, with the sensors and the door slid down.', True)}
</section>
<section class="sec brk">
<h3>Keeping water out and heat down</h3>
<p>The panel is the first roof. Below it the lid is one solid piece, closed by a soft gasket, and a skirt covers the seam so
that water runs off before it reaches it. Five small holes in the floor let the room breathe through a waterproof patch, so
it does not draw damp air in as it cools at night. Every other opening has a printed soft plug.</p>
{fig(SECTION, 'The box cut through the antenna tower, seen from the side.', True)}
<h3>On the pole</h3>
<p>The back of the box has a dovetail socket. A printed bracket slides into it and two steel hose clamps hold the bracket to
the pole. The same socket can take a short arm on a wall or a balcony rail.</p>
{fig(BRACKET, 'The bracket on a pole. This part is drawn but has no print file yet.', True)}
</section>
<section class="sec brk">
<h3>Wiring</h3>
{fig(wiring(), 'How the parts connect. Pin numbers are the ones the firmware expects.' + ref(10), True)}
<table class="tbl"><tr><th>Part</th><th>Connections</th></tr>
<tr><td>BME280</td><td>VCC → 3.3 V pin · GND → GND · SCL → GPIO 22 · SDA → GPIO 21 (I2C address 0x76). CSB and SDO left free.</td></tr>
<tr><td>MiniBoost</td><td>IN → the second 3.3 V pin · GND → GND · OUT → PMS7003 VCC. Covered in heat-shrink.</td></tr>
<tr><td>PMS7003</td><td>VCC → MiniBoost 5 V · GND → booster GND · TX → GPIO 13 · RX ← GPIO 14. Its data lines are 3.3 V, so no level shifter.</td></tr>
<tr><td>Power rail</td><td>Both 3.3 V pins come from the power chip’s DCDC3 rail, which the firmware must switch on. It stays on through sleep; the particle counter’s fan sleeps on a serial command.</td></tr></table>
<p>No extra board is needed. LilyGO’s schematic shows three ground pins and two 3.3 V pins on the header{ref(16)}, so every
wire has a pin of its own and nothing is spliced.</p>
<p class="small">Why not the “5V” pin? On the V1.2 it carries the board’s system supply, which follows the battery at night
and rises towards the panel’s voltage in the sun. The header has no battery pin. The 3.3 V rail is steady and the
booster turns it into the 5 V the particle counter needs.{ref(16)}</p>
<h3>Designed to fit</h3>
<p>The whole box exists as one 3D model, with every part in place. A script measures the space shared by every pair of parts:
no printed part cuts into another or into the electronics. The only overlaps are the soft seals, drawn slightly oversize so
that they squeeze.{ref(17)} The print files, the check and the scripts that drew these pictures are in the repository under
<code>hardware/</code>.</p>
<p>Nothing has been printed yet, and the sizes of the antenna, USB plug, wires and BME280 board are still assumed. We
measure them first, then hold the printed box under a hose, empty, before any electronics go in.</p>
</section>'''

s5 = f'''<section class="sec brk">
{h2('Power')}
<p>An air box lives on its panel and one 18650 cell. It spends most of its time asleep; most of its energy goes on the
particle counter's fan, which must run for about 30 seconds before each reading so the air in the chamber settles.</p>
{fig(duty_chart(), 'Current drawn from the cell over one five-minute cycle. Estimate from datasheet figures; the bench will measure it.', True)}
{fig(bars, f'Where a day’s energy goes, at one reading every five minutes: about {tot:.1f} Wh in total.', True)}
<table class="tbl"><tr><th></th><th>Estimate</th><th>How</th></tr>
<tr><td>Panel in</td><td>3.6 – 6 Wh a day</td><td>2 W (5 V, 400 mA) × 3 to 5 sun hours × 0.6 for angle, dust and charging loss</td></tr>
<tr><td>Box uses</td><td>about {tot:.1f} Wh a day</td><td>fan about 100 mA at 5 V{ref(6)} through the booster; ESP32 about 50 mA awake</td></tr>
<tr><td>No sun</td><td>about 4 days</td><td>3,000 mAh × 3.7 V = 11 Wh in a full cell</td></tr>
<tr><td>Bad week</td><td>stretch the interval</td><td>set it to 10 minutes from the server: the fan's share halves</td></tr></table>
<h3>Could a smaller panel do?</h3>
<p>Smaller panels exist with better cells, but the good ones are 6 V panels whose open-circuit voltage is above what the
T-Beam accepts, so each would need a small 5 V regulator.</p>
<table class="tbl"><tr><th>Panel</th><th>Size</th><th>Power</th><th>Open-circuit</th><th>Fit for us</th></tr>
<tr><td>Ours: 5 V 2 W USB</td><td>210 × 140 mm</td><td>2 W</td><td>to be measured</td><td>Yes: plugs straight in. Measure once.</td></tr>
<tr><td>Voltaic P124, ETFE</td><td>66 × 113 mm</td><td>1.2 W</td><td>7.1 – 7.3 V</td><td>Needs a 5 V regulator, and a 10-minute interval to balance the day{ref(15)}</td></tr>
<tr><td>Voltaic P126, ETFE</td><td>112 × 136 mm</td><td>2 W</td><td>8.7 V</td><td>Half the area of ours, needs a regulator{ref(15)}</td></tr></table>
<p>So we keep the panels we have: by this estimate 2 W covers a normal day with some to spare, and a sunny spot matters. A smaller box
could use the 1.2 W panel with a 10-minute interval, but the rails on the lid would have to be redrawn.</p>
<div class="note"><b>Before a panel touches a T-Beam.</b> The T-Beam's USB input is rated 3.9 to 6 V{ref(5)}, and its
power chip switches the board off above 7 V.{ref(11)} Our panels are sold as 5 V, but an unloaded panel in full sun can
read higher, so each one is measured once with a multimeter first. The firmware will also cap the charging current so a
weak panel does not collapse under load.</div>
</section>'''

s6 = f'''<section class="sec">
{h2('Firmware')}
<p>The firmware is written in C on ESP-IDF, with RadioLib for LoRaWAN. It follows a ports-and-adapters design: the
logic (sensor sampling, the payload codec, remote settings) lives in a portable core that builds both for the ESP32
and for a normal computer. On a computer it runs against simulated sensors, which is how the unit tests and our
network simulator exercise the real code without hardware.{ref(10)}</p>
<table class="tbl"><tr><th>Step</th><th>What the box does</th></tr>
<tr><td>Wake</td><td>Restores its LoRaWAN session from RTC memory, so it does not need to join again.</td></tr>
<tr><td>Measure</td><td>Wakes the PMS7003, waits 30 s, reads it; reads the BME280; reads the battery voltage.</td></tr>
<tr><td>Send</td><td>Encodes 13 bytes and sends them on port 2.</td></tr>
<tr><td>Listen</td><td>Opens the receive windows after the uplink for any queued setting.</td></tr>
<tr><td>Sleep</td><td>Puts the sensor's fan to sleep and the ESP32 in deep sleep until the next reading.</td></tr></table>
<h3>Remote settings</h3>
<p>Three settings can be changed from the server without visiting the box. A command is queued on port 10, applied
as soon as it arrives, stored in flash so it survives a power cut, and confirmed with a report on port 11.</p>
<table class="tbl"><tr><th>Setting</th><th>Range</th><th>Why</th></tr>
<tr><td>Sample interval</td><td>2 min to 6 h</td><td>save energy in a cloudy week; the lower limit respects the radio duty cycle</td></tr>
<tr><td>PM2.5 offset</td><td>± 50 µg/m³</td><td>correct a box against a reference</td></tr>
<tr><td>Temperature offset</td><td>± 10 °C</td><td>correct for self-heating in the box</td></tr></table>
<p>A value out of range is refused and reported as such; the box keeps its current setting. The same payload layout
and command codes are shared by the firmware and the server through common test vectors, so the two cannot drift apart
without the tests failing.</p>
</section>'''

s7 = f'''<section class="sec">
{h2('Server, storage and open data')}
<p>Everything on the server side is open source and self-hosted, on a single rented server (Netcup) to start with. None of it is specific to air: a new network adds a message format and a page.</p>
<table class="tbl"><tr><th>Part</th><th>Role</th></tr>
<tr><td>ChirpStack v4</td><td>LoRaWAN network server: joins, decryption, de-duplication when several gateways hear a box.{ref(12)}</td></tr>
<tr><td>Mosquitto</td><td>Message broker between the gateway bridge, ChirpStack and our services.</td></tr>
<tr><td>Ingestion service</td><td>Decodes each uplink, validates it, works out the air quality index and stores it.</td></tr>
<tr><td>TimescaleDB</td><td>Every reading, kept for a year; hourly averages kept up to date automatically; older data compressed after 7 days.</td></tr>
<tr><td>Redis</td><td>The latest value per box and the live feed to open pages.</td></tr>
<tr><td>API</td><td>REST and WebSocket for the dashboard and for anyone who wants the data.</td></tr></table>
<h3>Air quality index</h3>
<p>Readings are turned into one number from 0 to 500 with the US EPA method: an index is worked out for PM2.5 and for
PM10, and the higher of the two is the box's AQI.{ref(13)} The dashboard shows the six EPA categories in their standard colours,
with plain-language advice in Arabic and English.</p>
{fig(img('dash_live', 620, 'border:1px solid #d3dee6;border-radius:8px;display:block;margin:0 auto'), 'The Atri Air dashboard, live view. Shown here on sample data.', True)}
</section>'''

s8 = f'''<section class="sec">
{h2('Data quality and limits')}
<p>These are low-cost sensors, not regulatory monitors. They are good at showing differences between places and over
time, and at catching events such as a generator starting next door. A single reading can be off. We say so on the
website and design around it:</p>
<ul class="pl">
<li><b>Humidity.</b> In damp air, particles absorb water and swell, so optical counters read high. Every reading
carries the humidity it was taken at, so it can be corrected later.</li>
<li><b>Heat.</b> The electronics warm the box. The BME280 sits in the open bay, outside the sealed room and under the panel’s shade, and a
temperature offset can be set remotely.</li>
<li><b>Calibration.</b> A PM2.5 offset can be set per box. Where possible, a box will run next to a reference monitor
for a few weeks to find it.</li>
<li><b>Gaps.</b> A missing reading is shown as missing, never filled in. The battery voltage in every message shows a
box failing before it stops.</li>
<li><b>Ageing.</b> Particle counters drift as dust builds up inside. Boxes are compared with their neighbours over time,
and a worn-out counter slides out of the bay to be changed.</li></ul>
{h2('Deployment and roadmap')}
<p>We start small and spend more only once the step before has proven itself.</p>
<div class="stages">
<div><span class="tag done">Done</span><b>Bench test</b><p>One T-Beam joined our network through the DLOS8N gateway and its reading was decoded by our server (7 October 2026).</p></div>
<div><span class="tag now">Next</span><b>Three boxes</b><p>Wired by hand, in printed boxes, in three neighbourhoods. Run for months on sun alone.</p></div>
<div><span class="tag">Later</span><b>25 to 50 boxes</b><p>Our own circuit board, three gateways, and trials of the first water sensors.</p></div>
<div><span class="tag">Later</span><b>100+ boxes</b><p>Air data shared with OpenAQ, work with universities, and electricity on the same grid.</p></div></div>
<p>The order of the networks is fixed; their dates are not. Water comes after air: when supply arrives, how full the tanks
are, and later its quality. Electricity follows: which streets are cut, for how long, and how many hours the generators run.
Each will get a paper of its own once its sensor has been chosen and tested.</p>
{fig(f'<div class="map" style="width:47%;margin:0 auto"><img src="img/map.jpg"><svg viewBox="0 0 1280 1280">' + ''.join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="14" fill="#0a6788" stroke="#fff" stroke-width="4"/><text x="{x + (-20 if n.startswith(("El Mina", "Zahrieh")) else 20):.0f}" y="{y + 7:.0f}" text-anchor="{"end" if n.startswith(("El Mina", "Zahrieh")) else "start"}" class="mp">{n}</text>' for n, x, y in SITES) + f'<circle cx="640" cy="690" r="{3 * KM}" fill="none" stroke="#0c2231" stroke-width="3" stroke-dasharray="14 10"/><rect x="630" y="680" width="20" height="20" fill="#0c2231"/><rect x="60" y="1220" width="{KM}" height="10" fill="#0c2231"/><text x="60" y="1205" class="mp">1 km</text></svg></div>', 'Example sites from our simulator, and a 3 km ring around one possible gateway roof. Real sites are still to be chosen, with the owners’ permission. Map data © OpenStreetMap contributors.' + ref(14), True)}
</section>'''

s9 = f'''<section class="sec">
{h2('Status: verified and still to check')}
<div class="two"><div><h3>Verified on hardware</h3><ul class="ok">
<li>T-Beam V1.2 power chip (AXP2101) found and set up</li>
<li>LoRa radio started on the default pins</li>
<li>OTAA join through the DLOS8N to ChirpStack</li>
<li>Uplink on port 2 decoded by our ingestion service</li></ul>
<h3>Verified in software</h3><ul class="ok">
<li>Payload and settings codec shared by firmware and server, with common test vectors</li>
<li>Full pipeline running on simulated boxes: real LoRaWAN joins and encryption through ChirpStack</li>
<li>Dashboard working in both languages, with a demo on sample data</li>
<li>3D model of the box: no printed part cuts into another</li></ul></div>
<div><h3>Still to check</h3><ul class="todo">
<li>Solder the BME280 pins; confirm it is a BME280 (chip ID 0x60), not a BMP280</li>
<li>Fit the PMS7003 adapters and read the sensor on the real board</li>
<li>Measure each panel's open-circuit voltage in full sun: 6 V or less</li>
<li>Firmware: switch on the 3.3 V header rail (DCDC3) at boot</li>
<li>Measure sleep current and energy per cycle</li>
<li>Remote settings on a real box, including after a power cut</li>
<li>Measure the antenna, USB plug, wires and BME280 board; the box assumes their sizes</li>
<li>Print a test box; hose test for ten minutes; then heat in the sun</li>
<li>Draw the pole bracket as a printable part and load it</li>
<li>Measure what the 2 W panel really gives in full sun</li>
<li>Choose sites and the gateway roof; SIM and backup power for the gateway</li></ul></div></div>
</section>'''

s10 = f'''<section class="sec">
{h2('Open by design')}
<p>Firmware, server, dashboard and hardware designs are public under the AGPL-3.0 licence, so anyone can audit the
numbers, run their own copy or build a box. Every reading is published as it arrives and can be downloaded or read from
the API. The project collects no personal data: the boxes measure the city, not people, and the website needs no account.</p>
<p>The name joins <b>Atri</b>, Tripoli's Phoenician name (written ʾ-t-r; many sources read it Athar), to <b>grid</b>:
points across the city, each one sensing, all of them connected. The project is run by TripoliLabs volunteers. You can host a box on your building, improve the code, propose the next sensor or use the data:
<b><a href="https://atrigrid.com">atrigrid.com</a></b>. The code is at <b><a href="https://github.com/TripoliLabs/atrigrid">github.com/TripoliLabs/atrigrid</a></b>, and TripoliLabs is at <b><a href="https://tripolilabs.com">tripolilabs.com</a></b>.</p>
<h2 class="nonum brk">References</h2>
<ol class="refs">
<li>World Health Organization. <i>WHO global air quality guidelines</i>, 2021. who.int/publications/i/item/9789240034228</li>
<li>US EPA. <i>Particulate Matter (PM) Basics.</i> epa.gov/pm-pollution/particulate-matter-pm-basics</li>
<li>TripoliLabs. Project brief, <code>AGENTS.md</code>, in our repository.</li>
<li>TripoliLabs. Telemetry codec, <code>packages/telemetry-codec</code>.</li>
<li>LILYGO. T-Beam hardware notes and 3D model. github.com/Xinyuan-LilyGO/LilyGo-LoRa-Series</li>
<li>Plantower. PMS7003 digital particle concentration sensor, data manual.</li>
<li>Bosch Sensortec. BME280 datasheet. bosch-sensortec.com</li>
<li>Adafruit. MiniBoost 5 V 1 A, product 4654, and its CAD model. github.com/adafruit/Adafruit_CAD_Parts</li>
<li>Dragino. DLOS8N outdoor LoRaWAN gateway, user manual. wiki.dragino.com</li>
<li>TripoliLabs. Firmware README: build, pins and hardware status, <code>firmware/</code>.</li>
<li>X-Powers. AXP2101 datasheet V1.4.</li>
<li>ChirpStack documentation. chirpstack.io/docs</li>
<li>US EPA. <i>Technical Assistance Document for the Reporting of Daily Air Quality – the AQI</i>.</li>
<li>OpenStreetMap contributors. Map data under the ODbL. openstreetmap.org/copyright</li>
<li>Voltaic Systems. Small solar panels: P124, P126 specifications. voltaicsystems.com/small-solar-panels</li>
<li>LILYGO. T-Beam V1.2 schematic, <code>schematic/LilyGo_TBeam_V1.2.pdf</code>. github.com/Xinyuan-LilyGO/LilyGo-LoRa-Series</li>
<li>TripoliLabs. The air box: print files, assembly and overlap check, <code>hardware/enclosure</code>.</li>
<li>Telecommunications Regulatory Authority, Lebanon. National Frequency Allocation Table (2008), and specification TRATS013 for short-range devices.</li></ol>
<p class="small">All pictures in this paper, the cover included, are renders of our own 3D models, not photographs. Prices are estimates
from November 2026. Power figures are estimates from datasheets until measured.</p>
<div class="endsites"><img src="img/qr-atrigrid.svg" alt="QR code to atrigrid.com">
<p><b><a href="https://atrigrid.com">atrigrid.com</a></b><br>The air dashboard, the film and this paper.</p>
<p><b><a href="https://tripolilabs.com">tripolilabs.com</a></b><br>Who we are and what we build.</p></div>
<div class="endlogo"><img src="../../assets/tripolilabs-logo.svg" alt="TripoliLabs">
<p class="small">The logo is the outline of Tripoli, El Mina and Beddaoui, with Qalamoun and the islands off El Mina; the orange
dot marks the old city. City outline adapted from the CDR cadastre map via UN OCHA COD-AB (CC BY-IGO); islands ©
OpenStreetMap contributors (ODbL).</p></div>
</section>'''

css = open('style.css').read().replace('VERSION', f'Version {VERSION} · {DATE.split(" ", 1)[1]}')
html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Atrigrid white paper</title>
<style>{css}</style></head><body>{cover}{summary}{s1}{s3}{s4}{s5}{s6}{s7}{s8}{s9}{s10}</body></html>'''
open('whitepaper.html', 'w').write(html)
print('ok', FIG[0], 'figures')
