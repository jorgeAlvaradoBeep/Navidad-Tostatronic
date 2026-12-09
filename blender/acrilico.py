# -*- coding: utf-8 -*-
"""
Paquete de corte laser para la placa de acrilico de la pantalla LED.

Python normal (NO Blender).  Requiere Pillow y ezdxf  (pip install ezdxf).

    python blender/acrilico.py            # usa los valores supuestos de abajo
    python blender/acrilico.py --R 900    # sobrescribe R (medida pendiente)

Genera en  acrilico/ :
    pantalla_acrilico_2000x1020.dxf   (R2000, mm, 1:1, capa CORTE)
    pantalla_acrilico_2000x1020.svg   (mm, trazo fino)
    plano_acrilico.png / .pdf         (plano acotado para personas)
    orden_de_corte.txt                (texto para el taller)
    vista_previa_dxf.png              (render del DXF re-leido, para verificar)

Convencion: origen en la esquina SUPERIOR IZQUIERDA de la placa vista desde
la calle (cara de las tiras).  x hacia la derecha, y hacia ABAJO, en mm.
Lineas de reticula ("grid") en y = 34*k (k = 0..30); centros de tira en
y = 17 + 34*j (j = 0..29).  Todos los barrenos van SOBRE lineas de reticula,
en el hueco libre de 24 mm entre tiras.
"""
import argparse
import math
import os
import sys

# =====================================================================
#  PARAMETROS  (todo en mm)
# =====================================================================
ANCHO, ALTO = 2000.0, 1020.0        # placa
ESPESOR = 6.0                        # acrilico cast
RADIO_ESQUINA = 5.0

PASO = 34.0                          # paso entre renglones de tira
N_TIRAS = 30
ANCHO_TIRA = 10.0                    # WS2812B
LARGO_TIRA = 2000.0

# --- peines (regletas impresas, verticales, 170 mm, 5 renglones) ---
D_PEINE = 3.6                        # barreno M3 con holgura
LARGO_PEINE = 170.0
ANCHO_PEINE = 14.0                   # ancho de la regleta (sujetadores.py: PW)
PEINE_BARRENOS = (34.0, 136.0)       # desde el extremo superior del peine
PEINES_POR_COLUMNA = 6
X_COLUMNAS_PEINE = [60.0, 436.0, 812.0, 1188.0, 1564.0, 1940.0]

# --- abrazaderas al barandal (2 tornillos M5 c/u, ranura horizontal) ---
RANURA_ALTO = 6.5                    # ancho de la ranura (diametro de los extremos)
RANURA_LARGO = 60.0                  # largo total
RANURA_CC = RANURA_LARGO - RANURA_ALTO   # 53.5 centro a centro de arcos
ANCHO_ABRAZADERA = 40.0              # cuerpo de la abrazadera (sujetadores.py: CW)
X_COLUMNAS_ABRAZADERA = [250.0, 1000.0, 1750.0]
HOLGURA_TORNILLO_TUBO = 9.5          # centro de barreno a cara del tubo (minimo)

# abrazaderas superiores (pasamanos)
K_SUP_ARRIBA, K_SUP_ABAJO = 1, 3     # y = 34 y y = 102
Y_CARA_SUP_PASAMANOS = K_SUP_ARRIBA * PASO + HOLGURA_TORNILLO_TUBO   # 43.5

# abrazaderas inferiores (tubo inferior del barandal)
R_PASAMANOS_A_TUBO_INF = 908.0       # PENDIENTE: cara sup. pasamanos -> cara sup. tubo inferior
ALTO_TUBO_INF = 32.0                 # PENDIENTE: medida del tubo inferior
HOLGURA_TUBO_INF = 1.0

# barandal (solo para notas; PENDIENTE)
BARROTE_ANCHO = 12.0                 # PENDIENTE
BARROTE_PASO = 125.0                 # PENDIENTE (aprox.)

# --- reglas de verificacion ---
MARGEN_BORDE_MIN = 12.0              # de cualquier corte interior al borde
LIBRE_ABRAZ_PEINE_MIN = 20.0         # ranura/abrazadera vs peine
LIBRE_A_TIRA_MIN = 3.0               # borde de barreno a borde de tira
Y_MAX_RANURA = ALTO - 15.0

INCLUIR_REFERENCIA_EN_DXF = False    # lineas de centro de tira en capa REFERENCIA_NO_CORTAR

SELLO = "PRELIMINAR — NO ENVIAR A CORTE hasta confirmar medidas"

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(os.path.dirname(AQUI), 'acrilico')
NOMBRE = 'pantalla_acrilico_2000x1020'
FUENTE = 'C:/Windows/Fonts/arial.ttf'
FUENTE_N = 'C:/Windows/Fonts/arialbd.ttf'


# =====================================================================
#  GEOMETRIA
# =====================================================================
def es_reticula(y):
    k = y / PASO
    return abs(k - round(k)) < 1e-9


def calcular_abrazadera_inferior(R):
    """Devuelve dict con las dos y de ranura y las holguras resultantes.
    Lanza ValueError (en espanol) si no cabe."""
    y_t = Y_CARA_SUP_PASAMANOS + R
    y_b = y_t + ALTO_TUBO_INF + HOLGURA_TUBO_INF
    k_arr = math.floor((y_t - HOLGURA_TORNILLO_TUBO) / PASO + 1e-9)
    k_ab = math.ceil((y_b + HOLGURA_TORNILLO_TUBO) / PASO - 1e-9)
    y_arr, y_ab = k_arr * PASO, k_ab * PASO
    if y_ab > Y_MAX_RANURA:
        r_max = None
        # mayor R que todavia deja la ranura inferior en una linea valida
        k_lim = math.floor(Y_MAX_RANURA / PASO)
        r_max = (k_lim * PASO - HOLGURA_TORNILLO_TUBO - ALTO_TUBO_INF - HOLGURA_TUBO_INF
                 - Y_CARA_SUP_PASAMANOS)
        raise ValueError(
            "ERROR abrazadera inferior: con R = %.1f mm la cara superior del tubo inferior queda en "
            "y = %.1f y su cara inferior en y = %.1f. El tornillo de abajo necesita %.1f mm bajo el tubo "
            "(y >= %.1f) y la primera linea de reticula que lo cumple es y = %.0f, que esta fuera del "
            "limite y <= %.0f (placa de %.0f mm, margen 15 mm).\n"
            "  -> R maximo que cabe con esta placa: %.1f mm (tubo de %.0f + %.0f mm).\n"
            "  -> Opciones: medir R real; si R > %.1f, alargar la placa hacia abajo, o sujetar la "
            "parte baja con ambos tornillos ARRIBA del tubo (otra pieza impresa), o subir toda la "
            "pantalla (cambia la altura sobre el pasamanos)."
            % (R, y_t, y_b, HOLGURA_TORNILLO_TUBO, y_b + HOLGURA_TORNILLO_TUBO, y_ab, Y_MAX_RANURA,
               ALTO, r_max, ALTO_TUBO_INF, HOLGURA_TUBO_INF, r_max))
    return dict(R=R, y_t=y_t, y_b=y_b, y_arr=y_arr, y_ab=y_ab, sep=y_ab - y_arr,
                sobre_tubo=y_t - y_arr, bajo_tubo=y_ab - y_b)


def construir(R):
    inf = calcular_abrazadera_inferior(R)
    barrenos = []      # (x, y, d)
    for x in X_COLUMNAS_PEINE:
        for n in range(PEINES_POR_COLUMNA):
            for off in PEINE_BARRENOS:
                barrenos.append((x, n * LARGO_PEINE + off, D_PEINE))
    ranuras = []       # (cx, cy, largo, alto, grupo)
    for x in X_COLUMNAS_ABRAZADERA:
        for k in (K_SUP_ARRIBA, K_SUP_ABAJO):
            ranuras.append((x, k * PASO, RANURA_LARGO, RANURA_ALTO, 'sup'))
        for y in (inf['y_arr'], inf['y_ab']):
            ranuras.append((x, y, RANURA_LARGO, RANURA_ALTO, 'inf'))
    verificar_diseno(barrenos, ranuras)
    return barrenos, ranuras, inf


def dist_punto_segmento(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def verificar_diseno(barrenos, ranuras):
    errores = []
    strips = [(17 + PASO * j - ANCHO_TIRA / 2, 17 + PASO * j + ANCHO_TIRA / 2) for j in range(N_TIRAS)]
    feats = [(x, y, d / 2, 0.0, 'barreno') for x, y, d in barrenos] + \
            [(cx, cy, h / 2, (L - h) / 2, 'ranura') for cx, cy, L, h, _ in ranuras]
    for x, y, r, a, tipo in feats:
        if not es_reticula(y) or round(y / PASO) in (0, N_TIRAS):
            errores.append('%s en (%.1f, %.1f) no esta en una linea de reticula interior' % (tipo, x, y))
        for y0, y1 in strips:
            if y + r > y0 - LIBRE_A_TIRA_MIN and y - r < y1 + LIBRE_A_TIRA_MIN:
                errores.append('%s en (%.1f, %.1f) invade la tira %.0f..%.0f' % (tipo, x, y, y0, y1))
        m = min(x - a - r, ANCHO - (x + a + r), y - r, ALTO - (y + r))
        if m < MARGEN_BORDE_MIN:
            errores.append('%s en (%.1f, %.1f) a %.1f mm del borde (< %.0f)' % (tipo, x, y, m, MARGEN_BORDE_MIN))
    # ranuras vs barrenos de peine, y abrazadera (en su posicion extrema) vs columna de peine
    for cx, cy, L, h, _ in ranuras:
        a = (L - h) / 2
        for x, y, d in barrenos:
            libre = dist_punto_segmento(x, y, cx - a, cy, cx + a, cy) - h / 2 - d / 2
            if libre < LIBRE_ABRAZ_PEINE_MIN:
                errores.append('ranura (%.0f,%.0f) a %.1f mm del barreno (%.0f,%.0f)' % (cx, cy, libre, x, y))
        carrera = a  # el tornillo puede ir en cualquier punto de la ranura
        ab0, ab1 = cx - carrera - ANCHO_ABRAZADERA / 2, cx + carrera + ANCHO_ABRAZADERA / 2
        for xp in X_COLUMNAS_PEINE:
            p0, p1 = xp - ANCHO_PEINE / 2, xp + ANCHO_PEINE / 2
            libre = max(p0 - ab1, ab0 - p1)
            if libre < LIBRE_ABRAZ_PEINE_MIN:
                errores.append('abrazadera x=%.0f (deslizada al maximo) a %.1f mm del peine x=%.0f'
                               % (cx, libre, xp))
    # traslapes entre ranuras
    for i in range(len(ranuras)):
        for j in range(i + 1, len(ranuras)):
            a, b = ranuras[i], ranuras[j]
            if a[1] == b[1] and abs(a[0] - b[0]) < a[2] + 10:
                errores.append('ranuras traslapadas %s %s' % (a[:2], b[:2]))
    # barrenos duplicados
    if len(set((x, y) for x, y, _ in barrenos)) != len(barrenos):
        errores.append('barrenos duplicados')
    if errores:
        raise AssertionError('Verificacion de diseno fallo:\n  ' + '\n  '.join(errores))


# =====================================================================
#  DXF
# =====================================================================
def poly_contorno():
    """Vertices (X, Y, bulge) en coordenadas DXF (Y hacia arriba), CCW."""
    W, H, r = ANCHO, ALTO, RADIO_ESQUINA
    b = math.tan(math.radians(90) / 4)
    return [(r, 0, 0), (W - r, 0, b), (W, r, 0), (W, H - r, b),
            (W - r, H, 0), (r, H, b), (0, H - r, 0), (0, r, b)]


def poly_ranura(cx, cy_dxf, L, h):
    a, r = (L - h) / 2, h / 2
    return [(cx - a, cy_dxf - r, 0), (cx + a, cy_dxf - r, 1.0),
            (cx + a, cy_dxf + r, 0), (cx - a, cy_dxf + r, 1.0)]


def escribir_dxf(ruta, barrenos, ranuras):
    import ezdxf
    doc = ezdxf.new('R2000', setup=False)
    doc.units = ezdxf.units.MM
    doc.header['$INSUNITS'] = 4
    doc.header['$MEASUREMENT'] = 1
    doc.layers.add('CORTE', color=1)                     # rojo
    doc.layers.add('REFERENCIA_NO_CORTAR', color=8)      # gris
    msp = doc.modelspace()
    at = {'layer': 'CORTE', 'color': 256}
    msp.add_lwpolyline([(x, y, 0, 0, b) for x, y, b in poly_contorno()], format='xyseb',
                       close=True, dxfattribs=at)
    for x, y, d in barrenos:
        msp.add_circle((x, ALTO - y), d / 2, dxfattribs=at)
    for cx, cy, L, h, _ in ranuras:
        msp.add_lwpolyline([(x, y, 0, 0, b) for x, y, b in poly_ranura(cx, ALTO - cy, L, h)],
                           format='xyseb', close=True, dxfattribs=at)
    if INCLUIR_REFERENCIA_EN_DXF:
        for j in range(N_TIRAS):
            y = ALTO - (17 + PASO * j)
            msp.add_line((0, y), (ANCHO, y), dxfattribs={'layer': 'REFERENCIA_NO_CORTAR', 'color': 256})
    doc.header['$EXTMIN'] = (0, 0, 0)
    doc.header['$EXTMAX'] = (ANCHO, ALTO, 0)
    doc.saveas(ruta)


# =====================================================================
#  SVG
# =====================================================================
def escribir_svg(ruta, barrenos, ranuras):
    W, H, r = ANCHO, ALTO, RADIO_ESQUINA
    sw = 'stroke="#FF0000" stroke-width="0.0254" fill="none"'
    f = lambda v: ('%.4f' % v).rstrip('0').rstrip('.')
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="%smm" height="%smm" '
           'viewBox="0 0 %s %s">' % (f(W), f(H), f(W), f(H)),
           '<title>%s - corte (mm, 1:1)</title>' % NOMBRE,
           '<g id="CORTE" %s>' % sw]
    out.append('<path d="M %s 0 H %s A %s %s 0 0 1 %s %s V %s A %s %s 0 0 1 %s %s H %s '
               'A %s %s 0 0 1 0 %s V %s A %s %s 0 0 1 %s 0 Z"/>' % tuple(map(f, (
                   r, W - r, r, r, W, r, H - r, r, r, W - r, H, r, r, r, H - r, r, r, r, r))))
    for x, y, d in barrenos:
        out.append('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(d / 2)))
    for cx, cy, L, h, _ in ranuras:
        a, rr = (L - h) / 2, h / 2
        out.append('<path d="M %s %s H %s A %s %s 0 0 1 %s %s H %s A %s %s 0 0 1 %s %s Z"/>' % tuple(map(f, (
            cx - a, cy - rr, cx + a, rr, rr, cx + a, cy + rr, cx - a, rr, rr, cx - a, cy - rr))))
    out += ['</g>', '</svg>', '']
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(out))


# =====================================================================
#  VERIFICACION: lector DXF independiente (no usa ezdxf) + vista previa
# =====================================================================
def leer_dxf_simple(ruta):
    with open(ruta, 'r', encoding='utf-8', errors='replace') as fh:
        lineas = [l.rstrip('\r\n') for l in fh]
    pares = [(int(lineas[i].strip()), lineas[i + 1].strip()) for i in range(0, len(lineas) - 1, 2)]
    # solo seccion ENTITIES
    ents, en_ent, actual = [], False, None
    for i, (c, v) in enumerate(pares):
        if c == 2 and v == 'ENTITIES' and pares[i - 1] == (0, 'SECTION'):
            en_ent = True
            continue
        if not en_ent:
            continue
        if c == 0:
            if actual:
                ents.append(actual)
            if v == 'ENDSEC':
                break
            actual = {'tipo': v, 'pares': []}
        else:
            actual['pares'].append((c, v))
    resultado = []
    for e in ents:
        p = e['pares']
        capa = next((v for c, v in p if c == 8), '')
        if e['tipo'] == 'CIRCLE':
            g = {c: float(v) for c, v in p if c in (10, 20, 40)}
            resultado.append(dict(tipo='CIRCLE', capa=capa, c=(g[10], g[20]), r=g[40]))
        elif e['tipo'] == 'LWPOLYLINE':
            flags = int(next(v for c, v in p if c == 70))
            verts = []
            for c, v in p:
                if c == 10:
                    verts.append([float(v), 0.0, 0.0])
                elif c == 20:
                    verts[-1][1] = float(v)
                elif c == 42:
                    verts[-1][2] = float(v)
            resultado.append(dict(tipo='LWPOLYLINE', capa=capa, cerrada=bool(flags & 1), v=verts))
        else:
            resultado.append(dict(tipo=e['tipo'], capa=capa))
    return resultado


def muestrear_poly(verts, cerrada=True, pasos=24):
    pts = []
    n = len(verts)
    for i in range(n if cerrada else n - 1):
        x0, y0, b = verts[i]
        x1, y1, _ = verts[(i + 1) % n]
        if abs(b) < 1e-12:
            pts.append((x0, y0))
            continue
        th = 4 * math.atan(b)
        ch = math.hypot(x1 - x0, y1 - y0)
        rad = ch / (2 * math.sin(th / 2))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        dd = rad * math.cos(th / 2)
        nx, ny = -(y1 - y0) / ch, (x1 - x0) / ch
        cx, cy = mx + nx * dd, my + ny * dd
        a0 = math.atan2(y0 - cy, x0 - cx)
        for s in range(pasos):
            a = a0 + th * s / pasos
            pts.append((cx + abs(rad) * math.cos(a), cy + abs(rad) * math.sin(a)))
    pts.append(pts[0])
    return pts


def verificar_dxf(ruta, ruta_png, n_barrenos, n_ranuras):
    from PIL import Image, ImageDraw
    ents = leer_dxf_simple(ruta)
    rep = []
    corte = [e for e in ents if e['capa'] == 'CORTE']
    otros_tipos = [e['tipo'] for e in corte if e['tipo'] not in ('CIRCLE', 'LWPOLYLINE')]
    assert not otros_tipos, 'entidades no esperadas en CORTE: %s' % otros_tipos
    circs = [e for e in corte if e['tipo'] == 'CIRCLE']
    polys = [e for e in corte if e['tipo'] == 'LWPOLYLINE']
    assert all(e['cerrada'] for e in polys), 'hay polilineas abiertas'
    # contorno = la poli de 8 vertices
    contorno = [p for p in polys if len(p['v']) == 8]
    ranuras = [p for p in polys if len(p['v']) == 4]
    assert len(contorno) == 1 and len(ranuras) + 1 == len(polys)
    pts = [pt for p in polys for pt in muestrear_poly(p['v'], pasos=180)]
    pts += [(c['c'][0] + c['r'] * dx, c['c'][1] + c['r'] * dy) for c in circs
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    xmin, xmax = min(p[0] for p in pts), max(p[0] for p in pts)
    ymin, ymax = min(p[1] for p in pts), max(p[1] for p in pts)
    assert abs(xmin) < 1e-6 and abs(ymin) < 1e-6 and abs(xmax - ANCHO) < 1e-6 and abs(ymax - ALTO) < 1e-6, \
        'caja envolvente %s' % ((xmin, ymin, xmax, ymax),)
    rep.append('caja envolvente: X %.3f..%.3f  Y %.3f..%.3f  -> %.3f x %.3f mm'
               % (xmin, xmax, ymin, ymax, xmax - xmin, ymax - ymin))
    assert len(circs) == n_barrenos and all(abs(c['r'] * 2 - D_PEINE) < 1e-9 for c in circs)
    rep.append('circulos d%.1f: %d' % (D_PEINE, len(circs)))
    centros = []
    for c in circs:
        y = ALTO - c['c'][1]
        assert es_reticula(y), 'barreno fuera de reticula y=%s' % y
        centros.append((round(c['c'][0], 6), round(c['c'][1], 6)))
    for p in ranuras:
        v = p['v']
        bul = sorted(abs(b) for _, _, b in v)
        assert bul == [0, 0, 1, 1], 'ranura mal formada'
        cx = sum(q[0] for q in v) / 4
        cy = sum(q[1] for q in v) / 4
        L = max(q[0] for q in v) - min(q[0] for q in v) + RANURA_ALTO
        hh = max(q[1] for q in v) - min(q[1] for q in v)
        assert abs(L - RANURA_LARGO) < 1e-6 and abs(hh - RANURA_ALTO) < 1e-6
        assert es_reticula(ALTO - cy), 'ranura fuera de reticula'
        centros.append((round(cx, 6), round(cy, 6)))
    assert len(ranuras) == n_ranuras
    rep.append('ranuras cerradas %.0f x %.1f: %d' % (RANURA_LARGO, RANURA_ALTO, len(ranuras)))
    assert len(set(centros)) == len(centros), 'entidades duplicadas'
    rep.append('todas las polilineas cerradas: %d; sin duplicados; todos los centros en y = 34*k'
               % len(polys))
    rep.append('otras capas: %s' % sorted(set(e['capa'] for e in ents if e['capa'] != 'CORTE')))
    # chequeo cruzado con ezdxf
    import ezdxf
    doc = ezdxf.readfile(ruta)
    aud = doc.audit()
    rep.append('ezdxf: version %s, $INSUNITS=%s, auditoria errores=%d'
               % (doc.dxfversion, doc.header.get('$INSUNITS'), len(aud.errors)))
    # vista previa desde el DXF leido
    s = 0.9
    m = 40
    img = Image.new('RGB', (int(ANCHO * s) + 2 * m, int(ALTO * s) + 2 * m), 'white')
    dr = ImageDraw.Draw(img)
    T = lambda X, Y: (m + X * s, m + (ALTO - Y) * s)
    for p in polys:
        dr.line([T(*q) for q in muestrear_poly(p['v'])], fill=(200, 0, 0), width=2)
    for c in circs:
        (x0, y0), (x1, y1) = T(c['c'][0] - c['r'], c['c'][1] + c['r']), T(c['c'][0] + c['r'], c['c'][1] - c['r'])
        dr.ellipse([x0, y0, x1, y1], outline=(0, 0, 200), width=2)
    img.save(ruta_png)
    return rep


# =====================================================================
#  PLANO (PNG / PDF)
# =====================================================================
def plano(ruta_png, ruta_pdf, barrenos, ranuras, inf):
    from PIL import Image, ImageDraw, ImageFont
    F = lambda n, b=False: ImageFont.truetype(FUENTE_N if b else FUENTE, n)
    Wpx, Hpx = 3800, 3700
    img = Image.new('RGB', (Wpx, Hpx), 'white')
    d = ImageDraw.Draw(img)
    NEGRO, GRIS, ROJO, AZUL, VERDE = (0, 0, 0), (150, 150, 150), (200, 0, 0), (0, 60, 200), (0, 130, 60)
    TIRA = (255, 236, 170)

    def texto(xy, t, n=28, c=NEGRO, b=False, anc='la'):
        d.text(xy, t, font=F(n, b), fill=c, anchor=anc)

    def ancho_t(t, n, b=False):
        return d.textlength(t, font=F(n, b))

    def parrafo(x, y, t, ancho, n=28, c=NEGRO, b=False, inter=1.3):
        for linea_cruda in t.split('\n'):
            palabras, linea = linea_cruda.split(' '), ''
            for w in palabras:
                prueba = (linea + ' ' + w).strip()
                if ancho_t(prueba, n, b) > ancho and linea:
                    texto((x, y), linea, n, c, b)
                    y += n * inter
                    linea = w
                else:
                    linea = prueba
            texto((x, y), linea, n, c, b)
            y += n * inter
        return y

    def flecha(p0, p1, c=NEGRO, w=2, tam=14):
        d.line([p0, p1], fill=c, width=w)
        for a, b in ((p0, p1), (p1, p0)):
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            for s in (-1, 1):
                d.line([b, (b[0] - tam * math.cos(ang + s * 0.35), b[1] - tam * math.sin(ang + s * 0.35))],
                       fill=c, width=w)

    def guiones(p0, p1, c=GRIS, w=1, on=10, off=8):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        t = 0
        while t < L:
            t1 = min(L, t + on)
            d.line([(p0[0] + ux * t, p0[1] + uy * t), (p0[0] + ux * t1, p0[1] + uy * t1)], fill=c, width=w)
            t += on + off

    def ranura_px(T, cx, cy, L, h, s, c=ROJO, w=3):
        a, r = (L - h) / 2, h / 2
        x0, y0 = T(cx - a, cy)
        x1, _ = T(cx + a, cy)
        R = r * s
        d.arc([x0 - R, y0 - R, x0 + R, y0 + R], 90, 270, fill=c, width=w)
        d.arc([x1 - R, y0 - R, x1 + R, y0 + R], 270, 90, fill=c, width=w)
        d.line([(x0, y0 - R), (x1, y0 - R)], fill=c, width=w)
        d.line([(x0, y0 + R), (x1, y0 + R)], fill=c, width=w)

    # ---------------- encabezado
    texto((60, 40), 'PANTALLA LED — PLACA DE ACRÍLICO  %d × %d × %.1f mm' % (ANCHO, ALTO, ESPESOR), 64, b=True)
    texto((60, 125), 'Vista desde la calle (cara donde se pegan las tiras).  Cotas en mm.  '
          'Archivo de corte: %s.dxf / .svg' % NOMBRE, 32)
    d.rectangle([2330, 30, 3750, 170], outline=ROJO, width=8)
    texto((3040, 72), 'PRELIMINAR', 56, ROJO, True, 'mm')
    texto((3040, 135), 'NO ENVIAR A CORTE hasta confirmar medidas', 36, ROJO, True, 'mm')

    # ---------------- vista general
    s = 1.6
    X0, Y0 = 300, 520
    T = lambda x, y: (X0 + x * s, Y0 + y * s)
    for j in range(N_TIRAS):
        yc = 17 + PASO * j
        d.rectangle([T(0, yc - ANCHO_TIRA / 2), T(ANCHO, yc + ANCHO_TIRA / 2)], fill=TIRA)
    for k in range(1, N_TIRAS):
        guiones(T(0, k * PASO), T(ANCHO, k * PASO), (205, 205, 205), 1, 6, 6)
    for x in X_COLUMNAS_PEINE:
        for n in range(PEINES_POR_COLUMNA):
            d.rectangle([T(x - ANCHO_PEINE / 2, n * LARGO_PEINE + 1), T(x + ANCHO_PEINE / 2, (n + 1) * LARGO_PEINE - 1)],
                        outline=(120, 160, 230), width=1)
    # barandal
    guiones(T(-40, Y_CARA_SUP_PASAMANOS), T(ANCHO + 40, Y_CARA_SUP_PASAMANOS), VERDE, 3, 18, 10)
    guiones(T(-40, inf['y_t']), T(ANCHO + 40, inf['y_t']), VERDE, 3, 18, 10)
    guiones(T(-40, inf['y_b']), T(ANCHO + 40, inf['y_b']), VERDE, 3, 18, 10)
    texto(T(380, Y_CARA_SUP_PASAMANOS + 3), 'cara sup. pasamanos (y = %.1f)' % Y_CARA_SUP_PASAMANOS, 24, VERDE)
    texto(T(380, inf['y_t'] - 3), 'tubo inferior SUPUESTO: y = %.1f a %.1f  (R = %.0f)'
          % (inf['y_t'], inf['y_b'], inf['R']), 24, VERDE, anc='ld')
    # contorno
    d.rounded_rectangle([T(0, 0), T(ANCHO, ALTO)], radius=RADIO_ESQUINA * s, outline=ROJO, width=4)
    for x, y, dd in barrenos:
        px, py = T(x, y)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], outline=AZUL, width=3)
    for cx, cy, L, h, _ in ranuras:
        ranura_px(T, cx, cy, L, h, s)
    # origen
    ox, oy = T(0, 0)
    d.ellipse([ox - 9, oy - 9, ox + 9, oy + 9], fill=NEGRO)
    # cotas x (arriba)
    yA, yB, yC = Y0 - 50, Y0 - 125, Y0 - 210
    texto((X0 - 20, yA), 'peines x =', 26, AZUL, True, 'rm')
    texto((X0 - 20, yB), 'abrazaderas x =', 26, ROJO, True, 'rm')
    for x in X_COLUMNAS_PEINE:
        px, _ = T(x, 0)
        d.line([(px, yA + 18), (px, Y0)], fill=AZUL, width=1)
        texto((px, yA), '%g' % x, 30, AZUL, True, 'mm')
    for x in X_COLUMNAS_ABRAZADERA:
        px, _ = T(x, 0)
        d.line([(px, yB + 18), (px, Y0)], fill=ROJO, width=1)
        texto((px, yB), '%g' % x, 30, ROJO, True, 'mm')
    flecha(T(0, 0)[0:1] + (yC,), (T(ANCHO, 0)[0], yC))
    d.line([(X0, yC - 20), (X0, Y0)], fill=GRIS)
    d.line([(T(ANCHO, 0)[0], yC - 20), (T(ANCHO, 0)[0], Y0)], fill=GRIS)
    texto(((X0 + T(ANCHO, 0)[0]) / 2, yC - 8), '%d (esquinas R%g)' % (ANCHO, RADIO_ESQUINA), 34, b=True, anc='md')
    # cota alto (izquierda extrema)
    xh = 50
    flecha((xh, Y0), (xh, T(0, ALTO)[1]))
    t_img = Image.new('RGBA', (300, 50), (255, 255, 255, 0))
    ImageDraw.Draw(t_img).text((150, 25), '%d' % ALTO, font=F(34, True), fill=NEGRO, anchor='mm')
    t_img = t_img.rotate(90, expand=True)
    img.paste(t_img, (xh - 50, int(Y0 + ALTO * s / 2 - 150)), t_img)
    # y de peines (izquierda) y de ranuras (derecha)
    ys_peine = sorted(set(y for _, y, _ in barrenos))
    for y in ys_peine:
        _, py = T(0, y)
        texto((X0 - 16, py), '%g' % y, 26, AZUL, anc='rm')
        d.line([(X0 - 12, py), (X0, py)], fill=AZUL, width=2)
    texto((X0 - 16, Y0 + 22), 'y peines', 22, AZUL, True, 'rm')
    xr = T(ANCHO, 0)[0]
    for y in sorted(set(r[1] for r in ranuras)):
        _, py = T(0, y)
        d.line([(xr, py), (xr + 14, py)], fill=ROJO, width=2)
        texto((xr + 20, py), 'y = %g' % y, 28, ROJO, True, 'lm')
    texto((xr + 20, Y0 + 22), 'y ranuras', 22, ROJO, True, 'lm')
    texto((ox + 14, oy + 14), '0,0', 24, b=True)
    texto((X0, T(0, ALTO)[1] + 16), 'Origen (0,0) = esquina superior izquierda vista desde la calle; '
          'x → derecha, y ↓ hacia abajo.  Franjas amarillas = tiras (no cortar), azul = barrenos de peine, '
          'rojo = ranuras de abrazadera, verde = barandal.', 26)

    # ---------------- detalle
    DX0, DY0 = 60, 2380
    sd = 7.0
    xa, xb, ya, yb = 180.0, 320.0, -8.0, 128.0
    TD = lambda x, y: (DX0 + (x - xa) * sd, DY0 + (y - ya) * sd)
    texto((DX0, DY0 - 110), 'DETALLE A — abrazadera sup. x = %g  (≈ 4.4:1)' % X_COLUMNAS_ABRAZADERA[0], 34, b=True)
    texto((DX0, DY0 - 62), '(igual en x = %s; inferiores iguales en y = %g y %g)'
          % (', '.join('%g' % x for x in X_COLUMNAS_ABRAZADERA[1:]), inf['y_arr'], inf['y_ab']), 26)
    d.rectangle([TD(xa, ya), TD(xb, yb)], outline=GRIS, width=1)
    for j in range(4):
        yc = 17 + PASO * j
        d.rectangle([TD(xa, yc - 5), TD(xb, yc + 5)], fill=TIRA, outline=(220, 190, 90))
        texto(TD(xb - 2, yc), 'tira %d' % (j + 1), 22, (150, 110, 0), anc='rm')
    for k in range(0, 4):
        guiones(TD(xa, k * PASO), TD(xb, k * PASO), GRIS, 1, 8, 6)
        texto((TD(xa, 0)[0] + 6, TD(0, k * PASO)[1] - 4), 'k=%d  y=%g' % (k, k * PASO), 20, GRIS, anc='ld')
    d.line([TD(xa, 0), TD(xb, 0)], fill=ROJO, width=4)  # borde superior
    texto(TD(xa + 2, ya + 1), 'borde superior de la placa', 22, ROJO)
    guiones(TD(xa, Y_CARA_SUP_PASAMANOS), TD(xb, Y_CARA_SUP_PASAMANOS), VERDE, 3, 14, 8)
    texto((TD(xa, 0)[0] + 6, TD(0, Y_CARA_SUP_PASAMANOS)[1] + 4), 'cara sup. pasamanos y = %g'
          % Y_CARA_SUP_PASAMANOS, 22, VERDE)
    cx = X_COLUMNAS_ABRAZADERA[0]
    a = RANURA_CC / 2
    for k in (K_SUP_ARRIBA, K_SUP_ABAJO):
        ranura_px(TD, cx, k * PASO, RANURA_LARGO, RANURA_ALTO, sd, ROJO, 4)
        for xx in (cx - a, cx + a):
            p = TD(xx, k * PASO)
            d.line([(p[0] - 8, p[1]), (p[0] + 8, p[1])], fill=ROJO)
            d.line([(p[0], p[1] - 8), (p[0], p[1] + 8)], fill=ROJO)
    # cotas del detalle
    yq = TD(0, 68)[1]
    flecha(TD(cx - RANURA_LARGO / 2, 68), TD(cx + RANURA_LARGO / 2, 68), NEGRO, 2)
    texto((TD(cx, 0)[0], yq - 6), 'largo %g' % RANURA_LARGO, 26, b=True, anc='md')
    flecha(TD(cx - a, 66 + 8), TD(cx + a, 66 + 8), AZUL, 2)
    texto((TD(cx, 0)[0], TD(0, 74)[1] + 6), 'c-c %g  (carrera ±%g)' % (RANURA_CC, RANURA_CC / 2), 24, AZUL, anc='ma')
    xq = TD(cx + RANURA_LARGO / 2 + 8, 0)[0]
    flecha((xq, TD(0, 0)[1]), (xq, TD(0, 34)[1]), NEGRO, 2)
    texto((xq + 8, TD(0, 17)[1]), '34', 26, b=True, anc='lm')
    xq2 = TD(cx + RANURA_LARGO / 2 + 22, 0)[0]
    flecha((xq2, TD(0, 34)[1]), (xq2, TD(0, 102)[1]), NEGRO, 2)
    texto((xq2 + 8, TD(0, 90)[1]), '68 (2 pasos)', 26, b=True, anc='lm')
    xq3 = TD(cx - RANURA_LARGO / 2 - 6, 0)[0]
    flecha((xq3, TD(0, 34)[1]), (xq3, TD(0, Y_CARA_SUP_PASAMANOS)[1]), VERDE, 2, 10)
    texto((xq3 - 8, TD(0, 39)[1]), '9.5', 26, VERDE, True, 'rm')
    # alto ranura
    xq4 = TD(cx - a - 8, 0)[0]
    texto(TD(cx + RANURA_LARGO / 2 + 1.5, 102), 'alto %g' % RANURA_ALTO, 24, ROJO, True, 'lm')
    # hueco entre tiras
    xg = TD(xa + 18, 0)[0]
    flecha((xg, TD(0, 90)[1]), (xg, TD(0, 114)[1]), (150, 110, 0), 2, 10)
    texto((xg + 10, TD(0, 108)[1]), 'hueco libre 24', 22, (150, 110, 0), anc='lm')
    texto((DX0, TD(0, yb)[1] + 14), 'La abrazadera puede deslizarse ±%g mm para caer entre barrotes.'
          % (RANURA_CC / 2), 26)

    # ---------------- tabla
    TX, TY = 1150, 2270
    texto((TX, TY), 'TABLA DE CORTES (capa CORTE)', 36, b=True)
    cols = [TX, TX + 380, TX + 520, TX + 820]
    filas = [('Elemento', 'Cant.', 'Medida', 'Posición (x ; y)'),
             ('Contorno', '1', '%g×%g R%g' % (ANCHO, ALTO, RADIO_ESQUINA), '0..%g ; 0..%g' % (ANCHO, ALTO)),
             ('Barreno peine M3', str(len(barrenos)), 'Ø %.1f' % D_PEINE,
              'x = %s\ny = 170n + 34 y 170n + 136\n(n = 0..5) → 12 alturas' % ', '.join('%g' % x for x in X_COLUMNAS_PEINE)),
             ('Ranura abraz. sup. M5', str(sum(1 for r in ranuras if r[4] == 'sup')),
              '%g × %g\nc-c %g' % (RANURA_LARGO, RANURA_ALTO, RANURA_CC),
              'x = %s\ny = %g y %g' % (', '.join('%g' % x for x in X_COLUMNAS_ABRAZADERA), K_SUP_ARRIBA * PASO, K_SUP_ABAJO * PASO)),
             ('Ranura abraz. inf. M5', str(sum(1 for r in ranuras if r[4] == 'inf')),
              '%g × %g\nc-c %g' % (RANURA_LARGO, RANURA_ALTO, RANURA_CC),
              'x = %s\ny = %g y %g  (depende de R)' % (', '.join('%g' % x for x in X_COLUMNAS_ABRAZADERA), inf['y_arr'], inf['y_ab'])),
             ('TOTAL', '%d' % (1 + len(barrenos) + len(ranuras)), 'contornos', '%d barrenos + %d ranuras + contorno'
              % (len(barrenos), len(ranuras)))]
    y = TY + 60
    for i, fila in enumerate(filas):
        alto_f = max(c.count('\n') + 1 for c in fila) * 34 + 16
        if i == 0:
            d.rectangle([TX - 8, y - 6, TX + 1370, y + alto_f - 10], fill=(230, 230, 230))
        for cxx, celda in zip(cols, fila):
            for m_, ln in enumerate(celda.split('\n')):
                texto((cxx, y + m_ * 34), ln, 27, b=(i == 0 or i == len(filas) - 1))
        y += alto_f
        d.line([(TX - 8, y - 10), (TX + 1370, y - 10)], fill=GRIS)
    y += 20
    texto((TX, y), 'Comprobado en el script:', 28, b=True)
    y = parrafo(TX, y + 40, '• todos los centros en y = 34·k (hueco libre de 24 mm entre tiras; ninguno bajo una tira)\n'
                '• todo corte a ≥ %g mm del borde\n• ranura/abrazadera a ≥ %g mm de cualquier peine (aun deslizada al máximo)'
                % (MARGEN_BORDE_MIN, LIBRE_ABRAZ_PEINE_MIN), 1380, 26)
    y += 20
    texto((TX, y), 'Abrazadera inferior (resultado con R = %g):' % inf['R'], 28, b=True)
    y = parrafo(TX, y + 40, 'tubo inferior y = %.1f a %.1f; ranuras en y = %g y %g → separación entre tornillos %g mm; '
                'tornillo superior %.1f mm arriba de la cara sup. del tubo; tornillo inferior %.1f mm abajo de la cara '
                'inf. del tubo.' % (inf['y_t'], inf['y_b'], inf['y_arr'], inf['y_ab'], inf['sep'], inf['sobre_tubo'],
                                    inf['bajo_tubo']), 1380, 26)

    # ---------------- pendientes y notas
    PX, PY = 2620, 2270
    d.rectangle([PX - 20, PY - 20, Wpx - 40, PY + 470], outline=ROJO, width=5)
    texto((PX, PY), 'MEDIDAS PENDIENTES', 40, ROJO, True)
    yy = parrafo(PX, PY + 65,
                 ('(a) R = distancia de la cara superior del pasamanos a la cara superior del tubo inferior '
                 + ('(supuesto %g, que NO cabe: con esta placa el máximo es %g; este plano usa R = %g).\n'
                    if R_PASAMANOS_A_TUBO_INF > r_max_valido() else
                    '(supuesto %g; máximo que cabe con esta placa %g; este plano usa R = %g).\n') +
                 '(b) Medida y orientación del tubo inferior (supuesto %g mm de alto + %g de holgura).\n'
                 '(c) Separación entre barrotes y si hay postes intermedios (supuesto barrotes de %g mm '
                 'cada ~%g mm).')
                 % (R_PASAMANOS_A_TUBO_INF, r_max_valido(), inf['R'], ALTO_TUBO_INF, HOLGURA_TUBO_INF, BARROTE_ANCHO,
                    BARROTE_PASO), Wpx - 60 - PX, 28)
    yy = PY + 540
    texto((PX, yy), 'NOTAS', 36, b=True)
    parrafo(PX, yy + 55,
            '• Material: acrílico cast %.1f mm, humo/negro (transparente aceptable).\n'
            '• El cableado de las tiras va por los bordes de la placa: no lleva barrenos para cables.\n'
            '• Las tiras miden %g mm = ancho de la placa: no queda margen para conectores ni soldaduras en '
            'los extremos (ver nota en orden de corte).\n'
            '• Tornillos de abrazadera M5 en ranura: no apretar en exceso, el acrílico se dilata '
            '≈ %.1f mm a lo ancho con 40 °C de cambio.\n'
            '• Capa REFERENCIA_NO_CORTAR: %s.'
            % (ESPESOR, LARGO_TIRA, 7e-5 * ANCHO * 40,
               'líneas de centro de tira (NO cortar)' if INCLUIR_REFERENCIA_EN_DXF else 'vacía'),
            Wpx - 60 - PX, 26)

    img.save(ruta_png)
    img.save(ruta_pdf, 'PDF', resolution=150.0)


def r_max_valido():
    k_lim = math.floor(Y_MAX_RANURA / PASO)
    return (k_lim * PASO - HOLGURA_TORNILLO_TUBO - ALTO_TUBO_INF - HOLGURA_TUBO_INF - Y_CARA_SUP_PASAMANOS)


# =====================================================================
#  ORDEN DE CORTE
# =====================================================================
def orden(ruta, barrenos, ranuras, inf):
    margen_ext = 20.0
    txt = """ORDEN DE CORTE LÁSER — PLACA DE ACRÍLICO PARA PANTALLA LED
{sello}

Archivos adjuntos:
  - {nom}.dxf  (DXF R2000, unidades mm, escala 1:1, capa "CORTE")
  - {nom}.svg  (mismo corte en mm, por si usan CorelDRAW)
  - plano_acrilico.pdf / .png  (plano acotado de referencia)

Material:      acrílico CAST (colado), espesor {esp} mm
Color:         humo / negro (de preferencia). Si no hay, transparente.
Cantidad:      1 pieza
Medida:        {W:g} x {H:g} mm, esquinas redondeadas R{r:g}

Cortes (todos en la capa CORTE, todo es corte pasante, no hay grabado):
  - 1 contorno exterior {W:g} x {H:g} mm
  - {nb} barrenos redondos de Ø {db} mm
  - {nr} ranuras alargadas (oblongas) de {rl:g} x {rh:g} mm
  Total: {nt} contornos cerrados.

Tolerancias:
  - Generales: ±0.5 mm
  - Barrenos y ranuras: ±0.2 mm (diámetro/ancho y posición)

Acabado:
  - Dejar la película protectora en ambas caras.
  - Cantos pulidos a flama: opcional (cotizar aparte, por favor).

Por favor:
  - Confirmen que el archivo abre a {W:g} x {H:g} mm (escala 1:1, milímetros) antes de cortar.
  - Si la capa REFERENCIA_NO_CORTAR aparece en su programa, NO se corta.
  - Avísenme si el corte necesita compensación de rayo (kerf); las medidas del archivo son las finales.

Gracias.

-----------------------------------------------------------------------
NOTAS INTERNAS (no enviar al taller)
  - Abrazadera inferior con R = {R:g}: ranuras en y = {ya:g} y {yb:g} (separación {sep:g} mm),
    tornillo superior {st:.1f} mm arriba de la cara sup. del tubo, inferior {bt:.1f} mm abajo
    de la cara inf. del tubo.
  - Medidas pendientes: (a) R; (b) medida y orientación del tubo inferior;
    (c) separación entre barrotes y postes intermedios.
  - Las tiras miden {lt:g} mm = ancho de la placa: no hay margen para conectores ni
    soldaduras en los extremos. Para dejar {me:g} mm por lado la placa debería medir
    {w2:g} mm de ancho (no se cambió).
  - El cableado va por los bordes de la placa; no hay barrenos para cables.
""".format(sello=SELLO, nom=NOMBRE, esp=ESPESOR, W=ANCHO, H=ALTO, r=RADIO_ESQUINA, nb=len(barrenos),
           db=D_PEINE, nr=len(ranuras), rl=RANURA_LARGO, rh=RANURA_ALTO, nt=1 + len(barrenos) + len(ranuras),
           R=inf['R'], ya=inf['y_arr'], yb=inf['y_ab'], sep=inf['sep'], st=inf['sobre_tubo'],
           bt=inf['bajo_tubo'], lt=LARGO_TIRA, me=margen_ext, w2=LARGO_TIRA + 2 * margen_ext)
    with open(ruta, 'w', encoding='utf-8') as fh:
        fh.write(txt)


# =====================================================================
def main():
    ap = argparse.ArgumentParser(description='Genera los archivos de corte del acrilico de la pantalla.')
    ap.add_argument('--R', type=float, default=R_PASAMANOS_A_TUBO_INF,
                    help='cara sup. pasamanos -> cara sup. tubo inferior, mm (PENDIENTE)')
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    try:
        barrenos, ranuras, inf = construir(args.R)
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    os.makedirs(SALIDA, exist_ok=True)
    p = lambda n: os.path.join(SALIDA, n)
    escribir_dxf(p(NOMBRE + '.dxf'), barrenos, ranuras)
    escribir_svg(p(NOMBRE + '.svg'), barrenos, ranuras)
    plano(p('plano_acrilico.png'), p('plano_acrilico.pdf'), barrenos, ranuras, inf)
    orden(p('orden_de_corte.txt'), barrenos, ranuras, inf)
    rep = verificar_dxf(p(NOMBRE + '.dxf'), p('vista_previa_dxf.png'), len(barrenos), len(ranuras))
    print(SELLO)
    print('Barrenos de peine: %d (Ø%.1f)   Ranuras: %d' % (len(barrenos), D_PEINE, len(ranuras)))
    print('Abrazadera inferior (R = %g): tubo y = %.1f .. %.1f' % (inf['R'], inf['y_t'], inf['y_b']))
    print('  ranuras en y = %g y %g  -> separacion entre tornillos %g mm' % (inf['y_arr'], inf['y_ab'], inf['sep']))
    print('  tornillo superior %.1f mm arriba de la cara sup. del tubo' % inf['sobre_tubo'])
    print('  tornillo inferior %.1f mm abajo de la cara inf. del tubo' % inf['bajo_tubo'])
    print('Verificacion del DXF:')
    for r in rep:
        print('  ' + r)
    print('Salida en', SALIDA)


if __name__ == '__main__':
    main()
