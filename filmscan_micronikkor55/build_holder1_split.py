#!/usr/bin/env python3
"""
Split ../filmscan-nikkor55/shiura/holder1.stl into two interlocking,
M2x6mm-screw-clamped parts so that the film-contacting surface is printed
face-down directly on the smooth build plate:

  1. holder1_frame.stl (print right-side-up, Z_print = 0..12.0 mm):
     - Main outer frame, film guide walls (Y = +/-17.8), hinge, cap ramp
     - 1.5 mm thick rigid bottom web (Z = -6.0..-4.5) connecting top & bottom
     - 4x Ø2.2 mm M2 clearance holes at (±27.5, +14.0) and (±27.5, -16.0)
     - 2x Ø5.0 mm x 1.5 mm locating bosses at (±27.5, -1.0) with top chamfer

  2. holder1_filmplate.stl (print UPSIDE-DOWN, Z_print = 0..4.5 mm):
     - Exact film-contacting plate (Z = -4.5..0.0, Y = -17.65..+17.65)
     - Smooth Z=0.0 perforation rails print directly on the build plate
     - Preserves original 0.4 mm image-area relief and tapered aperture bevel
     - Preserves original 4x Ø1.55 mm M2 tapping pilot holes (3.0 mm deep,
       1.5 mm solid roof above screw tip) with 0.4 mm lead-in chamfers
     - 2x Ø5.3 mm x 1.8 mm locating sockets matching the frame bosses

Assembly with 4x M2x6mm tapping screws (from tube-for-nikkor55mm.stl):
  tube flange (1.5-2.0 mm, Ø2.2) -> holder1_frame web (1.5 mm, Ø2.2)
  -> threads directly into holder1_filmplate (3.0 mm depth, Ø1.55),
  clamping all three parts into a single rigid, glue-free sandwich.
"""

import os
import numpy as np
import trimesh
import manifold3d as m3d

SRC_STL = os.path.join('..', 'filmscan-nikkor55', 'shiura', 'holder1.stl')
OUT_FRAME = 'holder1_frame.stl'
OUT_PLATE = 'holder1_filmplate.stl'

# Split & clearance parameters (in original holder1.stl coordinates: Z in [-6.0, +6.0])
Z_MIN = -6.0
Z_SPLIT = -4.5          # 1.5 mm bottom web on frame; 4.5 mm thick film plate
Y_SLOT_HALF = 17.80     # exact inner film guide wall position
Y_CLEARANCE = 0.15      # per-side XY clearance for drop-in fit
SCREW_HOLES = [
    (-27.5,  14.0),
    ( 27.5,  14.0),
    (-27.5, -16.0),
    ( 27.5, -16.0),
]
SCREW_CLEARANCE_D = 2.20   # matches tube-for-nikkor55mm.stl
SCREW_CHAMFER_TOP_D = 2.35 # small 0.4 mm lead-in chamfer at plate bottom

BOSS_POSITIONS = [
    (-27.5, -1.0),
    ( 27.5, -1.0),
]
BOSS_D = 5.00
BOSS_H = 1.50
BOSS_CHAMFER = 0.40
SOCKET_D = 5.30         # 0.15 mm radial clearance
SOCKET_DEPTH = 1.80     # 0.30 mm Z clearance


def trimesh_to_manifold(tm: trimesh.Trimesh) -> m3d.Manifold:
    mesh = m3d.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    mesh.merge()
    mf = m3d.Manifold(mesh)
    if mf.status() != m3d.Error.NoError:
        raise RuntimeError(f"Manifold error: {mf.status()}")
    return mf


def manifold_to_trimesh(mf: m3d.Manifold) -> trimesh.Trimesh:
    mesh = mf.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    return tm


def make_box(x0, x1, y0, y1, z0, z1) -> m3d.Manifold:
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def make_cyl(cx, cy, z0, z1, r_bot, r_top=None, segs=48) -> m3d.Manifold:
    if r_top is None:
        r_top = r_bot
    return m3d.Manifold.cylinder(z1 - z0, r_bot, r_top, segs).translate([cx, cy, z0])


def main():
    src_tm = trimesh.load(SRC_STL, force='mesh')
    print(f"Loaded {SRC_STL}: {len(src_tm.faces)} faces, watertight={src_tm.is_watertight}, bounds={src_tm.bounds.tolist()}")
    holder1 = trimesh_to_manifold(src_tm)

    # 1. Cut pocket out of holder1_frame: X in [-36, 36], Y in [-17.80, +17.80], Z in [-4.5, +1.0]
    pocket_cut = make_box(-36.0, 36.0, -Y_SLOT_HALF, Y_SLOT_HALF, Z_SPLIT, 1.0)
    frame = holder1 - pocket_cut

    # Enlarge 4 M2 holes in frame bottom web to Ø2.20 mm clearance holes
    for hx, hy in SCREW_HOLES:
        frame = frame - make_cyl(hx, hy, Z_MIN - 0.5, Z_SPLIT + 0.5, SCREW_CLEARANCE_D / 2.0)

    # Add 2 chamfered locating bosses on frame pocket floor (Z_SPLIT .. Z_SPLIT + BOSS_H)
    for bx, by in BOSS_POSITIONS:
        cyl_body = make_cyl(bx, by, Z_SPLIT - 0.2, Z_SPLIT + BOSS_H - BOSS_CHAMFER, BOSS_D / 2.0)
        cyl_tip = make_cyl(
            bx, by,
            Z_SPLIT + BOSS_H - BOSS_CHAMFER, Z_SPLIT + BOSS_H,
            BOSS_D / 2.0, BOSS_D / 2.0 - BOSS_CHAMFER,
        )
        frame = frame + cyl_body + cyl_tip

    # 2. Extract holder1_filmplate: intersect holder1 with Y in [-17.65, +17.65], Z in [-4.5, +0.1]
    plate_keep = make_box(
        -36.0, 36.0,
        -(Y_SLOT_HALF - Y_CLEARANCE), (Y_SLOT_HALF - Y_CLEARANCE),
        Z_SPLIT, 0.1,
    )
    plate = holder1 ^ plate_keep

    # Subtract 2 locating sockets from underside of filmplate (Z_SPLIT .. Z_SPLIT + SOCKET_DEPTH)
    for bx, by in BOSS_POSITIONS:
        plate = plate - make_cyl(bx, by, Z_SPLIT - 0.2, Z_SPLIT + SOCKET_DEPTH, SOCKET_D / 2.0)

    # Add small 0.4 mm lead-in chamfers at the bottom of the 4 M2 tapping holes
    for hx, hy in SCREW_HOLES:
        chamfer = make_cyl(hx, hy, Z_SPLIT - 0.05, Z_SPLIT + 0.40, SCREW_CHAMFER_TOP_D / 2.0, 1.55 / 2.0)
        plate = plate - chamfer

    # 3. Verify zero interference between assembled frame and plate
    overlap = frame ^ plate
    overlap_vol = overlap.volume()
    print(f"Assembled frame volume: {frame.volume():.2f} mm^3")
    print(f"Assembled plate volume: {plate.volume():.2f} mm^3")
    print(f"Assembled frame ^ plate overlap volume: {overlap_vol:.6f} mm^3 (should be 0)")
    assert overlap_vol < 1e-3, f"Unexpected overlap: {overlap_vol}"

    # 4. Orient for printing (both Z_min = 0.0):
    #    - holder1_frame: right-side-up (translate Z by +6.0)
    #    - holder1_filmplate: UPSIDE-DOWN (rotate 180 deg around X so Z=0.0 film face is on bed!)
    frame_print = frame.translate([0.0, 0.0, -Z_MIN])
    plate_print = plate.rotate([180.0, 0.0, 0.0])  # Z in [-4.5, 0.0] -> Z in [0.0, +4.5]!

    tm_frame = manifold_to_trimesh(frame_print)
    tm_plate = manifold_to_trimesh(plate_print)

    print(f"Exporting {OUT_FRAME}: faces={len(tm_frame.faces)}, watertight={tm_frame.is_watertight}, bounds={np.round(tm_frame.bounds, 3).tolist()}")
    print(f"Exporting {OUT_PLATE}: faces={len(tm_plate.faces)}, watertight={tm_plate.is_watertight}, bounds={np.round(tm_plate.bounds, 3).tolist()}")
    assert tm_frame.is_watertight, "holder1_frame is not watertight!"
    assert tm_plate.is_watertight, "holder1_filmplate is not watertight!"

    tm_frame.export(OUT_FRAME)
    tm_plate.export(OUT_PLATE)
    print("Done!")


if __name__ == '__main__':
    main()
