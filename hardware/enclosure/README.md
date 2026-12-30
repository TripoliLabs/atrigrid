# Air box, version 5 (24 December 2026)

The 3D-printed box of an Atri Air node: a sealed room for the T-Beam, the 5 V booster and the
antenna, and an open, louvred bay behind it for the PMS7003 and the BME280. The solar panel lies
on the lid's rails at 30° and shades the whole box. The body is about 124 × 100 × 43 mm; with the
panel, about 210 × 139 × 148 mm.

**Nothing has been printed yet.** Measure the assumed sizes below before printing in ASA.

- `print/`: every printable part, laid flat, as STL and STEP.
- `assembly/`: the same parts where they sit in the finished box (mm, one shared origin). The bought
  parts' models belong to their makers and are not here.
- `check.py`: measures the overlap of every pair of parts. The printed parts must report `0 problem(s)`;
  the soft TPU parts overlap the body on purpose, because they squeeze. With the bought parts' models
  added, it also reports 13 mm³ between the T-Beam and its own display: the display sits on that board.

| Part | Material | Print |
|---|---|---|
| `body`, `lid`, `rain_skirt`, `sensor_door` | ASA | as exported, no supports for the body and lid |
| `cleat_x2` | ASA | two pieces |
| `gasket_tpu` | TPU | lip up |
| `wire_plug_tpu`, `cable_plug_tpu`, `cable_seal_tpu` | TPU | flange or disc down |

ASA: 4 walls, 5 top layers, fan off, closed printer.

**Screws:** 4 × M2 inserts (T-Beam posts), 4 × M3 inserts in the lid (OD 5 × 4 mm, in 4.8 mm holes) with
M3 × 10 from below, 2 × M3 for the door, 2 × M3 for the cleats.

## Putting it together

1. Bring the panel's lead up through the floor plug. Its USB joint lies flat in front of the T-Beam.
2. Screw the antenna on, bend it up, and drop the T-Beam onto its posts.
3. Lower the lid straight down over the antenna; the tower is part of the lid.
4. Slide the sensors up into the bay and close the door.
5. Lay the panel on the rails in a bead of neutral-cure silicone. The front hooks and rear cleats hold it if the glue fails.

## Keeping water out

1. Slide the skirt up until its ledge touches the lid's underside; weld it with acetone or bed it in neutral-cure silicone.
2. Brush thin acetone over the lid's top and tower (outdoors, no flames).
3. Stick a 14 mm waterproof, breathable (ePTFE) patch over the five holes in the floor, from inside.
4. Panel lead: plug from below, second seal from inside with its slit on the other side, a dab of silicone between. Leave a drip loop.
5. A dab of silicone where the sensor wires pass the dividing wall; thin silicone grease on the lid's gasket.
6. Hose test for 10 minutes with dry tissue inside, before any electronics go in.

## Measured, and still assumed

Measured: panel 140 × about 210 × 1.9 mm; USB joint 17 × 11.5 × 60 mm; cable 3.3 mm; antenna tip 110 mm above the
battery's underside.

Assumed: jack face to the middle of the bent antenna 12 mm; antenna 10 mm thick; plug at the T-Beam 11 × 8 mm with 25 mm of
room; sensor wire 1.4 mm; BME280 board 15 × 1.6 mm.

The pole bracket is drawn in [`../render/bracket.py`](../render/bracket.py) for the pictures only. It has no print file yet.
