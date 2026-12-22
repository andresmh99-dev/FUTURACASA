import * as THREE from "three";
import { LEVELS, MAP, SCENES } from "./recorrido-datos.js";

/**
 * Recorrido virtual 360° de la casa con la ampliación propuesta: una parada por espacio,
 * agrupadas por nivel, con mapa de ubicación y modo guiado.
 */

const wrap = document.getElementById("tour360-canvas-wrap");
if (wrap) {
  initTour360();
}

function initTour360() {
  const hotspotsLayer = document.getElementById("tour360-hotspots");
  const titleEl = document.getElementById("tour360-title");
  const descEl = document.getElementById("tour360-desc");
  const floorEl = document.getElementById("tour360-floor");
  const fadeEl = document.getElementById("tour360-fade");
  const navStrip = document.getElementById("tour360-stops");
  const prevBtn = document.getElementById("tour360-prev");
  const nextBtn = document.getElementById("tour360-next");
  const autoBtn = document.getElementById("tour360-autopan");
  const fsBtn = document.getElementById("tour360-fullscreen");
  const cardEl = document.getElementById("tour360-card");
  const statusEl = document.getElementById("tour360-status");
  const levelsEl = document.getElementById("tour360-levels");
  const guidedBtn = document.getElementById("tour360-guided");
  const mapEl = document.getElementById("tour360-map");
  const mapImg = document.getElementById("tour360-map-plan");
  const mapDots = document.getElementById("tour360-map-dots");
  const mapBtn = document.getElementById("tour360-map-toggle");

  const byId = new Map(SCENES.map((s, i) => [s.id, i]));

  // El centro de cada imagen mira hacia +x del modelo.
  function aim(from, to) {
    const dx = to[0] - from[0];
    const dy = to[1] - from[1];
    return {
      yaw: Math.atan2(-dy, dx) - Math.PI / 2,
      pitch: Math.atan2(to[2] - from[2], Math.hypot(dx, dy)),
    };
  }

  // Los puntos se fijan a media altura; si dos quedan encimados, se separan en vertical.
  function hotspotsFor(st) {
    const placed = [];
    return st.links.map(([target, label, via]) => {
      const to = SCENES[byId.get(target)];
      const dir = aim(st.cam, via || [to.cam[0], to.cam[1], to.cam[2] - 0.5]);
      let pitch = THREE.MathUtils.clamp(dir.pitch, -0.5, 0.45);
      const gap = (p) => Math.abs(Math.atan2(Math.sin(p.yaw - dir.yaw), Math.cos(p.yaw - dir.yaw)));
      while (placed.some((p) => gap(p) < 0.42 && Math.abs(p.pitch - pitch) < 0.11)) pitch -= 0.12;
      placed.push({ yaw: dir.yaw, pitch });
      return { target, label, yaw: dir.yaw, pitch };
    });
  }

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(wrap.clientWidth < wrap.clientHeight ? 88 : 72, wrap.clientWidth / wrap.clientHeight, 0.1, 200);
  camera.position.set(0, 0, 0);

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  wrap.prepend(renderer.domElement);

  const sphereGeo = new THREE.SphereGeometry(50, 64, 40);
  sphereGeo.scale(-1, 1, 1);
  const sphereMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const sphere = new THREE.Mesh(sphereGeo, sphereMat);
  scene.add(sphere);

  const texLoader = new THREE.TextureLoader();
  const texCache = new Map();

  let currentIdx = 0;
  let { yaw, pitch } = aim(SCENES[0].cam, SCENES[0].look);
  let fov = wrap.clientWidth < wrap.clientHeight ? 88 : 72;
  let autoPan = true;
  let isDragging = false;
  let lastPtr = { x: 0, y: 0 };
  let hotspotEls = [];
  let loadToken = 0;
  let guidedTimer = 0;
  const GUIDED_MS = 13000;

  const srcOf = (st) => `assets/recorrido/${st.id}.jpg`;

  function getTexture(st) {
    const src = srcOf(st);
    if (!texCache.has(src)) {
      const p = texLoader.loadAsync(src).then((tex) => {
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.minFilter = THREE.LinearFilter;
        tex.generateMipmaps = false;
        return tex;
      });
      p.catch(() => texCache.delete(src));
      texCache.set(src, p);
    }
    return texCache.get(src);
  }

  // Conserva en memoria solo la parada actual y sus vecinas.
  function trimCache(st) {
    const keep = new Set([st, ...st.links.map(([t]) => SCENES[byId.get(t)])].map(srcOf));
    for (const [src, p] of texCache) {
      if (texCache.size <= 8) break;
      if (keep.has(src)) continue;
      texCache.delete(src);
      p.then((tex) => tex.dispose(), () => {});
    }
  }

  async function loadScene(idx) {
    const token = ++loadToken;
    currentIdx = (idx + SCENES.length) % SCENES.length;
    const st = SCENES[currentIdx];
    const level = LEVELS.find((l) => l.id === st.level);

    fadeEl?.classList.add("is-fading");
    if (titleEl) titleEl.textContent = `${currentIdx + 1}. ${st.label}`;
    if (descEl) descEl.textContent = st.desc;
    if (floorEl) floorEl.textContent = level.label;
    if (statusEl) statusEl.textContent = "Cargando…";
    drawNav(st, level);
    if (hotspotsLayer) hotspotsLayer.innerHTML = "";
    hotspotEls = [];

    try {
      const tex = await getTexture(st);
      if (token !== loadToken) return;
      sphereMat.map = tex;
      sphereMat.needsUpdate = true;
      ({ yaw, pitch } = aim(st.cam, st.look));
      buildHotspots(st);
      if (statusEl) statusEl.textContent = `Parada ${currentIdx + 1} de ${SCENES.length}`;
      trimCache(st);
      getTexture(SCENES[(currentIdx + 1) % SCENES.length]).catch(() => {});
    } catch {
      if (token !== loadToken) return;
      if (statusEl) statusEl.textContent = "No se pudo cargar esta vista. Revisa tu conexión.";
    }
    fadeEl?.classList.remove("is-fading");
    scheduleGuided();
  }

  function scheduleGuided() {
    clearTimeout(guidedTimer);
    if (guidedBtn?.classList.contains("is-active")) guidedTimer = setTimeout(() => loadScene(currentIdx + 1), GUIDED_MS);
  }

  function setGuided(on) {
    if (!guidedBtn) return;
    guidedBtn.classList.toggle("is-active", on);
    guidedBtn.setAttribute("aria-pressed", String(on));
    guidedBtn.textContent = on ? "❚❚ Pausar" : "▶ Recorrido guiado";
    if (on) setAutoPan(true);
    scheduleGuided();
  }

  function setAutoPan(on) {
    autoPan = on;
    autoBtn?.classList.toggle("is-active", on);
    autoBtn?.setAttribute("aria-pressed", String(on));
  }

  function goTo(idx) {
    setGuided(false);
    loadScene(idx);
  }

  function drawNav(st, level) {
    levelsEl?.querySelectorAll("button").forEach((b) => b.classList.toggle("is-active", b.dataset.level === level.id));
    if (navStrip) {
      navStrip.innerHTML = "";
      SCENES.forEach((s, i) => {
        if (s.level !== level.id) return;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "chip-btn" + (i === currentIdx ? " is-active" : "");
        btn.textContent = s.label;
        btn.addEventListener("click", () => goTo(i));
        navStrip.appendChild(btn);
        if (i === currentIdx) navStrip.scrollLeft = btn.offsetLeft - navStrip.offsetLeft - navStrip.clientWidth / 3;
      });
    }
    if (mapImg) mapImg.src = `assets/recorrido/planta-${level.plan}.svg`;
    if (mapDots) {
      mapDots.innerHTML = "";
      SCENES.forEach((s, i) => {
        if (LEVELS.find((l) => l.id === s.level).plan !== level.plan) return;
        const [x, y] = [((s.cam[0] - MAP.x0) / MAP.w) * 100, ((MAP.y1 - s.cam[1]) / MAP.h) * 100];
        const dot = document.createElement("button");
        dot.type = "button";
        dot.className = "map-dot" + (i === currentIdx ? " is-active" : "");
        dot.style.left = `${x}%`;
        dot.style.top = `${y}%`;
        dot.title = s.label;
        dot.setAttribute("aria-label", s.label);
        dot.addEventListener("click", () => goTo(i));
        mapDots.appendChild(dot);
      });
    }
  }

  function buildHotspots(st) {
    if (!hotspotsLayer) return;
    hotspotsLayer.innerHTML = "";
    hotspotEls = hotspotsFor(st).map((hs) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hotspot-pin";
      btn.innerHTML = `<span class="hotspot-dot"></span><span>${hs.label}</span>`;
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        goTo(byId.get(hs.target));
      });
      hotspotsLayer.appendChild(btn);
      const dir = new THREE.Vector3(
        Math.cos(hs.pitch) * Math.sin(hs.yaw),
        Math.sin(hs.pitch),
        -Math.cos(hs.pitch) * Math.cos(hs.yaw)
      ).multiplyScalar(25);
      return { btn, pos3D: dir };
    });
  }

  if (levelsEl) {
    LEVELS.forEach((l) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.dataset.level = l.id;
      btn.textContent = l.label;
      btn.addEventListener("click", () => goTo(SCENES.findIndex((s) => s.level === l.id)));
      levelsEl.appendChild(btn);
    });
  }

  prevBtn?.addEventListener("click", () => goTo(currentIdx - 1));
  nextBtn?.addEventListener("click", () => goTo(currentIdx + 1));
  autoBtn?.addEventListener("click", () => setAutoPan(!autoPan));
  guidedBtn?.addEventListener("click", () => setGuided(!guidedBtn.classList.contains("is-active")));
  mapBtn?.addEventListener("click", () => {
    const hidden = mapEl.classList.toggle("is-hidden");
    mapBtn.classList.toggle("is-active", !hidden);
    mapBtn.setAttribute("aria-pressed", String(!hidden));
  });

  fsBtn?.addEventListener("click", () => {
    if (!document.fullscreenElement) {
      cardEl?.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
  });

  renderer.domElement.addEventListener("pointerdown", (e) => {
    isDragging = true;
    setAutoPan(false);
    setGuided(false);
    lastPtr = { x: e.clientX, y: e.clientY };
    renderer.domElement.setPointerCapture?.(e.pointerId);
  });

  renderer.domElement.addEventListener("pointermove", (e) => {
    if (!isDragging) return;
    const dx = e.clientX - lastPtr.x;
    const dy = e.clientY - lastPtr.y;
    lastPtr = { x: e.clientX, y: e.clientY };
    yaw -= dx * 0.0045;
    pitch = THREE.MathUtils.clamp(pitch + dy * 0.004, -1.15, 1.15);
  });

  const stopDrag = () => {
    isDragging = false;
  };
  renderer.domElement.addEventListener("pointerup", stopDrag);
  renderer.domElement.addEventListener("pointercancel", stopDrag);

  renderer.domElement.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      fov = THREE.MathUtils.clamp(fov + e.deltaY * 0.04, 38, 92);
      camera.fov = fov;
      camera.updateProjectionMatrix();
    },
    { passive: false }
  );

  const resizeObserver = new ResizeObserver(() => {
    const w = wrap.clientWidth;
    const h = wrap.clientHeight;
    if (!w || !h) return;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  });
  resizeObserver.observe(wrap);

  const proj = new THREE.Vector3();

  function animate() {
    requestAnimationFrame(animate);
    if (autoPan && !isDragging) {
      yaw += 0.0011;
    }

    const lookTarget = new THREE.Vector3(
      Math.cos(pitch) * Math.sin(yaw),
      Math.sin(pitch),
      -Math.cos(pitch) * Math.cos(yaw)
    );
    camera.lookAt(lookTarget);
    renderer.render(scene, camera);

    const w = wrap.clientWidth;
    const h = wrap.clientHeight;
    hotspotEls.forEach(({ btn, pos3D }) => {
      proj.copy(pos3D).project(camera);
      const visible = proj.z < 1.0 && Math.abs(proj.x) <= 1.05 && Math.abs(proj.y) <= 1.05;
      if (visible) {
        const sx = (proj.x * 0.5 + 0.5) * w;
        const sy = (-proj.y * 0.5 + 0.5) * h;
        btn.style.transform = `translate(-50%, -50%) translate(${sx.toFixed(1)}px, ${sy.toFixed(1)}px)`;
        btn.style.opacity = "1";
        btn.style.pointerEvents = "auto";
      } else {
        btn.style.opacity = "0";
        btn.style.pointerEvents = "none";
      }
    });
  }

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) setAutoPan(false);
  if (window.matchMedia("(max-width: 560px)").matches) mapBtn?.click();
  loadScene(0);
  animate();
}
