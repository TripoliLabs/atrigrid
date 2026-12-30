# 3D models and renders

- `box.py` builds the current air box ([version 5](../enclosure/README.md)) from its print files and the electronics
  in `node.py`. It renders the white paper's figures and the opening box on the home page.
- `bracket.py` is the pole bracket with its two hose clamps.
- `node.py` builds the electronics, the gateway, and the first box design (kept for its electronics).
- `scenes.py` renders the first design's placement scenes. The site no longer uses them.

```bash
blender -b --python box.py -- cad out still:closed still:exploded still:room still:bay still:section still:pole
blender -b --python box.py -- cad out still:part_box still:part_panel still:part_pms still:part_bme still:part_tbeam still:part_boost
blender -b --python box.py -- cad out scrub      # 60 frames + labels.json; stops and resumes safely
```

`--draft` renders small and rough. Each still comes with a `.json` that says where its labels point. Encode the 60 frames
as WebP, 1600 px at quality 86 into `apps/dashboard/src/assets/node/hi/` and 800 px at quality 80 into `.../lo/`, with
`labels.json` beside them. `docs/whitepaper/src/figures.py` prepares the stills for the white paper.

The three pictures under "Where the sensors go" are stills from the 3D city made for the film, which is not in this
repository. They are 2880 × 1800, saved at 2880, 1800 and 960 px wide in `apps/dashboard/src/assets/places/`.

The rest of this page is about `node.py`.

## What is modelled

| Part | Source |
|------|--------|
| LILYGO T-Beam V1.2 | LilyGO's own STEP (`dimensions/T-Beam-V1X.7z` in [LilyGo-LoRa-Series](https://github.com/Xinyuan-LilyGO/LilyGo-LoRa-Series)) |
| Adafruit MiniBoost 5 V 1 A | Adafruit's STEP (`4654 MiniBoost 5V` in [Adafruit_CAD_Parts](https://github.com/adafruit/Adafruit_CAD_Parts), MIT) |
| PMS7003 | Modelled: 48 × 37 × 12 mm, inlet and outlet on the front face |
| BME280 breakout | Modelled: purple 6-pin board, 15 × 11.5 mm |
| Solar panel | Modelled: 136 × 110 mm (typical 5 V 2 W panel; measure ours) |
| Printed box (first design, replaced by version 5) | 112 × 84 mm footprint, sealed top room, louvred bottom room |
| Wiring | Eight wires from the T-Beam's header pins (per the V1.2 schematic) through a grommet; the MiniBoost in clear heat-shrink in the sensor room |
| DLOS8N gateway | Modelled from Dragino's 2D enclosure drawings (DLOS8 Enclosure-01..03): 260 mm tall, 91 × 82 mm, round front, flat back plate. Dragino publishes no 3D model or internal layout, so only the outside is drawn. Per Dragino's product photos, the fibreglass antenna clamps to the pole on its own and joins the gateway by a short coax into the bottom end cap |

The T-Beam has one LoRa antenna, on the gold right-angle SMA jack on top of the board,
which points off the board's long edge. LilyGO's file draws a whip and swivel at the
board's end instead; we drop them and draw the antenna on the jack. The board is turned so
the jack faces the front wall: the antenna screws on through that wall and turns up, away
from the pole. The panel lead comes in through a gland in the right wall, behind the board,
into the micro-USB socket.

The board sits on four printed posts under its mounting holes: 2.0 mm, for M2 screws,
95.1 × 27.7 mm centre to centre (`TB_HOLES` in `node.py`, taken from LilyGO's STEP).

## Run

Blender 4.4, headless. The STEP files are not committed; download them and convert
to glTF first (needs `cadquery-ocp`):

```bash
pip install cadquery-ocp
python step2glb.py T-Beam-V1X-PCB.stp cad/tbeam.glb
python step2glb.py "4654 MiniBoost 5V.step" cad/boost.glb

blender -b --python node.py -- cad out check          # collision check
blender -b --python node.py -- cad out stills parts   # white paper images
blender -b --python node.py -- cad out scrub          # 60 frames + labels.json for the website
blender -b --python node.py -- cad out gw_check gw_stills gw_scrub   # the gateway
```

### Website renders of the gateway (Cycles)

The home page uses photoreal renders: Cycles on the GPU (OptiX), AgX colour,
soft area lights and a shadow-catcher floor, with the studio HDRI only in the
reflections.

```bash
blender -b --python node.py -- cad out hq_gw       # 60-frame explode sequence + labels.json
```

`hq_gw` (1200 × 1600 px) replaces `gw_scrub` for the website. Encode two WebP sets: full size (quality 86) into
`apps/dashboard/src/assets/gateway/hi/` and half size (quality 80) into `.../lo/`, with `labels.json` beside them.
The site loads `hi` only on sharp screens with a good connection.

`check` prints `COLLISIONS []` when nothing intersects. Intended contacts (a wire
ending in its plug, the lid on the walls, the gland through its hole) are listed
in `ALLOW` and printed object by object, so they can be reviewed too.
