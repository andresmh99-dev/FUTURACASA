# Lote 8, Manzana 147 — Fraccionamiento México (Morelia, Mich.)

Expediente digital interactivo y repositorio abierto para el proyecto residencial **Lote 8, Manzana 147**, ubicado en el Fraccionamiento México, Colonia Puerto de Buenavista, Morelia, Michoacán. Listo para publicar directamente en **GitHub Pages** sin paso de compilación.

## Qué incluye este sitio
- **Propuesta de ampliación (anteproyecto P-1)**: cochera techada, gimnasio, terraza en azotea, azotea verde y jardines, con 6 renders, comparador antes/después y plantas 1:100. El proyecto A-1 original no se modifica.
- **Recorrido 360° de toda la casa con la ampliación**: 25 paradas equirectangulares (`3072×1536`, Blender 5 Cycles), una por espacio, agrupadas por nivel (calle, acceso y planta alta, planta baja y patio, azotea), con puntos para pasar de un cuarto a otro, mapa de ubicación y modo guiado. Los baños, el vestidor, la sala TV, la alacena y la lavandería se amueblaron según la Lámina A-1.
- **Recorrido a pie (`caminar.html`)**: se camina por la casa con teclado, palanca táctil o tocando el piso. Respeta muros, muebles y escaleras, abre puertas al acercarse y tiene paseo guiado. La luz se calcula antes en Cycles y se guarda por vértice.
- **Maqueta 3D Interactiva abierta (Three.js)**: visor WebGL con 7 paradas guiadas, modo *Caminar dentro* (`WASD` / flechas / cruceta móvil), toggles por nivel (*Azotea*, *1ª Planta*, *Sótano*), corte horizontal y **exportación directa a `.GLB`** (formato abierto).
- **Galería de 5 Renders Arquitectónicos** con visor Lightbox a pantalla completa.
- **Poligonal Topográfica Interactiva (SVG a escala real desde UTM)** sincronizada con el **Cuadro de Construcción** (`281.30 m²`, perímetro `68.23 m`).
- **Visor Dual de Planos Oficiales (PDF)**: alterna entre la **Lámina Arquitectónica A-1** (*Arq. Salvador Emmanuel Valencia Contreras*) y el **Levantamiento Topográfico Hoja 1 de 2** (*Arq. José Alberto Méndez Aguilar*).

## Cuadro de Construcción (UTM)

| Lado (EST → PV) | Rumbo | Distancia (m) | Vértice | UTM X | UTM Y | Colindancia |
| --- | --- | ---: | :---: | ---: | ---: | --- |
| 1 → 2 | S 59° 44' 21" W | 13.06 | 2 | 276,452.185 | 2,178,455.250 | Lote 9 |
| 2 → 3 | S 24° 31' 18" E | 20.10 | 3 | 276,460.527 | 2,178,436.963 | Calle |
| 3 → 4 | N 59° 44' 21" E | 15.07 | 4 | 276,473.544 | 2,178,444.557 | Calle Zacatepec |
| 4 → 1 | N 30° 15' 39" W | 20.00 | 1 | 276,463.465 | 2,178,461.832 | Lote 7 |

## Casa nueva desde cero (anteproyecto N-1)

Opción alterna para comparar con la casa actual: estructura de acero y tres contenedores de 20 pies high cube, dibujada sobre el topográfico. No modifica la A-1 ni la propuesta P-1, y todavía no aparece en el sitio.

```bash
pip install bpy==5.3.1 shapely
python blender/casa_nueva.py       # revisa medidas y dibuja plantas y corte (assets/casa-nueva/*.svg)
python blender/casa_nueva_3d.py    # vistas (SHOTS=aerea,esquina,jardin,terraza)
python blender/instalacion_electrica.py  # planos eléctricos en PDF de las dos casas; acepta nueva o actual (assets/casa-nueva/electrica y assets/propuesta)
```

## Estructura del repositorio

```text
.
├── index.html                                  # Sitio web interactivo (listo para GitHub Pages)
├── styles.css                                  # Estilos arquitectónicos y diseño responsive
├── app.js                                      # Poligonal SVG UTM, lightbox y selector dual PDF
├── tour360.js                                  # Visor 360°: paradas, niveles, mapa y modo guiado
├── recorrido-datos.js                          # Paradas y niveles que comparten los dos recorridos
├── caminar.html, caminar.css, caminar.js       # Recorrido a pie
├── casa-l8-model.js                            # Modelo 3D paramétrico abierto
├── viewer3d.js                                 # Visor 3D interactivo, caminar libre y exportador .GLB
├── .nojekyll                                   # Desactiva Jekyll en GitHub Pages
├── blender/
│   ├── casa_l8_mexico.blend                    # Proyecto abierto editable en Blender 5 (1:1 exacto)
│   └── render_tour_360.py                      # Escena A-1 original y sus 8 panoramas
└── assets/
    ├── plano-arquitectonico-A1.pdf             # Lámina arquitectónica A-1
    ├── levantamiento-topografico-lote8.pdf     # Levantamiento topográfico oficial (Hoja 1 de 2)
    ├── L8_MEXICO_SKP_3.skp                     # Archivo original SketchUp 2025 (referencia)
    ├── L8_MEXICO_SKP_3.glb                     # Geometría base abierta GLB (1:1 exacto)
    ├── modelo-skp-preview.png                  # Vista previa extraída del .skp
    ├── galeria/                                # 5 renders arquitectónicos de referencia
    └── panoramas/                              # 8 panoramas del proyecto A-1 original (ya no se usan en el sitio)
```

## Regenerar los panoramas del proyecto A-1 original

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python "blender\render_tour_360.py"
```

## Regenerar la propuesta de ampliación

```bash
pip install bpy==5.3.1                      # o usar Blender 5.3 con --background --python
python blender/propuesta_ampliacion.py      # renders y casa_l8_propuesta.blend
python blender/planos_propuesta.py          # plantas en SVG
python blender/recorrido_360.py             # las 25 vistas del recorrido (assets/recorrido)
python blender/plantas_recorrido.py         # mini plantas del mapa del recorrido
python blender/mapa_caminata.py             # piso transitable del recorrido a pie (assets/caminata.json)
python blender/exportar_caminata.py         # modelo con luz calculada (assets/caminata)
VARIANTE=propuesta python blender/export_web_glb.py  # maqueta 3D de la propuesta
```

El `.blend` original (`casa_l8_mexico.blend`) solo se lee. Con `SHOTS=cochera RES=640x360 SAMPLES=20` se obtiene una vista de prueba.

## Cómo publicar en GitHub Pages

1. Crea un repositorio vacío en https://github.com/new (por ejemplo, `lote8-fracc-mexico`).
2. Conecta este repositorio local y sube la rama `main`:
   ```powershell
   git remote add origin https://github.com/TU-USUARIO/lote8-fracc-mexico.git
   git push -u origin main
   ```
3. En GitHub, ve a **Settings → Pages**, elige **Source: Deploy from a branch**, rama **`main`** y carpeta **`/ (root)`**, y guarda.
