# HANDOFF — Navidad Tostatronic

Estado al 2026-12-09. Este documento es la fuente de verdad para continuar el proyecto sin la conversación original.

## 1. Objetivo

Decoración navideña para la fachada de Tostatronic con tiras WS2812B:

1. **Pantalla LED**: placa de acrílico de 2000 x 1020 mm colgada del lado de la calle del barandal del balcón, con 30 renglones horizontales de tira a 30 LED/m → matriz de **60 x 30 = 1800 LEDs**, paso entre renglones 34 mm, 60 m de tira (12 rollos de 5 m).
2. **Muro**: 33 tiras colgantes bajo la losa a lo largo de 7.2 m, una cada ~20 cm, largos mezclados de 40/60/80/100 cm → **654 LEDs, 21.8 m** de tira.

Vista previa: `montaje/preview_noche.jpg`, `montaje/preview_dia.jpg`, `render/pantalla_60x30.jpg`.

## 2. Decisiones confirmadas por Jorge

| Tema | Decisión |
|---|---|
| Pantalla | 60 x 30 LEDs (la del render `render/pantalla_60x30.jpg`), 30 LED/m, paso 34 mm |
| Tira | WS2812B con funda de silicón: 10 mm de ancho, 3 mm de espesor al centro, abombada (más delgada en las orillas) |
| Muro | Tiras colgantes como en el primer montaje (33 tiras, ~20 cm, 40/60/80/100 cm) |
| Pasamanos del barandal | PTR 32 x 51 mm **acostado**: cara de 51 mm arriba, caras de 32 mm verticales |
| Abrazadera | Diseño aceptado; sobresale 18 mm arriba del pasamanos |
| Acrílico | **6 mm** (el taller solo tiene 3 y 6 mm). La geometría del corte no cambia; el texto de la orden ya dice 6 mm |
| Fuentes pantalla | 2 x 5 V 30 A: una para los 15 renglones de arriba, otra para los 15 de abajo, tierra común; limitador WLED ~50 A total |
| Fuente muro | Fuente aparte de 5 V 15–20 A |
| Control | WLED (v16.0.1 era la última al investigar). 1 ESP32 para la pantalla (matriz 2D serpentina, 4 salidas de 8+8+7+7 renglones); 1 ESP32 para el muro (3–4 salidas; cada tira colgante necesita cable de retorno de datos hasta la siguiente). Opcional: 3.er ESP32 "central" como director del show |
| Interfaz de datos | Level shifter 74AHCT125, resistencia en serie 220–470 Ω, capacitor 1000 µF en la entrada de cada fuente/tramo |

Medidas reales dadas por Jorge: fachada azul 7.2 m de ancho, barandal 1.02 m de alto, piso del balcón a techo 2.9 m. **Todo lo demás de la escena de Blender está estimado a partir de la foto.**

## 3. Estado de los entregables

| Entregable | Archivos | Estado |
|---|---|---|
| Montaje 2D sobre la foto de la fachada | `montaje/montaje_dia.jpg`, `montaje_noche.jpg`, `preview_*.jpg`, `zoom_*.jpg` | Terminado. El script que lo generó **no está en el repo** (no se puede regenerar tal cual) |
| Escena 3D y renders | `blender/fachada.py`, `blender/glow.py`, `blender/fachada.blend`, `render/dia_calle.jpg`, `noche_calle.jpg`, `noche_cerca.jpg`, `pantalla_60x30.jpg` | Terminado (ilustrativo; medidas estimadas salvo las de la sección 2) |
| Piezas imprimibles | `blender/sujetadores.py` → `stl/*.stl`, `stl/sujetadores.blend`, `render/sujetadores_*.jpg`, `render/ptr_orientacion.jpg` | STL listos, **sin probar físicamente** |
| Corte transversal de la abrazadera | `blender/seccion.py` → `render/ptr_seccion.jpg` | Terminado |
| Archivo de corte láser del acrílico | `blender/acrilico.py` → `acrilico/*.dxf`, `*.svg`, `plano_acrilico.png/.pdf`, `vista_previa_dxf.png`, `orden_de_corte.txt` | **PRELIMINAR — no mandar a cortar** hasta tener las medidas pendientes. Generado con `--R 900` |
| Diagrama de cableado | — | Pendiente |
| Configuración WLED / animaciones | — | Pendiente |

### Piezas STL (`stl/`)

| Archivo | Uso | Cantidad |
|---|---|---|
| `abrazadera_cuerpo_ptr_acostado_32alto.stl` + `abrazadera_tapa_ptr_acostado_32alto.stl` | Sujeta el acrílico al PTR; 2 tornillos M5 pasados, barrenos a 68 mm (= 2 renglones) | 6 juegos (3 en el pasamanos, 3 en el tubo inferior) |
| `peine_pantalla_5x34mm.stl` | Regleta vertical que fija 5 renglones de tira a paso de 34 mm; 2 tornillos M3 | ~36 (6 columnas x 6) |
| `clip_muro.stl` | Clip con oreja para pija #8 + canal a presión para la tira colgante + canal lateral para el cable de retorno de datos | ~80 |

Material final: PETG o ASA (exterior). La placa de prueba se imprimió en PLA.

### Corte del acrílico (resumen de `acrilico/orden_de_corte.txt`)

- 2000 x 1020 mm, acrílico cast 6 mm, esquinas R5, color humo/negro (o transparente).
- 72 barrenos Ø3.6 mm (peines) + 12 ranuras 60 x 6.5 mm (abrazaderas) = 85 contornos, todos en capa `CORTE`.
- Origen arriba a la izquierda visto desde la calle, y hacia abajo; todos los barrenos sobre líneas y = 34·k, en el hueco libre de 24 mm entre tiras.
- Con R = 900: ranuras de la abrazadera inferior en y = 918 y 986.
- La sección "NOTAS INTERNAS" del final del .txt **no se manda al taller**.

## 4. Cómo regenerar

Requisitos: Blender 5.3 (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`, se maneja en modo headless por script, sin MCP); Python 3 con `Pillow` y `ezdxf` (`pip install pillow ezdxf`). Ejecutar desde la raíz del repo. Abajo, `blender` = la ruta completa al ejecutable.

```powershell
# Archivo de corte del acrílico (Python normal, NO Blender). Sobrescribe todo acrilico/, incluido orden_de_corte.txt
python blender/acrilico.py --R 900
#   El default interno es R = 908, que NO cabe: sale con error (código 2). R máximo con placa de 1020 mm = 900.
#   Cambiar --R por la medida real cuando Jorge la dé. Regenerado el 2026-12-09: .txt y .svg idénticos; .dxf solo difiere en fecha/GUID.

# Piezas imprimibles: STL + stl/sujetadores.blend + render/sujetadores_*.jpg + puntos para las cotas
& blender --background --python blender/sujetadores.py -- stl render tmp
python blender/etiquetas.py tmp render/ptr_orientacion.jpg     # cotas sobre ptr_orientacion_raw.png
python blender/seccion.py                                      # render/ptr_seccion.jpg (lee las constantes de sujetadores.py)

# Escena de la fachada (render PNG) + resplandor de LEDs (JPG)
& blender --background --python blender/fachada.py -- --mode noche --cam calle --out render/noche_calle.png
python blender/glow.py render/noche_calle.png render/noche_calle.jpg [ganancia]
#   --mode noche|dia   --cam calle|cerca|pantalla|lado   --rows 30  --cols 60  --wall_pitch 0.20
#   --wall_density 30  --samples 96  --res 1600  --blend blender/fachada.blend (guarda la escena)
#   Nota: el ejemplo del docstring de fachada.py dice --rows 17 (versión vieja); el default actual 30 es el confirmado.
```

`tmp` es cualquier carpeta temporal (no se versiona). `blender/sujetadores.py` toma las medidas de sus constantes al inicio (`PTR_D, PTR_H`, `HOLG`, `ACR`, `TIRA_W, TIRA_T`, `TOL`, `OFF_SUP`, `SEP_BARRENOS`); `blender/acrilico.py` igual (`R_PASAMANOS_A_TUBO_INF`, `ALTO_TUBO_INF`, columnas de peines y abrazaderas).

### Impresión 3D (Bambu A1)

- El laminado se hace en **otro repo**: `C:\Users\jorge\source\repos\Impresiones 3D` (no se versiona aquí). Placa de prueba: `Trabajos\2026\Diciembre\9\1\impresion\placa_1.gcode.3mf` — cuerpo de abrazadera + tapa + peine + clip, PLA, 3 h 29 min, 96.2 g, $33.66 MXN.
- Ojo: el `perfiles.py` de las plantillas de Impresiones 3D **no** carga las plantillas de G-code de máquina del A1 (queda G-code de inicio genérico). Usar el de `C:\Users\jorge\OneDrive\Documents\GitHub\dispensador-perros\cad\impresion\perfiles.py`, que sí las carga.
- No iniciar impresiones sin coordinar con Jorge. El 2026-12-09 la impresión se mandó (al parecer desde su lado, AMS ranura A2, PLA negro) y se detuvo en la capa 0 con error de alimentación de filamento (HMS 1200-8006), esperando a Jorge en la impresora. **Resultado de la prueba de ajuste: desconocido.**

## 5. Pendientes de Jorge (medidas y pruebas)

1. **(a) R**: distancia de la cara superior del pasamanos a la cara superior del tubo inferior del barandal. El archivo supone 900 mm; con más de 900 no cabe en la placa de 1020 mm con la abrazadera inferior actual.
2. **(b)** Medida y orientación del tubo inferior (se supuso 32 mm de alto).
3. **(c)** Separación entre barrotes verticales y postes intermedios (se supuso barrote 12 mm, paso ~125 mm).
4. **(d)** ¿Ensanchar la placa a 2040 mm para dejar 20 mm por lado para conectores/soldaduras de las tiras? (hoy tira = 2000 mm = ancho de placa, sin margen).
5. ~~**(e)** Resultado de la prueba de impresión~~ — 2026-12-10: Jorge reporta que la placa de prueba "quedó perfecta" (PLA negro).

**Clips de muro (2026-12-10):** el montaje aprobado tiene 33 tiras colgantes → 1 clip por tira en el extremo superior (la tira cuelga al aire) = 33; se laminó una cama de 36 (3 de repuesto), rejilla 9 x 4, PLA, 4 h 20 min, 117.6 g, en `Impresiones 3D\Trabajos\2026\Diciembre\10\1\impresion\placa_1.gcode.3mf`. Caben hasta ~55 por cama. Enviada a la A1 con la ranura A2 y quedó en pausa en la capa 0 por error de alimentación de filamento (HMS 1200-8006, el mismo de ayer en A2); pendiente de que Jorge la destrabe o la reenvíe con otra ranura.

**Medidas dadas por Jorge el 2026-12-10** (guía: `render/medidas_pendientes.jpg`; faltan A/R, C2 centro a centro, D postes, E1 largo libre):
- (B) El tubo inferior es igual al pasamanos (PTR 32 x 51).
- (E2) El tubo inferior está prácticamente pegado al piso → la abrazadera actual NO sirve abajo (su ceja inferior necesita ~35 mm libres bajo el tubo), y con barandal de 1.02 m R sería ~988 mm (> 900): la placa quizá ni alcance el tubo inferior.
- (C1) Los barrotes miden 32 mm de ancho (el mismo PTR "volteado"), no 12 mm como se supuso. Por confirmar: 32 de frente x 51 de fondo. Si es así, la misma abrazadera girada 90° abraza un barrote (tornillos a 68 mm en horizontal) y sirve como sujeción inferior.

## 6. Siguientes pasos

1. Con R, tubo inferior y barrotes: regenerar `acrilico/` con `python blender/acrilico.py --R <R>`, revisar el plano y quitar el sello PRELIMINAR solo cuando esté confirmado.
2. Variante de abrazadera para el tubo inferior (hoy se usa la misma pieza; si R > 900, ver opciones que imprime el script: alargar placa, ambos tornillos arriba del tubo con otra pieza, o subir la pantalla).
3. Ajustar `TOL`/`LIP`/`TIRA_T`/`HOLG` en `blender/sujetadores.py` según la prueba física y reimprimir en PETG/ASA.
4. Diagrama de cableado: inyección de corriente por renglón/tramo, 2 fuentes de 30 A para la pantalla + 1 de 15–20 A para el muro, tierra común, fusibles por tramo.
5. Configuración WLED: matriz 2D 60 x 30 serpentina en 4 salidas (8+8+7+7 renglones), limitador ~50 A; muro en 3–4 salidas; sincronización entre ESP32.
6. Animaciones/textos (Feliz Navidad, árbol, nieve, etc.).

## 7. Riesgos y cosas no verificadas

- **Espesor del acrílico en `sujetadores.py`**: la constante `ACR` sigue en 4.5 mm; solo afecta la longitud de tornillo calculada y los renders, no la geometría de los STL. Con 6 mm el cálculo del script (`5·ceil((ACR + 6 + 51 + 7 + 6)/5)`) da **M5 x 80** en lugar de M5 x 75. Confirmar el largo antes de comprar; el comentario de `TIRA_T` dice "4 SIN CONFIRMAR" pero el valor usado es 3.0 (medida de Jorge).
- El PTR de 2" x 1 1/4" no se encontró en los catálogos mexicanos consultados; las piezas están dimensionadas con la medida de Jorge (32 x 51).
- Piezas impresas sin probar.
- El DXF no se ha abierto en CorelDRAW/AutoCAD (solo se re-leyó con ezdxf: 2000 x 1020 mm, $INSUNITS = mm, auditoría sin errores).
- El soporte de matriz 2D de WLED v16 no se confirmó en la documentación.
- El tornillo inferior de la abrazadera de abajo no tiene tubo detrás: apretar firme pero sin exceso (puede doblar/romper el acrílico).
- Consumo: 1800 LEDs a 60 mA = 108 A teóricos en blanco total; por eso el limitador de ~50 A. Muro: 654 LEDs = ~39 A teóricos → limitador acorde a la fuente de 15–20 A.

## 8. Lista de materiales estimada

| Concepto | Cantidad | Nota |
|---|---|---|
| Tira WS2812B 30 LED/m con funda de silicón, rollo 5 m | 12 (pantalla) + 5 (muro: 21.8 m) | Verificar sobrante para cortes |
| Placa acrílico cast 6 mm, 2000 x 1020 (o 2040) mm, corte láser | 1 | Ver `acrilico/orden_de_corte.txt` |
| Fuente 5 V 30 A | 2 | Pantalla, mitad superior / mitad inferior |
| Fuente 5 V 15–20 A | 1 | Muro |
| ESP32 con WLED | 2 (+1 opcional "central") | |
| 74AHCT125 | 2 | Uno por ESP32 |
| Resistencia 220–470 Ω | 1 por salida de datos (~8) | |
| Capacitor 1000 µF (≥ 10 V) | 1 por fuente/tramo | |
| Abrazadera (cuerpo + tapa) impresa | 6 juegos | PETG/ASA |
| Tornillo M5 + rondana + tuerca | 12 | M5 x 75 en el plan original; con acrílico de 6 mm el script da M5 x 80 |
| Peine impreso | ~36 | PETG/ASA |
| Tornillo M3 + tuerca | ~72 | Longitud por confirmar con la pieza impresa |
| Clip de muro impreso | ~80 | PETG/ASA |
| Pija #8 + taquete | ~80 | |
| Cable de alimentación (inyección), cable de datos de retorno para el muro, fusibles, caja estanca | — | Por definir en el diagrama de cableado |
