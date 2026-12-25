#!/usr/bin/env python3
"""Generate standalone WebGL2 3D Canvas simulator (index.html) embedding the 3 Y-axis STL parts."""

import base64
import struct
from build_thumbrest import from_print_pose_v, from_print_pose_n

def stl_to_b64_floats(path, part):
    with open(path, 'rb') as f:
        raw = f.read()
    count = struct.unpack('<I', raw[80:84])[0]
    buf = bytearray()
    for i in range(count):
        off = 84 + i * 50
        nx, ny, nz, x1, y1, z1, x2, y2, z2, x3, y3, z3 = struct.unpack('<12f', raw[off:off+48])
        anx, any_, anz = from_print_pose_n(part, (nx, ny, nz))
        ax1, ay1, az1 = from_print_pose_v(part, (x1, y1, z1))
        ax2, ay2, az2 = from_print_pose_v(part, (x2, y2, z2))
        ax3, ay3, az3 = from_print_pose_v(part, (x3, y3, z3))
        buf.extend(struct.pack('<6f', anx, any_, anz, ax1, ay1, az1))
        buf.extend(struct.pack('<6f', anx, any_, anz, ax2, ay2, az2))
        buf.extend(struct.pack('<6f', anx, any_, anz, ax3, ay3, az3))
    return base64.b64encode(buf).decode('ascii'), base64.b64encode(raw).decode('ascii'), count

frame_vbo, frame_stl, frame_n = stl_to_b64_floats('thumbrest_base_frame.stl', 'frame')
plate_vbo, plate_stl, plate_n = stl_to_b64_floats('thumbrest_base_plate.stl', 'plate')
lever_vbo, lever_stl, lever_n = stl_to_b64_floats('thumbrest_lever.stl', 'lever')
plug_vbo, plug_stl, plug_n = stl_to_b64_floats('thumbrest_lock_plug.stl', 'plug')

html = f'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Leica M10/M11 折りたたみサムレスト 3D WebGL シミュレーター</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #0f1115;
    --panel: #181c24;
    --border: #2a3140;
    --text: #eef2f7;
    --muted: #98a2b3;
    --accent: #d4a656;
    --accent-hover: #e4b96b;
    --blue: #5b9bd5;
    --green: #4ec990;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    height: 100%;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Segoe UI", sans-serif;
    overflow: hidden;
  }}
  .app {{
    display: grid;
    grid-template-columns: 1fr 340px;
    height: 100vh;
  }}
  @media (max-width: 860px) {{
    .app {{ grid-template-columns: 1fr; grid-template-rows: 1fr auto; }}
    .sidebar {{ max-height: 46vh; }}
  }}
  .viewport {{
    position: relative;
    width: 100%;
    height: 100%;
    background: radial-gradient(circle at 50% 45%, #1d222d 0%, #0d0f13 100%);
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 100%;
    cursor: grab;
    touch-action: none;
  }}
  canvas:active {{ cursor: grabbing; }}
  .hud-top {{
    position: absolute;
    top: 14px;
    left: 14px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    pointer-events: none;
  }}
  .badge {{
    background: rgba(24, 28, 36, 0.85);
    backdrop-filter: blur(8px);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 12px;
    color: var(--text);
    pointer-events: auto;
  }}
  .badge strong {{ color: var(--accent); }}
  .hud-bottom {{
    position: absolute;
    bottom: 14px;
    left: 14px;
    font-size: 11px;
    color: var(--muted);
    background: rgba(15, 17, 21, 0.72);
    padding: 5px 10px;
    border-radius: 6px;
    border: 1px solid var(--border);
    pointer-events: none;
  }}
  .axis-labels {{
    position: absolute;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
  }}
  .axis-tag {{
    position: absolute;
    transform: translate(-50%, -50%);
    font-size: 11px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 4px;
    background: rgba(15, 17, 21, 0.82);
    border: 1px solid currentColor;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .sidebar {{
    background: var(--panel);
    border-left: 1px solid var(--border);
    padding: 18px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
  h1 {{
    margin: 0;
    font-size: 16px;
    font-weight: 700;
    line-height: 1.35;
  }}
  .subtitle {{
    margin: 4px 0 0;
    font-size: 12px;
    color: var(--muted);
    line-height: 1.45;
  }}
  .card {{
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .card-title {{
    font-size: 12px;
    font-weight: 600;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .val-pill {{
    color: var(--accent);
    font-variant-numeric: tabular-nums;
    font-weight: 700;
    font-size: 13px;
  }}
  .btn-row {{
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }}
  button {{
    flex: 1;
    min-width: 72px;
    padding: 7px 10px;
    border-radius: 7px;
    border: 1px solid var(--border);
    background: #222834;
    color: var(--text);
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s;
  }}
  button:hover {{
    background: #2c3444;
    border-color: #424d63;
  }}
  button.active {{
    background: rgba(212, 166, 86, 0.18);
    border-color: var(--accent);
    color: var(--accent);
  }}
  button.primary {{
    background: var(--accent);
    color: #111318;
    border-color: var(--accent);
  }}
  button.primary:hover {{
    background: var(--accent-hover);
  }}
  input[type="range"] {{
    --slider-track-size: 6px;
    --slider-thumb-size: 18px;
    --slider-track-radius: 999px;
    --slider-thumb-radius: 50%;
    --slider-track-color: #2c3444;
    --slider-fill-color: var(--accent);
    --slider-thumb-color: #f4f6f9;
    appearance: none;
    inline-size: 100%;
    block-size: 28px;
    margin: 0;
    padding: 0;
    border: 0;
    background: transparent;
    cursor: pointer;
  }}
  input[type="range"]:focus-visible {{
    outline: 2px solid var(--accent);
    outline-offset: 3px;
  }}
  input[type="range"]::-webkit-slider-runnable-track {{
    block-size: var(--slider-track-size);
    border-radius: var(--slider-track-radius);
    background: linear-gradient(
      to right,
      var(--slider-fill-color) var(--slider-pct, 0%),
      var(--slider-track-color) var(--slider-pct, 0%)
    );
  }}
  input[type="range"]::-webkit-slider-thumb {{
    -webkit-appearance: none;
    appearance: none;
    inline-size: var(--slider-thumb-size);
    block-size: var(--slider-thumb-size);
    margin-block-start: calc((var(--slider-track-size) - var(--slider-thumb-size)) / 2);
    border-radius: var(--slider-thumb-radius);
    background: var(--slider-thumb-color);
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.5);
  }}
  input[type="range"]::-moz-range-track {{
    block-size: var(--slider-track-size);
    border-radius: var(--slider-track-radius);
    background: var(--slider-track-color);
  }}
  input[type="range"]::-moz-range-progress {{
    block-size: var(--slider-track-size);
    border-radius: var(--slider-track-radius);
    background: var(--slider-fill-color);
  }}
  input[type="range"]::-moz-range-thumb {{
    inline-size: var(--slider-thumb-size);
    block-size: var(--slider-thumb-size);
    border: 0;
    border-radius: var(--slider-thumb-radius);
    background: var(--slider-thumb-color);
  }}
  .spec-list {{
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: 12px;
    display: flex;
    flex-direction: column;
    gap: 5px;
    color: var(--muted);
  }}
  .spec-list li {{
    display: flex;
    justify-content: space-between;
    gap: 8px;
  }}
  .spec-list span:last-child {{
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }}
  .legend {{
    display: flex;
    gap: 10px;
    font-size: 11px;
    color: var(--muted);
  }}
  .dot {{
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    margin-right: 4px;
    vertical-align: middle;
  }}
</style>
</head>
<body>
<div class="app">
  <div class="viewport">
    <canvas id="glcanvas"></canvas>
    <div class="axis-labels" id="axis-labels"></div>
    <div class="hud-top">
      <div class="badge">可動角: <strong id="hud-angle">0.0°</strong> / 103.0° (<span id="hud-state">収納位置ストップ</span>)</div>
      <div class="badge">2分割ベース (曲線アリ溝嵌め合い) ＋ ネジ不要バヨネット</div>
    </div>
    <div class="hud-bottom">左ドラッグ: 回転 ｜ 右ドラッグ / Shift+ドラッグ: 移動 ｜ ホイール: ズーム</div>
  </div>

  <aside class="sidebar">
    <div>
      <h1>Leica M10/M11 折りたたみサムレスト</h1>
      <p class="subtitle">ベースをフレーム(A)＋水平印刷プレート(B)に2分割し、L字座面＋2箇所の曲線アリ溝で強固に嵌合・接着できる4パーツ構成です</p>
    </div>

    <div class="card">
      <div class="card-title">
        <label for="angle-slider">レバー可動角度</label>
        <span class="val-pill" id="angle-val">0°</span>
      </div>
      <input type="range" id="angle-slider" min="-26" max="103" step="0.5" value="0">
      <div class="btn-row">
        <button id="btn-assy">組込 (-26°)</button>
        <button id="btn-fold" class="active">収納 (0°)</button>
        <button id="btn-unfold">展開 (103°)</button>
        <button id="btn-anim">往復</button>
      </div>
      <div class="btn-row">
        <button id="btn-lock" class="active">ロックパーツ接着: ON (0°〜103°)</button>
      </div>
    </div>

    <div class="card">
      <div class="card-title">
        <label for="explode-slider">分解ビュー (組立確認)</label>
        <span class="val-pill" id="explode-val">0.0 mm</span>
      </div>
      <input type="range" id="explode-slider" min="0" max="16" step="0.2" value="0">
      <div class="btn-row">
        <button id="btn-xray">ベース透過 (X-Ray)</button>
        <button id="btn-axes" class="active">XYZ軸表示</button>
        <button id="btn-reset-view">視点リセット</button>
      </div>
    </div>

    <div class="card">
      <div class="card-title">視点プリセット</div>
      <div class="btn-row">
        <button data-cam="iso">斜め全体</button>
        <button data-cam="top">上面 (0-103°)</button>
        <button data-cam="bottom">底面 (ネジ・溝)</button>
        <button data-cam="pivot">軸拡大</button>
      </div>
    </div>

    <div class="card">
      <div class="card-title">設計仕様サマリー（4パーツ分割・高強度）</div>
      <ul class="spec-list">
        <li><span>ベース分割方式</span><span>上面1枚フラット + 隠しダボ×2 (深2.4mm)</span></li>
        <li><span>棚プレート高さ</span><span>Y=-6.45〜-3.45 (厚3.0mm・ウェブ1.5mm)</span></li>
        <li><span>レバー厚 / 全高</span><span>ハブ4.2mm / 先端3.7mm (Y=-10.80)</span></li>
        <li><span>組込角度 / 可動域</span><span>-26°組込 / 0°〜103° (221°〜324°)</span></li>
        <li><span>軸 / 平行キー爪</span><span>Φ4.5(根元45°補強) / 幅2.0×厚1.30mm</span></li>
        <li><span>ストッパー円弧溝</span><span>R5.95 × W2.4mm (Φ2.2mmピン)</span></li>
        <li><span>両端クリック機構</span><span>対称板バネデテント (0°/103°無負荷)</span></li>
        <li><span>接着ロックパーツ</span><span>3軸キー段付き (高2.9mm・195°〜199.5°)</span></li>
      </ul>
      <div class="legend">
        <span><i class="dot" style="background:#4b83c3"></i>ベースA(枠)</span>
        <span><i class="dot" style="background:#7fc4eb"></i>ベースB(棚)</span>
        <span><i class="dot" style="background:#d4a656"></i>レバー</span>
        <span><i class="dot" style="background:#4ec990"></i>ロック</span>
      </div>
    </div>

    <div class="card">
      <div class="card-title">STL エクスポート (印刷用4パーツ)</div>
      <div class="btn-row">
        <button class="primary" id="dl-frame">ベースA (枠)</button>
        <button class="primary" id="dl-plate">ベースB (棚)</button>
      </div>
      <div class="btn-row">
        <button class="primary" id="dl-lever">レバー STL</button>
        <button class="primary" id="dl-plug">ロックパーツ STL</button>
      </div>
    </div>
  </aside>
</div>

<script>
const MESH_DATA = {{
  frame: {{ vbo: "{frame_vbo}", stl: "{frame_stl}", count: {frame_n} }},
  plate: {{ vbo: "{plate_vbo}", stl: "{plate_stl}", count: {plate_n} }},
  lever: {{ vbo: "{lever_vbo}", stl: "{lever_stl}", count: {lever_n} }},
  plug: {{ vbo: "{plug_vbo}", stl: "{plug_stl}", count: {plug_n} }}
}};

const PIVOT = [38.00, 0.0, 13.40];

function b64ToFloat32(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}}

function downloadSTL(b64, filename) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const blob = new Blob([bytes], {{ type: "application/octet-stream" }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}}

function mat4Identity() {{
  return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
}}
function mat4Mul(a, b) {{
  const out = new Float32Array(16);
  for (let c = 0; c < 4; c++) {{
    for (let r = 0; r < 4; r++) {{
      out[c*4+r] = a[0*4+r]*b[c*4+0] + a[1*4+r]*b[c*4+1] + a[2*4+r]*b[c*4+2] + a[3*4+r]*b[c*4+3];
    }}
  }}
  return out;
}}
function mat4Perspective(fovy, aspect, near, far) {{
  const f = 1.0 / Math.tan(fovy / 2);
  const nf = 1 / (near - far);
  return new Float32Array([
    f/aspect, 0, 0, 0,
    0, f, 0, 0,
    0, 0, (far+near)*nf, -1,
    0, 0, (2*far*near)*nf, 0
  ]);
}}
function mat4Translate(tx, ty, tz) {{
  return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, tx,ty,tz,1]);
}}
// Rotate in XZ plane: x' = x*cos - z*sin, z' = x*sin + z*cos
function mat4RotXZ(rad) {{
  const c = Math.cos(rad), s = Math.sin(rad);
  return new Float32Array([
     c, 0, s, 0,
     0, 1, 0, 0,
    -s, 0, c, 0,
     0, 0, 0, 1
  ]);
}}
function mat4LookAt(eye, target, up) {{
  let zx = eye[0]-target[0], zy = eye[1]-target[1], zz = eye[2]-target[2];
  let len = Math.hypot(zx, zy, zz) || 1;
  zx /= len; zy /= len; zz /= len;
  let xx = up[1]*zz - up[2]*zy, xy = up[2]*zx - up[0]*zz, xz = up[0]*zy - up[1]*zx;
  len = Math.hypot(xx, xy, xz) || 1;
  xx /= len; xy /= len; xz /= len;
  const yx = zy*xz - zz*xy, yy = zz*xx - zx*xz, yz = zx*xy - zy*xx;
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

const canvas = document.getElementById("glcanvas");
const gl = canvas.getContext("webgl2", {{ antialias: true, alpha: false }});
if (!gl) alert("WebGL2 が利用できません。");

const vsSrc = `#version 300 es
layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aNorm;
uniform mat4 uProj;
uniform mat4 uView;
uniform mat4 uModel;
out vec3 vNorm;
out vec3 vWorldPos;
void main() {{
  vec4 wp = uModel * vec4(aPos, 1.0);
  vWorldPos = wp.xyz;
  vNorm = mat3(uModel) * aNorm;
  gl_Position = uProj * uView * wp;
}}`;

const fsSrc = `#version 300 es
precision highp float;
in vec3 vNorm;
in vec3 vWorldPos;
uniform vec4 uColor;
uniform vec3 uCamPos;
out vec4 fragColor;
void main() {{
  vec3 N = normalize(vNorm);
  // Light from above (-Y) and rear-left
  vec3 L1 = normalize(vec3(0.35, -0.85, -0.4));
  vec3 L2 = normalize(vec3(-0.6, 0.5, 0.6));
  vec3 V = normalize(uCamPos - vWorldPos);
  float diff1 = max(dot(N, L1), 0.0);
  float diff2 = max(dot(N, L2), 0.0) * 0.45;
  vec3 H1 = normalize(L1 + V);
  float spec = pow(max(dot(N, H1), 0.0), 42.0) * 0.35;
  vec3 col = uColor.rgb * (0.28 + diff1 * 0.72 + diff2) + vec3(spec);
  fragColor = vec4(col, uColor.a);
}}`;

function compileShader(type, src) {{
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}}
const prog = gl.createProgram();
gl.attachShader(prog, compileShader(gl.VERTEX_SHADER, vsSrc));
gl.attachShader(prog, compileShader(gl.FRAGMENT_SHADER, fsSrc));
gl.linkProgram(prog);
gl.useProgram(prog);

const uProj = gl.getUniformLocation(prog, "uProj");
const uView = gl.getUniformLocation(prog, "uView");
const uModel = gl.getUniformLocation(prog, "uModel");
const uColor = gl.getUniformLocation(prog, "uColor");
const uCamPos = gl.getUniformLocation(prog, "uCamPos");

function createMeshVAO(b64) {{
  const data = b64ToFloat32(b64);
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 12);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 0);
  gl.bindVertexArray(null);
  return {{ vao, vertCount: data.length / 6 }};
}}

const meshes = {{
  frame: createMeshVAO(MESH_DATA.frame.vbo),
  plate: createMeshVAO(MESH_DATA.plate.vbo),
  lever: createMeshVAO(MESH_DATA.lever.vbo),
  plug: createMeshVAO(MESH_DATA.plug.vbo)
}};

// Unlit line shader for 3D X/Y/Z axes
const lineVs = `#version 300 es
layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aCol;
uniform mat4 uProj;
uniform mat4 uView;
out vec3 vCol;
void main() {{
  vCol = aCol;
  gl_Position = uProj * uView * vec4(aPos, 1.0);
}}`;
const lineFs = `#version 300 es
precision highp float;
in vec3 vCol;
out vec4 fragColor;
void main() {{
  fragColor = vec4(vCol, 1.0);
}}`;
const lineProg = gl.createProgram();
gl.attachShader(lineProg, compileShader(gl.VERTEX_SHADER, lineVs));
gl.attachShader(lineProg, compileShader(gl.FRAGMENT_SHADER, lineFs));
gl.linkProgram(lineProg);
const uLineProj = gl.getUniformLocation(lineProg, "uProj");
const uLineView = gl.getUniformLocation(lineProg, "uView");

// Axis geometry passing through origin (0,0,0), spanning model bounds
// +X (bright red), -X (dim red), +Y (bright green), -Y (dim green), +Z (bright blue), -Z (dim blue)
const AX = {{ xMin: -22, xMax: 64, yMin: -22, yMax: 16, zMin: -18, zMax: 30 }};
const axisVerts = new Float32Array([
  // +X
  0,0,0, 1.0,0.38,0.40,   AX.xMax,0,0, 1.0,0.38,0.40,
  // -X
  0,0,0, 0.55,0.22,0.24,  AX.xMin,0,0, 0.55,0.22,0.24,
  // +Y (downward in camera coords)
  0,0,0, 0.31,0.79,0.56,  0,AX.yMax,0, 0.31,0.79,0.56,
  // -Y (upward in camera coords)
  0,0,0, 0.18,0.48,0.34,  0,AX.yMin,0, 0.18,0.48,0.34,
  // +Z (forward)
  0,0,0, 0.36,0.61,0.88,  0,0,AX.zMax, 0.36,0.61,0.88,
  // -Z (rear)
  0,0,0, 0.20,0.35,0.52,  0,0,AX.zMin, 0.20,0.35,0.52,
]);
const axisVAO = gl.createVertexArray();
gl.bindVertexArray(axisVAO);
const axisVBO = gl.createBuffer();
gl.bindBuffer(gl.ARRAY_BUFFER, axisVBO);
gl.bufferData(gl.ARRAY_BUFFER, axisVerts, gl.STATIC_DRAW);
gl.enableVertexAttribArray(0);
gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
gl.enableVertexAttribArray(1);
gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
gl.bindVertexArray(null);

const axisEndpoints = [
  {{ label: "+X (右)", pos: [AX.xMax + 2, 0, 0], color: "#ff6b70" }},
  {{ label: "-X (左)", pos: [AX.xMin - 2, 0, 0], color: "#c4686c" }},
  {{ label: "+Y (下)", pos: [0, AX.yMax + 2, 0], color: "#4ec990" }},
  {{ label: "-Y (上)", pos: [0, AX.yMin - 2, 0], color: "#7ee0b0" }},
  {{ label: "+Z (前)", pos: [0, 0, AX.zMax + 2], color: "#68a8f0" }},
  {{ label: "-Z (後)", pos: [0, 0, AX.zMin - 2], color: "#5882b0" }},
];
const axisLabelsEl = document.getElementById("axis-labels");
const axisTagEls = axisEndpoints.map(ep => {{
  const el = document.createElement("div");
  el.className = "axis-tag";
  el.textContent = ep.label;
  el.style.color = ep.color;
  axisLabelsEl.appendChild(el);
  return el;
}});

function projectToScreen(p, vpMat, w, h) {{
  const x = vpMat[0]*p[0] + vpMat[4]*p[1] + vpMat[8]*p[2] + vpMat[12];
  const y = vpMat[1]*p[0] + vpMat[5]*p[1] + vpMat[9]*p[2] + vpMat[13];
  const z = vpMat[2]*p[0] + vpMat[6]*p[1] + vpMat[10]*p[2] + vpMat[14];
  const cw = vpMat[3]*p[0] + vpMat[7]*p[1] + vpMat[11]*p[2] + vpMat[15];
  if (cw <= 0.001) return null;
  const ndcX = x / cw, ndcY = y / cw, ndcZ = z / cw;
  if (ndcZ < -1 || ndcZ > 1) return null;
  return [(ndcX * 0.5 + 0.5) * w, (0.5 - ndcY * 0.5) * h];
}}

// Camera orbit state (-Y is UP, -Z is rear camera-viewer side)
let cam = {{ yaw: 0.45, pitch: 0.65, dist: 76, target: [26, -4, 8] }};
let state = {{ angle: 0, explode: 0, xray: false, showAxes: true, lockInstalled: true, animating: false, animDir: 1 }};

function setCamPreset(name) {{
  if (name === "iso")    cam = {{ yaw: 0.45, pitch: 0.65, dist: 76, target: [26, -4, 8] }};
  if (name === "top")    cam = {{ yaw: 0.0,  pitch: 1.52, dist: 72, target: [26, -5, 8] }};
  if (name === "bottom") cam = {{ yaw: 0.0,  pitch: -1.48, dist: 48, target: [36, -4, 10] }};
  if (name === "pivot")  cam = {{ yaw: 0.35, pitch: 0.55, dist: 28, target: [38.0, -6.0, 13.4] }};
}}

let dragging = false, panMode = false, lastX = 0, lastY = 0;
canvas.addEventListener("pointerdown", e => {{
  dragging = true;
  panMode = e.button === 2 || e.shiftKey;
  lastX = e.clientX; lastY = e.clientY;
  canvas.setPointerCapture(e.pointerId);
}});
canvas.addEventListener("pointermove", e => {{
  if (!dragging) return;
  const dx = e.clientX - lastX, dy = e.clientY - lastY;
  lastX = e.clientX; lastY = e.clientY;
  if (panMode) {{
    const s = cam.dist * 0.002;
    cam.target[0] -= Math.cos(cam.yaw) * dx * s;
    cam.target[2] -= Math.sin(cam.yaw) * dx * s;
    cam.target[1] -= dy * s;
  }} else {{
    cam.yaw += dx * 0.007;
    cam.pitch = Math.max(-1.53, Math.min(1.53, cam.pitch + dy * 0.007));
  }}
}});
canvas.addEventListener("pointerup", () => dragging = false);
canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("wheel", e => {{
  e.preventDefault();
  cam.dist = Math.max(14, Math.min(180, cam.dist * (1 + e.deltaY * 0.001)));
}}, {{ passive: false }});

const angleSlider = document.getElementById("angle-slider");
const explodeSlider = document.getElementById("explode-slider");
const angleVal = document.getElementById("angle-val");
const explodeVal = document.getElementById("explode-val");
const hudAngle = document.getElementById("hud-angle");
const hudState = document.getElementById("hud-state");

function syncRangeVisual(el) {{
  const min = parseFloat(el.min), max = parseFloat(el.max), val = parseFloat(el.value);
  const pct = ((val - min) / (max - min)) * 100;
  el.style.setProperty("--slider-pct", pct + "%");
}}

const MIN_ASSY_ANGLE = -26;
const MAX_ANGLE = 103;
function updateAngleUI() {{
  if (state.lockInstalled && state.angle < 0) state.angle = 0;
  const a = state.angle;
  angleSlider.min = state.lockInstalled ? 0 : MIN_ASSY_ANGLE;
  angleSlider.value = a;
  syncRangeVisual(angleSlider);
  angleVal.textContent = a.toFixed(1) + "°";
  hudAngle.textContent = a.toFixed(1) + "°";
  if (a <= MIN_ASSY_ANGLE + 0.1) hudState.textContent = "組込・着脱位置 (-26°: 切り欠き一致)";
  else if (a < -0.1) hudState.textContent = "組込ゾーン (ロック未接着)";
  else if (a <= 0.1) hudState.textContent = "収納位置ストップ (0°)";
  else if (a >= MAX_ANGLE - 0.1) hudState.textContent = "展開位置ストップ (103°)";
  else hudState.textContent = "可動中 (バヨネットロック状態)";
  document.getElementById("btn-assy").classList.toggle("active", a <= MIN_ASSY_ANGLE + 0.1);
  document.getElementById("btn-fold").classList.toggle("active", Math.abs(a) <= 0.1);
  document.getElementById("btn-unfold").classList.toggle("active", a >= MAX_ANGLE - 0.1);
}}

angleSlider.addEventListener("input", () => {{
  state.animating = false;
  document.getElementById("btn-anim").classList.remove("active");
  state.angle = parseFloat(angleSlider.value);
  updateAngleUI();
}});
explodeSlider.addEventListener("input", () => {{
  state.explode = parseFloat(explodeSlider.value);
  syncRangeVisual(explodeSlider);
  explodeVal.textContent = state.explode.toFixed(1) + " mm";
}});

document.getElementById("btn-assy").addEventListener("click", () => {{
  state.animating = false;
  state.lockInstalled = false;
  const lockBtn = document.getElementById("btn-lock");
  lockBtn.classList.remove("active");
  lockBtn.textContent = "ロックパーツ接着: OFF (-26°着脱可)";
  state.angle = MIN_ASSY_ANGLE;
  updateAngleUI();
}});
document.getElementById("btn-fold").addEventListener("click", () => {{
  state.animating = false; state.angle = 0; updateAngleUI();
}});
document.getElementById("btn-unfold").addEventListener("click", () => {{
  state.animating = false; state.angle = MAX_ANGLE; updateAngleUI();
}});
document.getElementById("btn-lock").addEventListener("click", (e) => {{
  state.lockInstalled = !state.lockInstalled;
  e.target.classList.toggle("active", state.lockInstalled);
  e.target.textContent = state.lockInstalled ? "ロックパーツ接着: ON (0°〜103°)" : "ロックパーツ接着: OFF (-26°着脱可)";
  updateAngleUI();
}});
document.getElementById("btn-anim").addEventListener("click", (e) => {{
  state.animating = !state.animating;
  e.target.classList.toggle("active", state.animating);
}});
document.getElementById("btn-xray").addEventListener("click", (e) => {{
  state.xray = !state.xray;
  e.target.classList.toggle("active", state.xray);
}});
document.getElementById("btn-axes").addEventListener("click", (e) => {{
  state.showAxes = !state.showAxes;
  e.target.classList.toggle("active", state.showAxes);
  axisLabelsEl.style.display = state.showAxes ? "" : "none";
}});
document.getElementById("btn-reset-view").addEventListener("click", () => setCamPreset("iso"));
document.querySelectorAll("[data-cam]").forEach(btn => {{
  btn.addEventListener("click", () => setCamPreset(btn.dataset.cam));
}});

document.getElementById("dl-frame").addEventListener("click", () => downloadSTL(MESH_DATA.frame.stl, "thumbrest_base_frame.stl"));
document.getElementById("dl-plate").addEventListener("click", () => downloadSTL(MESH_DATA.plate.stl, "thumbrest_base_plate.stl"));
document.getElementById("dl-lever").addEventListener("click", () => downloadSTL(MESH_DATA.lever.stl, "thumbrest_lever.stl"));
document.getElementById("dl-plug").addEventListener("click", () => downloadSTL(MESH_DATA.plug.stl, "thumbrest_lock_plug.stl"));

syncRangeVisual(angleSlider);
syncRangeVisual(explodeSlider);
updateAngleUI();

function resize() {{
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = canvas.clientWidth * dpr, h = canvas.clientHeight * dpr;
  if (canvas.width !== w || canvas.height !== h) {{
    canvas.width = w; canvas.height = h;
  }}
  gl.viewport(0, 0, canvas.width, canvas.height);
}}

function render() {{
  resize();
  if (state.animating) {{
    state.angle += state.animDir * 0.9;
    if (state.angle >= MAX_ANGLE) {{ state.angle = MAX_ANGLE; state.animDir = -1; }}
    if (state.angle <= 0) {{ state.angle = 0; state.animDir = 1; }}
    updateAngleUI();
  }}

  gl.clearColor(0.06, 0.07, 0.09, 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);

  // -Y is UP, -Z is rear camera side
  const eye = [
    cam.target[0] + cam.dist * Math.cos(cam.pitch) * Math.sin(cam.yaw),
    cam.target[1] - cam.dist * Math.sin(cam.pitch),
    cam.target[2] - cam.dist * Math.cos(cam.pitch) * Math.cos(cam.yaw)
  ];
  const proj = mat4Perspective(Math.PI / 4, canvas.width / canvas.height, 0.5, 450);
  const view = mat4LookAt(eye, cam.target, [0, -1, 0]);

  gl.useProgram(prog);
  gl.uniformMatrix4fv(uProj, false, proj);
  gl.uniformMatrix4fv(uView, false, view);
  gl.uniform3fv(uCamPos, eye);

  // Part B (Pivot Plate) lifts upward (-Y) by 0.50*explode; Lever lifts by 1.25*explode; Plug drops downward (+Y) by 0.60*explode
  const plateModel = mat4Translate(0, -state.explode * 0.50, 0);
  const rad = state.angle * Math.PI / 180;
  const leverModel = mat4Mul(
    mat4Translate(PIVOT[0], -state.explode * 1.25, PIVOT[2]),
    mat4Mul(mat4RotXZ(rad), mat4Translate(-PIVOT[0], 0, -PIVOT[2]))
  );
  const plugModel = mat4Translate(0, state.explode * 0.60, 0);

  gl.disable(gl.BLEND);
  gl.depthMask(true);

  gl.uniformMatrix4fv(uModel, false, leverModel);
  gl.uniform4f(uColor, 0.83, 0.65, 0.34, 1.0);
  gl.bindVertexArray(meshes.lever.vao);
  gl.drawArrays(gl.TRIANGLES, 0, meshes.lever.vertCount);

  if (state.lockInstalled) {{
    gl.uniformMatrix4fv(uModel, false, plugModel);
    gl.uniform4f(uColor, 0.30, 0.79, 0.56, 1.0);
    gl.bindVertexArray(meshes.plug.vao);
    gl.drawArrays(gl.TRIANGLES, 0, meshes.plug.vertCount);
  }}

  if (state.xray) {{
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    gl.uniform4f(uColor, 0.29, 0.51, 0.76, 0.40);
  }} else {{
    gl.uniform4f(uColor, 0.29, 0.51, 0.76, 1.0);
  }}
  gl.uniformMatrix4fv(uModel, false, mat4Identity());
  gl.bindVertexArray(meshes.frame.vao);
  gl.drawArrays(gl.TRIANGLES, 0, meshes.frame.vertCount);

  gl.uniform4f(uColor, 0.50, 0.77, 0.92, state.xray ? 0.38 : 1.0);
  gl.uniformMatrix4fv(uModel, false, plateModel);
  gl.bindVertexArray(meshes.plate.vao);
  gl.drawArrays(gl.TRIANGLES, 0, meshes.plate.vertCount);

  gl.depthMask(true);
  gl.disable(gl.BLEND);

  if (state.showAxes) {{
    gl.useProgram(lineProg);
    gl.uniformMatrix4fv(uLineProj, false, proj);
    gl.uniformMatrix4fv(uLineView, false, view);
    gl.bindVertexArray(axisVAO);
    gl.drawArrays(gl.LINES, 0, 12);

    const vp = mat4Mul(proj, view);
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    axisEndpoints.forEach((ep, i) => {{
      const s = projectToScreen(ep.pos, vp, cw, ch);
      const el = axisTagEls[i];
      if (s && s[0] > 10 && s[0] < cw - 10 && s[1] > 10 && s[1] < ch - 10) {{
        el.style.display = "";
        el.style.left = s[0] + "px";
        el.style.top = s[1] + "px";
      }} else {{
        el.style.display = "none";
      }}
    }});
  }}
  requestAnimationFrame(render);
}}
requestAnimationFrame(render);
</script>
</body>
</html>
'''

for out_name in ('index.html', 'thumbrest.html'):
    with open(out_name, 'w', encoding='utf-8') as f:
        f.write(html)
print(f"Generated index.html & thumbrest.html ({len(html)//1024} KB)")
