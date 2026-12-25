#!/usr/bin/env python3
"""
Build a single PrusaSlicer 3MF project (filmscan_micronikkor55_mk4_pla.3mf)
containing all 7 print-oriented STL parts (with holder1.stl split into
holder1_frame.stl + build-plate-smooth holder1_filmplate.stl) on the
Prusa MK4 build plate (250x210 mm), and slice both:
  1. gcode/all_parts_mk4_pla.gcode (all 7 parts on one plate, 0.12 mm)
  2. gcode/<part>_mk4_pla.gcode    (per-part MK4-optimized G-code:
     0.10 mm for 52mm filter-thread parts, 0.12 mm for holder1_filmplate,
     0.15 mm for structural parts)
"""

import math
import os
import struct
import subprocess
import sys
import zipfile
from datetime import date

STL_DIR = os.path.join('..', 'filmscan-nikkor55', 'shiura')
GCODE_DIR = 'gcode'

PARTS = [
    {
        'id': 1,
        'file': 'holder1_frame.stl',
        'dir': '.',
        'pos': (52.0, 50.0, 0.0),
        'rot_x': 0.0,
        'single_layer_height': '0.15',
        'overrides': {},
    },
    {
        'id': 2,
        'file': 'holder1_filmplate.stl',
        'dir': '.',
        'pos': (132.0, 106.0, 0.0),
        'rot_x': 0.0,
        'single_layer_height': '0.12',
        'overrides': {},
    },
    {
        'id': 3,
        'file': 'holder2.stl',
        'dir': STL_DIR,
        'pos': (132.0, 46.0, 0.0),
        'rot_x': 0.0,
        'single_layer_height': '0.15',
        'overrides': {
            'ironing': '1',
            'ironing_type': 'top',
        },
    },
    {
        'id': 4,
        'file': 'locknut-for-nikkor55mm.stl',
        'dir': STL_DIR,
        'pos': (206.0, 46.0, 0.0),
        'rot_x': 0.0,
        'single_layer_height': '0.10',
        'overrides': {},
    },
    {
        'id': 5,
        'file': 'cap.stl',
        'dir': STL_DIR,
        'pos': (206.0, 112.0, 0.0),
        'rot_x': -84.5668,
        'single_layer_height': '0.15',
        'overrides': {},
    },
    {
        'id': 6,
        'file': 'ratainer.stl',
        'dir': STL_DIR,
        'pos': (52.0, 148.0, 0.0),
        'rot_x': 0.0,
        'single_layer_height': '0.15',
        'overrides': {
            'brim_width': '4',
            'brim_type': 'outer_only',
            'brim_separation': '0.15',
        },
    },
    {
        'id': 7,
        'file': 'tube-for-nikkor55mm.stl',
        'dir': STL_DIR,
        'pos': (145.0, 162.0, 0.0),
        'rot_x': 0.0,
        'single_layer_height': '0.10',
        'overrides': {},
    },
]


def read_stl_indexed(path, rot_x_deg=0.0):
    """Read binary STL, optionally rotate around X, center XY, and place min Z at 0."""
    rad = math.radians(rot_x_deg)
    c, s = math.cos(rad), math.sin(rad)

    raw_tris = []
    with open(path, 'rb') as f:
        f.read(80)
        count = struct.unpack('<I', f.read(4))[0]
        for _ in range(count):
            d = struct.unpack('<12fH', f.read(50))
            pts = []
            for k in (3, 6, 9):
                x, y, z = d[k], d[k + 1], d[k + 2]
                if rot_x_deg != 0.0:
                    y, z = y * c - z * s, y * s + z * c
                pts.append((x, y, z))
            raw_tris.append(pts)

    xs = [p[0] for t in raw_tris for p in t]
    ys = [p[1] for t in raw_tris for p in t]
    zs = [p[2] for t in raw_tris for p in t]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    minz = min(zs)

    verts = []
    vmap = {}
    tris = []
    for t in raw_tris:
        tri_idx = []
        for x, y, z in t:
            v = (round(x - cx, 5), round(y - cy, 5), round(z - minz, 5))
            idx = vmap.get(v)
            if idx is None:
                idx = len(verts)
                vmap[v] = idx
                verts.append(v)
            tri_idx.append(idx)
        tris.append(tuple(tri_idx))

    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    return verts, tris, dims


def build_3mf(parts_subset, out_3mf, ini_path, title, center_single=False):
    today = date.today().isoformat()
    obj_xml_parts = []
    build_items = []
    pe_model_objs = []

    for idx_i, part in enumerate(parts_subset, start=1):
        stl_path = os.path.join(part['dir'], part['file'])
        verts, tris, dims = read_stl_indexed(stl_path, part.get('rot_x', 0.0))
        oid = idx_i
        tx, ty, tz = (125.0, 105.0, 0.0) if center_single else part['pos']

        v_lines = [f'     <vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in verts]
        t_lines = [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris]

        obj_xml_parts.append(
            f'  <object id="{oid}" type="model">\n'
            f'   <mesh>\n'
            f'    <vertices>\n' + '\n'.join(v_lines) + '\n    </vertices>\n'
            f'    <triangles>\n' + '\n'.join(t_lines) + '\n    </triangles>\n'
            f'   </mesh>\n'
            f'  </object>'
        )
        build_items.append(
            f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {tx} {ty} {tz}" printable="1"/>'
        )

        meta_lines = [f'  <metadata type="object" key="name" value="{part["file"]}"/>']
        for k, v in part['overrides'].items():
            meta_lines.append(f'  <metadata type="object" key="{k}" value="{v}"/>')
        pe_model_objs.append(
            f' <object id="{oid}" instances_count="1">\n'
            + '\n'.join(meta_lines) + '\n'
            f'  <volume firstid="0" lastid="{len(tris) - 1}">\n'
            f'   <metadata type="volume" key="name" value="{part["file"]}"/>\n'
            f'   <metadata type="volume" key="volume_type" value="ModelPart"/>\n'
            f'   <metadata type="volume" key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            f'   <metadata type="volume" key="source_file" value="{part["file"]}"/>\n'
            f'   <metadata type="volume" key="source_object_id" value="0"/>\n'
            f'   <metadata type="volume" key="source_volume_id" value="0"/>\n'
            f'   <mesh edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
            f'  </volume>\n'
            f' </object>'
        )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="config" ContentType="text/plain"/>\n'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">\n'
        ' <metadata name="slic3rpe:Version3mf">1</metadata>\n'
        f' <metadata name="Title">{title}</metadata>\n'
        f' <metadata name="CreationDate">{today}</metadata>\n'
        f' <metadata name="ModificationDate">{today}</metadata>\n'
        ' <metadata name="Application">PrusaSlicer-2.7.2</metadata>\n'
        ' <resources>\n'
        + '\n'.join(obj_xml_parts) + '\n'
        ' </resources>\n'
        ' <build>\n'
        + '\n'.join(build_items) + '\n'
        ' </build>\n'
        '</model>\n'
    )
    pe_model_config = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + '\n'.join(pe_model_objs) + '\n'
        '</config>\n'
    )

    with open(ini_path, 'r', encoding='utf-8') as f:
        pe_config_lines = [f'; {line}' for line in f.read().splitlines() if line.strip()]
    pe_config = '; generated by PrusaSlicer\n' + '\n'.join(pe_config_lines) + '\n'

    with zipfile.ZipFile(out_3mf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', content_types)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('3D/3dmodel.model', model_xml)
        zf.writestr('Metadata/Slic3r_PE_model.config', pe_model_config)
        zf.writestr('Metadata/Slic3r_PE.config', pe_config)


def slice_3mf(in_3mf, ini_path, out_gcode, extra_args=None):
    cmd = [
        'prusa-slicer',
        '--export-gcode',
        '--dont-arrange',
        '--load', ini_path,
    ]
    if extra_args:
        cmd.extend(extra_args)
    cmd.extend(['--output', out_gcode, in_3mf])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr, file=sys.stderr)
        sys.exit(res.returncode)
    # Extract summary lines
    est_time = ''
    est_grams = ''
    with open(out_gcode, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('; estimated printing time (normal mode) = '):
                est_time = line.split('=', 1)[1].strip()
            elif line.startswith('; filament used [g] = '):
                est_grams = line.split('=', 1)[1].strip()
    print(f"  -> {out_gcode:48s} ({os.path.getsize(out_gcode)//1024:5d} KB) | {est_grams:>6s} g | {est_time}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Slice filmscan_micronikkor55 for Prusa MK4')
    parser.add_argument('--ini', default='mk4_pla.ini', help='PrusaSlicer INI profile')
    parser.add_argument('--out-dir', default=GCODE_DIR, help='Output directory for G-code files')
    parser.add_argument('--suffix', default='mk4_pla', help='Filename suffix before .gcode')
    parser.add_argument('--out-3mf', default='filmscan_micronikkor55_mk4_pla.3mf', help='Output 3MF path (or empty for temp)')
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    ini_path = args.ini
    tmp_all_3mf = not bool(args.out_3mf)
    out_3mf = args.out_3mf or os.path.join(args.out_dir, '_tmp_all.3mf')

    # 1. All-in-one plate (7 parts, 0.12 mm)
    print(f"Building all-in-one 3MF and G-code (0.12 mm, {ini_path})...")
    build_3mf(
        PARTS,
        out_3mf,
        ini_path,
        f'35mm Film Digitize Adapter for Micro-Nikkor 55mm ({args.suffix})',
        center_single=False,
    )
    slice_3mf(out_3mf, ini_path, os.path.join(args.out_dir, f'all_parts_{args.suffix}.gcode'))
    if tmp_all_3mf and os.path.exists(out_3mf):
        os.remove(out_3mf)

    # 2. Individual per-part MK4-optimized G-code files
    print(f"Building per-part MK4-optimized G-code files ({ini_path})...")
    tmp_3mf = os.path.join(args.out_dir, '_tmp_single.3mf')
    for part in PARTS:
        base = os.path.splitext(part['file'])[0]
        lh = part['single_layer_height']
        out_g = os.path.join(args.out_dir, f'{base}_{args.suffix}.gcode')
        build_3mf([part], tmp_3mf, ini_path, f'{base} ({args.suffix})', center_single=True)
        slice_3mf(tmp_3mf, ini_path, out_g, extra_args=[f'--layer-height={lh}'])
    if os.path.exists(tmp_3mf):
        os.remove(tmp_3mf)

    print(f"All G-code files generated in {args.out_dir}/.")


if __name__ == '__main__':
    main()
