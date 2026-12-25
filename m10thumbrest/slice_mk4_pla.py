#!/usr/bin/env python3
"""
Build PrusaSlicer 3MF projects and slice them into Prusa MK4 PLA G-code files
inside gcode/ (standard PLA) and gcode/eSUN/ (eSUN PLA+ anti-stringing profile).

Each profile outputs 6 G-code files:
  1. all 4 parts bundled (standard profile also saves thumbrest_mk4_pla.3mf)
  2. 3 parts bundled: Base B + Lever + Lock Plug
  3. Base A only (centered on MK4 bed)
  4. Base B only (centered on MK4 bed)
  5. Lever only (centered on MK4 bed)
  6. Lock Plug only (centered on MK4 bed)

Per-object overrides:
  - thumbrest_base_frame.stl : no supports (clean 1.6mm pocket bridges), no brim
  - thumbrest_base_plate.stl : no supports (100% support-free), no brim
  - thumbrest_lever.stl      : snug supports ONLY (for the 2 horizontal bayonet lugs;
                               support_material_threshold=30 keeps the 42..54 deg
                               bed-facing R bevel support-free), no brim
  - thumbrest_lock_plug.stl  : no supports, no brim (low-profile 2.9mm tall, 20mm/s 1st layer)
"""

import os
import struct
import subprocess
import sys
import tempfile
import zipfile
from datetime import date

GCODE_DIR = 'gcode'
BED_CENTER = (125.0, 105.0, 0.0)

PROFILES = [
    {
        'name': 'MK4 PLA',
        'ini': 'mk4_pla.ini',
        'out_dir': GCODE_DIR,
        'tag': 'mk4_pla',
        'save_all_3mf': 'thumbrest_mk4_pla.3mf',
    },
    {
        'name': 'MK4 eSUN PLA+',
        'ini': 'mk4_esun_pla_plus.ini',
        'out_dir': os.path.join(GCODE_DIR, 'eSUN'),
        'tag': 'mk4_esun_pla_plus',
        'save_all_3mf': None,
    },
]

LEVER_OVERRIDES = {
    'support_material': '1',
    'support_material_auto': '1',
    'support_material_threshold': '30',
    'support_material_buildplate_only': '0',
    'support_material_style': 'snug',
    'support_material_contact_distance': '0.2',
    'support_material_interface_layers': '3',
    'dont_support_bridges': '1',
    'brim_width': '0',
    'brim_type': 'no_brim',
}

NO_SUPPORT_OVERRIDES = {
    'support_material': '0',
    'brim_width': '0',
    'brim_type': 'no_brim',
}

PARTS_ALL = [
    {
        'id': 1,
        'file': 'thumbrest_base_frame.stl',
        'pos': (125.0, 126.0, 0.0),
        'overrides': NO_SUPPORT_OVERRIDES,
    },
    {
        'id': 2,
        'file': 'thumbrest_base_plate.stl',
        'pos': (142.0, 100.0, 0.0),
        'overrides': NO_SUPPORT_OVERRIDES,
    },
    {
        'id': 3,
        'file': 'thumbrest_lever.stl',
        'pos': (96.0, 96.0, 0.0),
        'overrides': LEVER_OVERRIDES,
    },
    {
        'id': 4,
        'file': 'thumbrest_lock_plug.stl',
        'pos': (125.0, 82.0, 0.0),
        'overrides': NO_SUPPORT_OVERRIDES,
    },
]

PARTS_PLATE_LEVER_PLUG = [
    {
        'id': 1,
        'file': 'thumbrest_base_plate.stl',
        'pos': (146.0, 105.0, 0.0),
        'overrides': NO_SUPPORT_OVERRIDES,
    },
    {
        'id': 2,
        'file': 'thumbrest_lever.stl',
        'pos': (101.0, 101.0, 0.0),
        'overrides': LEVER_OVERRIDES,
    },
    {
        'id': 3,
        'file': 'thumbrest_lock_plug.stl',
        'pos': (119.5, 92.0, 0.0),
        'overrides': NO_SUPPORT_OVERRIDES,
    },
]

SINGLE_PARTS = [
    ('thumbrest_base_frame.stl', 'thumbrest_base_frame', NO_SUPPORT_OVERRIDES, 'Base A Frame'),
    ('thumbrest_base_plate.stl', 'thumbrest_base_plate', NO_SUPPORT_OVERRIDES, 'Base B Plate'),
    ('thumbrest_lever.stl',      'thumbrest_lever',      LEVER_OVERRIDES,      'Lever'),
    ('thumbrest_lock_plug.stl',  'thumbrest_lock_plug',  NO_SUPPORT_OVERRIDES, 'Lock Plug'),
]


def read_stl_indexed(path):
    """Read binary STL and deduplicate vertices for compact 3MF XML."""
    verts = []
    vmap = {}
    tris = []
    with open(path, 'rb') as f:
        f.read(80)
        count = struct.unpack('<I', f.read(4))[0]
        for _ in range(count):
            d = struct.unpack('<12fH', f.read(50))
            tri_idx = []
            for k in (3, 6, 9):
                v = (round(d[k], 5), round(d[k + 1], 5), round(d[k + 2], 5))
                idx = vmap.get(v)
                if idx is None:
                    idx = len(verts)
                    vmap[v] = idx
                    verts.append(v)
                tri_idx.append(idx)
            tris.append(tuple(tri_idx))
    return verts, tris


def build_3mf(out_3mf, ini_path, parts, title):
    today = date.today().isoformat()
    obj_xml_parts = []
    build_items = []
    pe_model_objs = []

    for part in parts:
        verts, tris = read_stl_indexed(part['file'])
        oid = part['id']
        tx, ty, tz = part['pos']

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
    print(f"Built {out_3mf} ({os.path.getsize(out_3mf)//1024} KB)")


def slice_bundle(ini_path, out_3mf, out_gcode, parts, title):
    os.makedirs(os.path.dirname(out_gcode) or '.', exist_ok=True)
    tmp_path = None
    if out_3mf is None:
        fd, tmp_path = tempfile.mkstemp(suffix='.3mf')
        os.close(fd)
        target_3mf = tmp_path
    else:
        target_3mf = out_3mf

    try:
        build_3mf(target_3mf, ini_path, parts, title)
        cmd = [
            'prusa-slicer',
            '--export-gcode',
            '--dont-arrange',
            '--load', ini_path,
            '--output', out_gcode,
            target_3mf,
        ]
        print('Running:', ' '.join(cmd))
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.stdout:
            print(res.stdout)
        if res.stderr:
            print(res.stderr, file=sys.stderr)
        if res.returncode != 0:
            sys.exit(res.returncode)
        print(f"Generated {out_gcode} ({os.path.getsize(out_gcode)//1024} KB)")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def slice_profile(prof):
    ini_path = prof['ini']
    out_dir = prof['out_dir']
    tag = prof['tag']
    pname = prof['name']
    os.makedirs(out_dir, exist_ok=True)

    # 1. All 4 parts bundled
    slice_bundle(
        ini_path,
        prof['save_all_3mf'],
        os.path.join(out_dir, f'thumbrest_{tag}.gcode'),
        PARTS_ALL,
        f'Leica M10/M11 Folding Thumbrest ({pname} - All 4 Parts)',
    )

    # 2. 3-part reprint bundle (Base B + Lever + Lock Plug)
    slice_bundle(
        ini_path,
        None,
        os.path.join(out_dir, f'thumbrest_{tag}_plate_lever_plug.gcode'),
        PARTS_PLATE_LEVER_PLUG,
        f'Leica M10/M11 Folding Thumbrest ({pname} - Base B + Lever + Lock Plug)',
    )

    # 3. Individual single-part G-code files (each centered on the MK4 bed)
    for stl_file, base_name, overrides, label in SINGLE_PARTS:
        part = [{
            'id': 1,
            'file': stl_file,
            'pos': BED_CENTER,
            'overrides': overrides,
        }]
        slice_bundle(
            ini_path,
            None,
            os.path.join(out_dir, f'{base_name}_{tag}.gcode'),
            part,
            f'Leica M10/M11 Folding Thumbrest ({pname} - {label})',
        )


def main():
    filters = [a.lower() for a in sys.argv[1:]]
    for prof in PROFILES:
        if filters and not any(f in prof['tag'].lower() or f in prof['out_dir'].lower() for f in filters):
            continue
        slice_profile(prof)


if __name__ == '__main__':
    main()


