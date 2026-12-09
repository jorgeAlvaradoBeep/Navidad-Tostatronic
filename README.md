# Navidad Tostatronic

Decoración navideña con tiras LED WS2812B para la fachada de la tienda de electrónica Tostatronic:

- **Pantalla LED** de 60 x 30 píxeles (1800 LEDs) sobre una placa de acrílico de 2000 x 1020 mm colgada del barandal del balcón.
- **33 tiras colgantes** bajo la losa (654 LEDs) a lo largo de 7.2 m.
- Control con **WLED** en ESP32.

![Montaje de noche sobre la fachada](montaje/preview_noche.jpg)

![Render de la pantalla 60 x 30](render/pantalla_60x30.jpg)

## Contenido

| Carpeta | Qué hay |
|---|---|
| `montaje/` | Montaje 2D de la decoración sobre la foto de la fachada (día y noche) |
| `blender/` | Scripts: escena 3D y renders (`fachada.py`, `glow.py`), piezas imprimibles (`sujetadores.py`, `seccion.py`, `etiquetas.py`), archivo de corte láser (`acrilico.py`) |
| `stl/` | Piezas para imprimir: abrazadera al PTR del barandal, peine para las tiras, clip de muro |
| `acrilico/` | DXF/SVG de corte, plano acotado y orden de corte (**preliminar**) |
| `render/` | Renders de la escena y de las piezas |

Estado, decisiones, comandos para regenerar todo, pendientes y lista de materiales: **[HANDOFF.md](HANDOFF.md)**.
