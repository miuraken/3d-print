#!/usr/bin/env python3
"""
Watertight, 100% manifold STL generator for the Leica M10/M11 Folding Thumbrest.
Screw-Free Bayonet Lock + Glue-in Lock Plug Design:
  - Base (thumbrest_base_mod.stl):
      * Keyhole pivot at (X=38.00, Z=13.40): Φ4.30mm bore + two opposite 26° keyway notches (90° & 270°)
        through upper web (Y=-6.00..-4.90), opening into a Φ6.90mm recessed circular bayonet track (Y=-4.90..-4.00).
      * Extended arc stopper slot (R=5.40mm, W=2.00mm): 193° (assembly end) to 324° (unfolded stop).
      * Preserves 100% exact original hotshoe dimensions from thumbrest.stl.
  - Lever (thumbrest_lever.stl):
      * 100% flat top (Y=-10.85mm, hub 4.70mm, tip 4.20mm) for direct bed printing.
      * Φ4.00mm shaft with two opposite 22° bayonet locking tabs (r=3.25mm, Y=-4.75..-4.15)
        aligned with the keyhole ONLY at the -28° assembly angle (pin at 193°).
      * Φ1.80mm stopper pin at R=5.40mm, 221° (0° folded).
  - Lock Plug (thumbrest_lock_plug.stl):
      * Glue-in arc plug filling the 193°..201.6° assembly zone of the arc slot after twisting the lever
        into the 0°..103° operating zone, permanently preventing rotation back to the -28° release angle.
"""

import struct
import math
from collections import defaultdict, Counter

PIVOT_X = 38.00
PIVOT_Z = 13.40

SHELF_DY = 0.55         # Lower the right shelf bottom (+Y) by +0.55mm to sit flush on camera top plate (Y=-3.45)
SHELF_THICKNESS = 3.00  # Reinforced 3.00mm Base B plate (was 2.00mm -> 3.38x bending stiffness!)
SHELF_Y_BOT = round(-4.00 + SHELF_DY, 4)                  # -3.45 (flush on camera top plate)
SHELF_Y_TOP = round(SHELF_Y_BOT - SHELF_THICKNESS, 4)     # -6.45 (+1.00mm upward vs -5.45)

# Reinforced Bayonet Lock dimensions (parallel-sided lugs, notches at 0°/180° away from arc slot!)
BORE_R = 2.40           # Φ4.80mm pivot bore in upper web (for sturdy Φ4.50mm shaft)
TRACK_R = 3.45          # Φ6.90mm recessed circular bayonet track (Y=-4.95..-3.45)
WEB_Y_BOT = round(SHELF_Y_TOP + 1.50, 4)   # -4.95 (1.50mm thick upper bearing web, 3.38x stiffness!)
SHAFT_FILLET = 0.40     # 45° reinforcing root fillet on lever shaft & matching bore lead-in chamfer in Base B
BORE_CHAMFER_Y = round(SHELF_Y_TOP + SHAFT_FILLET, 4)     # -6.05 (0.40mm 45° chamfer; 1.10mm straight bearing below)
KEY_ANGLES_DEG = (0.0, 180.0)   # Notches at +X / -X (completely away from the rear arc slot!)
KEY_HALF_W = 1.12       # Parallel-sided keyhole notch width = 2.24mm (for 2.00mm wide lugs)

# Assembly angle & 103° operating range
ASSEMBLY_OFFSET_DEG = -26.0     # Rotate -26° from 0° folded to align bayonet lugs with keyhole
ARC_R = 5.95                    # R=5.95mm with W=2.40mm slot -> inner wall r=4.75 (keeps exact 1.30mm wall to track!)
ARC_HALF_W = 1.20               # Slot width = 2.40mm (for Φ2.20mm stopper pin)
ARC_A_ASSY = math.radians(195.0)  # 221° - 26° = 195° (assembly end of slot)
ARC_A0     = math.radians(221.0)  # 0° folded stop (against glued-in lock plug)
ARC_A1     = math.radians(324.0)  # 103° unfolded stop
START_OFFSET_RAD = math.radians(5.0)

# Lever (Y- is UP) — reduced by 0.50mm (hub 4.20mm, tip 3.70mm) so total height rises only +0.50mm
LEVER_Y_BOT = round(SHELF_Y_TOP - 0.15, 4) # -6.60 (0.15mm axial clearance above shelf top -6.45)
LEVER_Y_TOP = round(LEVER_Y_BOT - 4.20, 4) # -10.80 (100% flat top; hub 4.20mm, tip 3.70mm)
SHAFT_R = 2.25          # Φ4.50mm pivot shaft (flares to Φ5.30mm at root via 0.40mm 45° fillet!)
SHAFT_FILLET_Y = round(LEVER_Y_BOT + SHAFT_FILLET, 4)     # -6.20
TAB_R = 3.30            # Φ6.60mm across bayonet lugs (0.15mm radial clearance in Φ6.90 track)
TAB_HALF_W = 1.00       # Parallel-sided lug width = 2.00mm root-to-tip (zero necking)
TAB_Y_TOP = round(WEB_Y_BOT + 0.12, 4)     # -4.83 (0.12mm axial clearance below upper web -4.95)
TAB_Y_BOT = round(SHELF_Y_BOT - 0.08, 4)   # -3.53 (1.30mm thick lug! +62% shear, 2.64x bending vs 0.80mm)
PIN_R = 1.10            # Φ2.20mm stopper pin (+49% area, +83% bending strength vs Φ1.80mm!)
PIN_Y_BOT = round(SHELF_Y_BOT - 0.30, 4)   # -3.75 (2.70mm engagement in Base B, stays 0.30mm shy of camera top plate)

# Glue-in Lock Plug (fills 195°..199.5° so Φ2.2mm pin stops cleanly at 221.0°; center-to-center at R=5.95 is 21.5°)
PLUG_HALF_W = 1.12      # 2.24mm wide (0.08mm glue clearance per side in 2.40mm slot)
PLUG_A0 = ARC_A_ASSY
PLUG_A1 = math.radians(199.5)
NOTCH_Y = WEB_Y_BOT                        # -4.95 (stepped pocket ceiling in base, 1.50mm deep)
NOTCH_R_OUT = 8.00      # Base outer locating pocket radius (0.85mm deep outside r=7.15)
PLUG_KEY_R_OUT = 7.88   # Plug locating key outer radius (0.12mm radial clearance)
PLUG_Y_TOP = round(SHELF_Y_TOP + 0.05, 4)  # -6.40 (0.05mm recessed from shelf top -6.45)
PLUG_Y_STEP = round(NOTCH_Y - 0.05, 4)     # -5.00 (0.05mm glue clearance to base step ceiling -4.95)
PLUG_Y_BOT = round(SHELF_Y_BOT - 0.05, 4)  # -3.50 (0.05mm recessed from shelf bottom -3.45)


# -------------------- STL I/O & Geometry Helpers --------------------

def read_stl(path):
    tris = []
    with open(path, 'rb') as f:
        f.read(80)
        count = struct.unpack('<I', f.read(4))[0]
        for _ in range(count):
            d = struct.unpack('<12fH', f.read(50))
            v1 = (round(d[3], 4), round(d[4], 4), round(d[5], 4))
            v2 = (round(d[6], 4), round(d[7], 4), round(d[8], 4))
            v3 = (round(d[9], 4), round(d[10], 4), round(d[11], 4))
            tris.append((v1, v2, v3))
    return tris


def write_stl(path, tris, header_text=b"Thumbrest CAD"):
    with open(path, 'wb') as f:
        f.write(header_text[:80].ljust(80, b'\x00'))
        f.write(struct.pack('<I', len(tris)))
        for v1, v2, v3 in tris:
            ux, uy, uz = v2[0]-v1[0], v2[1]-v1[1], v2[2]-v1[2]
            vx, vy, vz = v3[0]-v1[0], v3[1]-v1[1], v3[2]-v1[2]
            nx = uy*vz - uz*vy
            ny = uz*vx - ux*vz
            nz = ux*vy - uy*vx
            ln = math.sqrt(nx*nx + ny*ny + nz*nz)
            if ln > 1e-12:
                nx, ny, nz = nx/ln, ny/ln, nz/ln
            else:
                nx, ny, nz = 0.0, -1.0, 0.0
            f.write(struct.pack('<12fH', nx, ny, nz, *v1, *v2, *v3, 0))


# Rigid, orientation-preserving (det=+1) transforms between assembly coords (-Y up)
# and 3D-print Z-up coords (recommended bottom face flat on Z=0, XY centered at origin).
def to_print_pose_v(part, v):
    x, y, z = v
    if part == 'frame':
        # Rear face Z=-0.50 on build plate (Z=0), hotshoe pointing +Z
        return (round(x - 18.25, 4), round(y + 2.50, 4), round(z + 0.50, 4))
    elif part == 'plate':
        # Seamless flat top Y=SHELF_Y_TOP (-6.45) on build plate (Z=0), tenons pointing +Z
        return (round(x - 30.30, 4), round(9.12 - z, 4), round(y - SHELF_Y_TOP, 4))
    elif part == 'lever':
        # Flat top Y=LEVER_Y_TOP (-10.80) on build plate (Z=0), shaft/lugs/pin pointing +Z
        return (round(x - 28.75, 4), round(13.80 - z, 4), round(y - LEVER_Y_TOP, 4))
    elif part == 'plug':
        # Wider keyed bottom Y=PLUG_Y_BOT (-3.50) on build plate (Z=0), narrow upper arc pointing +Z
        return (round(x - 32.15, 4), round(z - 11.15, 4), round(PLUG_Y_BOT - y, 4))
    raise ValueError(f"Unknown part: {part}")


def from_print_pose_v(part, v):
    X, Y, Z = v
    if part == 'frame':
        return (X + 18.25, Y - 2.50, Z - 0.50)
    elif part == 'plate':
        return (X + 30.30, Z + SHELF_Y_TOP, 9.12 - Y)
    elif part == 'lever':
        return (X + 28.75, Z + LEVER_Y_TOP, 13.80 - Y)
    elif part == 'plug':
        return (X + 32.15, PLUG_Y_BOT - Z, Y + 11.15)
    raise ValueError(f"Unknown part: {part}")


def from_print_pose_n(part, n):
    nx, ny, nz = n
    if part == 'frame':
        return (nx, ny, nz)
    elif part == 'plate' or part == 'lever':
        return (nx, nz, -ny)
    elif part == 'plug':
        return (nx, -nz, ny)
    raise ValueError(f"Unknown part: {part}")


def to_print_pose_tris(part, tris):
    return [(to_print_pose_v(part, v1), to_print_pose_v(part, v2), to_print_pose_v(part, v3)) for v1, v2, v3 in tris]


def round2(p):
    return (round(p[0], 4), round(p[1], 4))


def poly_area(poly):
    n = len(poly)
    return 0.5 * sum(poly[i][0]*poly[(i+1)%n][1] - poly[(i+1)%n][0]*poly[i][1] for i in range(n))


def ensure_ccw(poly):
    return list(poly) if poly_area(poly) > 0 else list(reversed(poly))


def ensure_cw(poly):
    return list(poly) if poly_area(poly) < 0 else list(reversed(poly))


def make_circle_poly(cx, cz, r, n=36):
    return [round2((cx + r * math.cos(2*math.pi*i/n), cz + r * math.sin(2*math.pi*i/n))) for i in range(n)]


def make_parallel_keyhole_poly(cx, cz, r_bore, r_outer, angles_deg, half_w, n_arc=14, n_tip=6):
    """
    CCW 2D polygon for a circular bore/shaft with PARALLEL-SIDED (constant width 2*half_w)
    radial lugs/notches — eliminates root necking and maximizes bending & shear strength.
    """
    ang_bore = math.asin(min(0.98, half_w / r_bore))
    ang_out  = math.asin(min(0.98, half_w / r_outer))
    angles = sorted([a % 360.0 for a in angles_deg])
    pts = []
    m = len(angles)
    for k in range(m):
        ac = math.radians(angles[k])
        # Root start on bore circle at ac - ang_bore
        pts.append(round2((cx + r_bore * math.cos(ac - ang_bore), cz + r_bore * math.sin(ac - ang_bore))))
        # Outer tip arc from ac - ang_out to ac + ang_out (parallel straight side from root to tip!)
        for i in range(n_tip + 1):
            a = (ac - ang_out) + (2.0 * ang_out) * i / n_tip
            pts.append(round2((cx + r_outer * math.cos(a), cz + r_outer * math.sin(a))))
        # Root end on bore circle at ac + ang_bore -> bore arc to next lug's ac_next - ang_bore
        ac_next = math.radians(angles[(k + 1) % m] + (360.0 if k == m - 1 else 0.0))
        a_s = ac + ang_bore
        a_e = ac_next - ang_bore
        for i in range(n_arc):
            a = a_s + (a_e - a_s) * i / n_arc
            pts.append(round2((cx + r_bore * math.cos(a), cz + r_bore * math.sin(a))))
    clean = []
    for p in pts:
        if not clean or p != clean[-1]:
            clean.append(p)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    return ensure_ccw(clean)


def fillet_corner_2d(p_prev, p_curr, p_next, radius, n_arc=8):
    """Replace a sharp 2D corner p_curr with a tangent circular fillet arc."""
    v1x, v1z = p_prev[0] - p_curr[0], p_prev[1] - p_curr[1]
    v2x, v2z = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
    l1, l2 = math.hypot(v1x, v1z), math.hypot(v2x, v2z)
    u1x, u1z = v1x / l1, v1z / l1
    u2x, u2z = v2x / l2, v2z / l2
    dot = max(-0.999, min(0.999, u1x * u2x + u1z * u2z))
    half_ang = math.acos(dot) * 0.5
    t_dist = min(radius / math.tan(half_ang), l1 * 0.48, l2 * 0.48)
    r_eff = t_dist * math.tan(half_ang)
    t1 = (p_curr[0] + u1x * t_dist, p_curr[1] + u1z * t_dist)
    t2 = (p_curr[0] + u2x * t_dist, p_curr[1] + u2z * t_dist)
    bx, bz = u1x + u2x, u1z + u2z
    bl = math.hypot(bx, bz) or 1.0
    c_dist = r_eff / math.sin(half_ang)
    fcx, fcz = p_curr[0] + (bx / bl) * c_dist, p_curr[1] + (bz / bl) * c_dist
    a1 = math.atan2(t1[1] - fcz, t1[0] - fcx)
    a2 = math.atan2(t2[1] - fcz, t2[0] - fcx)
    da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
    return [
        round2((fcx + r_eff * math.cos(a1 + da * k / n_arc),
                fcz + r_eff * math.sin(a1 + da * k / n_arc)))
        for k in range(n_arc + 1)
    ]


def build_detent_outer_segment(cx, cz, r_out):
    """
    Build mirror-symmetric twin compliant cantilever leaf springs supported by a
    WIDE SOLID center anchor bridge (~3.8mm wide between rounded slit roots)
    and smooth R0.70/R0.80 filleted opening shoulders (zero sharp corners!).
      - Beam thickness = 0.80mm (2 crisp Arachne perimeters @ 0.40mm)
      - Relief slit width = 0.85mm, Z_min = 3.29mm (+0.29mm clear of Base A Z=3.00 glue seat!)
      - Raised-cosine cam bumps at 233.0° & 312.0° (h=0.30mm -> r=6.85mm, throat=2.10mm for Φ2.20 pin)
      - Zero spring deflection (+0.10mm clearance) at 0° (221°) & 103° (324°) rest stops -> zero PLA creep!
    """
    a_mid = 272.5
    beam_t = 0.90     # 2 crisp continuous Arachne perimeters @ 0.45mm (+42% stiffness vs 0.80mm!)
    slit_w = 0.85     # clean open relief slit (never fuses @ 0.4mm nozzle)
    bump_h = 0.52     # r_peak=6.63mm -> throat=1.88mm for Φ2.20 pin (crisp ~70..100gf thumb-tip snap!)
    a_open = 221.5    # smooth R-filleted opening shoulder just past 221° rest stop
    a_tip  = 230.0
    a_bump = 233.5    # 12.5° past 221° folded -> rest clearance +0.10mm (zero PLA creep!)
    bump_half = 4.2   # snappier raised-cosine cam ramp
    a_root = 262.0    # leaves sturdy 2.79mm wide solid center anchor bridge
    r_root = 9.05     # Z_min=3.15mm -> strictly clear in front of Base A Z=3.00 glue seat!

    def beam_r(u):
        r0 = r_out + beam_t * 0.5
        if u <= 0.12:
            return r0
        s = (u - 0.12) / 0.88
        s = s * s * (3.0 - 2.0 * s)
        return r0 + (r_root - r0) * s

    def mirror_pt(p):
        dx, dz = p[0] - cx, p[1] - cz
        a = math.radians(a_mid)
        ux, uz = math.cos(a), math.sin(a)
        dot = dx * ux + dz * uz
        return round2((cx + 2.0 * dot * ux - dx, cz + 2.0 * dot * uz - dz))

    n_seg = 28
    c_pts = []
    degs = []
    for i in range(n_seg + 1):
        u = i / n_seg
        deg = a_tip + (a_root - a_tip) * u
        r = beam_r(u)
        rad = math.radians(deg)
        c_pts.append((cx + r * math.cos(rad), cz + r * math.sin(rad)))
        degs.append(deg)

    n_out = []
    for i in range(n_seg + 1):
        p_prev = c_pts[max(0, i - 1)]
        p_next = c_pts[min(n_seg, i + 1)]
        tx, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        nx, nz = tz, -tx
        if nx * (c_pts[i][0] - cx) + nz * (c_pts[i][1] - cz) < 0.0:
            nx, nz = -nx, -nz
        n_out.append((nx, nz))

    f_pts, b_pts, s_pts = [], [], []
    for i in range(n_seg + 1):
        nx, nz = n_out[i]
        d = degs[i]
        bh = 0.0
        if abs(d - a_bump) < bump_half:
            bh = bump_h * 0.5 * (1.0 + math.cos(math.pi * (d - a_bump) / bump_half))
        f_pts.append(round2((c_pts[i][0] - (beam_t * 0.5 + bh) * nx, c_pts[i][1] - (beam_t * 0.5 + bh) * nz)))
        b_pts.append(round2((c_pts[i][0] + (beam_t * 0.5) * nx, c_pts[i][1] + (beam_t * 0.5) * nz)))
        s_pts.append(round2((c_pts[i][0] + (beam_t * 0.5 + slit_w) * nx, c_pts[i][1] + (beam_t * 0.5 + slit_w) * nz)))

    # Rounded semicircular relief root connecting s_pts[-1] -> b_pts[-1]
    rcx = 0.5 * (s_pts[-1][0] + b_pts[-1][0])
    rcz = 0.5 * (s_pts[-1][1] + b_pts[-1][1])
    rr  = 0.5 * math.hypot(s_pts[-1][0] - b_pts[-1][0], s_pts[-1][1] - b_pts[-1][1])
    a_sn = math.atan2(s_pts[-1][1] - rcz, s_pts[-1][0] - rcx)
    tx_n, tz_n = c_pts[-1][0] - c_pts[-2][0], c_pts[-1][1] - c_pts[-2][1]
    mid_r = (rcx + rr * math.cos(a_sn + math.pi * 0.5), rcz + rr * math.sin(a_sn + math.pi * 0.5))
    sgn_r = 1.0 if ((mid_r[0] - rcx) * tx_n + (mid_r[1] - rcz) * tz_n) > 0.0 else -1.0
    root_arc = [
        round2((rcx + rr * math.cos(a_sn + sgn_r * math.pi * k / 6),
                rcz + rr * math.sin(a_sn + sgn_r * math.pi * k / 6)))
        for k in range(1, 6)
    ]

    # Rounded semicircular free tip connecting b_pts[0] -> f_pts[0]
    tcx = 0.5 * (b_pts[0][0] + f_pts[0][0])
    tcz = 0.5 * (b_pts[0][1] + f_pts[0][1])
    tr  = 0.5 * math.hypot(b_pts[0][0] - f_pts[0][0], b_pts[0][1] - f_pts[0][1])
    a_b0 = math.atan2(b_pts[0][1] - tcz, b_pts[0][0] - tcx)
    tx_0, tz_0 = c_pts[1][0] - c_pts[0][0], c_pts[1][1] - c_pts[0][1]
    mid_t = (tcx + tr * math.cos(a_b0 + math.pi * 0.5), tcz + tr * math.sin(a_b0 + math.pi * 0.5))
    sgn_t = 1.0 if ((mid_t[0] - tcx) * (-tx_0) + (mid_t[1] - tcz) * (-tz_0)) > 0.0 else -1.0
    tip_arc = [
        round2((tcx + tr * math.cos(a_b0 + sgn_t * math.pi * k / 6),
                tcz + tr * math.sin(a_b0 + sgn_t * math.pi * k / 6)))
        for k in range(1, 6)
    ]

    # Smooth R-filleted opening corners (R=0.70mm inner shoulder + R=0.80mm outer bay corner)
    p_pre  = (cx + r_out * math.cos(math.radians(a_open - 6.0)), cz + r_out * math.sin(math.radians(a_open - 6.0)))
    p_open = (cx + r_out * math.cos(math.radians(a_open)),       cz + r_out * math.sin(math.radians(a_open)))
    p_out  = (cx + (r_out + beam_t + slit_w) * math.cos(math.radians(a_open)),
              cz + (r_out + beam_t + slit_w) * math.sin(math.radians(a_open)))
    fil1 = fillet_corner_2d(p_pre, p_open, p_out, radius=0.70, n_arc=8)
    fil2 = fillet_corner_2d(p_open, p_out, s_pts[0], radius=0.80, n_arc=8)

    # Smooth solid inner arch joining left & right springs across the wide center anchor
    a_f1 = math.degrees(math.atan2(f_pts[-1][1] - cz, f_pts[-1][0] - cx)) % 360.0
    r_f1 = math.hypot(f_pts[-1][0] - cx, f_pts[-1][1] - cz)
    a_f2 = 2.0 * a_mid - a_f1
    inner_bridge_arc = []
    for k in range(1, 12):
        t = k / 12.0
        ang = a_f1 + (a_f2 - a_f1) * t
        r_arch = r_f1 - 0.38 * (math.sin(math.pi * t) ** 2)
        inner_bridge_arc.append(round2((cx + r_arch * math.cos(math.radians(ang)),
                                        cz + r_arch * math.sin(math.radians(ang)))))

    branch1 = fil1 + fil2 + s_pts + root_arc + list(reversed(b_pts)) + tip_arc + f_pts
    branch2 = [mirror_pt(p) for p in reversed(branch1)]
    a_start_deg = math.degrees(math.atan2(fil1[0][1] - cz, fil1[0][0] - cx)) % 360.0
    return branch1 + inner_bridge_arc + branch2, a_start_deg, 2.0 * a_mid - a_start_deg


def make_arc_slot_with_notch(cx, cz, r_mid, half_w, a0, a1, notch_i0, notch_i1, r_notch_out, n_arc=32, n_cap=10, with_detents=False):
    """
    Build two topology-matched CCW polygons for the arc slot:
      - plain_poly:   smooth arc slot (outer radius r_mid + half_w), optionally with twin compliant detents
      - notched_poly: identical everywhere except between outer-arc indices [notch_i0..notch_i1],
                      where it steps radially outward to r_notch_out to form a positive locating pocket.
    Also returns (inner_arc_pts, outer_arc_pts) for stitching the horizontal step ceiling at Y=NOTCH_Y.
    """
    outer_plain = []
    outer_notched = []
    step_inner = []
    step_outer = []

    detent_pts, det_a0_deg, det_a1_deg = (build_detent_outer_segment(cx, cz, r_mid + half_w) if with_detents else (None, 999.0, -999.0))
    detent_emitted = False

    for i in range(n_arc + 1):
        a = a0 + (a1 - a0) * i / n_arc
        a_deg = math.degrees(a)
        if with_detents and det_a0_deg <= a_deg <= det_a1_deg:
            if not detent_emitted:
                outer_plain.extend(detent_pts)
                outer_notched.extend(detent_pts)
                detent_emitted = True
            continue
        p_in = round2((cx + (r_mid + half_w) * math.cos(a), cz + (r_mid + half_w) * math.sin(a)))
        outer_plain.append(p_in)
        if i == notch_i0:
            p_out = round2((cx + r_notch_out * math.cos(a), cz + r_notch_out * math.sin(a)))
            outer_notched.append(p_in)
            outer_notched.append(p_out)
            step_inner.append(p_in)
            step_outer.append(p_out)
        elif notch_i0 < i < notch_i1:
            p_out = round2((cx + r_notch_out * math.cos(a), cz + r_notch_out * math.sin(a)))
            outer_notched.append(p_out)
            step_inner.append(p_in)
            step_outer.append(p_out)
        elif i == notch_i1:
            p_out = round2((cx + r_notch_out * math.cos(a), cz + r_notch_out * math.sin(a)))
            outer_notched.append(p_out)
            outer_notched.append(p_in)
            step_inner.append(p_in)
            step_outer.append(p_out)
        else:
            outer_notched.append(p_in)

    tail = []
    c1x, c1z = cx + r_mid * math.cos(a1), cz + r_mid * math.sin(a1)
    for i in range(1, n_cap):
        ca = a1 + math.pi * i / n_cap
        tail.append(round2((c1x + half_w * math.cos(ca), c1z + half_w * math.sin(ca))))
    for i in range(n_arc + 1):
        a = a1 - (a1 - a0) * i / n_arc
        tail.append(round2((cx + (r_mid - half_w) * math.cos(a), cz + (r_mid - half_w) * math.sin(a))))
    c0x, c0z = cx + r_mid * math.cos(a0), cz + r_mid * math.sin(a0)
    for i in range(1, n_cap):
        ca = a0 + math.pi + math.pi * i / n_cap
        tail.append(round2((c0x + half_w * math.cos(ca), c0z + half_w * math.sin(ca))))

    def dedup(pts):
        res = []
        for p in pts:
            if not res or math.hypot(p[0] - res[-1][0], p[1] - res[-1][1]) > 1e-3:
                res.append(p)
        if len(res) > 1 and math.hypot(res[0][0] - res[-1][0], res[0][1] - res[-1][1]) < 1e-3:
            res.pop()
        return ensure_ccw(res)

    plain_poly = dedup(outer_plain + tail)
    notched_poly = dedup(outer_notched + tail)
    return plain_poly, notched_poly, step_inner, step_outer


# -------------------- Exact 2D Polygon-with-Holes Triangulation --------------------

def cross2(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def pt_in_tri(p, a, b, c):
    d1 = cross2(p, a, b)
    d2 = cross2(p, b, c)
    d3 = cross2(p, c, a)
    has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
    has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
    return not (has_neg and has_pos)


def segs_intersect_strict(a, b, c, d):
    o1 = cross2(a, b, c)
    o2 = cross2(a, b, d)
    o3 = cross2(c, d, a)
    o4 = cross2(c, d, b)
    return (o1 * o2 < -1e-12) and (o3 * o4 < -1e-12)


def pt_seg_dist(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    l2 = dx*dx + dy*dy
    if l2 < 1e-18:
        return math.hypot(p[0]-a[0], p[1]-a[1])
    t = max(0.0, min(1.0, ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / l2))
    return math.hypot(p[0] - (a[0] + t*dx), p[1] - (a[1] + t*dy))


def point_in_poly(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def connect_hole_to_outer(outer_ccw, hole_cw):
    m_idx = max(range(len(hole_cw)), key=lambda i: (hole_cw[i][0], -hole_cw[i][1]))
    M = hole_cw[m_idx]
    n_out = len(outer_ccw)
    cands = sorted(range(n_out), key=lambda i: math.hypot(outer_ccw[i][0]-M[0], outer_ccw[i][1]-M[1]))

    best_idx = None
    for idx in cands:
        P = outer_ccw[idx]
        if P == M:
            continue
        blocked = False
        for i in range(n_out):
            a, b = outer_ccw[i], outer_ccw[(i+1)%n_out]
            if a == P or b == P:
                continue
            if segs_intersect_strict(M, P, a, b) or pt_seg_dist(a, M, P) < 1e-4:
                blocked = True
                break
        if blocked:
            continue
        for i in range(len(hole_cw)):
            a, b = hole_cw[i], hole_cw[(i+1)%len(hole_cw)]
            if a == M or b == M:
                continue
            if segs_intersect_strict(M, P, a, b) or pt_seg_dist(a, M, P) < 1e-4:
                blocked = True
                break
        if blocked:
            continue
        inside_ok = True
        for f in (0.1, 0.3, 0.5, 0.7, 0.9):
            q = (M[0] + (P[0]-M[0])*f, M[1] + (P[1]-M[1])*f)
            if not point_in_poly(q, outer_ccw) or point_in_poly(q, hole_cw):
                inside_ok = False
                break
        if not inside_ok:
            continue
        best_idx = idx
        break

    if best_idx is None:
        raise RuntimeError("Could not find visible bridge vertex for hole")

    hole_rot = hole_cw[m_idx:] + hole_cw[:m_idx]
    return (
        outer_ccw[:best_idx + 1]
        + hole_rot
        + [hole_rot[0], outer_ccw[best_idx]]
        + outer_ccw[best_idx + 1:]
    )


def ear_clip_ccw(poly):
    pts = list(poly)
    idx = list(range(len(pts)))
    tris = []

    def is_ear(i_prev, i_curr, i_next):
        a, b, c = pts[i_prev], pts[i_curr], pts[i_next]
        if cross2(a, b, c) <= 1e-9:
            return False
        for j in idx:
            if j in (i_prev, i_curr, i_next):
                continue
            p = pts[j]
            if p == a or p == b or p == c:
                continue
            if pt_in_tri(p, a, b, c):
                return False
        return True

    guard = len(idx) * len(idx) + 200
    while len(idx) > 3 and guard > 0:
        guard -= 1
        m = len(idx)
        clipped = False
        for k in range(m):
            ip, ic, inx = idx[(k-1)%m], idx[k], idx[(k+1)%m]
            if is_ear(ip, ic, inx):
                tris.append((pts[ip], pts[ic], pts[inx]))
                idx.pop(k)
                clipped = True
                break
        if not clipped:
            for k in range(m):
                ip, ic, inx = idx[(k-1)%m], idx[k], idx[(k+1)%m]
                a, b, c = pts[ip], pts[ic], pts[inx]
                if cross2(a, b, c) > 1e-12:
                    tris.append((a, b, c))
                    idx.pop(k)
                    clipped = True
                    break
            if not clipped:
                break
    if len(idx) == 3:
        a, b, c = pts[idx[0]], pts[idx[1]], pts[idx[2]]
        if abs(cross2(a, b, c)) > 1e-10:
            tris.append((a, b, c))
    return tris


def triangulate_poly_with_holes(outer_ccw, holes_ccw):
    poly = ensure_ccw(outer_ccw)
    holes_sorted = sorted([ensure_cw(h) for h in holes_ccw], key=lambda h: max(p[0] for p in h), reverse=True)
    for h_cw in holes_sorted:
        poly = connect_hole_to_outer(poly, h_cw)
    return ear_clip_ccw(poly)


# -------------------- 3D Extrusion Helpers (Y-axis) --------------------

def emit_xz_tri(tris, p1, p2, p3, y, normal_minus_y=True):
    if p1 == p2 or p2 == p3 or p3 == p1:
        return
    area = cross2(p1, p2, p3)
    if abs(area) < 1e-10:
        return
    if (area < 0 and normal_minus_y) or (area > 0 and not normal_minus_y):
        p2, p3 = p3, p2
    tris.append(((p1[0], y, p1[1]), (p2[0], y, p2[1]), (p3[0], y, p3[1])))


def add_y_wall(tris, poly_ccw, y_top, y_bot, inward=True):
    n = len(poly_ccw)
    for i in range(n):
        p0 = poly_ccw[i]
        p1 = poly_ccw[(i + 1) % n]
        vt0 = (p0[0], y_top, p0[1])
        vt1 = (p1[0], y_top, p1[1])
        vb0 = (p0[0], y_bot, p0[1])
        vb1 = (p1[0], y_bot, p1[1])
        if inward:
            tris.append((vt0, vt1, vb1))
            tris.append((vt0, vb1, vb0))
        else:
            tris.append((vt0, vb1, vt1))
            tris.append((vt0, vb0, vb1))


def add_y_loft_wall(tris, poly_top_ccw, poly_bot_ccw, y_top, y_bot, inward=True):
    """Loft between two topology-matched CCW polygons at y_top and y_bot (e.g. 45° chamfer/fillet)."""
    assert len(poly_top_ccw) == len(poly_bot_ccw), "Loft polygons must have equal vertex counts"
    n = len(poly_top_ccw)
    for i in range(n):
        j = (i + 1) % n
        pt0, pt1 = poly_top_ccw[i], poly_top_ccw[j]
        pb0, pb1 = poly_bot_ccw[i], poly_bot_ccw[j]
        vt0 = (pt0[0], y_top, pt0[1])
        vt1 = (pt1[0], y_top, pt1[1])
        vb0 = (pb0[0], y_bot, pb0[1])
        vb1 = (pb1[0], y_bot, pb1[1])
        if inward:
            tris.append((vt0, vt1, vb1))
            tris.append((vt0, vb1, vb0))
        else:
            tris.append((vt0, vb1, vt1))
            tris.append((vt0, vb0, vb1))


# -------------------- 1. Watertight Base (Bayonet Keyhole + Track + Extended Slot) --------------------

def extract_boundary_loops(tri_list):
    ec = defaultdict(int)
    for v1, v2, v3 in tri_list:
        for a, b in ((v1, v2), (v2, v3), (v3, v1)):
            if ec[(b, a)] > 0:
                ec[(b, a)] -= 1
            else:
                ec[(a, b)] += 1
    nxt = {}
    for (a, b), c in ec.items():
        if c > 0:
            nxt[a] = b
    loops = []
    vis = set()
    for start in nxt:
        if start in vis:
            continue
        loop = []
        cur = start
        while cur is not None and cur not in vis:
            vis.add(cur)
            loop.append(cur)
            cur = nxt.get(cur)
        loops.append(loop)
    return loops


def warp_shelf_lobe(v):
    """
    1. Map the right shelf (X>=14.0, Y in [-6,-4], Z>0.01 or X>46.55) to [SHELF_Y_TOP, SHELF_Y_BOT]
       (-6.45..-3.45, 3.00mm thick, flush on Leica M10/M11 top plate), keeping hotshoe & rear Z=0 bar unchanged.
    2. Smoothly expand pivot lobe by +1.45mm (r=3.9->5.35mm, +0.35mm extra reinforcement) with C1 transitions.
    3. Reinforce the left (-X) bridge/shoulder (X=14.2..38.0, Z>6.5) outward by ~0.70mm.
    """
    x, y, z = v
    if not (-6.05 <= y <= -3.95):
        return v

    # 1. Remap right-side shelf & rounded wing Y from [-6.0, -4.0] to [SHELF_Y_TOP, SHELF_Y_BOT]
    ny = y
    if x >= 13.99 and (z > 0.01 or x > 46.55):
        t_y = (y - (-6.00)) / 2.00
        ny = round(SHELF_Y_TOP + t_y * (SHELF_Y_BOT - SHELF_Y_TOP), 4)

    if z <= 3.05:
        return (x, ny, z)

    dx = x - PIVOT_X
    dz = z - PIVOT_Z
    r = math.hypot(dx, dz)
    if r < 2.0:
        return (x, ny, z)

    nx, nz = x, z

    # 2. Radial pivot-lobe expansion (+1.45mm at lobe -> r=5.35mm, 1.90mm wall around track)
    if r < 14.5 and z > 8.2:
        z_fade = min(1.0, (z - 8.2) / 1.5)
        z_fade = z_fade * z_fade * (3.0 - 2.0 * z_fade)
        r_inner, r_outer = 4.20, 14.50
        r_fade = 1.0 if r <= r_inner else 0.5 * (1.0 + math.cos(math.pi * (r - r_inner) / (r_outer - r_inner)))
        dr = 1.45 * r_fade * z_fade
        nx += (dx / r) * dr
        nz += (dz / r) * dr

    # 3. Left (-X) bridge reinforcement (+0.70mm outward along the concave bridge X=14.2..38.0, Z>6.5)
    if 14.2 < x < 38.0 and z > 6.5:
        if x < 20.0:
            tx = (x - 14.2) / (20.0 - 14.2)
            wx = tx * tx * (3.0 - 2.0 * tx)
        elif x <= 33.5:
            wx = 1.0
        else:
            tx = (38.0 - x) / (38.0 - 33.5)
            wx = tx * tx * (3.0 - 2.0 * tx)
        tz = min(1.0, (z - 6.5) / 1.5)
        wz = tz * tz * (3.0 - 2.0 * tz)
        w = wx * wz
        nx -= 0.55 * w
        nz += 0.85 * w

    return (round(nx, 4), ny, round(nz, 4))


def offset_polygon_selective(poly, d_default, is_fixed_edge):
    """
    Offset a simple CCW 2D polygon inward by d_default on exposed outer edges,
    while keeping mating edges (where is_fixed_edge(p0, p1) is True) at offset 0.0
    so mating seams stay 100% flush with zero step or bevel gap!
    """
    n = len(poly)
    lines = []
    for i in range(n):
        p0, p1 = poly[i], poly[(i + 1) % n]
        ex, ey = p1[0] - p0[0], p1[1] - p0[1]
        el = math.hypot(ex, ey) or 1.0
        nx, ny = -ey / el, ex / el  # Inward normal for CCW polygon
        d = 0.0 if is_fixed_edge(p0, p1) else d_default
        # Shifted line passes through (p0 + d*n) with direction (ex, ey)
        lines.append(((p0[0] + nx * d, p0[1] + ny * d), (ex / el, ey / el), (nx, ny), d))

    out = []
    for i in range(n):
        (a0, d0, n0, off0) = lines[(i - 1) % n]
        (a1, d1, n1, off1) = lines[i]
        denom = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(denom) > 1e-4:
            rx, ry = a1[0] - a0[0], a1[1] - a0[1]
            t = (rx * d1[1] - ry * d1[0]) / denom
            px, py = a0[0] + t * d0[0], a0[1] + t * d0[1]
            # Clamp extreme miter spikes
            orig = poly[i]
            max_shift = max(off0, off1) * 2.2 + 1e-4
            if math.hypot(px - orig[0], py - orig[1]) <= max_shift:
                out.append(round2((px, py)))
                continue
        # Collinear or near-parallel fallback
        orig = poly[i]
        bx, by = n0[0] + n1[0], n0[1] + n1[1]
        bl = math.hypot(bx, by) or 1.0
        d_avg = 0.5 * (off0 + off1)
        out.append(round2((orig[0] + (bx / bl) * d_avg, orig[1] + (by / bl) * d_avg)))
    return out


def add_rear_face_chamfer(tris, mid_in=0.25, full_in=0.65, z_mid=-0.35, z_full=-0.65, is_fixed_edge=None):
    z0_tris = []
    out = []
    for t in tris:
        if all(abs(v[2]) < 0.005 for v in t):
            z0_tris.append(t)
        else:
            out.append(t)
    if not z0_tris:
        return tris
    loops = extract_boundary_loops(z0_tris)
    if len(loops) != 1:
        return tris

    loop_2d = ensure_ccw([(v[0], v[1]) for v in loops[0]])
    if is_fixed_edge is None:
        mid_2d = ensure_ccw(offset_polygon_inward(loop_2d, mid_in))
        in_2d  = ensure_ccw(offset_polygon_inward(loop_2d, full_in))
    else:
        mid_2d = ensure_ccw(offset_polygon_selective(loop_2d, mid_in, is_fixed_edge))
        in_2d  = ensure_ccw(offset_polygon_selective(loop_2d, full_in, is_fixed_edge))
    n = len(loop_2d)
    r0 = [(p[0], p[1],  0.00)  for p in loop_2d]
    r1 = [(p[0], p[1],  z_mid) for p in mid_2d]
    r2 = [(p[0], p[1], z_full) for p in in_2d]

    def stitch_z_rings(ring_front, ring_back):
        for i in range(n):
            j = (i + 1) % n
            f0, f1 = ring_front[i], ring_front[j]
            b0, b1 = ring_back[i], ring_back[j]
            out.append((f0, b1, f1))
            out.append((f0, b0, b1))

    stitch_z_rings(r0, r1)
    stitch_z_rings(r1, r2)
    for p1, p2, p3 in ear_clip_ccw(in_2d):
        if cross2(p1, p2, p3) > 0:
            p2, p3 = p3, p2
        out.append(((p1[0], p1[1], z_full), (p2[0], p2[1], z_full), (p3[0], p3[1], z_full)))
    return out


def build_modified_base(src_path, dst_path):
    raw_tris = [(warp_shelf_lobe(v1), warp_shelf_lobe(v2), warp_shelf_lobe(v3)) for v1, v2, v3 in read_stl(src_path)]

    is_old_hole = [False] * len(raw_tris)
    is_top_cand = [False] * len(raw_tris)
    is_bot_cand = [False] * len(raw_tris)

    for i, (v1, v2, v3) in enumerate(raw_tris):
        in_y = all(SHELF_Y_TOP - 0.05 <= v[1] <= SHELF_Y_BOT + 0.05 for v in (v1, v2, v3))
        if in_y:
            cx = (v1[0] + v2[0] + v3[0]) / 3.0
            cz = (v1[2] + v2[2] + v3[2]) / 3.0
            if math.hypot(cx - PIVOT_X, cz - PIVOT_Z) < 1.25 and not all(abs(v[1] - v1[1]) < 0.005 for v in (v2, v3)):
                is_old_hole[i] = True
                continue
        if all(abs(v[1] - SHELF_Y_TOP) < 0.01 for v in (v1, v2, v3)) and min(v1[2], v2[2], v3[2]) >= 2.95 and min(v1[0], v2[0], v3[0]) >= 13.0:
            is_top_cand[i] = True
        elif all(SHELF_Y_BOT - 0.40 <= v[1] <= SHELF_Y_BOT + 0.05 for v in (v1, v2, v3)) and min(v1[2], v2[2], v3[2]) >= 2.95 and min(v1[0], v2[0], v3[0]) >= 13.0:
            is_bot_cand[i] = True

    def flood_from_hole(cand_mask):
        edge_to_tris = defaultdict(list)
        seeds = set()
        for i, ok in enumerate(cand_mask):
            if not ok:
                continue
            v1, v2, v3 = raw_tris[i]
            for a, b in ((v1, v2), (v2, v3), (v3, v1)):
                edge_to_tris[tuple(sorted((a, b)))].append(i)
            if any(math.hypot(v[0] - PIVOT_X, v[2] - PIVOT_Z) < 6.0 for v in (v1, v2, v3)):
                seeds.add(i)
        vis = set(seeds)
        q = list(seeds)
        while q:
            cur = q.pop()
            v1, v2, v3 = raw_tris[cur]
            for a, b in ((v1, v2), (v2, v3), (v3, v1)):
                for nb in edge_to_tris[tuple(sorted((a, b)))]:
                    if nb not in vis:
                        vis.add(nb)
                        q.append(nb)
        return vis

    top_idx = flood_from_hole(is_top_cand)
    bot_idx = flood_from_hole(is_bot_cand)

    top_shelf = [raw_tris[i] for i in top_idx]
    bot_shelf = [raw_tris[i] for i in bot_idx]
    kept = [raw_tris[i] for i in range(len(raw_tris)) if not is_old_hole[i] and i not in top_idx and i not in bot_idx]

    top_loops = extract_boundary_loops(top_shelf)
    bot_loops = extract_boundary_loops(bot_shelf)
    top_outer_2d = ensure_ccw([(v[0], v[2]) for v in max(top_loops, key=lambda l: abs(poly_area([(v[0], v[2]) for v in l])))])
    bot_outer_2d = ensure_ccw([(v[0], v[2]) for v in max(bot_loops, key=lambda l: abs(poly_area([(v[0], v[2]) for v in l])))])

    # Build parallel-sided keyhole polygon (notches at 0° / 180°, completely away from rear arc slot!)
    keyhole_poly     = make_parallel_keyhole_poly(PIVOT_X, PIVOT_Z, BORE_R, TRACK_R - 0.05, KEY_ANGLES_DEG, KEY_HALF_W, n_arc=14, n_tip=6)
    keyhole_top_poly = make_parallel_keyhole_poly(PIVOT_X, PIVOT_Z, BORE_R + SHAFT_FILLET, TRACK_R - 0.05, KEY_ANGLES_DEG, KEY_HALF_W, n_arc=14, n_tip=6)
    track_poly       = make_circle_poly(PIVOT_X, PIVOT_Z, TRACK_R, 48)
    # Extended arc slot (195°..324°, n_arc=144 -> ~0.896°/step):
    # Locating notch on bottom half (Y=-4.95..-3.45) at indices 1..6 (195.90°..200.38°, r_out=8.00mm)
    slot_poly, slot_notched_poly, notch_in, notch_out = make_arc_slot_with_notch(
        PIVOT_X, PIVOT_Z, ARC_R, ARC_HALF_W, ARC_A_ASSY, ARC_A1,
        notch_i0=1, notch_i1=6, r_notch_out=NOTCH_R_OUT, n_arc=144, n_cap=10, with_detents=True
    )

    # Top face (Y=SHELF_Y_TOP): chamfered keyhole entry + detent arc slot
    for p1, p2, p3 in triangulate_poly_with_holes(top_outer_2d, [keyhole_top_poly, slot_poly]):
        emit_xz_tri(kept, p1, p2, p3, SHELF_Y_TOP, normal_minus_y=True)

    # Bottom face (Y=SHELF_Y_BOT): circular bayonet track (r=3.45) + notched detent arc slot
    for p1, p2, p3 in triangulate_poly_with_holes(bot_outer_2d, [track_poly, slot_notched_poly]):
        emit_xz_tri(kept, p1, p2, p3, SHELF_Y_BOT, normal_minus_y=False)

    # 45° keyhole entry chamfer (SHELF_Y_TOP -> BORE_CHAMFER_Y) + straight bearing wall (BORE_CHAMFER_Y -> WEB_Y_BOT)
    add_y_loft_wall(kept, keyhole_top_poly, keyhole_poly, SHELF_Y_TOP, BORE_CHAMFER_Y, inward=True)
    add_y_wall(kept, keyhole_poly, BORE_CHAMFER_Y, WEB_Y_BOT, inward=True)

    # Underside of upper bearing web at Y=WEB_Y_BOT: outer=track_poly, hole=keyhole_poly!
    for p1, p2, p3 in triangulate_poly_with_holes(track_poly, [keyhole_poly]):
        emit_xz_tri(kept, p1, p2, p3, WEB_Y_BOT, normal_minus_y=False)

    # Recessed circular bayonet track wall (WEB_Y_BOT to SHELF_Y_BOT)
    add_y_wall(kept, track_poly, WEB_Y_BOT, SHELF_Y_BOT, inward=True)

    # Stepped arc slot walls
    add_y_wall(kept, slot_poly, SHELF_Y_TOP, NOTCH_Y, inward=True)
    add_y_wall(kept, slot_notched_poly, NOTCH_Y, SHELF_Y_BOT, inward=True)
    for k in range(len(notch_in) - 1):
        emit_xz_tri(kept, notch_in[k], notch_out[k], notch_out[k + 1], NOTCH_Y, normal_minus_y=False)
        emit_xz_tri(kept, notch_in[k], notch_out[k + 1], notch_in[k + 1], NOTCH_Y, normal_minus_y=False)

    # Smooth 2-step rear face chamfer
    kept = add_rear_face_chamfer(kept)

    write_stl(dst_path, kept, b"Thumbrest Base Modified (Bayonet Keyhole + Keyed Lock Pocket)")
    return kept


# -------------------- 1B. 2-Part Split Base (Seamless Single-Sheet Top + Hidden Underside Keys) --------------------

def make_stadium_poly(cx, cz, half_len_x, half_w_z, n_cap=10):
    """CCW 2D stadium (rounded-rectangle) polygon in XZ centered at (cx, cz)."""
    r = half_w_z
    dx = max(0.0, half_len_x - r)
    pts = []
    # Right semicircle (-90° to +90°)
    for i in range(n_cap + 1):
        a = -math.pi * 0.5 + math.pi * i / n_cap
        pts.append(round2((cx + dx + r * math.cos(a), cz + r * math.sin(a))))
    # Left semicircle (+90° to +270°)
    for i in range(n_cap + 1):
        a = math.pi * 0.5 + math.pi * i / n_cap
        pts.append(round2((cx - dx + r * math.cos(a), cz + r * math.sin(a))))
    clean = []
    for p in pts:
        if not clean or p != clean[-1]:
            clean.append(p)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    return ensure_ccw(clean)


def make_rounded_front_rect(x0, x1, z0, z1, r_front, n_arc=8):
    """CCW 2D polygon in XZ for rectangle [x0,x1] x [z0,z1] with R=r_front rounded corners at z=z1."""
    pts = [(round(x0, 4), round(z0, 4)), (round(x1, 4), round(z0, 4))]
    # Front-right corner centered at (x1 - r_front, z1 - r_front), angle 0° -> 90°
    for i in range(n_arc + 1):
        a = 0.0 + (math.pi * 0.5) * i / n_arc
        pts.append(round2((x1 - r_front + r_front * math.cos(a), z1 - r_front + r_front * math.sin(a))))
    # Front-left corner centered at (x0 + r_front, z1 - r_front), angle 90° -> 180°
    for i in range(n_arc + 1):
        a = (math.pi * 0.5) + (math.pi * 0.5) * i / n_arc
        pts.append(round2((x0 + r_front + r_front * math.cos(a), z1 - r_front + r_front * math.sin(a))))
    clean = []
    for p in pts:
        if not clean or p != clean[-1]:
            clean.append(p)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    return ensure_ccw(clean)


def build_split_base(src_path, frame_dst, plate_dst):
    """
    Split the base into 2 watertight, 100% manifold printable parts:
      - Part A (thumbrest_base_frame.stl):
          * Hotshoe front corners rounded at R=2.0mm (lower rail) & R=1.5mm (upper center rail).
          * Left shoulder (X=-10.0..-9.0) raised flush to Y=-8.00 top surface.
          * R=2.50mm reinforcing concave fillet at the right-bar inner corner (X=38.0, Y=-2.20).
          * Flush Z=-0.50 rear wall along the Part B seam + selective 0.45mm outer rear chamfer.
          * Flat Y=-3.45 seat (X=9.50..46.50, Z=-0.50..3.00) with 2 hidden underside pockets.
      - Part B (thumbrest_base_plate.stl):
          * Seamless flush-rear flat 2.00mm top plate (X=9.60..52.0, Z=-0.50..18.4) + 2 underside tenons.
    """
    raw_orig = read_stl(src_path)

    Z_REAR = -0.50
    Z_REAR_MID = -0.28

    # Hidden underside key pocket & tenon specs (centered at Z=1.30, X=20.0 & X=32.0)
    # Pockets are extended +1.10mm on the +X side so Part B can drop down vertically and slide 1.0mm left (-X)
    # into the 1.0mm deep mortise at X=8.50..9.50! Deepened to 2.40mm tenons / 2.50mm pockets for +60% bond strength.
    KEY_CENTERS_TENON  = [(20.0, 1.30), (32.0, 1.30)]
    KEY_CENTERS_POCKET = [(20.55, 1.30), (32.55, 1.30)]
    POCKET_Y_BOT = round(SHELF_Y_BOT + 2.50, 4)   # -0.95 (2.50mm deep; >4.5mm solid wall below!)
    TENON_Y_BOT  = round(SHELF_Y_BOT + 2.40, 4)   # -1.05 (2.40mm deep tenon)
    pockets_2d = [make_stadium_poly(kx, kz, 3.55, 0.80, n_cap=10) for kx, kz in KEY_CENTERS_POCKET]
    tenons_2d  = [make_stadium_poly(kx, kz, 2.90, 0.70, n_cap=10) for kx, kz in KEY_CENTERS_TENON]

    # Left interlocking groove (ミゾ) at X=8.50..9.50 (1.00mm deep, Y=-6.55..-3.45, Z=0.30..3.00)
    # Below Y=-6.00 it is open to +Z; above Y=-6.00 (-6.55..-6.00) it stops cleanly against the back of the hotshoe rail at Z=3.00,
    # leaving 1.45mm solid ceiling up to Y=-8.00 and keeping the hotshoe lower rail (Z=3.0..20.0) 100% untouched!
    MORTISE_X_BACK = 8.50
    MORTISE_Y_TOP  = round(SHELF_Y_TOP - 0.10, 4) # -6.55 (0.10mm clearance above 3.00mm Part B top -6.45)
    MORTISE_Z0, MORTISE_Z1 = 0.30, 3.00

    # ---------- PART A: Parametric Watertight Frame ----------
    # 1. Extract exact bottom-left & bottom-right rounded corners from original Z=0 loop
    z0_tris = [t for t in raw_orig if all(abs(v[2]) < 0.005 for v in t)]
    orig_z0_ccw = ensure_ccw([(v[0], v[1]) for v in extract_boundary_loops(z0_tris)[0]])
    # Extract the bottom profile from (-10.0, 1.1945) along Y=+4.00 up to (38.0, 0.4496)
    bot_arc_pts = [p for p in orig_z0_ccw if p[1] > 0.30]
    # Sort along the bottom path: left side (x < 0, y increasing) -> bottom -> right side (x > 30, y decreasing)
    left_arc  = sorted([p for p in bot_arc_pts if p[0] < 0.0],  key=lambda p: (p[0], p[1]))
    right_arc = sorted([p for p in bot_arc_pts if p[0] > 30.0], key=lambda p: (p[0], -p[1]))

    # R = 2.50mm reinforcing concave fillet at (X=38.00, Y=-2.20): center = (40.50, +0.30), 180° -> 270°
    r_fillet = 2.50
    fillet_pts = []
    for i in range(13):
        a = math.pi + (math.pi * 0.5) * i / 12
        fillet_pts.append(round2((38.0 + r_fillet + r_fillet * math.cos(a), -2.20 + r_fillet + r_fillet * math.sin(a))))

    # R = 1.00mm quarter-round on Part A top-left corner (-10.0, -8.0): center = (-9.0, -7.0), 180° -> 270°
    # Smoothly rounds the entire 1.00mm left shoulder from (-10.0, -7.0) up to (-9.0, -8.0) flush with hotshoe left edge!
    r_sh = 1.00
    shoulder_pts = []
    for i in range(7):
        a = math.pi + (math.pi * 0.5) * i / 6
        shoulder_pts.append(round2((-10.0 + r_sh + r_sh * math.cos(a), -8.0 + r_sh + r_sh * math.sin(a))))
    # shoulder_pts goes (-10.0, -7.0) -> ... -> (-9.0, -8.0); reversed gives (-9.0, -8.0) -> ... -> (-10.0, -7.0)
    shoulder_ccw = list(reversed(shoulder_pts))

    # Full rear-bar XY profile (CCW in XY -> normal +Z)
    bar_xy = ensure_ccw(
        shoulder_ccw
        + left_arc
        + right_arc
        + fillet_pts
        + [(46.5, -2.20), (46.5, -3.45), (9.5, -3.45), (9.5, -8.0)]
    )

    # Front Z=3.00 XY profile (hotshoe lower rail occupies X=-9.0..9.5, Y=-8.0..-6.0; open groove below Y=-6.0):
    front_xy = ensure_ccw(
        shoulder_ccw
        + left_arc
        + right_arc
        + fillet_pts
        + [(46.5, -2.20), (46.5, -3.45), (MORTISE_X_BACK, -3.45), (MORTISE_X_BACK, -6.0), (-9.0, -6.0)]
    )

    frame_tris = []

    # A) Rear face at Z = 0.00 (normal -Z; will be selectively chamfered to Z = -0.50 below!)
    for p1, p2, p3 in ear_clip_ccw(bar_xy):
        if cross2(p1, p2, p3) > 0:
            p2, p3 = p3, p2
        frame_tris.append(((p1[0], p1[1], 0.0), (p2[0], p2[1], 0.0), (p3[0], p3[1], 0.0)))

    # B) Front face at Z = 3.00 (normal +Z)
    for p1, p2, p3 in ear_clip_ccw(front_xy):
        frame_tris.append(((p1[0], p1[1], 3.0), (p2[0], p2[1], 3.0), (p3[0], p3[1], 3.0)))

    # C) Side walls of Rear Bar (Z = 0.00 -> Z = 3.00) for all perimeter edges EXCEPT:
    #    - top edge (-10.0,-8.0) <-> (9.5,-8.0) (merged with hotshoe top face at Y=-8.0!)
    #    - Part B seat edge (9.5,-3.45) <-> (46.5,-3.45) (triangulated with 2 hidden pockets!)
    #    - right step wall (9.5,-8.0) <-> (9.5,-3.45): full Y=-8.0..-3.45 with 3.10mm tall mortise cutout!
    n_b = len(bar_xy)
    for i in range(n_b):
        p0, p1 = bar_xy[i], bar_xy[(i + 1) % n_b]
        # Skip top edge Y=-8.0
        if abs(p0[1] - (-8.0)) < 0.01 and abs(p1[1] - (-8.0)) < 0.01:
            continue
        # Skip Part B seat edge Y=-3.45
        if abs(p0[1] - SHELF_Y_BOT) < 0.01 and abs(p1[1] - SHELF_Y_BOT) < 0.01:
            continue
        # Handle full X=9.50 step wall (Y=-8.0..-3.45) with 1.0mm deep mortise pocket (Y=-6.55..-3.45, Z=0.30..3.00)
        if abs(p0[0] - 9.5) < 0.01 and abs(p1[0] - 9.5) < 0.01:
            # L-shaped frame around the groove on X=9.50 (normal +X)
            step_yz = [
                (-8.0, 0.0), (SHELF_Y_BOT, 0.0), (SHELF_Y_BOT, MORTISE_Z0),
                (MORTISE_Y_TOP, MORTISE_Z0), (MORTISE_Y_TOP, 3.0), (-8.0, 3.0)
            ]
            for q1, q2, q3 in ear_clip_ccw(ensure_ccw(step_yz)):
                frame_tris.append(((9.5, q1[0], q1[1]), (9.5, q2[0], q2[1]), (9.5, q3[0], q3[1])))
            # Groove back wall at X = 8.50 (normal +X), splitting Z=3.0 edge at Y=-6.0 to match front_xy & front upper wall
            back_yz = [
                (MORTISE_Y_TOP, MORTISE_Z0), (SHELF_Y_BOT, MORTISE_Z0),
                (SHELF_Y_BOT, 3.0), (-6.0, 3.0), (MORTISE_Y_TOP, 3.0)
            ]
            for q1, q2, q3 in ear_clip_ccw(ensure_ccw(back_yz)):
                frame_tris.append(((MORTISE_X_BACK, q1[0], q1[1]), (MORTISE_X_BACK, q2[0], q2[1]), (MORTISE_X_BACK, q3[0], q3[1])))
            # Groove ceiling at Y = MORTISE_Y_TOP (-6.55, normal +Y DOWN)
            emit_xz_tri(frame_tris, (MORTISE_X_BACK, MORTISE_Z0), (9.5, MORTISE_Z0), (9.5, 3.0), MORTISE_Y_TOP, normal_minus_y=False)
            emit_xz_tri(frame_tris, (MORTISE_X_BACK, MORTISE_Z0), (9.5, 3.0), (MORTISE_X_BACK, 3.0), MORTISE_Y_TOP, normal_minus_y=False)
            # Groove rear inner wall at Z = MORTISE_Z0 (normal +Z)
            frame_tris.append(((MORTISE_X_BACK, MORTISE_Y_TOP, MORTISE_Z0), (9.5, SHELF_Y_BOT, MORTISE_Z0), (MORTISE_X_BACK, SHELF_Y_BOT, MORTISE_Z0)))
            frame_tris.append(((MORTISE_X_BACK, MORTISE_Y_TOP, MORTISE_Z0), (9.5, MORTISE_Y_TOP, MORTISE_Z0), (9.5, SHELF_Y_BOT, MORTISE_Z0)))
            # Groove front upper stop wall at Z = 3.00 (Y = MORTISE_Y_TOP..-6.00, normal -Z facing into mortise)
            frame_tris.append(((MORTISE_X_BACK, MORTISE_Y_TOP, 3.0), (9.5, -6.0, 3.0), (9.5, MORTISE_Y_TOP, 3.0)))
            frame_tris.append(((MORTISE_X_BACK, MORTISE_Y_TOP, 3.0), (MORTISE_X_BACK, -6.0, 3.0), (9.5, -6.0, 3.0)))
            continue
        # Standard outer perimeter wall from Z=0.0 to Z=3.0 (outward normal for CCW bar_xy!)
        v00 = (p0[0], p0[1], 0.0)
        v10 = (p1[0], p1[1], 0.0)
        v11 = (p1[0], p1[1], 3.0)
        v01 = (p0[0], p0[1], 3.0)
        frame_tris.append((v00, v10, v11))
        frame_tris.append((v00, v11, v01))

    # D) Part B Flat Seat at Y = SHELF_Y_BOT (-3.45, X=9.5..46.5, Z=0.0..3.0, plus groove floor X=8.5..9.5, Z=0.3..3.0)
    seat_outer = ensure_ccw([
        (9.5, 0.0), (46.5, 0.0), (46.5, 3.0),
        (MORTISE_X_BACK, 3.0), (MORTISE_X_BACK, MORTISE_Z0), (9.5, MORTISE_Z0)
    ])
    for p1, p2, p3 in triangulate_poly_with_holes(seat_outer, pockets_2d):
        emit_xz_tri(frame_tris, p1, p2, p3, SHELF_Y_BOT, normal_minus_y=True)
    for p_poly in pockets_2d:
        add_y_wall(frame_tris, p_poly, SHELF_Y_BOT, POCKET_Y_BOT, inward=True)
        for p1, p2, p3 in ear_clip_ccw(p_poly):
            emit_xz_tri(frame_tris, p1, p2, p3, POCKET_Y_BOT, normal_minus_y=True)

    # E) Hotshoe Lower Rail (Y=-8.0..-6.0, X=-9.0..9.5, Z=3.0..20.0 with R=2.0mm front corners!)
    #    Combined top face at Y=-8.0 covers rear bar (-9.0..9.5, Z=0..3) + hotshoe lower rail (-9.0..9.5, Z=3..20)!
    hs_low_2d = make_rounded_front_rect(-9.0, 9.5, 3.0, 20.0, r_front=2.0, n_arc=8)
    idx_fr = hs_low_2d.index((9.5, 3.0))
    hs_rot = hs_low_2d[idx_fr:] + hs_low_2d[:idx_fr]
    top_y8_outer = ensure_ccw([(-9.0, 0.0), (9.5, 0.0)] + hs_rot)

    # Hotshoe Upper Center Rail (Y=-9.0..-8.0, X=-6.0..6.45, R=1.5mm front corners, 30° rear ramp!)
    # Bottom footprint starts at Z=0.25 (Y=-8.0) and ramps up 1.00mm over 1.73mm (30.0°) to Z=1.98 (Y=-9.0)!
    hs_up_bot = make_rounded_front_rect(-6.0, 6.45, 0.25, 19.85, r_front=1.5, n_arc=8)
    hs_up_top = make_rounded_front_rect(-6.0, 6.45, 1.98, 19.85, r_front=1.5, n_arc=8)

    # Top face at Y = -8.00 (normal -Y UP) with cutout for upper center rail footprint
    for p1, p2, p3 in triangulate_poly_with_holes(top_y8_outer, [hs_up_bot]):
        emit_xz_tri(frame_tris, p1, p2, p3, -8.0, normal_minus_y=True)

    # Upper center rail walls (30° rear ramp + planar tapered sides + vertical R=1.5 front) & flat top at Y=-9.0
    n_up = len(hs_up_bot)
    for i in range(n_up):
        j = (i + 1) % n_up
        vt0 = (hs_up_top[i][0], -9.0, hs_up_top[i][1])
        vt1 = (hs_up_top[j][0], -9.0, hs_up_top[j][1])
        vb0 = (hs_up_bot[i][0], -8.0, hs_up_bot[i][1])
        vb1 = (hs_up_bot[j][0], -8.0, hs_up_bot[j][1])
        frame_tris.append((vt0, vb0, vb1))
        frame_tris.append((vt0, vb1, vt1))
    for p1, p2, p3 in ear_clip_ccw(hs_up_top):
        emit_xz_tri(frame_tris, p1, p2, p3, -9.0, normal_minus_y=True)

    # Hotshoe Lower Rail underside at Y = -6.00 (normal +Y DOWN); split rear Z=3.0 edge at X=MORTISE_X_BACK!
    hs_low_bot_2d = ensure_ccw([(-9.0, 3.0), (MORTISE_X_BACK, 3.0)] + hs_rot[:-1])
    for p1, p2, p3 in ear_clip_ccw(hs_low_bot_2d):
        emit_xz_tri(frame_tris, p1, p2, p3, -6.0, normal_minus_y=False)

    # Hotshoe Lower Rail outer vertical wall (Y=-8.0..-6.0, Z=3.0 -> front arc -> (-9.0, 3.0)):
    # Split the start vertical edge at (9.5, MORTISE_Y_TOP, 3.0) so it matches step_yz & mortise front upper wall!
    wall_low_path = hs_rot
    for k in range(len(wall_low_path) - 1):
        p0, p1 = wall_low_path[k], wall_low_path[k + 1]
        vt0, vt1 = (p0[0], -8.0, p0[1]), (p1[0], -8.0, p1[1])
        vb0, vb1 = (p0[0], -6.0, p0[1]), (p1[0], -6.0, p1[1])
        if k == 0:
            vm0 = (p0[0], MORTISE_Y_TOP, p0[1])
            frame_tris.append((vt0, vm0, vt1))
            frame_tris.append((vm0, vb1, vt1))
            frame_tris.append((vm0, vb0, vb1))
        else:
            frame_tris.append((vt0, vb1, vt1))
            frame_tris.append((vt0, vb0, vb1))

    # F) Selective 2-step rear face chamfer (Z=0.00 -> Z=-0.50):
    #    Keep Part B mating edges (Y=-3.45 top seat, X=9.50 step, X=46.50 right end) flush at 0.0mm inset!
    def is_mating_edge(p0, p1):
        if abs(p0[1] - SHELF_Y_BOT) < 0.01 and abs(p1[1] - SHELF_Y_BOT) < 0.01:
            return True
        if abs(p0[0] - 9.5) < 0.01 and abs(p1[0] - 9.5) < 0.01:
            return True
        if abs(p0[0] - 46.5) < 0.01 and abs(p1[0] - 46.5) < 0.01:
            return True
        return False

    frame_tris = add_rear_face_chamfer(
        frame_tris, mid_in=0.22, full_in=0.45, z_mid=Z_REAR_MID, z_full=Z_REAR,
        is_fixed_edge=is_mating_edge
    )
    write_stl(frame_dst, to_print_pose_tris('frame', frame_tris), b"Thumbrest Base Part A - Frame (Print-Ready Z=0 Rear Down)")

    # ---------- PART B: Seamless Flush-Rear 3.00mm Top Plate + 2.40mm Deep Underside Tenons ----------
    raw_warped = [(warp_shelf_lobe(v1), warp_shelf_lobe(v2), warp_shelf_lobe(v3)) for v1, v2, v3 in raw_orig]
    wing_top = [
        t for t in raw_warped
        if all(abs(v[1] - SHELF_Y_TOP) < 0.01 for v in t)
        and min(v[0] for v in t) >= 13.5
    ]
    shelf_loops = extract_boundary_loops(wing_top)
    shelf_outer_3d = max(shelf_loops, key=lambda l: abs(poly_area([(v[0], v[2]) for v in l])))
    shelf_outer_2d = ensure_ccw([(v[0], v[2]) for v in shelf_outer_3d])

    idx_14 = min(range(len(shelf_outer_2d)), key=lambda i: math.hypot(shelf_outer_2d[i][0]-14.0, shelf_outer_2d[i][1]-3.0))
    rot = shelf_outer_2d[idx_14:] + shelf_outer_2d[:idx_14]
    if rot[1][1] < 3.5:
        rot = [rot[0]] + list(reversed(rot[1:]))
    front_wing_pts = []
    for p in rot:
        front_wing_pts.append(p)
        if p[0] <= 46.6 and p[1] < 0.10:
            break

    # Build flush rear edge at Z = Z_REAR (-0.50) from right rounded wing to X = 9.55,
    # PLUS the full-3.0mm-thick interlocking left tongue (X = 8.58..9.55, Z = 0.42..2.92) clearing the Z=3.00 stop wall,
    # PLUS a hotshoe-clearing R=1.50mm concave fillet from (12.50, 2.92) tangentially into X=14.00 at Z=4.42!
    Z_TONGUE_FRONT = 2.92
    r_b_fillet = 1.50
    f_cx = 14.00 - r_b_fillet          # 12.50 (keeps X=9.50..12.50 wide open for camera hotshoe rail!)
    f_cz = Z_TONGUE_FRONT + r_b_fillet # 4.42
    join_idx = next(i for i, p in enumerate(front_wing_pts) if p[1] >= f_cz + 0.05)
    n_fil = 8
    b_fillet_pts = [
        round2((f_cx + r_b_fillet * math.cos(-math.pi * 0.5 + (math.pi * 0.5) * k / n_fil),
                f_cz + r_b_fillet * math.sin(-math.pi * 0.5 + (math.pi * 0.5) * k / n_fil)))
        for k in range(n_fil + 1)
    ]

    plate_outline = [
        (9.55, Z_REAR), (9.55, 0.42), (8.58, 0.42), (8.58, Z_TONGUE_FRONT)
    ] + b_fillet_pts
    for p in front_wing_pts[join_idx:]:
        px, pz = p
        if px > 46.5 and pz < 3.0:
            # Smoothly map Z in [0.0..3.0] -> [-0.50..3.0] on the right wing rear curve so it meets (46.5, -0.50) smoothly!
            pz = round(Z_REAR + (pz / 3.0) * (3.0 - Z_REAR), 4)
            plate_outline.append((px, pz))
        elif px <= 46.60 and pz < 0.10:
            plate_outline.append((46.50, Z_REAR))
        else:
            plate_outline.append((px, pz))

    clean_plate = []
    for p in plate_outline:
        # Filter out the tiny original-STL backtrack/dent vertices around (48.2..49.6, 8.7..9.35)
        if 48.20 < p[0] < 49.60 and 8.70 < p[1] < 9.35:
            continue
        if not clean_plate or math.hypot(p[0]-clean_plate[-1][0], p[1]-clean_plate[-1][1]) > 1e-3:
            clean_plate.append(p)
    if math.hypot(clean_plate[0][0]-clean_plate[-1][0], clean_plate[0][1]-clean_plate[-1][1]) < 1e-3:
        clean_plate.pop()
    plate_outer_2d = ensure_ccw(clean_plate)

    keyhole_poly     = make_parallel_keyhole_poly(PIVOT_X, PIVOT_Z, BORE_R, TRACK_R - 0.05, KEY_ANGLES_DEG, KEY_HALF_W, n_arc=14, n_tip=6)
    keyhole_top_poly = make_parallel_keyhole_poly(PIVOT_X, PIVOT_Z, BORE_R + SHAFT_FILLET, TRACK_R - 0.05, KEY_ANGLES_DEG, KEY_HALF_W, n_arc=14, n_tip=6)
    track_poly       = make_circle_poly(PIVOT_X, PIVOT_Z, TRACK_R, 48)
    slot_poly, slot_notched_poly, notch_in, notch_out = make_arc_slot_with_notch(
        PIVOT_X, PIVOT_Z, ARC_R, ARC_HALF_W, ARC_A_ASSY, ARC_A1,
        notch_i0=1, notch_i1=6, r_notch_out=NOTCH_R_OUT, n_arc=144, n_cap=10, with_detents=True
    )

    plate_tris = []
    # Smooth 4-step ~2x larger rounded top perimeter bevel (0.85mm horizontal x 0.95mm vertical, 41.5°..58° support-free!)
    # Keep the left mating edge & 1.0mm interlocking tongue (X <= 9.60) completely un-beveled so it locks tightly!
    def is_plate_left_mating(p0, p1):
        return p0[0] <= 9.60 and p1[0] <= 9.60

    p_b0 = plate_outer_2d
    plate_bevel_steps = [
        (0.85, 0.00),  # flat build-plate face Y = -6.45
        (0.59, 0.23),  # 41.5° crisp bed-facing chamfer
        (0.35, 0.47),  # 45.0°
        (0.15, 0.71),  # 50.2°
        (0.00, 0.95),  # 58.0° smooth blend into vertical outer wall
    ]
    plate_rings_2d = [
        p_b0 if d == 0.0 else ensure_ccw(offset_polygon_selective(p_b0, d, is_plate_left_mating))
        for d, _ in plate_bevel_steps
    ]
    p_top_in = plate_rings_2d[0]

    n_pl = len(p_b0)
    plate_rings_3d = [
        [(p[0], round(SHELF_Y_TOP + dy, 4), p[1]) for p in poly]
        for poly, (_, dy) in zip(plate_rings_2d, plate_bevel_steps)
    ]
    r_bot = [(p[0], SHELF_Y_BOT, p[1]) for p in p_b0]

    def stitch_plate_rings(rA, rB):
        for i in range(n_pl):
            j = (i + 1) % n_pl
            plate_tris.append((rA[i], rB[j], rA[j]))
            plate_tris.append((rA[i], rB[i], rB[j]))

    for k in range(len(plate_rings_3d) - 1):
        stitch_plate_rings(plate_rings_3d[k], plate_rings_3d[k + 1])
    stitch_plate_rings(plate_rings_3d[-1], r_bot)  # Lower vertical outer wall

    # 100% SEAMLESS flat top face (Y = -6.45) with chamfered keyhole entry + detent arc slot
    for p1, p2, p3 in triangulate_poly_with_holes(p_top_in, [keyhole_top_poly, slot_poly]):
        emit_xz_tri(plate_tris, p1, p2, p3, SHELF_Y_TOP, normal_minus_y=True)
    # Bottom face (Y = -3.45) with cutouts for track, arc slot, AND the 2 underside tenons!
    for p1, p2, p3 in triangulate_poly_with_holes(plate_outer_2d, [track_poly, slot_notched_poly] + tenons_2d):
        emit_xz_tri(plate_tris, p1, p2, p3, SHELF_Y_BOT, normal_minus_y=False)
    # Stitch the 2 underside locating tenons (Y = -3.45 down to TENON_Y_BOT = -1.05, 2.40mm deep!)
    for t_poly in tenons_2d:
        add_y_wall(plate_tris, t_poly, SHELF_Y_BOT, TENON_Y_BOT, inward=False)
        for p1, p2, p3 in ear_clip_ccw(t_poly):
            emit_xz_tri(plate_tris, p1, p2, p3, TENON_Y_BOT, normal_minus_y=False)
    # Internal 45° bore lead-in chamfer, straight keyhole wall, bayonet track, and stepped arc slot walls
    add_y_loft_wall(plate_tris, keyhole_top_poly, keyhole_poly, SHELF_Y_TOP, BORE_CHAMFER_Y, inward=True)
    add_y_wall(plate_tris, keyhole_poly, BORE_CHAMFER_Y, WEB_Y_BOT, inward=True)
    for p1, p2, p3 in triangulate_poly_with_holes(track_poly, [keyhole_poly]):
        emit_xz_tri(plate_tris, p1, p2, p3, WEB_Y_BOT, normal_minus_y=False)
    add_y_wall(plate_tris, track_poly, WEB_Y_BOT, SHELF_Y_BOT, inward=True)
    add_y_wall(plate_tris, slot_poly, SHELF_Y_TOP, NOTCH_Y, inward=True)
    add_y_wall(plate_tris, slot_notched_poly, NOTCH_Y, SHELF_Y_BOT, inward=True)
    for k in range(len(notch_in) - 1):
        emit_xz_tri(plate_tris, notch_in[k], notch_out[k], notch_out[k + 1], NOTCH_Y, normal_minus_y=False)
        emit_xz_tri(plate_tris, notch_in[k], notch_out[k + 1], notch_in[k + 1], NOTCH_Y, normal_minus_y=False)

    write_stl(plate_dst, to_print_pose_tris('plate', plate_tris), b"Thumbrest Base Part B - Plate (Print-Ready Z=0 Top Down)")
    return frame_tris, plate_tris


# -------------------- 2. Watertight Flat-Top Lever (Bayonet Tabs + Stopper Pin) --------------------

def cubic_bezier(p0, p1, p2, p3, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        x = mt**3*p0[0] + 3*mt**2*t*p1[0] + 3*mt*t**2*p2[0] + t**3*p3[0]
        z = mt**3*p0[1] + 3*mt**2*t*p1[1] + 3*mt*t**2*p2[1] + t**3*p3[1]
        pts.append((x, z))
    return pts


def offset_polygon_inward(poly, d):
    n = len(poly)
    out = []
    for i in range(n):
        p_prev, p_curr, p_next = poly[(i-1)%n], poly[i], poly[(i+1)%n]
        e1x, e1z = p_curr[0]-p_prev[0], p_curr[1]-p_prev[1]
        e2x, e2z = p_next[0]-p_curr[0], p_next[1]-p_curr[1]
        l1 = math.hypot(e1x, e1z) or 1.0
        l2 = math.hypot(e2x, e2z) or 1.0
        n1x, n1z = -e1z/l1, e1x/l1
        n2x, n2z = -e2z/l2, e2x/l2
        bx, bz = n1x+n2x, n1z+n2z
        bl = math.hypot(bx, bz) or 1.0
        bx, bz = bx/bl, bz/bl
        dot = max(0.35, bx*n1x + bz*n1z)
        scale = min(d / dot, d * 1.8)
        out.append(round2((p_curr[0] + bx * scale, p_curr[1] + bz * scale)))
    return out


def build_lever(dst_path):
    tris = []
    cos_s = math.cos(START_OFFSET_RAD)
    sin_s = math.sin(START_OFFSET_RAD)

    def uv_to_xz(u, v):
        dx, dz = -u, -v
        rx = dx * cos_s - dz * sin_s
        rz = dx * sin_s + dz * cos_s
        return round2((PIVOT_X + rx, PIVOT_Z + rz))

    hub_r = 5.05
    uv_pts = []
    n_hub = 32
    a_start = math.radians(108.0)  # Convex Magatama back tangent point on hub
    a_end   = math.radians(328.0)  # Smooth concave inner neck tangent point on hub
    for i in range(n_hub + 1):
        a = a_start + (a_end - a_start) * i / n_hub
        uv_pts.append((hub_r * math.cos(a), hub_r * math.sin(a)))

    # Exact hub circle tangents: at angle a, CCW tangent is (-sin(a), cos(a))
    p_end   = (hub_r * math.cos(a_end),   hub_r * math.sin(a_end))
    p_start = (hub_r * math.cos(a_start), hub_r * math.sin(a_start))
    t_end   = (-math.sin(a_end),   math.cos(a_end))
    t_start = (-math.sin(a_start), math.cos(a_start))

    # Concave inner belly (Magatama inner curve)
    inner_c1 = cubic_bezier(
        p_end,
        (p_end[0] + 3.4 * t_end[0], p_end[1] + 3.4 * t_end[1]),
        (11.5, 2.4),
        (17.2, 4.0),
        14
    )
    inner_c2 = cubic_bezier((17.2, 4.0), (21.4, 4.8), (24.6, 5.2), (26.6, 5.6), 10)
    tip_c    = cubic_bezier((26.6, 5.6), (28.6, 6.3), (28.5, 10.2), (26.0, 10.7), 12)
    # Single continuous CONVEX outer back (Magatama outer curve — zero concavity, tangent into hub at 108°!)
    outer_c  = cubic_bezier(
        (26.0, 10.7),
        (17.5, 12.2),
        (p_start[0] - 8.5 * t_start[0], p_start[1] - 8.5 * t_start[1]),
        p_start,
        24
    )

    uv_pts.extend(inner_c1[1:])
    uv_pts.extend(inner_c2[1:])
    uv_pts.extend(tip_c[1:])
    uv_pts.extend(outer_c[1:-1])

    poly_outer = ensure_ccw([uv_to_xz(u, v) for u, v in uv_pts])

    # Smooth ~2x larger perimeter rounding on Lever:
    #   - Top (bed-facing Z=0): 4-step support-free progressive R (1.10mm horiz x 1.18mm vert, 42°..54°)
    #   - Bottom (top-facing during print): 5-step true circular quarter-round R=1.45mm (leaves 1.07..1.57mm side wall)
    top_steps = [
        (1.10, 0.00),
        (0.79, 0.28),
        (0.50, 0.57),
        (0.23, 0.87),
        (0.00, 1.18),
    ]
    bot_r = 1.45
    n_bot_steps = 5
    bot_steps = [
        (round(bot_r * (1.0 - math.cos(math.pi * 0.5 * k / n_bot_steps)), 4),
         round(bot_r * (1.0 - math.sin(math.pi * 0.5 * k / n_bot_steps)), 4))
        for k in range(n_bot_steps + 1)
    ]

    top_polys = [
        poly_outer if d == 0.0 else ensure_ccw(offset_polygon_inward(poly_outer, d))
        for d, _ in top_steps
    ]
    bot_polys = [
        poly_outer if d == 0.0 else ensure_ccw(offset_polygon_inward(poly_outer, d))
        for d, _ in bot_steps
    ]
    poly_top_in = top_polys[0]
    poly_bot_in = bot_polys[-1]

    def y_bot_at(x, z):
        r = math.hypot(x - PIVOT_X, z - PIVOT_Z)
        t = max(0.0, min(1.0, (r - 7.2) / 21.3))
        s = t * t * (3.0 - 2.0 * t)
        return round(LEVER_Y_BOT - 0.50 * s, 4)

    n_p = len(poly_outer)
    top_rings_3d = [
        [(poly[i][0], round(LEVER_Y_TOP + dy, 4), poly[i][1]) for i in range(n_p)]
        for poly, (_, dy) in zip(top_polys, top_steps)
    ]
    bot_rings_3d = [
        [(poly[i][0], round(y_bot_at(poly[i][0], poly[i][1]) - dy_above, 4), poly[i][1]) for i in range(n_p)]
        for poly, (_, dy_above) in zip(bot_polys, bot_steps)
    ]

    def stitch_rings(rA, rB):
        for i in range(n_p):
            j = (i + 1) % n_p
            tris.append((rA[i], rB[j], rA[j]))
            tris.append((rA[i], rB[i], rB[j]))

    all_rings = top_rings_3d + bot_rings_3d
    for k in range(len(all_rings) - 1):
        stitch_rings(all_rings[k], all_rings[k + 1])

    # 100% flat top face (normal -Y)
    for p1, p2, p3 in ear_clip_ccw(poly_top_in):
        emit_xz_tri(tris, p1, p2, p3, LEVER_Y_TOP, normal_minus_y=True)

    # Bottom face with TWO exact cutouts: flared pivot shaft root (r=2.65) and Φ2.20mm stopper pin (r=1.10 at R=5.95, 221°)
    shaft_root_poly = make_circle_poly(PIVOT_X, PIVOT_Z, SHAFT_R + SHAFT_FILLET, 36)
    shaft_poly      = make_circle_poly(PIVOT_X, PIVOT_Z, SHAFT_R, 36)
    pin_cx = round(PIVOT_X + ARC_R * math.cos(ARC_A0), 4)
    pin_cz = round(PIVOT_Z + ARC_R * math.sin(ARC_A0), 4)
    pin_poly = make_circle_poly(pin_cx, pin_cz, PIN_R, 24)

    for p1, p2, p3 in triangulate_poly_with_holes(poly_bot_in, [shaft_root_poly, pin_poly]):
        v1 = (p1[0], y_bot_at(p1[0], p1[1]), p1[1])
        v2 = (p2[0], y_bot_at(p2[0], p2[1]), p2[1])
        v3 = (p3[0], y_bot_at(p3[0], p3[1]), p3[1])
        if cross2(p1, p2, p3) > 0:
            v2, v3 = v3, v2
        tris.append((v1, v2, v3))

    # 45° reinforcing shaft root fillet (LEVER_Y_BOT=-6.60 -> SHAFT_FILLET_Y=-6.20, r=2.65 -> 2.25)
    # + cylindrical bayonet shaft neck (SHAFT_FILLET_Y=-6.20 -> TAB_Y_TOP=-4.83)
    add_y_loft_wall(tris, shaft_root_poly, shaft_poly, LEVER_Y_BOT, SHAFT_FILLET_Y, inward=False)
    add_y_wall(tris, shaft_poly, SHAFT_FILLET_Y, TAB_Y_TOP, inward=False)

    # Bayonet parallel-sided lugs (TAB_Y_TOP=-4.83 to TAB_Y_BOT=-3.53, 1.30mm thick, 2.00mm wide root-to-tip!)
    # In 0° folded pose, lugs are at KEY_ANGLES_DEG - ASSEMBLY_OFFSET_DEG = (26°, 206°),
    # so rotating by -26° aligns them dead-center with the (0°, 180°) keyhole notches!
    tab_angles = tuple(a - ASSEMBLY_OFFSET_DEG for a in KEY_ANGLES_DEG)
    tab_poly = make_parallel_keyhole_poly(PIVOT_X, PIVOT_Z, SHAFT_R + 0.04, TAB_R, tab_angles, TAB_HALF_W, n_arc=14, n_tip=6)

    # Top horizontal locking ledge of bayonet tabs (Y = TAB_Y_TOP = -4.83, normal -Y)
    for p1, p2, p3 in triangulate_poly_with_holes(tab_poly, [shaft_poly]):
        emit_xz_tri(tris, p1, p2, p3, TAB_Y_TOP, normal_minus_y=True)

    # Outer side wall of bayonet flange (TAB_Y_TOP=-4.83 to TAB_Y_BOT=-3.53)
    add_y_wall(tris, tab_poly, TAB_Y_TOP, TAB_Y_BOT, inward=False)

    # Flat bottom cap of bayonet shaft/tabs (Y = TAB_Y_BOT = -3.53, normal +Y)
    for p1, p2, p3 in ear_clip_ccw(tab_poly):
        emit_xz_tri(tris, p1, p2, p3, TAB_Y_BOT, normal_minus_y=False)

    # Stopper pin outer wall + bottom cap
    add_y_wall(tris, pin_poly, LEVER_Y_BOT, PIN_Y_BOT, inward=False)
    for i in range(24):
        emit_xz_tri(tris, (pin_cx, pin_cz), pin_poly[i], pin_poly[(i+1)%24], PIN_Y_BOT, normal_minus_y=False)

    write_stl(dst_path, to_print_pose_tris('lever', tris), b"Thumbrest Lever (Print-Ready Z=0 Flat Top Down)")
    return tris


# -------------------- 3. Watertight 3-Axis Keyed Glue-in Lock Plug --------------------

def build_lock_plug(dst_path):
    """
    3-axis positively keyed glue-in arc stopper plug (2.90mm tall for 3.00mm Base B):
      - Upper body (Y=-6.40..-5.00): smooth arc filling 195.0°..199.5° (W=2.24mm) to stop the Φ2.2mm pin at 221.0° (0°).
      - Lower flange (Y=-5.00..-3.50): includes outer locating key (196.5°..199.5°, r_out=7.88mm)
        that inserts from the bottom (+Y) into the base's stepped pocket (195.90°..200.38°, r_out=8.00mm, Y=-4.95..-3.45)
        and bottoms out cleanly on the Y=-4.95 ceiling. Zero wobble in X, Y, or Z!
    """
    # n_arc=9 over 195.0°..199.5° (0.50°/step): key spans indices 3..9 (196.5°..199.5°), strictly inside base notch (195.90°..200.38°)!
    plug_upper, plug_lower, step_in, step_out = make_arc_slot_with_notch(
        PIVOT_X, PIVOT_Z, ARC_R, PLUG_HALF_W, PLUG_A0, PLUG_A1,
        notch_i0=3, notch_i1=9, r_notch_out=PLUG_KEY_R_OUT, n_arc=9, n_cap=10
    )
    tris = []
    # Upper section wall (PLUG_Y_TOP=-6.40 to PLUG_Y_STEP=-5.00) + top cap
    add_y_wall(tris, plug_upper, PLUG_Y_TOP, PLUG_Y_STEP, inward=False)
    for p1, p2, p3 in ear_clip_ccw(plug_upper):
        emit_xz_tri(tris, p1, p2, p3, PLUG_Y_TOP, normal_minus_y=True)

    # Horizontal step shoulder at Y=PLUG_Y_STEP (-5.00, normal -Y, butts against base Y=-4.95 ceiling)
    for k in range(len(step_in) - 1):
        emit_xz_tri(tris, step_in[k], step_out[k], step_out[k + 1], PLUG_Y_STEP, normal_minus_y=True)
        emit_xz_tri(tris, step_in[k], step_out[k + 1], step_in[k + 1], PLUG_Y_STEP, normal_minus_y=True)

    # Lower section wall (PLUG_Y_STEP=-5.00 to PLUG_Y_BOT=-3.50) + flat bottom cap (bed-facing for support-free printing!)
    add_y_wall(tris, plug_lower, PLUG_Y_STEP, PLUG_Y_BOT, inward=False)
    for p1, p2, p3 in ear_clip_ccw(plug_lower):
        emit_xz_tri(tris, p1, p2, p3, PLUG_Y_BOT, normal_minus_y=False)

    write_stl(dst_path, to_print_pose_tris('plug', tris), b"Thumbrest Lock Plug (Print-Ready Z=0 Keyed Bottom Down)")
    return tris


def check_manifold(path):
    tris = read_stl(path)
    dir_edges = Counter()
    undir_edges = Counter()
    degen = 0
    for v1, v2, v3 in tris:
        if v1 == v2 or v2 == v3 or v3 == v1:
            degen += 1
            continue
        for a, b in ((v1, v2), (v2, v3), (v3, v1)):
            dir_edges[(a, b)] += 1
            undir_edges[tuple(sorted((a, b)))] += 1
    non_man = sum(1 for c in undir_edges.values() if c != 2)
    unmatched = sum(1 for (a, b), c in dir_edges.items() if dir_edges.get((b, a), 0) != c)
    vol = sum(
        (v1[0]*(v2[1]*v3[2]-v2[2]*v3[1]) + v1[1]*(v2[2]*v3[0]-v2[0]*v3[2]) + v1[2]*(v2[0]*v3[1]-v2[1]*v3[0])) / 6.0
        for v1, v2, v3 in tris
    )
    print(f"{path:26s}: tris={len(tris):5d}, degen={degen}, non_manifold={non_man}, unmatched_dir={unmatched}, vol={vol:.1f} mm^3")


if __name__ == '__main__':
    build_modified_base('thumbrest.stl', 'thumbrest_base_mod.stl')
    build_split_base('thumbrest.stl', 'thumbrest_base_frame.stl', 'thumbrest_base_plate.stl')
    build_lever('thumbrest_lever.stl')
    build_lock_plug('thumbrest_lock_plug.stl')
    check_manifold('thumbrest_base_mod.stl')
    check_manifold('thumbrest_base_frame.stl')
    check_manifold('thumbrest_base_plate.stl')
    check_manifold('thumbrest_lever.stl')
    check_manifold('thumbrest_lock_plug.stl')
