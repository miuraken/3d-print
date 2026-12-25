#!/usr/bin/env python3
"""
Generate a standalone, zero-dependency WebGL2 3D STL viewer (index.html)
embedding all 7 print-oriented STL parts for filmscan_micronikkor55.

Features:
  - Single-part inspection (7 parts) with dimensions, triangle count, notes, and STL download
  - holder1 Split Assembly view with Explode slider (holder1_frame + holder1_filmplate + optional tube)
  - Full Prusa MK4 250x210 mm build plate layout preview (all 7 parts)
  - Orbit / Pan / Zoom, camera presets (Iso/Top/Bottom/Front/Side), X-Ray translucency & grid
"""

import base64
import json
import math
import os
import struct

STL_DIR = os.path.join('..', 'filmscan-nikkor55', 'shiura')

PARTS = [
    {
        'id': 'holder1_frame',
        'file': 'holder1_frame.stl',
        'dir': '.',
        'label': 'holder1_frame.stl',
        'ja': 'ホルダー1 外枠（分割・通常向き）',
        'note': '底板1.5mm厚・Ø2.2mmバカ穴×4・Ø5mm位置決めボス×2。サポート不要。',
        'color': [0.34, 0.62, 0.92],
        'rot_x': 0.0,
        'plate_pos': [52.0, 50.0, 0.0],
    },
    {
        'id': 'holder1_filmplate',
        'file': 'holder1_filmplate.stl',
        'dir': '.',
        'label': 'holder1_filmplate.stl',
        'ja': 'ホルダー1 フィルム面プレート（分割・反転）',
        'note': 'フィルム接触面(Z=0)をビルドプレートに密着造形。M2下穴Ø1.55×深3mm。',
        'color': [0.92, 0.44, 0.36],
        'rot_x': 0.0,
        'plate_pos': [132.0, 106.0, 0.0],
    },
    {
        'id': 'holder2',
        'file': 'holder2.stl',
        'dir': STL_DIR,
        'label': 'holder2.stl',
        'ja': 'ホルダー2（フィルム押さえ）',
        'note': '天面アイロニング有効。サポート不要。',
        'color': [0.32, 0.78, 0.60],
        'rot_x': 0.0,
        'plate_pos': [132.0, 46.0, 0.0],
    },
    {
        'id': 'tube',
        'file': 'tube-for-nikkor55mm.stl',
        'dir': STL_DIR,
        'label': 'tube-for-nikkor55mm.stl',
        'ja': 'チューブ（Micro-Nikkor 55mm 用）',
        'note': '先端52mmフィルターねじ（ピッチ0.75mm）。0.12mm積層・サポート不要。',
        'color': [0.83, 0.67, 0.36],
        'rot_x': 0.0,
        'plate_pos': [145.0, 162.0, 0.0],
    },
    {
        'id': 'locknut',
        'file': 'locknut-for-nikkor55mm.stl',
        'dir': STL_DIR,
        'label': 'locknut-for-nikkor55mm.stl',
        'ja': 'ロックナット（52mm）',
        'note': '角度固定用ロックナット。0.12mm積層で52mmねじを精密出力。',
        'color': [0.73, 0.56, 0.88],
        'rot_x': 0.0,
        'plate_pos': [206.0, 46.0, 0.0],
    },
    {
        'id': 'cap',
        'file': 'cap.stl',
        'dir': STL_DIR,
        'label': 'cap.stl',
        'ja': '遮光キャップ（平面接地向き）',
        'note': 'X軸回りに-84.567°回転して1,036mm²平面をベッド接地。サポート不要。',
        'color': [0.90, 0.60, 0.34],
        'rot_x': -84.5668,
        'plate_pos': [206.0, 112.0, 0.0],
    },
    {
        'id': 'ratainer',
        'file': 'ratainer.stl',
        'dir': STL_DIR,
        'label': 'ratainer.stl',
        'ja': 'リテーナー',
        'note': '4mmアウターブリム設定。サポート不要。',
        'color': [0.46, 0.76, 0.84],
        'rot_x': 0.0,
        'plate_pos': [52.0, 148.0, 0.0],
    },
]


def load_oriented_stl(path, rot_x_deg=0.0):
    """Read binary STL, apply optional X rotation, center XY and put minZ=0, return new binary STL bytes + stats."""
    with open(path, 'rb') as f:
        raw = f.read()
    count = struct.unpack('<I', raw[80:84])[0]
    rad = math.radians(rot_x_deg)
    c, s = math.cos(rad), math.sin(rad)

    tris = []
    for i in range(count):
        off = 84 + i * 50
        d = struct.unpack('<12fH', raw[off:off + 50])
        pts = []
        for k in (3, 6, 9):
            x, y, z = d[k], d[k + 1], d[k + 2]
            if rot_x_deg != 0.0:
                y, z = y * c - z * s, y * s + z * c
            pts.append((x, y, z))
        tris.append(pts)

    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    minz = min(zs)
    dims = [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)]

    # Pack print-oriented binary STL (centered XY, Z>=0)
    out = bytearray(80)
    out[:24] = b'filmscan_micronikkor55  '
    out.extend(struct.pack('<I', count))
    for v1, v2, v3 in tris:
        p1 = (v1[0] - cx, v1[1] - cy, v1[2] - minz)
        p2 = (v2[0] - cx, v2[1] - cy, v2[2] - minz)
        p3 = (v3[0] - cx, v3[1] - cy, v3[2] - minz)
        ax, ay, az = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
        bx, by, bz = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        out.extend(struct.pack(
            '<12fH',
            nx / ln, ny / ln, nz / ln,
            p1[0], p1[1], p1[2],
            p2[0], p2[1], p2[2],
            p3[0], p3[1], p3[2],
            0,
        ))
    return bytes(out), count, dims, [round(cx, 3), round(cy, 3), round(minz, 3)]


def build_html():
    part_payload = []
    for p in PARTS:
        stl_path = os.path.join(p['dir'], p['file'])
        stl_bytes, tri_count, dims, orig_offset = load_oriented_stl(stl_path, p['rot_x'])
        part_payload.append({
            'id': p['id'],
            'file': p['file'],
            'label': p['label'],
            'ja': p['ja'],
            'note': p['note'],
            'color': p['color'],
            'platePos': p['plate_pos'],
            'dims': dims,
            'tris': tri_count,
            'origOffset': orig_offset,
            'stlB64': base64.b64encode(stl_bytes).decode('ascii'),
        })

    parts_json = json.dumps(part_payload, ensure_ascii=False)

    return f'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>35mm Film Digitize Adapter (Micro-Nikkor 55mm) 3D STL ビューアー</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #0f1115;
    --panel: #171b23;
    --card: #1e2430;
    --border: #2a3242;
    --text: #eef2f7;
    --muted: #98a2b3;
    --accent: #d4a656;
    --accent-bg: rgba(212, 166, 86, 0.14);
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; height: 100%;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Segoe UI", sans-serif;
    overflow: hidden;
  }}
  .app {{
    display: grid;
    grid-template-columns: 1fr 340px;
    height: 100vh;
  }}
  @media (max-width: 860px) {{
    .app {{ grid-template-columns: 1fr; grid-template-rows: 1fr 46vh; }}
  }}
  .viewport {{
    position: relative;
    width: 100%; height: 100%;
    background: radial-gradient(circle at 50% 45%, #1c2230 0%, #0c0e13 100%);
  }}
  canvas {{
    display: block; width: 100%; height: 100%;
    cursor: grab; touch-action: none;
  }}
  canvas:active {{ cursor: grabbing; }}
  .hud-top {{
    position: absolute; top: 14px; left: 14px; right: 14px;
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
    pointer-events: none;
  }}
  .badge {{
    background: rgba(23, 27, 35, 0.86);
    backdrop-filter: blur(8px);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 12px;
    pointer-events: auto;
  }}
  .badge strong {{ color: var(--accent); }}
  .hud-bottom {{
    position: absolute; bottom: 14px; left: 14px;
    font-size: 11px; color: var(--muted);
    background: rgba(15, 17, 21, 0.78);
    padding: 5px 10px; border-radius: 6px;
    border: 1px solid var(--border);
    pointer-events: none;
  }}
  .sidebar {{
    background: var(--panel);
    border-left: 1px solid var(--border);
    padding: 16px;
    overflow-y: auto;
    display: flex; flex-direction: column; gap: 14px;
  }}
  h1 {{ margin: 0; font-size: 15px; font-weight: 700; line-height: 1.35; }}
  .sub {{ margin: 3px 0 0; font-size: 11.5px; color: var(--muted); }}
  .tabs {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;
  }}
  .tab {{
    background: var(--card); border: 1px solid var(--border);
    color: var(--muted); border-radius: 8px; padding: 7px 4px;
    font-size: 11.5px; font-weight: 600; cursor: pointer;
    transition: all 0.15s;
  }}
  .tab:hover {{ color: var(--text); border-color: #3f4b61; }}
  .tab.active {{
    background: var(--accent-bg); border-color: var(--accent); color: var(--accent);
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 11px 12px;
    display: flex; flex-direction: column; gap: 8px;
  }}
  .card-title {{
    font-size: 11px; font-weight: 700; letter-spacing: 0.04em;
    color: var(--muted); text-transform: uppercase;
  }}
  .part-list {{
    display: flex; flex-direction: column; gap: 5px;
  }}
  .part-btn {{
    display: flex; align-items: center; gap: 9px;
    width: 100%; text-align: left;
    background: rgba(255,255,255,0.02); border: 1px solid transparent;
    border-radius: 8px; padding: 7px 9px; cursor: pointer;
    color: var(--text); transition: all 0.12s;
  }}
  .part-btn:hover {{ background: rgba(255,255,255,0.05); border-color: var(--border); }}
  .part-btn.active {{ background: var(--accent-bg); border-color: var(--accent); }}
  .swatch {{
    width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0;
  }}
  .part-meta {{ display: flex; flex-direction: column; min-width: 0; }}
  .part-name {{ font-size: 12px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .part-dims {{ font-size: 10.5px; color: var(--muted); font-variant-numeric: tabular-nums; }}
  .cam-grid {{
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 5px;
  }}
  .btn {{
    background: rgba(255,255,255,0.04); border: 1px solid var(--border);
    color: var(--text); border-radius: 7px; padding: 6px 8px;
    font-size: 11.5px; cursor: pointer; transition: all 0.12s;
  }}
  .btn:hover {{ background: rgba(255,255,255,0.09); border-color: #4a5770; }}
  .btn.active {{ background: var(--accent-bg); border-color: var(--accent); color: var(--accent); }}
  .btn-primary {{
    background: var(--accent); color: #111; border-color: var(--accent); font-weight: 700;
  }}
  .btn-primary:hover {{ background: #e3b868; }}
  .row {{ display: flex; gap: 6px; align-items: center; justify-content: space-between; }}
  .note {{ font-size: 11.5px; color: #cbd5e1; line-height: 1.5; }}
  input[type="range"] {{ width: 100%; accent-color: var(--accent); }}
  label.chk {{ display: flex; align-items: center; gap: 7px; font-size: 12px; cursor: pointer; }}
  .hidden {{ display: none !important; }}
</style>
</head>
<body>
<div class="app">
  <div class="viewport">
    <canvas id="gl"></canvas>
    <div class="hud-top">
      <div class="badge" id="hudTitle"><strong>holder1_frame.stl</strong></div>
      <div class="badge" id="hudDims">70.0 × 69.8 × 12.0 mm</div>
    </div>
    <div class="hud-bottom">左ドラッグ: 回転 ／ 右ドラッグ(Shift+ドラッグ): 移動 ／ ホイール: 拡大縮小</div>
  </div>

  <aside class="sidebar">
    <div>
      <h1>35mm Film Digitize Adapter</h1>
      <p class="sub">Micro-Nikkor 55mm / Prusa MK4 PLA 造形用 STL プレビュー</p>
    </div>

    <div class="tabs">
      <button class="tab active" data-mode="single">個別パーツ</button>
      <button class="tab" data-mode="assembly">holder1 組立</button>
      <button class="tab" data-mode="plate">MK4 配置</button>
    </div>

    <div class="card" id="partCard">
      <div class="card-title">パーツ選択（7 点）</div>
      <div class="part-list" id="partList"></div>
    </div>

    <div class="card hidden" id="assemblyCard">
      <div class="card-title">holder1 分割・共締めシミュレーション</div>
      <div class="row">
        <span style="font-size:12px;">展開距離（Z軸）</span>
        <strong id="explodeVal" style="font-size:12px;color:var(--accent);">8.0 mm</strong>
      </div>
      <input type="range" id="explodeRange" min="0" max="28" step="0.5" value="8">
      <label class="chk"><input type="checkbox" id="showTubeChk" checked> チューブ (tube-for-nikkor55mm) も表示</label>
      <div class="note">
        4 本の M2×6mm ネジがチューブ (Ø2.2) → 外枠底板 (1.5mm / Ø2.2) を通り、フィルム面プレート (Ø1.55 / 深さ3mm) へ直接締結されます。左右の Ø5mm ボスで XY 位置決めします。
      </div>
    </div>

    <div class="card" id="infoCard">
      <div class="card-title">パーツ詳細</div>
      <div class="note" id="partNote"></div>
      <button class="btn btn-primary" id="downloadBtn">選択中の STL をダウンロード</button>
    </div>

    <div class="card">
      <div class="card-title">カメラ視点・表示</div>
      <div class="cam-grid">
        <button class="btn" data-cam="iso">斜め</button>
        <button class="btn" data-cam="top">上面</button>
        <button class="btn" data-cam="bottom">底面</button>
        <button class="btn" data-cam="front">正面</button>
        <button class="btn" data-cam="side">側面</button>
      </div>
      <div class="row" style="margin-top:4px;">
        <label class="chk"><input type="checkbox" id="xrayChk"> 半透明 (X-Ray)</label>
        <label class="chk"><input type="checkbox" id="gridChk" checked> グリッド表示</label>
      </div>
    </div>
  </aside>
</div>

<script>
const PARTS = {parts_json};

// Decode base64 binary STL -> interleaved [nx,ny,nz, x,y,z] Float32Array
function decodeSTL(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const dv = new DataView(bytes.buffer);
  const count = dv.getUint32(80, true);
  const out = new Float32Array(count * 18);
  for (let i = 0; i < count; i++) {{
    const off = 84 + i * 50;
    const nx = dv.getFloat32(off, true);
    const ny = dv.getFloat32(off + 4, true);
    const nz = dv.getFloat32(off + 8, true);
    for (let k = 0; k < 3; k++) {{
      const base = i * 18 + k * 6;
      const voff = off + 12 + k * 12;
      out[base] = nx; out[base + 1] = ny; out[base + 2] = nz;
      out[base + 3] = dv.getFloat32(voff, true);
      out[base + 4] = dv.getFloat32(voff + 4, true);
      out[base + 5] = dv.getFloat32(voff + 8, true);
    }}
  }}
  return {{ data: out, verts: count * 3, bytes }};
}}

// Minimal 4x4 matrix math (column-major)
function mat4Identity() {{ return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]); }}
function mat4Mul(a, b) {{
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++)
    for (let r = 0; r < 4; r++)
      o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3];
  return o;
}}
function mat4Translate(x, y, z) {{
  const m = mat4Identity(); m[12]=x; m[13]=y; m[14]=z; return m;
}}
function mat4RotateX(rad) {{
  const c = Math.cos(rad), s = Math.sin(rad);
  return new Float32Array([1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]);
}}
function mat4Perspective(fovy, aspect, near, far) {{
  const f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far);
  return new Float32Array([f/aspect,0,0,0, 0,f,0,0, 0,0,(far+near)*nf,-1, 0,0,2*far*near*nf,0]);
}}
function mat4LookAt(eye, target, up) {{
  let zx=eye[0]-target[0], zy=eye[1]-target[1], zz=eye[2]-target[2];
  let zl = Math.hypot(zx,zy,zz) || 1; zx/=zl; zy/=zl; zz/=zl;
  let xx = up[1]*zz - up[2]*zy, xy = up[2]*zx - up[0]*zz, xz = up[0]*zy - up[1]*zx;
  let xl = Math.hypot(xx,xy,xz) || 1; xx/=xl; xy/=xl; xz/=xl;
  let yx = zy*xz - zz*xy, yy = zz*xx - zx*xz, yz = zx*xy - zy*xx;
  return new Float32Array([
    xx, yx, zx, 0,
    xy, yy, zy, 0,
    xz, yz, zz, 0,
    -(xx*eye[0]+xy*eye[1]+xz*eye[2]),
    -(yx*eye[0]+yy*eye[1]+yz*eye[2]),
    -(zx*eye[0]+zy*eye[1]+zz*eye[2]),
    1
  ]);
}}

const canvas = document.getElementById('gl');
const gl = canvas.getContext('webgl2', {{ antialias: true, alpha: false }});
if (!gl) {{ alert('WebGL2 が利用できません'); }}

function compile(type, src) {{
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
  return sh;
}}
function createProg(vs, fs) {{
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl.VERTEX_SHADER, vs));
  gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}}

const meshProg = createProg(`#version 300 es
layout(location=0) in vec3 aNorm;
layout(location=1) in vec3 aPos;
uniform mat4 uMVP;
uniform mat4 uModel;
out vec3 vNorm;
out vec3 vWorldPos;
void main() {{
  vec4 wp = uModel * vec4(aPos, 1.0);
  vWorldPos = wp.xyz;
  vNorm = normalize(mat3(uModel) * aNorm);
  gl_Position = uMVP * wp;
}}`, `#version 300 es
precision highp float;
in vec3 vNorm;
in vec3 vWorldPos;
uniform vec3 uColor;
uniform float uAlpha;
uniform vec3 uEye;
out vec4 fragColor;
void main() {{
  vec3 n = normalize(vNorm);
  if (!gl_FrontFacing) n = -n;
  vec3 v = normalize(uEye - vWorldPos);
  vec3 l1 = normalize(vec3(0.55, 0.45, 0.85));
  vec3 l2 = normalize(vec3(-0.7, -0.5, 0.35));
  vec3 l3 = normalize(vec3(0.0, 0.2, -0.9));
  float d1 = max(dot(n, l1), 0.0);
  float d2 = max(dot(n, l2), 0.0) * 0.45;
  float d3 = max(dot(n, l3), 0.0) * 0.25;
  vec3 h = normalize(l1 + v);
  float spec = pow(max(dot(n, h), 0.0), 42.0) * 0.28;
  float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0) * 0.14;
  vec3 col = uColor * (0.28 + 0.65 * d1 + d2 + d3) + vec3(spec + rim);
  fragColor = vec4(col, uAlpha);
}}`);

const lineProg = createProg(`#version 300 es
layout(location=0) in vec3 aPos;
uniform mat4 uVP;
void main() {{ gl_Position = uVP * vec4(aPos, 1.0); }}`, `#version 300 es
precision highp float;
uniform vec4 uColor;
out vec4 fragColor;
void main() {{ fragColor = uColor; }}`);

// Upload all STL meshes
const meshes = {{}};
for (const p of PARTS) {{
  const dec = decodeSTL(p.stlB64);
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, dec.data, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
  gl.bindVertexArray(null);
  meshes[p.id] = {{ ...p, vao, verts: dec.verts, bytes: dec.bytes }};
}}

function makeGrid(x0, x1, y0, y1, step) {{
  const pts = [];
  for (let x = x0; x <= x1 + 1e-4; x += step) {{ pts.push(x, y0, 0, x, y1, 0); }}
  for (let y = y0; y <= y1 + 1e-4; y += step) {{ pts.push(x0, y, 0, x1, y, 0); }}
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pts), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  gl.bindVertexArray(null);
  return {{ vao, count: pts.length / 3 }};
}}

const singleGrid = makeGrid(-60, 60, -60, 60, 10);
const plateGrid = makeGrid(0, 250, 0, 210, 10);

// State
let mode = 'single'; // 'single' | 'assembly' | 'plate'
let activePartId = 'holder1_frame';
let explode = 8.0;
let showTube = true;
let xray = false;
let showGrid = true;

let cam = {{ yaw: -0.65, pitch: 0.55, dist: 120, target: [0, 0, 10] }};

function setCamPreset(preset) {{
  if (mode === 'plate') {{
    cam.target = [125, 105, 10];
    cam.dist = 330;
  }} else if (mode === 'assembly') {{
    cam.target = [0, 5, showTube ? -12 : 6];
    cam.dist = showTube ? 175 : 130;
  }} else {{
    const m = meshes[activePartId];
    cam.target = [0, 0, m.dims[2] * 0.5];
    cam.dist = Math.max(m.dims[0], m.dims[1], m.dims[2]) * 1.95;
  }}
  if (preset === 'iso') {{ cam.yaw = -0.65; cam.pitch = 0.52; }}
  else if (preset === 'top') {{ cam.yaw = 0.0; cam.pitch = 1.54; }}
  else if (preset === 'bottom') {{ cam.yaw = 0.0; cam.pitch = -1.54; }}
  else if (preset === 'front') {{ cam.yaw = 0.0; cam.pitch = 0.02; }}
  else if (preset === 'side') {{ cam.yaw = 1.57; cam.pitch = 0.02; }}
}}

// Build UI
const partList = document.getElementById('partList');
for (const p of PARTS) {{
  const btn = document.createElement('button');
  btn.className = 'part-btn' + (p.id === activePartId ? ' active' : '');
  btn.dataset.id = p.id;
  const rgb = p.color.map(v => Math.round(v * 255)).join(',');
  btn.innerHTML = `<span class="swatch" style="background:rgb(${{rgb}})"></span>
    <span class="part-meta">
      <span class="part-name">${{p.label}}</span>
      <span class="part-dims">${{p.dims[0]}} × ${{p.dims[1]}} × ${{p.dims[2]}} mm · ${{p.tris.toLocaleString()}} tris</span>
    </span>`;
  btn.onclick = () => {{
    activePartId = p.id;
    document.querySelectorAll('.part-btn').forEach(b => b.classList.toggle('active', b.dataset.id === activePartId));
    updateHUD();
    setCamPreset('iso');
  }};
  partList.appendChild(btn);
}}

function updateHUD() {{
  if (mode === 'single') {{
    const m = meshes[activePartId];
    document.getElementById('hudTitle').innerHTML = `<strong>${{m.label}}</strong> — ${{m.ja}}`;
    document.getElementById('hudDims').textContent = `${{m.dims[0]}} × ${{m.dims[1]}} × ${{m.dims[2]}} mm`;
    document.getElementById('partNote').textContent = m.note;
  }} else if (mode === 'assembly') {{
    document.getElementById('hudTitle').innerHTML = `<strong>holder1 分割・共締め組立ビュー</strong>`;
    document.getElementById('hudDims').textContent = `展開量: ${{explode.toFixed(1)}} mm`;
  }} else {{
    document.getElementById('hudTitle').innerHTML = `<strong>Prusa MK4 ビルドプレート全体</strong>（全 7 パーツ）`;
    document.getElementById('hudDims').textContent = `250 × 210 mm / 0.12mm PLA / 約 8h15m`;
  }}
}}

document.querySelectorAll('.tab').forEach(t => {{
  t.onclick = () => {{
    mode = t.dataset.mode;
    document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b === t));
    document.getElementById('partCard').classList.toggle('hidden', mode !== 'single');
    document.getElementById('infoCard').classList.toggle('hidden', mode !== 'single');
    document.getElementById('assemblyCard').classList.toggle('hidden', mode !== 'assembly');
    updateHUD();
    setCamPreset('iso');
  }};
}});

document.querySelectorAll('[data-cam]').forEach(b => b.onclick = () => setCamPreset(b.dataset.cam));
document.getElementById('xrayChk').onchange = e => xray = e.target.checked;
document.getElementById('gridChk').onchange = e => showGrid = e.target.checked;
document.getElementById('showTubeChk').onchange = e => {{ showTube = e.target.checked; setCamPreset('iso'); }};
document.getElementById('explodeRange').oninput = e => {{
  explode = parseFloat(e.target.value);
  document.getElementById('explodeVal').textContent = explode.toFixed(1) + ' mm';
  updateHUD();
}};
document.getElementById('downloadBtn').onclick = () => {{
  const m = meshes[activePartId];
  const blob = new Blob([m.bytes], {{ type: 'application/octet-stream' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = m.file;
  a.click();
  URL.revokeObjectURL(a.href);
}};

// Pointer controls
let dragMode = null, lastX = 0, lastY = 0;
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('pointerdown', e => {{
  canvas.setPointerCapture(e.pointerId);
  dragMode = (e.button === 2 || e.shiftKey) ? 'pan' : 'orbit';
  lastX = e.clientX; lastY = e.clientY;
}});
canvas.addEventListener('pointermove', e => {{
  if (!dragMode) return;
  const dx = e.clientX - lastX, dy = e.clientY - lastY;
  lastX = e.clientX; lastY = e.clientY;
  if (dragMode === 'orbit') {{
    cam.yaw -= dx * 0.008;
    cam.pitch = Math.max(-1.55, Math.min(1.55, cam.pitch + dy * 0.008));
  }} else {{
    const s = cam.dist * 0.0014;
    const rx = Math.cos(cam.yaw), ry = Math.sin(cam.yaw);
    cam.target[0] -= (dx * rx - dy * ry * Math.sin(cam.pitch)) * s;
    cam.target[1] -= (dx * ry + dy * rx * Math.sin(cam.pitch)) * s;
    cam.target[2] += dy * Math.cos(cam.pitch) * s;
  }}
}});
canvas.addEventListener('pointerup', () => dragMode = null);
canvas.addEventListener('wheel', e => {{
  e.preventDefault();
  cam.dist = Math.max(20, Math.min(700, cam.dist * (1 + e.deltaY * 0.0012)));
}}, {{ passive: false }});

function drawMesh(m, modelMat, alpha) {{
  gl.uniformMatrix4fv(gl.getUniformLocation(meshProg, 'uModel'), false, modelMat);
  gl.uniform3fv(gl.getUniformLocation(meshProg, 'uColor'), m.color);
  gl.uniform1f(gl.getUniformLocation(meshProg, 'uAlpha'), alpha);
  gl.bindVertexArray(m.vao);
  gl.drawArrays(gl.TRIANGLES, 0, m.verts);
}}

function render() {{
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.floor(canvas.clientWidth * dpr);
  const h = Math.floor(canvas.clientHeight * dpr);
  if (canvas.width !== w || canvas.height !== h) {{ canvas.width = w; canvas.height = h; }}
  gl.viewport(0, 0, w, h);
  gl.clearColor(0.06, 0.07, 0.095, 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);

  const eye = [
    cam.target[0] + cam.dist * Math.cos(cam.pitch) * Math.sin(cam.yaw),
    cam.target[1] - cam.dist * Math.cos(cam.pitch) * Math.cos(cam.yaw),
    cam.target[2] + cam.dist * Math.sin(cam.pitch),
  ];
  const proj = mat4Perspective(40 * Math.PI / 180, w / Math.max(h, 1), 1.0, 2000.0);
  const view = mat4LookAt(eye, cam.target, [0, 0, 1]);
  const vp = mat4Mul(proj, view);

  if (showGrid) {{
    gl.useProgram(lineProg);
    gl.uniformMatrix4fv(gl.getUniformLocation(lineProg, 'uVP'), false, vp);
    gl.uniform4f(gl.getUniformLocation(lineProg, 'uColor'), 0.25, 0.30, 0.40, 0.65);
    const g = (mode === 'plate') ? plateGrid : singleGrid;
    gl.bindVertexArray(g.vao);
    gl.drawArrays(gl.LINES, 0, g.count);
  }}

  gl.useProgram(meshProg);
  gl.uniformMatrix4fv(gl.getUniformLocation(meshProg, 'uMVP'), false, vp);
  gl.uniform3fv(gl.getUniformLocation(meshProg, 'uEye'), eye);

  const alpha = xray ? 0.45 : 1.0;
  if (xray) {{
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
  }} else {{
    gl.disable(gl.BLEND);
    gl.depthMask(true);
  }}

  if (mode === 'single') {{
    drawMesh(meshes[activePartId], mat4Identity(), alpha);
  }} else if (mode === 'plate') {{
    for (const p of PARTS) {{
      const m = meshes[p.id];
      drawMesh(m, mat4Translate(m.platePos[0], m.platePos[1], m.platePos[2]), alpha);
    }}
  }} else if (mode === 'assembly') {{
    const fr = meshes['holder1_frame'];
    const pl = meshes['holder1_filmplate'];
    const tb = meshes['tube'];
    // Restore original XY offsets so screw holes line up exactly
    drawMesh(fr, mat4Translate(fr.origOffset[0], fr.origOffset[1], 0), alpha);
    // Flip holder1_filmplate back right-side-up (print Z=0..4.5 -> assembled Z=6.0..1.5)
    const plMat = mat4Mul(
      mat4Translate(pl.origOffset[0], -pl.origOffset[1], 6.0 + explode),
      mat4RotateX(Math.PI)
    );
    drawMesh(pl, plMat, alpha);
    if (showTube) {{
      // After 180-deg X rotation, tube screw holes (orig Y=+16/-14) map directly to Y=-16/+14, matching holder1_frame!
      const tbMat = mat4Mul(
        mat4Translate(tb.origOffset[0], -tb.origOffset[1], -explode),
        mat4RotateX(Math.PI)
      );
      drawMesh(tb, tbMat, alpha);
    }}
  }}
  gl.depthMask(true);
  requestAnimationFrame(render);
}}

updateHUD();
setCamPreset('iso');
render();
</script>
</body>
</html>
'''


def main():
    html = build_html()
    out_path = 'index.html'
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"Generated {out_path} ({os.path.getsize(out_path)//1024} KB)")


if __name__ == '__main__':
    main()
