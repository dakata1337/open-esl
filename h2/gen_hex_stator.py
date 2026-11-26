#!/usr/bin/env python3
"""Generate a KiCad footprint with a hex grid of plated stator holes.

The perforated area follows the stator/spacer outline from a DXF, shrunk inward by
OFFSET mm (or, by default, the spacer opening from h2-Stator-Hole-Outline.dxf).
Notches in the outline can be smoothed over first (FILL_NOTCHES) so the
hole area stays round. Optionally (SCREW_CLEARANCE_ENABLED) a round clearance is cut around each
mounting hole. Set SHAPE = "ellipse" to use a
plain ellipse instead.

Needs:  pip install ezdxf shapely
Run:    python3 gen_hex_stator.py
Output: h2-stator/h2-stator.pretty/<name>.kicad_mod (see LIB_DIR).

Footprint origin = the DXF origin. In this project that is KiCad (100, 100) mm,
so place the footprint there. KiCad's Y axis points down, so DXF Y is flipped.
All pads are numbered "1": one 1-pin symbol in the schematic puts every hole on
the stator net when you update the PCB.
"""
import math
import os
import uuid

# ---- parameters (mm) -------------------------------------------------------
DRILL = 1.2          # hole diameter
PITCH = 1.7          # centre-to-centre distance to the 6 neighbours
PAD = 1.5            # copper pad diameter (annular ring = (PAD - DRILL) / 2)
ROWS_HORIZONTAL = True       # rows run along X (True) or along Y (False)
SOLDER_MASK_OPENING = False  # False: mask stays on the rings (insulation toward the diaphragm)

SHAPE = "hole_outline"  # "hole_outline": the spacer opening from HOLE_OUTLINE_DXF
                        # "dxf": OUTLINE_DXF shrunk by OFFSET;  "ellipse": ELLIPSE_W x ELLIPSE_H
HERE = os.path.dirname(os.path.abspath(__file__))
DXF_DIR = os.path.join(HERE, "dxf")  # all input and output DXFs live here
HOLE_OUTLINE_DXF = os.path.join(DXF_DIR, "h2-Stator-Hole-Outline.dxf")  # spacer opening (80 x 115 mm)
HOLE_OUTLINE_INSET = 0.0  # shrink the spacer opening by this much (0 = holes fill it exactly)
OUTLINE_DXF = os.path.join(DXF_DIR, "h2-Spacer-Edge.dxf")  # used when SHAPE == "dxf"
SCREW_DXF = os.path.join(DXF_DIR, "h2-Stator-Screw-Holes.dxf")  # used only if SCREW_CLEARANCE_ENABLED
LIB_DIR = os.path.join(HERE, "h2-stator", "h2-stator.pretty")  # KiCad footprint library
OFFSET = 6.0         # SHAPE "dxf": perforated boundary = outline moved inward by this much
FILL_NOTCHES = True  # SHAPE "dxf": True = smooth over notches in the outline first, so the hole area stays round
NOTCH_FILL_RADIUS = 30.0  # smoothing radius; larger = rounder (30 is practically round)
EDGE_MARGIN = 0.3    # hole edge at least this far inside the boundary
SCREW_CLEARANCE_ENABLED = False  # True: cut a round clearance around each mounting hole
SCREW_CLEARANCE = 3.0  # clearance from each mounting hole edge (when enabled)
MIN_SCREW_R = 0.9    # circles smaller than this in SCREW_DXF are ignored (centre mark)
ELLIPSE_W, ELLIPSE_H = 72.0, 109.0   # used only when SHAPE == "ellipse"
GUIDE_GROW = 1.0     # extra outline drawn on Eco1.User as a guide for the copper zone

# Copper outline export: the hole boundary (blue, Cmts.User) as a closed polyline DXF,
# in the same coordinates as the input DXFs, ready to import and convert to a zone.
EXPORT_COPPER_DXF = True
COPPER_DXF = os.path.join(DXF_DIR, "h2-Stator-Copper-Outline.dxf")
COPPER_GROW = 0.0    # 0 = exactly the blue boundary; GUIDE_GROW = the green guide
# ---------------------------------------------------------------------------


def boundary_polygon():
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    if SHAPE == "ellipse":
        pts = [(ELLIPSE_W / 2 * math.cos(t), ELLIPSE_H / 2 * math.sin(t))
               for t in (2 * math.pi * k / 360 for k in range(360))]
        return Polygon(pts), load_screws()
    import ezdxf
    if SHAPE == "hole_outline":
        # closed curve(s) of the spacer opening; small circles (old hole template) are ignored
        rings = []
        for e in ezdxf.readfile(HOLE_OUTLINE_DXF).modelspace():
            try:
                pts = [(v[0], v[1]) for v in e.flattening(0.005)]
            except (AttributeError, TypeError):
                continue
            if len(pts) > 3:
                p = Polygon(pts).buffer(0)
                if p.area > 100:
                    rings.append(p)
        opening = largest(unary_union(rings))
        screws = load_screws()
        region = opening.buffer(-HOLE_OUTLINE_INSET, join_style=1) if HOLE_OUTLINE_INSET else opening
        return carve(region, screws), screws
    msp = ezdxf.readfile(OUTLINE_DXF).modelspace()
    by_z = {}
    for e in msp:
        try:
            pts = [(v[0], v[1], v[2]) for v in e.flattening(0.005)]
        except (AttributeError, TypeError):
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if max(xs) - min(xs) < 1e-6 and max(ys) - min(ys) < 1e-6:
            continue  # vertical edge of a 3D export
        z = round(pts[0][2], 3)
        by_z.setdefault(z, []).append(LineString([(p[0], p[1]) for p in pts]))
    # a 3D export repeats the outline at each face height: keep one level
    lines = by_z[min(by_z)]
    merged = unary_union(lines).buffer(0.01)
    outline = largest(Polygon(merged.exterior).buffer(-0.01))
    if FILL_NOTCHES:
        # morphological closing: grow then shrink by the same radius fills concave notches
        outline = largest(outline.buffer(NOTCH_FILL_RADIUS, join_style=1)
                          .buffer(-NOTCH_FILL_RADIUS, join_style=1))
    screws = load_screws()
    return carve(outline.buffer(-OFFSET, join_style=1), screws), screws


def load_screws():
    screws = []
    if SCREW_CLEARANCE_ENABLED and SCREW_DXF and os.path.exists(SCREW_DXF):
        import ezdxf
        for c in ezdxf.readfile(SCREW_DXF).modelspace().query("CIRCLE"):
            if c.dxf.radius >= MIN_SCREW_R:
                screws.append((c.dxf.center[0], c.dxf.center[1], c.dxf.radius))
    return screws


def largest(shape):
    """Keep the biggest piece of a geometry (drops slivers left by buffering)."""
    if shape.geom_type == "MultiPolygon":
        return max(shape.geoms, key=lambda g: g.area)
    return shape


def carve(shape, screws):
    """Cut a round clearance around every screw out of the shape."""
    from shapely.geometry import Point
    for sx, sy, sr in screws:
        shape = shape.difference(Point(sx, sy).buffer(sr + SCREW_CLEARANCE, 128))
    if shape.geom_type == "MultiPolygon":  # keep the main piece
        shape = max(shape.geoms, key=lambda g: g.area)
    return shape


def hole_centres(region, screws):
    from shapely.geometry import Point
    from shapely.prepared import prep
    r = DRILL / 2
    inner = prep(region.buffer(-(r + EDGE_MARGIN), join_style=1))
    minx, miny, maxx, maxy = region.bounds
    row = PITCH * math.sqrt(3) / 2
    pts = []
    if ROWS_HORIZONTAL:
        j0, j1 = math.floor(miny / row) - 1, math.ceil(maxy / row) + 1
        i0, i1 = math.floor(minx / PITCH) - 1, math.ceil(maxx / PITCH) + 1
    else:
        j0, j1 = math.floor(minx / row) - 1, math.ceil(maxx / row) + 1
        i0, i1 = math.floor(miny / PITCH) - 1, math.ceil(maxy / PITCH) + 1
    for j in range(j0, j1 + 1):
        v = j * row
        off = PITCH / 2 if j % 2 else 0.0
        for i in range(i0, i1 + 1):
            u = i * PITCH + off
            x, y = (u, v) if ROWS_HORIZONTAL else (v, u)
            if not inner.contains(Point(x, y)):
                continue
            pts.append((x, y))
    return pts


def poly_sexpr(poly, layer):
    ring = ' '.join(f'(xy {x:.4f} {-y:.4f})' for x, y in list(poly.exterior.coords)[:-1])
    return (f'\t(fp_poly (pts {ring}) (stroke (width 0.05) (type solid)) (fill no)'
            f' (layer "{layer}") (uuid "{uuid.uuid4()}"))')


def footprint(pts, region, name, screws):
    layers = '"*.Cu" "*.Mask"' if SOLDER_MASK_OPENING else '"*.Cu"'
    open_area = math.pi / (2 * math.sqrt(3)) * (DRILL / PITCH) ** 2
    _, miny, _, maxy = region.bounds
    out = [
        f'(footprint "{name}"',
        '\t(version 20240108)',
        '\t(generator "gen_hex_stator.py")',
        '\t(layer "F.Cu")',
        f'\t(descr "Hex stator holes: drill {DRILL} mm, pitch {PITCH} mm, {len(pts)} holes, '
        f'{open_area*100:.1f}% open within the grid, boundary = outline inset {OFFSET} mm")',
        '\t(attr through_hole exclude_from_pos_files exclude_from_bom)',
        f'\t(property "Reference" "H1" (at 0 {-maxy-2:.3f} 0) (layer "F.SilkS") (hide yes)'
        f' (uuid "{uuid.uuid4()}") (effects (font (size 1 1) (thickness 0.15))))',
        f'\t(property "Value" "{name}" (at 0 {-miny+2:.3f} 0) (layer "F.Fab")'
        f' (uuid "{uuid.uuid4()}") (effects (font (size 1 1) (thickness 0.15))))',
        poly_sexpr(region.simplify(0.01), "Cmts.User"),
        poly_sexpr(carve(region.buffer(GUIDE_GROW, join_style=1), screws).simplify(0.01), "Eco1.User"),
    ]
    for x, y in pts:
        out.append(
            f'\t(pad "1" thru_hole circle (at {x:.4f} {-y:.4f}) (size {PAD} {PAD}) '
            f'(drill {DRILL}) (layers {layers}) (remove_unused_layers no) (uuid "{uuid.uuid4()}"))'
        )
    out.append(')')
    return '\n'.join(out) + '\n'


def main():
    region, screws = boundary_polygon()
    pts = hole_centres(region, screws)
    tag = "Ellipse" if SHAPE == "ellipse" else "Outline"
    name = f'Stator_Hex_{DRILL:g}mm_P{PITCH:g}mm_{tag}'
    lib = LIB_DIR
    os.makedirs(lib, exist_ok=True)
    path = os.path.join(lib, name + '.kicad_mod')
    with open(path, 'w') as f:
        f.write(footprint(pts, region, name, screws))
    hole_area = len(pts) * math.pi * DRILL ** 2 / 4
    minx, miny, maxx, maxy = region.bounds
    print(f'{len(pts)} holes; boundary {maxx-minx:.1f} x {maxy-miny:.1f} mm, '
          f'{region.area:.0f} mm2; holes cover {hole_area/region.area*100:.1f}% of it; '
          f'{len(screws)} screw clearances -> {path}')
    if EXPORT_COPPER_DXF:
        export_copper_dxf(region, screws)


def export_copper_dxf(region, screws):
    """Write the boundary (+ COPPER_GROW) as one closed LWPOLYLINE, units mm, Y up like the input DXFs."""
    import ezdxf
    shape = carve(region.buffer(COPPER_GROW, join_style=1), screws) if COPPER_GROW else region
    shape = shape.simplify(0.005)
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.layers.add("COPPER")
    pts = [(x, y) for x, y in list(shape.exterior.coords)[:-1]]
    doc.modelspace().add_lwpolyline(pts, close=True, dxfattribs={"layer": "COPPER"})
    doc.saveas(COPPER_DXF)
    minx, miny, maxx, maxy = shape.bounds
    print(f'copper outline: {len(pts)} points, {maxx-minx:.1f} x {maxy-miny:.1f} mm, '
          f'grow {COPPER_GROW} mm -> {COPPER_DXF}')


if __name__ == '__main__':
    main()
