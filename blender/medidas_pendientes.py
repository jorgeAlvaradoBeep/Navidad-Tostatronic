"""Hoja de medidas pendientes del barandal (Python normal + Pillow, NO Blender).

Genera render/medidas_pendientes.jpg: dibujo esquematico (frente desde la calle +
corte lateral) con las cotas A-F que Jorge debe tomar con flexometro.

Uso (desde la raiz del repo):
    python blender/medidas_pendientes.py

Datos reales: fachada 7.2 m, barandal 1.02 m de alto, pasamanos PTR 32 x 51 acostado.
Todo lo demas se rotula como "supuesto". El dibujo NO esta a escala en el largo.
"""
import os
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(RAIZ, 'render', 'medidas_pendientes.jpg')
FOTO = os.path.join(RAIZ, 'montaje', 'zoom_dia.jpg')
F_REG = 'C:/Windows/Fonts/arial.ttf'
F_BOLD = 'C:/Windows/Fonts/arialbd.ttf'

W, H = 2000, 3070
ALTO_P1 = 1000
FONDO = (255, 255, 255)
NEGRO = (25, 25, 25)
GRIS = (120, 120, 120)
GRIS_CL = (215, 215, 215)
ACERO = (35, 35, 38)
PLACA = (200, 30, 30)

COL = {
    'A': (215, 25, 35),
    'B': (20, 90, 200),
    'C': (0, 135, 60),
    'D': (130, 40, 170),
    'E': (225, 110, 0),
    'F': (0, 140, 150),
}

_fcache = {}


def fnt(size, bold=False):
    k = (size, bold)
    if k not in _fcache:
        _fcache[k] = ImageFont.truetype(F_BOLD if bold else F_REG, size)
    return _fcache[k]


def tsize(d, txt, f):
    b = d.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1], b


def etiqueta(d, cx, cy, txt, color, size=34, bold=True, fondo=FONDO, borde=None, anchor='c'):
    """Texto con caja de fondo. anchor: c (centro), l (izq en cx), r (der en cx)."""
    f = fnt(size, bold)
    lineas = txt.split('\n')
    dims = [tsize(d, ln, f) for ln in lineas]
    lh = int(size * 1.18)
    w = max(x[0] for x in dims)
    h = lh * len(lineas)
    if anchor == 'c':
        x0 = cx - w / 2
    elif anchor == 'l':
        x0 = cx
    else:
        x0 = cx - w
    y0 = cy - h / 2
    pad = 7
    d.rounded_rectangle([x0 - pad, y0 - pad + 2, x0 + w + pad, y0 + h + pad - 2], radius=8,
                        fill=fondo, outline=borde, width=3 if borde else 0)
    for i, ln in enumerate(lineas):
        lw = dims[i][0]
        if anchor == 'c':
            lx = cx - lw / 2
        elif anchor == 'l':
            lx = x0
        else:
            lx = x0 + w - lw
        d.text((lx, y0 + i * lh), ln, font=f, fill=color)
    return (x0 - pad, y0 - pad, x0 + w + pad, y0 + h + pad)


def punta(d, tip, dirx, diry, color, L=22, Wd=9):
    """Punta de flecha en tip, apuntando en direccion (dirx, diry) unitaria."""
    bx, by = tip[0] - dirx * L, tip[1] - diry * L
    px, py = -diry, dirx
    d.polygon([tip, (bx + px * Wd, by + py * Wd), (bx - px * Wd, by - py * Wd)], fill=color)


def cota_h(d, x1, x2, y, color, txt, ext=None, lado_txt='arriba', size=34, w=4):
    """Cota horizontal entre x1 y x2 a la altura y. ext = (y_desde1, y_desde2) para lineas de referencia."""
    if ext:
        for x, ye in ((x1, ext[0]), (x2, ext[1])):
            if ye is not None:
                d.line([(x, ye), (x, y + (10 if y > ye else -10))], fill=color, width=2)
    if x2 - x1 >= 60:
        d.line([(x1, y), (x2, y)], fill=color, width=w)
        punta(d, (x1, y), -1, 0, color)
        punta(d, (x2, y), 1, 0, color)
    else:  # flechas por fuera apuntando hacia dentro
        d.line([(x1 - 50, y), (x2 + 50, y)], fill=color, width=w)
        punta(d, (x1, y), 1, 0, color)
        punta(d, (x2, y), -1, 0, color)
    if txt:
        cx = (x1 + x2) / 2
        dy = -(size * 0.85) if lado_txt == 'arriba' else (size * 0.85)
        etiqueta(d, cx, y + dy, txt, color, size)


def cota_v(d, x, y1, y2, color, txt, ext=None, lado_txt='der', size=34, w=4, txt_dx=14):
    """Cota vertical entre y1 (arriba) y y2 (abajo) en x. ext = (x_desde1, x_desde2)."""
    if ext:
        for yy, xe in ((y1, ext[0]), (y2, ext[1])):
            if xe is not None:
                d.line([(xe, yy), (x + (10 if x > xe else -10), yy)], fill=color, width=2)
    if y2 - y1 >= 60:
        d.line([(x, y1), (x, y2)], fill=color, width=w)
        punta(d, (x, y1), 0, -1, color)
        punta(d, (x, y2), 0, 1, color)
    else:
        d.line([(x, y1 - 50), (x, y2 + 50)], fill=color, width=w)
        punta(d, (x, y1), 0, 1, color)
        punta(d, (x, y2), 0, -1, color)
    if txt:
        cy = (y1 + y2) / 2
        if lado_txt == 'der':
            etiqueta(d, x + txt_dx, cy, txt, color, size, anchor='l')
        else:
            etiqueta(d, x - txt_dx, cy, txt, color, size, anchor='r')


def linea_punteada(d, p1, p2, color, w=4, on=18, off=12):
    import math
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    if L == 0:
        return
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    s = 0.0
    while s < L:
        e = min(s + on, L)
        d.line([(x1 + ux * s, y1 + uy * s), (x1 + ux * e, y1 + uy * e)], fill=color, width=w)
        s += on + off


def rect_punteado(d, x0, y0, x1, y1, color, w=4):
    linea_punteada(d, (x0, y0), (x1, y0), color, w)
    linea_punteada(d, (x1, y0), (x1, y1), color, w)
    linea_punteada(d, (x1, y1), (x0, y1), color, w)
    linea_punteada(d, (x0, y1), (x0, y0), color, w)


def burbuja(d, cx, cy, letra, r=26):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=COL[letra])
    f = fnt(int(r * 1.35), True)
    tw, th, b = tsize(d, letra, f)
    d.text((cx - tw / 2 - b[0], cy - th / 2 - b[1]), letra, font=f, fill=(255, 255, 255))


def marca(d, x, y, letra, texto, size=30, r=24):
    """Burbuja con letra en (x, y) y texto pegado a su derecha."""
    burbuja(d, x, y, letra, r)
    if texto:
        etiqueta(d, x + r + 10, y, texto, COL[letra], size, anchor='l')


def titulo_panel(d, x, y, txt):
    d.text((x, y), txt, font=fnt(40, True), fill=NEGRO)


# =====================================================================
#  PANEL 1: VISTA DE FRENTE DESDE LA CALLE
# =====================================================================
def panel_frente(img, d, top):
    d.rounded_rectangle([20, top, W - 20, top + ALTO_P1], radius=18, outline=GRIS_CL, width=3)
    titulo_panel(d, 45, top + 18, '1. VISTA DE FRENTE (parado en la calle, mirando al balcón)')
    d.text((45, top + 68), 'Esquema; el largo NO está a escala. El poste intermedio es solo un ejemplo.',
           font=fnt(28), fill=GRIS)

    S = 0.48                      # px por mm
    X0 = 110                      # px del extremo izquierdo (cara exterior del poste izq)
    Y_PISO = top + 870            # px del nivel del piso del balcon
    LARGO = 3300                  # mm dibujados
    POSTE = 50
    P_INT = 1450                  # mm, poste intermedio de ejemplo (cara izq)
    Z_TUBO_INF_BAJO, Z_TUBO_INF_ALTO = 88, 120
    Z_PAS_BAJO, Z_PAS_ALTO = 988, 1020

    def X(mm):
        return X0 + mm * S

    def Y(mm):
        return Y_PISO - mm * S

    # losa / piso del balcon
    d.rectangle([X(-120), Y(0), X(LARGO + 120), Y(-110)], fill=(190, 190, 185))
    for i in range(0, int((LARGO + 240) * S), 26):
        x = X(-120) + i
        d.line([(x, Y(-110)), (x + 26, Y(0))], fill=(165, 165, 160), width=2)
    d.text((X(-100) , Y(-110) + 8), 'losa / piso del balcón', font=fnt(26), fill=GRIS)

    # placa (detras se ve el barandal; la dibujo primero como relleno tenue)
    PX0, PX1 = 900, 2900
    PZ_TOP = Z_PAS_ALTO + 43.5
    PZ_BOT = PZ_TOP - 1020
    capa = Image.new('RGBA', img.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    dc.rectangle([X(PX0), Y(PZ_TOP), X(PX1), Y(PZ_BOT)], fill=(220, 40, 40, 28))
    img.alpha_composite(capa)

    # barrotes
    for a, b in ((POSTE, P_INT), (P_INT + POSTE, LARGO - POSTE)):
        x = a + 125 / 2
        while x + 6 < b:
            d.rectangle([X(x - 6), Y(Z_PAS_BAJO), X(x + 6), Y(Z_TUBO_INF_ALTO)], fill=ACERO)
            x += 125
    # tubos
    d.rectangle([X(0), Y(Z_PAS_ALTO), X(LARGO), Y(Z_PAS_BAJO)], fill=ACERO)
    d.rectangle([X(0), Y(Z_TUBO_INF_ALTO), X(LARGO), Y(Z_TUBO_INF_BAJO)], fill=ACERO)
    # postes
    for a in (0, P_INT, LARGO - POSTE):
        d.rectangle([X(a), Y(Z_PAS_ALTO + 15), X(a + POSTE), Y(0)], fill=(10, 10, 10))
    # muros a los lados
    for a, b in ((-120, 0), (LARGO, LARGO + 120)):
        d.rectangle([X(a), Y(1250), X(b), Y(0)], fill=(70, 150, 215))
    d.text((X(-118), Y(1250) - 34), 'muro', font=fnt(26), fill=GRIS)

    # contorno punteado de la placa
    rect_punteado(d, X(PX0), Y(PZ_TOP), X(PX1), Y(PZ_BOT), PLACA, 5)
    etiqueta(d, X(2250), Y(560), 'PLACA DE ACRÍLICO 2000 x 1020 mm\n(contorno punteado, posición aproximada)',
             PLACA, 28, fondo=(255, 255, 255), borde=PLACA)

    # rotulos de piezas
    etiqueta(d, X(700), Y(Z_PAS_ALTO) - 30, 'pasamanos (PTR acostado)', NEGRO, 26, bold=False, anchor='c')
    etiqueta(d, X(700), Y(Z_TUBO_INF_BAJO) + 26, 'tubo inferior', NEGRO, 26, bold=False, anchor='c')

    # ---- A: R entre caras superiores (a la derecha)
    xa = X(LARGO) + 45
    d.line([(X(LARGO - POSTE), Y(Z_PAS_ALTO)), (xa + 10, Y(Z_PAS_ALTO))], fill=COL['A'], width=2)
    d.line([(X(LARGO), Y(Z_TUBO_INF_ALTO)), (xa + 10, Y(Z_TUBO_INF_ALTO))], fill=COL['A'], width=2)
    cota_v(d, xa, Y(Z_PAS_ALTO), Y(Z_TUBO_INF_ALTO), COL['A'], None)
    burbuja(d, xa + 60, Y(560) - 70, 'A', 32)
    etiqueta(d, xa + 22, Y(560) + 20, 'R = ¿?', COL['A'], 34, anchor='l')
    etiqueta(d, xa + 22, Y(560) + 70, '(sup. 900)', COL['A'], 28, bold=False, anchor='l')

    # ---- E2: cara inferior tubo inferior -> piso
    xe = X(LARGO) + 45
    d.line([(X(LARGO), Y(Z_TUBO_INF_BAJO)), (xe + 10, Y(Z_TUBO_INF_BAJO))], fill=COL['E'], width=2)
    cota_v(d, xe, Y(Z_TUBO_INF_BAJO), Y(0), COL['E'], None)
    marca(d, xe + 40, Y(44), 'E', '2 ¿?', 28)

    # ---- E1: largo total libre (arriba)
    ye1 = Y(PZ_TOP) - 150
    cota_h(d, X(POSTE), X(LARGO - POSTE), ye1, COL['E'], None,
           ext=(Y(Z_PAS_ALTO + 15), Y(Z_PAS_ALTO + 15)))
    marca(d, X(LARGO / 2) - 330, ye1 - 40, 'E', '1  largo libre total = ¿?  (sin dato)', 32, 28)

    # ---- D: posicion y ancho del poste intermedio
    yd = Y(PZ_TOP) - 62
    cota_h(d, X(POSTE), X(P_INT), yd, COL['D'], None,
           ext=(Y(Z_PAS_ALTO + 15), Y(Z_PAS_ALTO + 15)))
    marca(d, X(POSTE) + 70, yd - 38, 'D', '1  posición = ¿?  (sup.: no hay)', 30, 26)
    # D2 ancho del poste
    cota_h(d, X(P_INT), X(P_INT + POSTE), yd, COL['D'], None,
           ext=(Y(Z_PAS_ALTO + 15), Y(Z_PAS_ALTO + 15)))
    marca(d, X(P_INT + POSTE) + 90, yd, 'D', '2  ancho = ¿?', 28, 22)
    etiqueta(d, X(P_INT + POSTE / 2), Y(250), 'poste\nintermedio\n(ejemplo)', COL['D'], 24, bold=True)

    # ---- C: barrotes (zona libre a la izquierda de la placa)
    b1 = POSTE + 125 / 2 + 125 * 2
    b2 = b1 + 125
    yc2 = Y(640)
    cota_h(d, X(b1), X(b2), yc2, COL['C'], None, ext=(Y(560), Y(560)))
    marca(d, X(b1) - 120, yc2 - 70, 'C', '2  centro a centro\n     (sup. ~125)', 28, 22)
    yc1 = Y(250)
    cota_h(d, X(b1 - 6), X(b1 + 6), yc1, COL['C'], None)
    marca(d, X(b1) - 120, yc1 - 75, 'C', '1  ancho barrote\n     (sup. 12)', 28, 22)

    # ---- B y F: flechas de llamada al tubo inferior y al pasamanos
    xb = X(2150)
    d.line([(xb, Y(Z_TUBO_INF_BAJO) + 2), (xb + 40, Y(-150) - 14)], fill=COL['B'], width=3)
    marca(d, xb + 62, Y(-150), 'B', 'tubo inferior: alto y fondo  (sup. 32 alto)', 28, 22)
    xf = X(3060)
    d.line([(xf, Y(Z_PAS_ALTO)), (xf - 30, Y(PZ_TOP) - 40)], fill=COL['F'], width=3)
    marca(d, xf - 30, Y(PZ_TOP) - 60, 'F', 'verificar\n51 x 32', 26, 22)


# =====================================================================
#  PANEL 2: CORTE LATERAL
# =====================================================================
def panel_corte(d, top, left, right, bottom):
    d.rounded_rectangle([left, top, right, bottom], radius=18, outline=GRIS_CL, width=3)
    titulo_panel(d, left + 25, top + 18, '2. CORTE DE LADO')
    d.text((left + 25, top + 66), '(como si cortaras el barandal con un serrucho)', font=fnt(26), fill=GRIS)

    S = 3.0                         # px/mm en el detalle de tubos
    cx = left + 470                 # centro del barandal en x (px)
    y_pas_top = top + 230
    # pasamanos 51 ancho x 32 alto
    pw, ph = 51 * S, 32 * S
    px0 = cx - pw / 2
    d.rectangle([px0, y_pas_top, px0 + pw, y_pas_top + ph], fill=ACERO)
    d.rectangle([px0 + 8, y_pas_top + 8, px0 + pw - 8, y_pas_top + ph - 8], fill=(120, 120, 125))
    # barrote (12 de fondo) con corte de interrupcion
    bw = 12 * S
    y_brk1 = y_pas_top + ph + 110
    y_brk2 = y_brk1 + 60
    y_tubo_top = y_brk2 + 110
    d.rectangle([cx - bw / 2, y_pas_top + ph, cx + bw / 2, y_brk1], fill=ACERO)
    d.rectangle([cx - bw / 2, y_brk2, cx + bw / 2, y_tubo_top], fill=ACERO)
    for yy in (y_brk1, y_brk2):
        d.line([(cx - 70, yy + 10), (cx - 20, yy - 10), (cx + 20, yy + 10), (cx + 70, yy - 10)],
               fill=GRIS, width=3)
    d.text((cx + 85, (y_brk1 + y_brk2) / 2 - 16), 'barrote (cortado\npara que quepa)', font=fnt(24), fill=GRIS)
    # tubo inferior 32 x 32 supuesto
    tw, th = 32 * S, 32 * S
    tx0 = cx - tw / 2
    d.rectangle([tx0, y_tubo_top, tx0 + tw, y_tubo_top + th], fill=ACERO)
    d.rectangle([tx0 + 8, y_tubo_top + 8, tx0 + tw - 8, y_tubo_top + th - 8], fill=(120, 120, 125))
    # piso
    y_piso = y_tubo_top + th + 110
    d.rectangle([cx - 230, y_piso, cx + 300, y_piso + 40], fill=(190, 190, 185))
    d.text((cx + 120, y_piso + 46), 'piso del balcón', font=fnt(24), fill=GRIS)
    d.rectangle([cx - bw / 2, y_tubo_top + th, cx + bw / 2, y_piso], fill=(60, 60, 60))  # pata/poste
    # placa (lado calle = izquierda)
    acr_x = px0 - 70
    linea_punteada(d, (acr_x, y_pas_top - 60), (acr_x, y_piso - 10), PLACA, 6)
    etiqueta(d, acr_x - 12, y_pas_top - 95, 'placa', PLACA, 26, anchor='r')

    # caras superiores resaltadas
    amar = (255, 190, 0)
    d.line([(px0 - 2, y_pas_top), (px0 + pw + 2, y_pas_top)], fill=amar, width=8)
    d.line([(tx0 - 2, y_tubo_top), (tx0 + tw + 2, y_tubo_top)], fill=amar, width=8)
    etiqueta(d, cx + 230, y_pas_top + 2, 'CARA SUPERIOR', (150, 100, 0), 26, anchor='l')
    d.line([(px0 + pw + 6, y_pas_top), (cx + 220, y_pas_top + 2)], fill=(150, 100, 0), width=2)
    etiqueta(d, cx + 230, y_tubo_top + 2, 'CARA SUPERIOR', (150, 100, 0), 26, anchor='l')
    d.line([(tx0 + tw + 6, y_tubo_top), (cx + 220, y_tubo_top + 2)], fill=(150, 100, 0), width=2)

    # A: entre caras superiores (a la izquierda, lado calle)
    xa = acr_x - 75
    d.line([(px0, y_pas_top), (xa - 10, y_pas_top)], fill=COL['A'], width=2)
    d.line([(tx0, y_tubo_top), (xa - 10, y_tubo_top)], fill=COL['A'], width=2)
    cota_v(d, xa, y_pas_top, y_tubo_top, COL['A'], None)
    burbuja(d, xa - 45, (y_pas_top + y_tubo_top) / 2 - 70, 'A', 28)
    etiqueta(d, xa - 45, (y_pas_top + y_tubo_top) / 2 + 30, 'R = ¿?\n(sup. 900)', COL['A'], 28)

    # F: pasamanos 51 x 32
    cota_h(d, px0, px0 + pw, y_pas_top - 45, COL['F'], None, ext=(y_pas_top - 4, y_pas_top - 4))
    burbuja(d, cx - 80, y_pas_top - 95, 'F', 22)
    etiqueta(d, cx - 52, y_pas_top - 95, '51 ancho (verificar)', COL['F'], 26, anchor='l')
    cota_v(d, px0 + pw + 40, y_pas_top, y_pas_top + ph, COL['F'], None,
           ext=(px0 + pw + 4, px0 + pw + 4))
    etiqueta(d, px0 + pw + 60, y_pas_top + ph / 2 + 22, '32 alto (verificar)', COL['F'], 26, anchor='l')

    # B: tubo inferior alto y fondo
    cota_v(d, tx0 + tw + 40, y_tubo_top, y_tubo_top + th, COL['B'], None,
           ext=(tx0 + tw + 4, tx0 + tw + 4))
    burbuja(d, tx0 + tw + 82, y_tubo_top + th / 2 + 30, 'B', 22)
    etiqueta(d, tx0 + tw + 110, y_tubo_top + th / 2 + 30, 'alto (sup. 32)', COL['B'], 26, anchor='l')
    cota_h(d, tx0, tx0 + tw, y_tubo_top + th + 45, COL['B'], None,
           ext=(y_tubo_top + th + 4, y_tubo_top + th + 4))
    etiqueta(d, tx0 + tw + 55, y_tubo_top + th + 75, 'fondo = ¿?', COL['B'], 26, anchor='l')
    d.line([(cx, y_tubo_top + th + 45), (tx0 + tw + 50, y_tubo_top + th + 75)], fill=COL['B'], width=2)

    # E2: cara inferior del tubo -> piso
    xe = tx0 - 40
    cota_v(d, xe, y_tubo_top + th, y_piso, COL['E'], None, ext=(tx0 - 4, None))
    ym = (y_tubo_top + th + y_piso) / 2
    d.line([(xe, ym), (acr_x - 30, ym)], fill=COL['E'], width=2)
    marca(d, acr_x - 140, ym, 'E', '2 ¿?', 26, 22)

    # rotulos calle / balcon
    d.text((left + 25, bottom - 60), '← CALLE', font=fnt(32, True), fill=NEGRO)
    tw2, _, _ = tsize(d, 'BALCÓN →', fnt(32, True))
    d.text((right - 25 - tw2, bottom - 60), 'BALCÓN →', font=fnt(32, True), fill=NEGRO)


# =====================================================================
#  PANEL 3: FOTO DE UBICACION + NOTA
# =====================================================================
def panel_foto(img, d, top, left, right, bottom):
    d.rounded_rectangle([left, top, right, bottom], radius=18, outline=GRIS_CL, width=3)
    titulo_panel(d, left + 25, top + 18, '3. ¿CUÁL BARANDAL?')
    d.text((left + 25, top + 66), 'Foto de la fachada con el montaje (solo ubicación).', font=fnt(26), fill=GRIS)
    foto = Image.open(FOTO).convert('RGB')
    rec = foto.crop((560, 330, 1560, 700))
    ancho = right - left - 50
    alto = int(rec.height * ancho / rec.width)
    rec = rec.resize((ancho, alto), Image.LANCZOS)
    py = top + 115
    img.paste(rec, (left + 25, py))
    d.rectangle([left + 25, py, left + 25 + ancho, py + alto], outline=NEGRO, width=2)

    # nota
    ny = py + alto + 25
    d.rounded_rectangle([left + 25, ny, right - 25, bottom - 25], radius=14,
                        fill=(255, 246, 210), outline=(220, 170, 0), width=3)
    lineas = [
        ('NOTA', True),
        ('• Medir en milímetros, del lado de', False),
        ('  la calle si se puede.', False),
        ('• Si algo estorba en esa cara', False),
        ('  (macetas, cables, soldaduras', False),
        ('  salientes), tómale foto.', False),
    ]
    y = ny + 18
    for t, b in lineas:
        d.text((left + 50, y), t, font=fnt(36, b), fill=NEGRO)
        y += 54


# =====================================================================
#  TABLA A-F
# =====================================================================
FILAS = [
    ('A', 'R: de la CARA SUPERIOR del pasamanos a la CARA SUPERIOR del tubo inferior',
     'Supuesto: 900 mm (es el máximo que cabe en la placa).'),
    ('B', 'Tubo inferior: alto y fondo, y si el PTR está acostado o parado',
     'Supuesto: 32 mm de alto (fondo y posición sin dato).'),
    ('C', 'Barrotes: C1 = ancho de un barrote;  C2 = de centro a centro entre barrotes',
     'Supuesto: 12 mm de ancho, ~125 mm de centro a centro.'),
    ('D', 'Postes intermedios (o lo que sea más grueso que un barrote): posición y ancho',
     'D1 desde el extremo izquierdo visto desde la calle;  D2 su ancho. Anota TODOS. (Sup.: no hay)'),
    ('E', 'E1 = largo libre total;  E2 = cara INFERIOR del tubo inferior al piso',
     'E1 sirve para ubicar la placa de 2000 mm.  Supuesto: sin dato en ambos.'),
    ('F', 'Pasamanos: confirmar 51 mm de ancho (arriba) x 32 mm de alto',
     'Ya medido (PTR acostado): solo verificar.'),
]


def tabla(d, top):
    d.text((45, top), 'QUÉ MEDIR (anota el número junto a cada letra)', font=fnt(40, True), fill=NEGRO)
    y = top + 70
    for letra, l1, l2 in FILAS:
        d.rounded_rectangle([30, y, W - 30, y + 112], radius=12, fill=(247, 247, 247))
        burbuja(d, 85, y + 56, letra, 36)
        d.text((145, y + 12), l1, font=fnt(32, True), fill=NEGRO)
        d.text((145, y + 58), l2, font=fnt(30), fill=(70, 70, 70))
        # casilla para anotar
        y += 124
    return y


def main():
    img = Image.new('RGBA', (W, H), FONDO + (255,))
    d = ImageDraw.Draw(img)
    # encabezado
    d.rectangle([0, 0, W, 150], fill=(20, 60, 40))
    d.text((40, 22), 'MEDIDAS QUE NECESITAMOS DEL BARANDAL', font=fnt(58, True), fill=(255, 255, 255))
    d.text((42, 95), 'Pantalla LED de Navidad · lleva flexómetro · todo en milímetros · '
           '"¿?" = falta medir; "supuesto" = lo que usamos hoy',
           font=fnt(28), fill=(220, 240, 225))

    panel_frente(img, d, 170)
    d = ImageDraw.Draw(img)
    top2 = 170 + ALTO_P1 + 20
    bot2 = top2 + 980
    panel_corte(d, top2, 20, 1000, bot2)
    panel_foto(img, d, top2, 1020, W - 20, bot2)
    d = ImageDraw.Draw(img)
    yfin = tabla(d, bot2 + 30)
    d.text((45, yfin + 8), 'Datos reales ya conocidos: fachada 7.2 m, barandal 1.02 m de alto, '
           'pasamanos PTR 32 x 51 mm. Lo demás es supuesto.', font=fnt(26), fill=GRIS)

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    img.convert('RGB').save(SALIDA, quality=92)
    print('OK ->', SALIDA, img.size, 'contenido hasta y =', yfin + 40)


if __name__ == '__main__':
    main()
