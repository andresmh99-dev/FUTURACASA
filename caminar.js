import * as THREE from "three";
import { Reflector } from "three/addons/objects/Reflector.js";
import { LEVELS, MAP, SCENES } from "./recorrido-datos.js";

/**
 * Recorrido a pie de la casa con la ampliación propuesta.
 *
 * Coordenadas del modelo, en metros: x hacia el lote 7, y hacia el lote 9, z altura.
 * blender/exportar_caminata.py calcula la luz y blender/mapa_caminata.py el piso donde se puede pisar.
 */

const EYE = 1.6;
const SPEED = 2.1;
const STEP_UP = 0.32;
const $ = (id) => document.getElementById(id);
const stage = $("caminar-stage");
const loadingEl = $("caminar-carga");
const barEl = $("caminar-barra");

start().catch((err) => {
  console.error("Recorrido a pie:", err);
  loadingEl.hidden = false;
  loadingEl.classList.add("con-error");
  $("caminar-carga-texto").textContent = "No se pudo abrir el recorrido a pie en este navegador.";
});

// ------------------------------------------------------------------ descarga
async function fetchAll() {
  const json = async (url) => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.json();
  };
  const [meta, nav] = await Promise.all([json("assets/caminata/casa.json"), json("assets/caminata.json")]);
  const res = await fetch("assets/caminata/casa.bin");
  if (!res.ok) throw new Error(`casa.bin: ${res.status}`);
  let got = 0;
  const meter = new TransformStream({
    transform(chunk, ctl) {
      got += chunk.length;
      barEl.style.width = `${Math.min(100, (got / meta.bytes) * 100)}%`;
      ctl.enqueue(chunk);
    },
  });
  const inflate = (stream) => new Response(stream.pipeThrough(new DecompressionStream("deflate"))).arrayBuffer();
  const raw = await inflate(res.body.pipeThrough(meter));
  const b64 = Uint8Array.from(atob(nav.data), (c) => c.charCodeAt(0));
  nav.grid = new Uint16Array(await inflate(new Blob([b64]).stream()));
  return { meta, raw, nav };
}

// ------------------------------------------------------------------ geometría
/** Los valores vienen agrupados por byte (todos los bytes 0, luego los 1…). */
function unshuffle(raw, offset, count, size) {
  const src = new Uint8Array(raw, offset, count * size);
  const out = new Uint8Array(count * size);
  for (let b = 0; b < size; b++) for (let i = 0; i < count; i++) out[i * size + b] = src[b * count + i];
  return out.buffer;
}

function buildGeometry(raw, t, box) {
  const geo = new THREE.BufferGeometry();
  const p = new Uint16Array(unshuffle(raw, t.p, t.nv, 6));
  for (let i = 3; i < p.length; i++) p[i] += p[i - 3];
  const index = new Int32Array(unshuffle(raw, t.i, t.ni, 4));
  for (let i = 1; i < index.length; i++) index[i] += index[i - 1];
  geo.setAttribute("position", new THREE.BufferAttribute(p, 3, true));
  geo.setAttribute("normal", new THREE.BufferAttribute(new Int8Array(unshuffle(raw, t.n, t.nv, 4)), 4, true));
  geo.setAttribute("luz", new THREE.BufferAttribute(new Uint8Array(unshuffle(raw, t.l, t.nv, 4)), 4, true));
  if (t.uv !== undefined) geo.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(unshuffle(raw, t.uv, t.nv, 8)), 2));
  geo.setIndex(new THREE.BufferAttribute(new Uint32Array(index.buffer), 1));
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0.5, 0.5, 0.5), 0.9);
  if (t.caja) {
    // Caja propia del tramo, para no dibujar lo que queda fuera de cuadro
    const [a, b] = t.caja.map((v) => new THREE.Vector3(...v).sub(box.min).divide(box.size));
    geo.boundingSphere = new THREE.Box3(a, b).getBoundingSphere(new THREE.Sphere());
  }
  return geo;
}

// ------------------------------------------------------------------ materiales
const vertexShader = /* glsl */ `
  attribute vec4 luz;
  varying vec3 vLuz, vNormalW, vPos;
  varying vec2 vUv;
  void main() {
    vLuz = luz.rgb * exp2(luz.a * 255.0 - 128.0);
    vUv = uv;
    vNormalW = normalize(mat3(modelMatrix) * (normal / vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz))));
    vec4 w = modelMatrix * vec4(position, 1.0);
    vPos = w.xyz;
    gl_Position = projectionMatrix * viewMatrix * w;
  }`;

const fragmentShader = /* glsl */ `
  uniform vec3 color;
  uniform float rough, metal, alpha, glow, grain;
  uniform sampler2D envIn, envOut, map;
  uniform float inside, envGain, libre;
  varying vec3 vLuz, vNormalW, vPos;
  varying vec2 vUv;

  float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
  }
  vec3 env(vec3 d, float lod) {
    vec2 uv = vec2(0.5 - atan(d.y, d.x) * 0.15915494, 0.5 + asin(clamp(d.z, -1.0, 1.0)) * 0.31830989);
    vec3 c = mix(textureLod(envOut, uv, lod).rgb, textureLod(envIn, uv, lod).rgb, inside);
    return c * (1.0 + 2.5 * c * c) * envGain; // las fotos ya vienen comprimidas: se recuperan los brillos
  }
  void main() {
    vec3 v = normalize(cameraPosition - vPos), n = normalize(vNormalW);
    #ifdef PLANO
      n = normalize(cross(dFdx(vPos), dFdy(vPos))); // caras planas: sin ondas en los reflejos
    #endif
    if (dot(n, v) < 0.0) n = -n;
    vec3 base = color;
    #ifdef CON_TEXTURA
      base = texture2D(map, vUv).rgb;
    #endif
    #if GRANO == 1 // madera: veta a lo largo de la pieza
      vec3 q = abs(n.z) > 0.7 ? vPos.yxz * vec3(38.0, 1.6, 9.0) : vPos * vec3(34.0, 34.0, 1.5);
      base *= 0.80 + 0.26 * noise(q) + 0.14 * noise(q * 2.7);
    #elif GRANO == 2 // pasto, asfalto y grava
      float far = clamp(length(cameraPosition - vPos) / 22.0, 0.0, 1.0);
      base *= mix(0.55 + 0.6 * noise(vPos * grain) + 0.35 * noise(vPos * grain * 0.13), 1.0, far * 0.8);
    #elif GRANO == 3 // microcemento
      base *= 0.95 + 0.10 * noise(vPos * 1.7) * noise(vPos * 6.0 + 4.0);
    #elif GRANO == 4 // mármol: vetas cálidas
      vec3 m = vPos * 2.1 + 1.6 * vec3(noise(vPos * 2.4), noise(vPos * 2.4 + 9.0), noise(vPos * 2.4 + 17.0)) + 0.35 * noise(vPos * 11.0);
      float vein = 1.0 - smoothstep(0.02, 0.085, abs(noise(m * 2.2) - 0.5));
      base = mix(vec3(0.86, 0.845, 0.82), vec3(0.33, 0.28, 0.22), vein * (0.6 + 0.4 * noise(vPos * 5.0)));
    #endif
    float nv = max(dot(n, v), 0.0);
    vec3 f0 = mix(vec3(0.04), base, metal);
    vec3 f = f0 + (max(vec3(1.0 - rough), f0) - f0) * pow(1.0 - nv, 5.0);
    float shade = clamp(dot(vLuz, vec3(0.3333)) * (metal > 0.5 ? 0.4 : 0.22), 0.0, 1.0);
    if (libre > 0.5) shade = 1.0;
    vec3 spec = env(reflect(-v, n), 1.0 + rough * 7.0 + metal * 2.0) * f * shade * (1.0 - rough * 0.55);
    vec3 c = base * (1.0 - metal) * vLuz + spec + base * glow;
    gl_FragColor = vec4(c, alpha + (1.0 - alpha) * f.r * step(alpha, 0.99));
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

const FLAT = /^(Aluminio|Vidrio_Negro|Espejo)/;
const WOOD = /^Madera/;
const GROUND = { Pasto_Base: 34, Asfalto: 60, Grava_Patio: 48, Tierra: 40, Concreto_Banqueta: 24, Andador_Concreto: 22 };

// Hojas y vidrios se ven por los dos lados; el resto, solo por el que tiene luz
const twoSided = (key) => /^(Vidrio_Arch|Follaje|Flor|Agave|Pasto_Orn|Lavanda|Cortina|Corteza|Rattan|Espejo)/.test(key);

function makeMaterial(m, shared, textures) {
  const key = m.nombre.split(".")[0];
  const glass = key === "Vidrio_ArchViz";
  const grano = WOOD.test(key) ? 1 : GROUND[key] ? 2 : key === "Piso_Microcemento" ? 3 : key.startsWith("Marmol") ? 4 : 0;
  const k = 1 / Math.max(0.02, 1 - m.metal); // el color horneado de un metal viene atenuado
  const photo = key.startsWith("Cuadro") && m.textura;
  const mat = new THREE.ShaderMaterial({
    vertexShader,
    fragmentShader,
    defines: { GRANO: grano, ...(photo ? { CON_TEXTURA: 1 } : {}), ...(FLAT.test(key) ? { PLANO: 1 } : {}) },
    side: twoSided(key) ? THREE.DoubleSide : THREE.FrontSide,
    transparent: glass,
    depthWrite: !glass,
    uniforms: {
      ...shared,
      color: { value: glass ? new THREE.Vector3(0.5, 0.6, 0.62) : key === "Espejo" ? new THREE.Vector3(0.6, 0.6, 0.6) : new THREE.Vector3(...m.color.map((c) => Math.min(0.95, c * k))) },
      rough: { value: glass ? 0.02 : m.rugosidad },
      metal: { value: m.metal },
      alpha: { value: glass ? 0.07 : 1 },
      libre: { value: /^(Espejo|Cromo|Vidrio_ArchViz)/.test(key) ? 1 : 0 },
      glow: { value: key.startsWith("LED") ? 9 : 0 },
      grain: { value: GROUND[key] || 1 },
      map: { value: photo ? textures(m.textura) : null },
    },
  });
  return mat;
}

/** AgX con el contraste "Medium High" de los renders. */
function installToneMapping() {
  const src = "vec3 CustomToneMapping( vec3 color ) { return color; }";
  THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(
    src,
    `vec3 CustomToneMapping( vec3 color ) {
      vec3 c = pow( max( AgXToneMapping( color ), 0.0 ), vec3( 0.4545 ) );
      float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
      c = mix( vec3( l ), c, 1.08 );
      c = pow( max( c, 0.0 ), vec3( 1.14 ) ) * 1.06;
      return pow( clamp( c, 0.0, 1.0 ), vec3( 2.2 ) );
    }`
  );
}

const MIRROR = {
  name: "Espejo",
  uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } },
  vertexShader: "uniform mat4 textureMatrix; varying vec4 vUv; void main() { vUv = textureMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: `uniform sampler2D tDiffuse; varying vec4 vUv;
    void main() {
      gl_FragColor = vec4(texture2DProj(tDiffuse, vUv).rgb * vec3(0.90, 0.92, 0.92), 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
};

// ------------------------------------------------------------------ piso
class Floor {
  constructor(nav) {
    Object.assign(this, nav);
    this.size = nav.nx * nav.ny;
    // Distancia al obstáculo más cercano, en celdas: los trayectos automáticos van por en medio
    this.gap = new Uint8Array(this.grid.length).fill(4);
    for (let n = 0; n < this.grid.length; n++) {
      if (!this.grid[n]) continue;
      for (const m of this.around(n)) if (m < 0) this.gap[n] = 0;
    }
    for (let r = 1; r < 4; r++) {
      for (let n = 0; n < this.grid.length; n++) {
        if (!this.grid[n] || this.gap[n] < r) continue;
        for (const m of this.around(n)) if (m >= 0 && this.gap[m] === r - 1) this.gap[n] = Math.min(this.gap[n], r);
      }
    }
  }

  h(n) {
    return (this.grid[n] - 1000) / 100 - 3.093;
  }

  /** Celda pisable en (x, y) a la altura z, o -1. */
  at(x, y, z, tol = STEP_UP) {
    const i = Math.floor((x - this.x0) / this.cell);
    const j = Math.floor((y - this.y0) / this.cell);
    return this.cellAt(i, j, z, tol);
  }

  cellAt(i, j, z, tol) {
    if (i < 0 || j < 0 || i >= this.nx || j >= this.ny) return -1;
    let best = -1;
    let gap = tol;
    for (let k = 0; k < this.layers; k++) {
      const n = k * this.size + j * this.nx + i;
      if (!this.grid[n]) continue;
      const d = Math.abs(this.h(n) - z);
      if (d <= gap) {
        gap = d;
        best = n;
      }
    }
    return best;
  }

  center(n) {
    const c = n % this.size;
    return [this.x0 + ((c % this.nx) + 0.5) * this.cell, this.y0 + (Math.floor(c / this.nx) + 0.5) * this.cell];
  }

  around(n) {
    const c = n % this.size;
    const i = c % this.nx;
    const j = Math.floor(c / this.nx);
    const z = this.h(n);
    return [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => this.cellAt(i + a, j + b, z, STEP_UP));
  }

  /** Celda pisable más cercana a un punto (busca hasta 1 m alrededor). */
  nearest(x, y, z, tol = 0.6) {
    for (let r = 0; r < 13; r++) {
      for (let a = 0; a < Math.max(1, r * 8); a++) {
        const t = (a / Math.max(1, r * 8)) * Math.PI * 2;
        const n = this.at(x + Math.cos(t) * r * this.cell, y + Math.sin(t) * r * this.cell, z, tol);
        if (n >= 0) return n;
      }
    }
    return -1;
  }

  /** Ruta más corta (Dijkstra con cubetas), evitando pegarse a los muros. */
  path(from, to) {
    const cost = new Float32Array(this.grid.length).fill(Infinity);
    const prev = new Int32Array(this.grid.length).fill(-1);
    const buckets = [[from]];
    cost[from] = 0;
    for (let b = 0; b < buckets.length; b++) {
      const list = buckets[b];
      for (let q = 0; list && q < list.length; q++) {
        const n = list[q];
        if (Math.floor(cost[n]) !== b) continue;
        if (n === to) {
          const out = [];
          for (let m = to; m >= 0; m = prev[m]) out.push(m);
          return out.reverse();
        }
        for (const m of this.around(n)) {
          if (m < 0) continue;
          const c = cost[n] + 1 + [6, 3, 1.2, 0.3, 0][this.gap[m]];
          if (c < cost[m]) {
            cost[m] = c;
            prev[m] = n;
            const k = Math.floor(c);
            (buckets[k] ||= []).push(m);
          }
        }
      }
      buckets[b] = null;
    }
    return null;
  }

  /** ¿Se puede caminar en línea recta entre dos celdas? */
  clear(a, b) {
    const [ax, ay] = this.center(a);
    const [bx, by] = this.center(b);
    const steps = Math.ceil(Math.hypot(bx - ax, by - ay) / (this.cell * 0.6));
    let z = this.h(a);
    for (let s = 1; s <= steps; s++) {
      const n = this.at(ax + ((bx - ax) * s) / steps, ay + ((by - ay) * s) / steps, z);
      if (n < 0 || this.gap[n] < 1) return false;
      z = this.h(n);
    }
    return Math.abs(z - this.h(b)) < 0.05;
  }
}

// ------------------------------------------------------------------ recorrido
async function start() {
  const { meta, raw, nav } = await fetchAll();
  $("caminar-carga-texto").textContent = "Preparando la casa…";
  await new Promise((r) => setTimeout(r, 30));

  installToneMapping();
  const touch = matchMedia("(pointer: coarse)").matches;
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio, touch ? 1.6 : 2));
  renderer.toneMapping = THREE.CustomToneMapping;
  stage.prepend(renderer.domElement);
  const canvas = renderer.domElement;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(68, 1, 0.05, 400);
  camera.up.set(0, 0, 1);

  const loader = new THREE.TextureLoader();
  const picture = (url, opts = {}) => {
    const t = loader.load(url);
    t.colorSpace = THREE.SRGBColorSpace;
    return Object.assign(t, opts);
  };
  const pano = { wrapS: THREE.RepeatWrapping, minFilter: THREE.LinearMipmapLinearFilter };
  const horizon = picture("assets/caminata/horizonte.jpg", pano);
  const shared = {
    envOut: { value: horizon },
    envIn: { value: picture("assets/recorrido/sala.jpg", pano) },
    inside: { value: 0 },
    envGain: { value: 3 },
  };

  // Cielo y bosque: imagen ya revelada, sin volver a pasar por el tono
  const sky = new THREE.Mesh(
    new THREE.SphereGeometry(300, 48, 32),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: { map: { value: horizon } },
      vertexShader: "varying vec3 d; void main() { d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: `uniform sampler2D map; varying vec3 d;
        void main() {
          vec3 n = normalize(d);
          vec2 uv = vec2(0.5 - atan(n.y, n.x) * 0.15915494, 0.5 + asin(n.z) * 0.31830989);
          gl_FragColor = vec4(textureLod(map, uv, 0.0).rgb, 1.0);
          #include <colorspace_fragment>
        }`,
    })
  );
  sky.renderOrder = -1;
  scene.add(sky);

  // Casa
  const box = { min: new THREE.Vector3(...meta.min), max: new THREE.Vector3(...meta.max) };
  box.size = box.max.clone().sub(box.min);
  const textures = (file) => picture(`assets/caminata/${file}`, { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 4 });
  const mats = meta.materiales.map((m) => makeMaterial(m, shared, textures));
  const house = new THREE.Group();
  scene.add(house);
  const doors = meta.puertas.map((d) => {
    const pivot = new THREE.Group();
    const c = d.giro ? [d.giro[0], d.giro[1], 0] : [0, 0, 0];
    pivot.position.set(...c);
    const body = new THREE.Group();
    body.position.set(-c[0], -c[1], 0);
    pivot.add(body);
    scene.add(pivot);
    return { ...d, pivot, body, open: 0 };
  });
  for (const t of meta.tramos) {
    const mesh = new THREE.Mesh(buildGeometry(raw, t, box), mats[t.material]);
    mesh.position.copy(box.min);
    mesh.scale.copy(box.size);
    if (mats[t.material].transparent) mesh.renderOrder = 5;
    (t.puerta < 0 ? house : doors[t.puerta].body).add(mesh);
  }

  // Espejos de verdad, solo el que está cerca
  const mirrors = meta.espejos.map((m) => {
    const r = new Reflector(new THREE.PlaneGeometry(m.w, m.h), { textureWidth: touch ? 512 : 1024, textureHeight: touch ? 512 : 1024, shader: MIRROR });
    r.position.set(...m.c);
    r.up.set(0, 0, 1);
    r.lookAt(m.c[0] + m.n[0], m.c[1] + m.n[1], m.c[2]);
    r.visible = false;
    scene.add(r);
    return r;
  });

  // ---------------------------------------------------------------- estado
  const floor = new Floor(nav);
  const pos = new THREE.Vector3();
  let zSmooth = 0;
  let yaw = 0; // 0 = hacia +x; crece hacia +y
  let pitch = 0;
  let auto = null;
  let guide = null;
  const keys = new Set();
  const stick = { x: 0, y: 0 };
  const byId = new Map(SCENES.map((s) => [s.id, s]));

  const place = (id) => {
    const s = byId.get(id);
    const n = floor.nearest(s.cam[0], s.cam[1], s.cam[2] - EYE);
    return { s, n };
  };
  const aim = (s) => ({
    yaw: Math.atan2(s.look[1] - s.cam[1], s.look[0] - s.cam[0]),
    pitch: Math.atan2(s.look[2] - s.cam[2], Math.hypot(s.look[0] - s.cam[0], s.look[1] - s.cam[1])) * 0.6,
  });
  const turn = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

  function jump(id) {
    const { s, n } = place(id);
    const [x, y] = floor.center(n);
    pos.set(x, y, floor.h(n));
    zSmooth = pos.z;
    ({ yaw, pitch } = aim(s));
    auto = null;
  }

  function walkTo(n, look, done) {
    const from = floor.nearest(pos.x, pos.y, pos.z);
    const cells = from >= 0 && n >= 0 ? floor.path(from, n) : null;
    if (!cells) return false;
    const len = cells.length * floor.cell;
    auto = { cells, k: 0, look, done, speed: THREE.MathUtils.clamp(len / 9, 1.5, guide ? 2.3 : 4.2) };
    return true;
  }

  function goTo(id) {
    const { s, n } = place(id);
    if (!walkTo(n, aim(s))) jump(id);
  }

  function stopAuto() {
    auto = null;
    if (guide) setGuide(false);
  }

  // ---------------------------------------------------------------- paseo guiado
  const ROUTE = ["frente", "cochera", "gimnasio", "andador", "escalera_azotea", "azotea", "azotea_verde", "vestibulo", "studio", "pasillo", "cocina", "sala",
    "sala_tv", "principal", "vestidor", "bano_principal", "rec1", "rec2", "terraza_patio", "patio"];
  const guideBtn = $("caminar-guia");
  function setGuide(on) {
    guide = on ? { i: -1, wait: 0 } : null;
    guideBtn.classList.toggle("is-active", on);
    guideBtn.setAttribute("aria-pressed", String(on));
    guideBtn.textContent = on ? "❚❚ Detener paseo" : "▶ Paseo guiado";
    if (on) {
      // Empieza por la parada que quede más cerca
      const d = ROUTE.map((id) => Math.hypot(byId.get(id).cam[0] - pos.x, byId.get(id).cam[1] - pos.y, 3 * (byId.get(id).cam[2] - EYE - pos.z)));
      guide.i = d.indexOf(Math.min(...d)) - 1;
      nextGuide();
    } else auto = null;
  }
  function nextGuide() {
    guide.i = (guide.i + 1) % ROUTE.length;
    const { s, n } = place(ROUTE[guide.i]);
    walkTo(n, aim(s), () => {
      if (guide) guide.wait = 2.6;
    });
  }
  guideBtn.addEventListener("click", () => setGuide(!guide));

  // ---------------------------------------------------------------- lista de espacios
  const menu = $("caminar-menu");
  const menuBtn = $("caminar-ir");
  LEVELS.forEach((l) => {
    const h = document.createElement("p");
    h.textContent = l.label;
    menu.append(h);
    SCENES.filter((s) => s.level === l.id).forEach((s) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = s.label;
      b.addEventListener("click", () => {
        if (guide) setGuide(false);
        toggleMenu(false);
        goTo(s.id);
      });
      menu.append(b);
    });
  });
  function toggleMenu(on) {
    menu.hidden = !on;
    menuBtn.classList.toggle("is-active", on);
    menuBtn.setAttribute("aria-expanded", String(on));
  }
  menuBtn.addEventListener("click", () => toggleMenu(menu.hidden));

  // ---------------------------------------------------------------- mapa
  const mapEl = $("caminar-mapa");
  const mapImg = $("caminar-mapa-plano");
  const me = $("caminar-yo");
  const mapBtn = $("caminar-mapa-btn");
  mapBtn.addEventListener("click", () => {
    mapEl.hidden = !mapEl.hidden;
    mapBtn.classList.toggle("is-active", !mapEl.hidden);
    mapBtn.setAttribute("aria-pressed", String(!mapEl.hidden));
  });
  if (innerWidth < 720) mapBtn.click();

  $("caminar-completa").addEventListener("click", () => {
    const p = document.fullscreenElement ? document.exitFullscreen?.() : document.documentElement.requestFullscreen?.();
    p?.catch?.(() => {});
  });

  // ---------------------------------------------------------------- controles
  const MOVE = ["KeyW", "KeyA", "KeyS", "KeyD", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"];
  addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.code === "Escape") toggleMenu(false);
    if (MOVE.includes(e.code)) {
      e.preventDefault();
      stopAuto();
      hideHint();
    }
    keys.add(e.code);
  });
  addEventListener("keyup", (e) => keys.delete(e.code));
  addEventListener("blur", () => keys.clear());

  const hint = $("caminar-ayuda");
  hint.textContent = touch
    ? "Mueve la palanca para caminar y arrastra para mirar. Toca el piso para ir ahí."
    : "Camina con las flechas o WASD y arrastra para mirar. Haz clic en el piso para ir ahí.";
  let hintTimer = setTimeout(hideHint, 14000);
  function hideHint() {
    clearTimeout(hintTimer);
    hint.classList.add("oculta");
  }

  // Arrastrar para mirar; un toque corto en el piso camina hasta ahí
  let drag = null;
  canvas.addEventListener("pointerdown", (e) => {
    if (drag) return;
    toggleMenu(false);
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, sum: 0, t: performance.now() };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    drag.x = e.clientX;
    drag.y = e.clientY;
    drag.sum += Math.abs(dx) + Math.abs(dy);
    if (drag.sum < 6) return;
    if (guide) setGuide(false);
    if (auto) auto.free = true;
    const k = (camera.fov * Math.PI) / 180 / stage.clientHeight;
    yaw += dx * k * 1.25;
    pitch = THREE.MathUtils.clamp(pitch + dy * k * 1.1, -1.3, 1.3);
  });
  const release = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const tap = drag.sum < 6 && performance.now() - drag.t < 400 && e.type === "pointerup";
    drag = null;
    if (tap) tapFloor(e.clientX, e.clientY);
  };
  canvas.addEventListener("pointerup", release);
  canvas.addEventListener("pointercancel", release);

  const marker = new THREE.Mesh(
    new THREE.RingGeometry(0.13, 0.19, 40),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, toneMapped: false, side: THREE.DoubleSide })
  );
  scene.add(marker);

  function tapFloor(cx, cy) {
    const r = canvas.getBoundingClientRect();
    const dir = new THREE.Vector3(((cx - r.left) / r.width) * 2 - 1, 1 - ((cy - r.top) / r.height) * 2, 0.5).unproject(camera).sub(camera.position).normalize();
    const p = new THREE.Vector3();
    for (let t = 0.4; t < 28; t += 0.04) {
      p.copy(camera.position).addScaledVector(dir, t);
      const n = floor.at(p.x, p.y, p.z, 0.05);
      if (n < 0) continue;
      if (guide) setGuide(false);
      const [x, y] = floor.center(n);
      if (walkTo(n, null)) {
        marker.position.set(x, y, floor.h(n) + 0.03);
        marker.material.opacity = 0.9;
        hideHint();
      }
      return;
    }
  }

  // Palanca para celular
  const pad = $("caminar-palanca");
  const knob = pad.firstElementChild;
  pad.hidden = !touch;
  let padId = null;
  const padMove = (e) => {
    const r = pad.getBoundingClientRect();
    let x = (e.clientX - r.left - r.width / 2) / (r.width / 2);
    let y = (e.clientY - r.top - r.height / 2) / (r.height / 2);
    const l = Math.max(1, Math.hypot(x, y));
    x /= l;
    y /= l;
    stick.x = x;
    stick.y = -y;
    knob.style.transform = `translate(${x * 34}px, ${y * 34}px)`;
  };
  pad.addEventListener("pointerdown", (e) => {
    padId = e.pointerId;
    pad.setPointerCapture(padId);
    stopAuto();
    hideHint();
    padMove(e);
  });
  pad.addEventListener("pointermove", (e) => e.pointerId === padId && padMove(e));
  const padEnd = () => {
    padId = null;
    stick.x = stick.y = 0;
    knob.style.transform = "";
  };
  pad.addEventListener("pointerup", padEnd);
  pad.addEventListener("pointercancel", padEnd);

  // ---------------------------------------------------------------- movimiento
  function moveBy(dx, dy) {
    // En pasos cortos, y deslizándose por el muro si no se puede avanzar de frente
    const parts = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.05));
    for (let s = 0; s < parts; s++) {
      const sx = dx / parts;
      const sy = dy / parts;
      for (const [a, b] of [[sx, sy], [sx, 0], [0, sy]]) {
        if (!a && !b) continue;
        const n = floor.at(pos.x + a, pos.y + b, pos.z);
        if (n < 0) continue;
        pos.set(pos.x + a, pos.y + b, floor.h(n));
        break;
      }
    }
  }

  function followPath(dt) {
    const { cells, look } = auto;
    const here = floor.nearest(pos.x, pos.y, pos.z);
    // Punto más lejano de la ruta que se alcanza en línea recta
    while (auto.k < cells.length - 1) {
      const n = Math.min(auto.k + 1, cells.length - 1);
      const [x, y] = floor.center(cells[n]);
      if (Math.hypot(x - pos.x, y - pos.y) < 0.35 || (n - auto.k < 2 && here >= 0 && Math.hypot(x - pos.x, y - pos.y) < 1.3 && floor.clear(here, cells[n]))) auto.k = n;
      else break;
    }
    const last = auto.k === cells.length - 1;
    const [tx, ty] = floor.center(cells[auto.k]);
    const dx = tx - pos.x;
    const dy = ty - pos.y;
    const d = Math.hypot(dx, dy);
    if (last && d < 0.06) {
      const dy2 = look && !auto.free ? turn(yaw, look.yaw) : 0;
      yaw += dy2 * Math.min(1, dt * 3);
      if (look && !auto.free) pitch += (look.pitch - pitch) * Math.min(1, dt * 3);
      if (Math.abs(dy2) < 0.03) {
        const { done } = auto;
        auto = null;
        done?.();
      }
      return;
    }
    const step = Math.min(d, auto.speed * dt * Math.min(1, last ? 0.35 + d : 1));
    pos.x += (dx / d) * step;
    pos.y += (dy / d) * step;
    const n = floor.at(pos.x, pos.y, pos.z, 0.45);
    const z = floor.h(n >= 0 ? n : cells[auto.k]);
    pos.z = Math.abs(z - pos.z) < 0.5 ? z : floor.h(cells[auto.k]);
    if (!auto.free && d > 0.12) {
      yaw += turn(yaw, Math.atan2(dy, dx)) * Math.min(1, dt * 3.2);
      pitch += (-0.05 - pitch) * Math.min(1, dt * 2);
    }
  }

  // ---------------------------------------------------------------- cuadro
  const nameEl = $("caminar-lugar");
  let current = null;
  function updatePlace() {
    let best = null;
    let min = Infinity;
    for (const s of SCENES) {
      const d = Math.hypot(s.cam[0] - pos.x, s.cam[1] - pos.y, 4 * (s.cam[2] - EYE - pos.z));
      if (d < min) {
        min = d;
        best = s;
      }
    }
    if (best !== current) {
      current = best;
      nameEl.textContent = best.label;
    }
    const plan = LEVELS.find((l) => l.id === best.level).plan;
    const src = `assets/recorrido/planta-${plan}.svg`;
    if (!mapImg.src.endsWith(src)) mapImg.src = src;
    me.style.left = `${((pos.x - MAP.x0) / MAP.w) * 100}%`;
    me.style.top = `${((MAP.y1 - pos.y) / MAP.h) * 100}%`;
    me.style.transform = `translate(-50%, -50%) rotate(${-yaw + Math.PI / 2}rad)`;
  }

  // Exposición de los renders: más luz adentro que afuera
  const OUTDOOR = new Set(["esquina", "frente", "patio", "terraza_patio", "azotea", "azotea_verde", "andador"]);
  const EXPO = { esquina: -1.95, frente: -1.95, patio: -1.45, terraza_patio: -1.45, azotea: -1.9, azotea_verde: -1.95 };
  let expo = null;
  function updateLight(dt) {
    let sum = 0;
    let e = 0;
    let inside = 0;
    for (const s of SCENES) {
      const d = Math.hypot(s.cam[0] - pos.x, s.cam[1] - pos.y, 4 * (s.cam[2] - EYE - pos.z));
      const w = 1 / (0.05 + d ** 4);
      sum += w;
      e += w * (EXPO[s.id] ?? -1.5);
      inside += w * (OUTDOOR.has(s.id) ? 0 : 1);
    }
    const k = expo === null ? 1 : Math.min(1, dt * 2.5);
    expo = (expo ?? 0) + (e / sum - (expo ?? 0)) * k;
    renderer.toneMappingExposure = 2 ** expo;
    shared.inside.value += (inside / sum - shared.inside.value) * k;
  }

  function updateDoors(dt) {
    for (const d of doors) {
      const near = Math.hypot(d.centro[0] - pos.x, d.centro[1] - pos.y) < 1.75 && Math.abs(d.centro[2] - pos.z) < 1.3;
      d.open += ((near ? 1 : 0) - d.open) * Math.min(1, dt * 4.5);
      if (d.giro) d.pivot.rotation.z = (d.giro[2] * Math.PI * d.open) / 180;
      else d.pivot.position.set(0.035 * Math.min(1, d.open * 8), d.corre * d.open, 0);
    }
  }

  function updateMirrors() {
    let best = null;
    let min = touch ? 4.5 : 7;
    for (const m of mirrors) {
      m.visible = false;
      const dz = Math.abs(m.position.z - pos.z - 1);
      const d = Math.hypot(m.position.x - pos.x, m.position.y - pos.y);
      if (dz < 1.4 && d < min) {
        const nrm = new THREE.Vector3(0, 0, 1).applyQuaternion(m.quaternion);
        if (nrm.dot(camera.position.clone().sub(m.position)) <= 0) continue;
        min = d;
        best = m;
      }
    }
    if (best) best.visible = true;
  }

  function resize() {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    camera.aspect = w / h;
    camera.fov = w < h ? 78 : 64;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }
  new ResizeObserver(resize).observe(stage);
  resize();

  let quality = renderer.getPixelRatio();
  let slow = 0;
  function frame(dt) {
    const f = (keys.has("KeyW") || keys.has("ArrowUp") ? 1 : 0) - (keys.has("KeyS") || keys.has("ArrowDown") ? 1 : 0) + stick.y;
    const r = (keys.has("KeyD") ? 1 : 0) - (keys.has("KeyA") ? 1 : 0) + stick.x;
    yaw += ((keys.has("ArrowLeft") ? 1 : 0) - (keys.has("ArrowRight") ? 1 : 0)) * dt * 1.7;
    if (f || r) {
      const l = Math.max(1, Math.hypot(f, r));
      const v = (SPEED * dt * (keys.has("ShiftLeft") || keys.has("ShiftRight") ? 2 : 1)) / l;
      moveBy((Math.cos(yaw) * f + Math.sin(yaw) * r) * v, (Math.sin(yaw) * f - Math.cos(yaw) * r) * v);
    } else if (auto) followPath(dt);
    else if (guide) {
      guide.wait -= dt;
      yaw += dt * 0.12;
      if (guide.wait <= 0) nextGuide();
    }
    zSmooth += (pos.z - zSmooth) * Math.min(1, dt * 9);
    camera.position.set(pos.x, pos.y, zSmooth + EYE);
    camera.lookAt(pos.x + Math.cos(yaw) * Math.cos(pitch), pos.y + Math.sin(yaw) * Math.cos(pitch), zSmooth + EYE + Math.sin(pitch));
    camera.updateMatrixWorld();
    sky.position.copy(camera.position);
    marker.material.opacity = auto ? marker.material.opacity : Math.max(0, marker.material.opacity - dt * 3);
    updateDoors(dt);
    updatePlace();
    updateLight(dt);
    updateMirrors();
    renderer.render(scene, camera);
  }

  jump(byId.has(location.hash.slice(1)) ? location.hash.slice(1) : "frente");
  frame(0);
  loadingEl.hidden = true;
  document.body.classList.add("lista");

  let before = performance.now();
  renderer.setAnimationLoop((now) => {
    const dt = Math.min(0.1, (now - before) / 1000);
    before = now;
    // En equipos lentos baja la resolución antes que la fluidez
    slow = slow * 0.95 + (dt > 0.04 ? 0.05 : 0);
    if (slow > 0.7 && quality > 0.8) {
      quality = Math.max(0.8, quality * 0.8);
      renderer.setPixelRatio(quality);
      slow = 0;
    }
    frame(dt);
  });

  window.caminata = { jump, goTo, frame, floor, place, pos, loop: renderer, get state() { return { yaw, pitch, auto: !!auto, lugar: current?.id, expo }; } };
}
