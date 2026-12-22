import * as THREE from "three";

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

  // Cámaras de blender/recorrido_360.py, en metros: x hacia el lote 7, y hacia el lote 9, z altura.
  // look = [x, y, z] hacia donde se mira al entrar. links = paradas a las que se puede pasar.
  const LEVELS = [
    { id: "calle", label: "Calle", plan: "pa" },
    { id: "pa", label: "Acceso y planta alta", plan: "pa" },
    { id: "pb", label: "Planta baja y patio", plan: "pb" },
    { id: "az", label: "Azotea", plan: "az" },
  ];

  const SCENES = [
    {
      id: "esquina",
      level: "calle",
      label: "Esquina",
      desc: "La esquina con la calle Zacatepec: volumen volado, barda y jardín exterior de bajo riego.",
      cam: [12, -4.3, -1.44],
      look: [6.5, 3, 0.6],
      links: [
        ["frente", "Subir por la calle", [-1, -2, -1]],
        ["sala", "Entrar a la sala", [6, 0.5, 1.6]],
        ["patio", "Entrar al patio", [12, 1, -2]],
      ],
    },
    {
      id: "frente",
      level: "calle",
      label: "Frente y acceso",
      desc: "La rampa y la cochera techada, con la celosía corrediza abierta de un lado.",
      cam: [-3.6, 15.6, 0.74],
      look: [3, 14.5, 0.6],
      links: [
        ["cochera", "Entrar a la cochera", [3, 15.2, 0.2]],
        ["esquina", "Bajar a la esquina", [-3.5, 0, -1]],
      ],
    },
    {
      id: "cochera",
      level: "pa",
      label: "Cochera",
      desc: "Dos autos bajo techo, guardado al fondo, cargador eléctrico y arranque de la escalera a la azotea.",
      cam: [7.7, 16.95, 0.98],
      look: [3, 16.9, 0.7],
      links: [
        ["vestibulo", "Entrar a la casa", [2.9, 13.5, 0.9]],
        ["gimnasio", "Ir al gimnasio", [9, 14, 0.7]],
        ["azotea", "Subir a la azotea", [9.6, 19.7, 0.9]],
        ["servicio", "Patio de servicio", [7.6, 13.6, 1.2]],
        ["frente", "Salir a la calle", [1.5, 14.6, 0.4]],
      ],
    },
    {
      id: "gimnasio",
      level: "pa",
      label: "Gimnasio",
      desc: "27 m² con espejo, pesas, caminadora y bicicleta, abiertos hacia el jardín.",
      cam: [10.55, 16.9, 0.98],
      look: [12.6, 14.2, 0.5],
      links: [
        ["cochera", "Volver a la cochera", [9.1, 14.2, 0.4]],
        ["bano_gym", "Medio baño", [14.25, 19, 0.6]],
        ["terraza_patio", "Bajar al patio", [14.3, 13.2, -0.9]],
      ],
    },
    {
      id: "bano_gym",
      level: "pa",
      label: "Medio baño del gimnasio",
      desc: "Aprovecha el hueco bajo el descanso de la escalera a la azotea.",
      cam: [13.55, 19.62, 0.93],
      look: [14.3, 20.3, 0.4],
      links: [
        ["gimnasio", "Volver al gimnasio", [14.25, 19.2, 0.4]],
      ],
    },
    {
      id: "vestibulo",
      level: "pa",
      label: "Vestíbulo",
      desc: "Llegada desde la cochera, con banca, espejo y percheros.",
      cam: [2.7, 9.85, 1.7],
      look: [3.5, 11.9, 1.1],
      links: [
        ["cochera", "Salir a la cochera", [2.9, 11.6, 1.2]],
        ["studio", "Estudio", [4.6, 9.75, 1.2]],
        ["bano_pa", "Baño", [4.9, 9.2, 1]],
        ["pasillo", "Pasar a la casa", [2.8, 5, 0.9]],
      ],
    },
    {
      id: "pasillo",
      level: "pa",
      label: "Pasillo y escalera",
      desc: "Une el acceso con la cocina y la sala, y baja a las recámaras.",
      cam: [2.75, 6.6, 1.7],
      look: [5.5, 4.2, 1.1],
      links: [
        ["vestibulo", "Ir al vestíbulo", [2.8, 10.5, 1.1]],
        ["cocina", "Cocina", [6.2, 6.5, 1.1]],
        ["sala", "Sala y comedor", [4.6, 2, 1]],
        ["sala_tv", "Bajar a planta baja", [1.4, 6.4, 0.1]],
      ],
    },
    {
      id: "cocina",
      level: "pa",
      label: "Cocina",
      desc: "Isla con parrilla, cubierta de mármol y paso directo a la alacena.",
      cam: [7.55, 6.5, 1.7],
      look: [4.6, 5.9, 1],
      links: [
        ["servicio", "Alacena y servicio", [7.9, 8.6, 1.2]],
        ["sala", "Sala y comedor", [6, 3.2, 1]],
        ["pasillo", "Pasillo y escalera", [3, 6.5, 1.1]],
      ],
    },
    {
      id: "sala",
      level: "pa",
      label: "Sala y comedor",
      desc: "Ventanal de piso a techo hacia la calle Zacatepec y las lomas.",
      cam: [5.4, 1.35, 1.63],
      look: [6, 5.2, 1.1],
      links: [
        ["cocina", "Cocina", [7.6, 6, 1.3]],
        ["pasillo", "Pasillo y escalera", [2.7, 5.6, 1.3]],
      ],
    },
    {
      id: "studio",
      level: "pa",
      label: "Estudio o recámara",
      desc: "Escritorio, librero y sofá cama para visitas.",
      cam: [4.95, 11.1, 1.65],
      look: [5.7, 12.6, 1],
      links: [
        ["vestibulo", "Vestíbulo", [4.1, 9.8, 1.2]],
        ["bano_pa", "Baño", [4.6, 9.6, 0.9]],
      ],
    },
    {
      id: "bano_pa",
      level: "pa",
      label: "Baño de planta alta",
      desc: "Baño completo para el estudio y las visitas.",
      cam: [5.5, 9.1, 1.67],
      look: [6.6, 8.8, 1.1],
      links: [
        ["vestibulo", "Vestíbulo", [4.6, 9.3, 1.2]],
        ["studio", "Estudio", [4.6, 9.75, 1]],
      ],
    },
    {
      id: "servicio",
      level: "pa",
      label: "Alacena y patio de servicio",
      desc: "Lavadora, secadora y tarja al aire libre, junto a la alacena.",
      cam: [8.05, 9.95, 1.7],
      look: [6.8, 11.4, 1.1],
      links: [
        ["cocina", "Volver a la cocina", [7.8, 8, 1.2]],
        ["cochera", "Salir a la cochera", [7.65, 13.5, 1.2]],
      ],
    },
    {
      id: "sala_tv",
      level: "pb",
      label: "Sala de TV",
      desc: "El espacio familiar al que llegan las tres recámaras.",
      cam: [3.62, 6.3, -1.39],
      look: [3.4, 9, -1.8],
      links: [
        ["pasillo", "Subir a planta alta", [1.6, 7.6, -1.2]],
        ["bano_pb", "Baño", [3.6, 10, -1.9]],
        ["rec2", "Recámara 2", [4.2, 9.4, -1.8]],
        ["rec1", "Recámara 1", [4.6, 6, -1.9]],
        ["principal", "Recámara principal", [4.6, 4.95, -1.9]],
      ],
    },
    {
      id: "principal",
      level: "pb",
      label: "Recámara principal",
      desc: "Con salida al jardín, vestidor y baño propio.",
      cam: [6.15, 4.25, -1.39],
      look: [7.6, 2.2, -1.9],
      links: [
        ["patio", "Salir al jardín", [8.6, 3.4, -1.9]],
        ["vestidor", "Vestidor y baño", [5.4, 2.6, -1.9]],
        ["sala_tv", "Sala de TV", [4.1, 4.95, -1.8]],
      ],
    },
    {
      id: "vestidor",
      level: "pb",
      label: "Vestidor",
      desc: "Dos clósets de piso a techo, entre la recámara y el baño.",
      cam: [4.75, 2.54, -1.39],
      look: [4.5, 4.3, -1.7],
      links: [
        ["bano_principal", "Baño principal", [3.6, 2.54, -1.8]],
        ["principal", "Recámara principal", [5.5, 2.54, -1.8]],
      ],
    },
    {
      id: "bano_principal",
      level: "pb",
      label: "Baño principal",
      desc: "Regadera amplia, lavabo con espejo iluminado y luz natural desde arriba.",
      cam: [3.08, 3.25, -1.39],
      look: [2.6, 1.9, -1.7],
      links: [
        ["vestidor", "Vestidor", [3.6, 2.54, -1.8]],
      ],
    },
    {
      id: "rec1",
      level: "pb",
      label: "Recámara 1",
      desc: "Cama queen, clóset completo tras la cabecera y salida al jardín.",
      cam: [7.75, 6.7, -1.39],
      look: [6, 7.6, -2],
      links: [
        ["patio", "Salir al jardín", [8.6, 7.2, -1.9]],
        ["sala_tv", "Sala de TV", [4.1, 6, -1.8]],
      ],
    },
    {
      id: "rec2",
      level: "pb",
      label: "Recámara 2",
      desc: "Dos camas individuales, clóset y vista a la terraza del patio.",
      cam: [6.75, 9.85, -1.39],
      look: [6.7, 11.8, -2],
      links: [
        ["terraza_patio", "Salir a la terraza", [8.6, 10.6, -1.9]],
        ["bano_pb", "Baño", [4.1, 9.6, -2.1]],
        ["sala_tv", "Sala de TV", [4.1, 9.35, -1.7]],
      ],
    },
    {
      id: "bano_pb",
      level: "pb",
      label: "Baño de planta baja",
      desc: "Baño completo para las recámaras 1 y 2.",
      cam: [3.15, 11.05, -1.39],
      look: [2.5, 11.6, -1.8],
      links: [
        ["sala_tv", "Sala de TV", [3.6, 9.9, -1.7]],
      ],
    },
    {
      id: "patio",
      level: "pb",
      label: "Patio y espejo de agua",
      desc: "Árboles, piedra volcánica y espejo de agua, a la vista de las tres recámaras.",
      cam: [10.55, 5.2, -1.47],
      look: [12.4, 5.8, -1.8],
      links: [
        ["principal", "Recámara principal", [8.6, 2.8, -1.6]],
        ["rec1", "Recámara 1", [8.6, 7.3, -1.6]],
        ["terraza_patio", "Terraza y muro verde", [12, 10.2, -2]],
      ],
    },
    {
      id: "terraza_patio",
      level: "pb",
      label: "Terraza y muro verde",
      desc: "Zona para sentarse, frente al muro verde y bajo el gimnasio.",
      cam: [12.75, 10.15, -1.29],
      look: [11.4, 13, -1.6],
      links: [
        ["patio", "Espejo de agua", [11, 5, -1.9]],
        ["rec2", "Recámara 2", [8.6, 10.6, -1.6]],
        ["gimnasio", "Subir al gimnasio", [14.3, 11.8, -1]],
      ],
    },
    {
      id: "azotea",
      level: "az",
      label: "Terraza de azotea",
      desc: "Pérgola, sala exterior y barra con asador, sobre el gimnasio.",
      cam: [12.55, 15, 4.93],
      look: [11.4, 18.2, 4.3],
      links: [
        ["azotea_verde", "Azotea verde y paneles", [8, 14, 4.4]],
        ["cochera", "Bajar a la cochera", [9.4, 19.4, 3.8]],
      ],
    },
    {
      id: "azotea_verde",
      level: "az",
      label: "Azotea verde y paneles",
      desc: "Huerto, jardín ligero sobre la cochera y 12 paneles solares.",
      cam: [6.9, 14.45, 4.93],
      look: [5.2, 17.5, 3.9],
      links: [
        ["azotea", "Terraza con asador", [10.5, 15, 4.5]],
      ],
    },
  ];

  // Recuadro del mapa: el mismo de blender/plantas_recorrido.py, más margen para la calle.
  const MAP = { x0: -5, y1: 21.2, w: 20.6, h: 27.2 };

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
