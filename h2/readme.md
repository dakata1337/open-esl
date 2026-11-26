# H2

Second revision of the open-esl electrostatic headphones. This revision is compatible (for now) with the H1 one. It uses the same stator outline, but with tighter holes for bigger open area. The spacer is the same one as the one for H1.

## Boards

| Stator | Spacer |
| :---: | :---: |
| <img src="images/stator-pcb-3d.png" alt="H2 stator PCB, 3D view" width="360"> | <img src="images/spacer-pcb-3d.png" alt="H2 spacer PCB, 3D view" width="360"> |
| 2,779 Ø1.2 mm holes on a 1.7 mm hex pitch (about 43% open area), filling the 80 × 115 mm spacer opening. Copper fill only over the perforated area, connected to the wire pad at the bottom. | Unchanged from H1. Copper charge ring around an 80 × 115 mm elliptical opening that matches the stator's hole area. |

## Files

| File | What it is |
| --- | --- |
| `dxf/h2-Stator-Edge.dxf` | Stator board outline |
| `dxf/h2-Spacer-Edge.dxf` | Spacer outer outline (same shape as the stator) |
| `dxf/h2-Stator-Hole-Outline.dxf` | Old elliptical perforation outline (80 × 115 mm), kept for reference |
| `dxf/h2-Stator-Screw-Holes.dxf` | Six screw holes (Ø2 mm) plus a centre mark |
| `gen_hex_stator.py` | Generates the stator hole pattern as a KiCad footprint, plus the copper outline |
| `dxf/h2-Stator-Copper-Outline.dxf` | Generated: hole boundary as one closed polyline, for the stator copper zone |
| `h2-stator/` | KiCad project for the stator PCB |
| `h2-spacer/` | KiCad project for the spacer PCB. Same board as H1, renamed from `pcb-spacer`; its 80 × 115 mm elliptical opening matches the H2 hole area |
| `images/` | 3D renders of the boards |

The DXFs are 3D exports from FreeCAD. Each holds the outline twice, at the top and the bottom face of the part, joined by short vertical edges. KiCad's DXF import flattens all of that into the same plane, so you get stacked duplicate outlines. Delete the extras after importing, or use **Tools → Cleanup Graphics → Delete redundant graphics**. The script handles this by itself.

## Stator hole generator (`gen_hex_stator.py`)

Generates a KiCad footprint containing a hexagonal grid of plated holes. By default the holes fill the spacer opening (`dxf/h2-Stator-Hole-Outline.dxf`, an 80 × 115 mm oval), which is exactly the area where the membrane is free to move. Alternatively they can follow the board outline shrunk inward by a fixed margin. Optionally, a round clearance can be cut out around each mounting hole. The same boundary is exported as a DXF for the copper zone.

### Why hex

For a given web width between holes, a hex grid gives the most open area. The defaults give about 45% open area, compared with about 9% on H1 (Ø1 mm holes on a 4 × 2.25 mm staggered grid). Less blocked area means less air mass moving through the stator, and less colouration.

The defaults also keep the hole diameter at no more than 2× the diaphragm-to-stator gap (1.2 mm for a 0.6 mm spacer). Above that, the electrostatic field over each hole gets uneven.

### Requirements

```sh
pip install ezdxf shapely
```

### Usage

```sh
cd h2
python3 gen_hex_stator.py
```

Outputs:

- `h2-stator/h2-stator.pretty/Stator_Hex_<drill>mm_P<pitch>mm_Outline.kicad_mod`: the hole footprint.
- `dxf/h2-Stator-Copper-Outline.dxf`: the hole boundary (the blue Cmts.User line) as a single closed polyline, in mm, in the same coordinates as the other H2 DXFs.

The script prints a summary, for example:

```
2779 holes; boundary 80.0 x 115.0 mm, 7225 mm2; holes cover 43.5% of it; 0 screw clearances -> ...
copper outline: 256 points, 80.0 x 115.0 mm, grow 0.0 mm -> .../dxf/h2-Stator-Copper-Outline.dxf
```

### Parameters

Edit the block at the top of the script.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `DRILL` | 1.2 mm | Hole diameter. Keep it ≤ 2× the spacer thickness |
| `PITCH` | 1.7 mm | Centre-to-centre distance between neighbouring holes. Web = `PITCH − DRILL`; check your fab's minimum hole spacing |
| `PAD` | 1.5 mm | Copper pad diameter. Annular ring = (`PAD` − `DRILL`) / 2 |
| `ROWS_HORIZONTAL` | `True` | Rows run along X (`True`) or Y (`False`) |
| `SOLDER_MASK_OPENING` | `False` | `False` leaves solder mask over the copper rings, which insulates toward the diaphragm |
| `SHAPE` | `"hole_outline"` | `"hole_outline"`: the spacer opening from `HOLE_OUTLINE_DXF`. `"dxf"`: `OUTLINE_DXF` shrunk by `OFFSET`. `"ellipse"`: `ELLIPSE_W` × `ELLIPSE_H` |
| `HOLE_OUTLINE_DXF` | `dxf/h2-Stator-Hole-Outline.dxf` | Spacer opening, used when `SHAPE = "hole_outline"`. The small circle in that file (old hole template) is ignored |
| `HOLE_OUTLINE_INSET` | 0.0 mm | Shrink the spacer opening by this much. `0` = the holes fill the opening |
| `DXF_DIR` | `dxf/` | Folder holding the input DXFs and the generated copper outline |
| `OUTLINE_DXF` | `dxf/h2-Spacer-Edge.dxf` | Board/spacer outline, used when `SHAPE = "dxf"` |
| `SCREW_DXF` | `dxf/h2-Stator-Screw-Holes.dxf` | Mounting hole positions, used only when `SCREW_CLEARANCE_ENABLED` is on |
| `SCREW_CLEARANCE_ENABLED` | `False` | Cut a round clearance around each mounting hole out of the boundary |
| `LIB_DIR` | `h2-stator/h2-stator.pretty` | Where the footprint is written |
| `OFFSET` | 6.0 mm | `SHAPE = "dxf"`: distance from the outline in to the perforated boundary |
| `FILL_NOTCHES` | `True` | `SHAPE = "dxf"`: smooth over the alignment notches before shrinking, so the hole area stays round instead of denting in at each notch. Costs edge clearance at the notches (see below) |
| `NOTCH_FILL_RADIUS` | 30.0 mm | How strongly the notches are smoothed over. 10 mm keeps a small dent at the top and bottom notches; 30 mm is practically round |
| `EDGE_MARGIN` | 0.3 mm | Minimum gap from a hole edge to the boundary |
| `SCREW_CLEARANCE` | 3.0 mm | Clearance from each mounting hole edge, when enabled. Holes, both guide outlines and the copper DXF all respect it |
| `MIN_SCREW_R` | 0.9 mm | Circles smaller than this in `SCREW_DXF` are never treated as mounting holes (the Ø1.45 mm circle at the origin) |
| `ELLIPSE_W`, `ELLIPSE_H` | 72, 109 mm | Ellipse size, used only when `SHAPE = "ellipse"` |
| `GUIDE_GROW` | 1.0 mm | How much bigger the copper zone guide (Eco1.User) is than the hole boundary |
| `EXPORT_COPPER_DXF` | `True` | Also write the copper outline DXF |
| `COPPER_DXF` | `dxf/h2-Stator-Copper-Outline.dxf` | Where the copper outline is written |
| `COPPER_GROW` | 0.0 mm | Grow the exported outline. `0` = exactly the blue boundary; set it to `GUIDE_GROW` to match the green guide |

### What the footprint contains

- One plated pad per hole, **all numbered `1`**.
- The perforated boundary on **Cmts.User**.
- A copper zone guide (the boundary + `GUIDE_GROW`) on **Eco1.User**.

The footprint origin is the DXF origin. Y is flipped to KiCad's convention (Y down).

### Using it in KiCad

1. **Add the library:** Preferences → Manage Footprint Libraries → Project Specific Libraries → add `${KIPRJMOD}/h2-stator.pretty`.
2. **Schematic:** add a 1-pin connector (Conn_01x01) and set its footprint to `h2-stator:Stator_Hex_1.2mm_P1.7mm_Outline`. Wire it to the stator net. Because every pad is numbered `1`, all holes get that net when you update the PCB from the schematic.
3. **Placement:** place the footprint at **X = 100 mm, Y = 100 mm**, where the DXF origin lands when the outline is imported. Check that the Cmts.User boundary sits evenly inside the board edge.
4. **Copper:** make the stator copper zone from the exported outline:
    1. **File → Import → Graphics…**, choose `dxf/h2-Stator-Copper-Outline.dxf`, and set the layer to a user layer (for example User.1). Use the same placement as when you imported the board outline, so the DXF origin lands at (100, 100).
    2. Check that the imported line sits on the blue Cmts.User line of the footprint.
    3. Select the polyline, right-click → **Create from Selection → Create Zone**. Choose the copper layer(s) and the stator net, and set pad connection to **Solid**.
    4. Delete the imported line and press **B** to fill the zones.

    Keep copper only over the perforated area. Copper over the spacer/frame adds capacitance and arcing paths, and makes no sound. With `COPPER_GROW = 0`, every pad still sits fully inside the zone: hole edges are at least `EDGE_MARGIN` (0.3 mm) inside the boundary, and the pad ring adds 0.15 mm.
5. **Check:** run DRC, and check the drill count with your fab: about 2,800 holes per stator, about 11,100 for two headphones.

### Things to keep in mind

- The spacer's inner opening must be at least as large as the hole boundary. Holes covered by the spacer do nothing. With the default `SHAPE = "hole_outline"` this is automatic: the holes are generated from the spacer opening itself, and all 2,779 sit fully inside it.
- With the defaults, the copper zone (exported outline) follows the spacer opening. It ends up about 6 mm from the board edge along the sides, but only about 2.2 mm from the bottom notches and about 1.6 mm from the nearest mounting hole edges, because the mounting holes sit close to the boundary. If you use metal screws, consider `SCREW_CLEARANCE_ENABLED = True` (3 mm clearance) or a larger `OFFSET`. The stators sit at up to about 870 V peak relative to the bias.
- Rerunning the script overwrites the footprint with new pad UUIDs. In KiCad, use **Update Footprints from Library** to pick up the change.
