"""
Corte transversal (a escala) de la abrazadera sobre el PTR acostado -> render/ptr_seccion.jpg
Las medidas se leen de las constantes de blender/sujetadores.py, asi el dibujo coincide con el STL.

  python blender/seccion.py
"""
import math, os, re
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, '..', 'render', 'ptr_seccion.jpg')

# ---------------------------------------------------------------- constantes del script de Blender
src = open(os.path.join(AQUI, 'sujetadores.py'), encoding='utf-8').read()
K = {'math': math}
bloque = src[src.index('# ------------------------------------------------------------------ parametros'):
             src.index('bpy.ops.wm.read_factory_settings')]
exec(bloque, K)
exec(re.search(r'^CW, TF, TP = .*$', src, re.M).group(0), K)
D, H = K['PTR_D'], K['PTR_H']
TF, TP, CW, HOLG, ACR = K['TF'], K['TP'], K['CW'], K['HOLG'], K['ACR']
M5, M5_NUT = K['M5'], K['M5_NUT']
PASO, TIRA_W, TIRA_T = K['PASO'], K['TIRA_W'], K['TIRA_T']
SEP = K['SEP_BARRENOS']
G = K['geom_abrazadera'](D, H, K['OFF_SUP'], SEP)        # misma funcion que usa Blender
HT, FLI, FLS = G['ht'], G['fli'], G['fls']
ZS = (G['zl'], G['zu'])
TZ0, TZ1 = G['tz0'], G['tz1']
YT0, YT1 = TF, TF + D
TORN = 5 * math.ceil((ACR + TF + D + TP + 6) / 5)
PARED = 1.9

# ---------------------------------------------------------------- lienzo
S = 7.0                       # px por mm
W, HH = 1600, 1270
OX, OY = 500, 890             # pixel de Y=0, Z=0
img = Image.new('RGB', (W, HH), (236, 238, 241))
d = ImageDraw.Draw(img)
F = 'C:/Windows/Fonts/arial.ttf'
FB = 'C:/Windows/Fonts/arialbd.ttf'
f_t, f_l, f_s, f_b = ImageFont.truetype(FB, 34), ImageFont.truetype(F, 24), ImageFont.truetype(F, 20), ImageFont.truetype(FB, 30)


def P(y, z):
    return (OX + y * S, OY - z * S)


def rect(y0, y1, z0, z1, fill=None, outline=(30, 30, 30), width=2):
    (a, b), (c, e) = P(y0, z1), P(y1, z0)
    d.rectangle([a, b, c, e], fill=fill, outline=outline, width=width)


def dashed(p0, p1, col=(60, 60, 60), w=2, dash=10):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    n = int(L // dash)
    for i in range(0, n, 2):
        t0, t1 = i / n, min((i + 1) / n, 1)
        d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)], fill=col, width=w)


def flecha(p0, p1, col=(20, 20, 20), w=2, s=12):
    d.line([p0, p1], fill=col, width=w)
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for da in (2.7, -2.7):
        d.line([p1, (p1[0] + s * math.cos(a + da), p1[1] + s * math.sin(a + da))], fill=col, width=w)


def cota(p0, p1, col=(20, 20, 20)):
    flecha(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p0, col)
    flecha(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1, col)


def etiqueta(xy, texto, font=f_l, col=(15, 15, 15), fondo=(255, 255, 255), borde=(40, 40, 40), anchor='la'):
    bb = d.multiline_textbbox(xy, texto, font=font, anchor=anchor, spacing=4)
    d.rectangle([bb[0] - 8, bb[1] - 6, bb[2] + 8, bb[3] + 6], fill=fondo, outline=borde, width=2)
    d.multiline_text(xy, texto, font=font, fill=col, anchor=anchor, spacing=4)
    return bb


def lider(bb, pt, lado, col=(20, 20, 20)):
    """linea de la caja de texto al punto, con punto al final"""
    x = bb[2] + 8 if lado == 'der' else bb[0] - 8
    y = (bb[1] + bb[3]) / 2
    d.line([(x, y), pt], fill=col, width=2)
    d.ellipse([pt[0] - 5, pt[1] - 5, pt[0] + 5, pt[1] + 5], fill=col)


NAR, NAR_O = (235, 120, 30), (140, 60, 5)
GRIS_TUBO, ACRC, MET, MET_O = (55, 55, 60), (120, 160, 205), (175, 178, 185), (70, 70, 75)
ZB = -34                                   # hasta donde se dibuja hacia abajo

# barrote (detras del plano de corte): relleno claro + contorno punteado
yb0, yb1 = (YT0 + YT1) / 2 - 6, (YT0 + YT1) / 2 + 6
rect(yb0, yb1, ZB, TZ0, fill=(200, 202, 208), outline=None)

# acrilico (con linea de corte abajo)
rect(-ACR, 0, ZB, HT, fill=ACRC, outline=(40, 70, 110))
# cuerpo en C
for (y0, y1, z0, z1) in [(0, TF, 0, HT), (0, TF + D - 1, 0, FLI), (0, TF + D - 1, FLI + H + HOLG, HT)]:
    rect(y0, y1, z0, z1, fill=NAR, outline=None)
d.line([P(0, 0), P(TF + D - 1, 0), P(TF + D - 1, FLI), P(TF, FLI), P(TF, FLI + H + HOLG), P(TF + D - 1, FLI + H + HOLG),
        P(TF + D - 1, HT), P(0, HT), P(0, 0)], fill=NAR_O, width=3)
# reticula de la pantalla en la cara de la calle: lineas de renglon (pasan por los ejes de los
# barrenos) y tiras de 10 x 3 centradas a +-PASO/2 de ellas
GL = [ZS[0] + k * PASO for k in range(-2, 4) if ZB < ZS[0] + k * PASO < HT]
TIRAS = [z + PASO / 2 for z in GL if z + PASO / 2 + TIRA_W / 2 < HT - 4]
for z in GL:
    dashed(P(-ACR - 16, z), P(0, z), col=(40, 90, 160), w=1, dash=6)
for z in TIRAS:
    rect(-ACR - TIRA_T, -ACR, z - TIRA_W / 2, z + TIRA_W / 2, fill=(250, 250, 238), outline=(110, 110, 90))
# tapa
rect(YT1, YT1 + TP, 0, HT, fill=NAR, outline=NAR_O, width=3)
# PTR hueco
rect(YT0, YT1, TZ0, TZ1, fill=GRIS_TUBO, outline=(10, 10, 10))
rect(YT0 + PARED, YT1 - PARED, TZ0 + PARED, TZ1 - PARED, fill=(236, 238, 241), outline=(10, 10, 10))
# barrote oculto detras de la ceja inferior: contorno punteado
for yy in (yb0, yb1):
    dashed(P(yy, TZ0), P(yy, ZB))
# tornillos
cab0, cab1 = -ACR - 4.5, -ACR - 1
for z in ZS:
    rect(-ACR - 1, -ACR - 1 + TORN, z - 2.5, z + 2.5, fill=MET, outline=MET_O)      # vastago
    rect(-ACR - 1, -ACR, z - 5, z + 5, fill=MET, outline=MET_O)                       # rondana
    rect(cab0, cab1, z - 4.25, z + 4.25, fill=MET, outline=MET_O)                    # cabeza
    rect(YT1 + TP - 4.2, YT1 + TP, z - M5_NUT / 2 / math.cos(math.radians(30)) - 0.3,
         z + M5_NUT / 2 / math.cos(math.radians(30)) + 0.3, fill=(150, 75, 15), outline=NAR_O)  # alojamiento
    rect(YT1 + TP - 4.2, YT1 + TP - 0.2, z - 4.6, z + 4.6, fill=(120, 122, 128), outline=MET_O)  # tuerca
    rect(YT1 + TP - 4.2, -ACR - 1 + TORN, z - 2.5, z + 2.5, fill=MET, outline=MET_O)
    dashed(P(-ACR - 8, z), P(-ACR - 1 + TORN + 3, z), col=(90, 90, 90), w=1, dash=8)       # eje

# ---------------------------------------------------------------- cotas
# 51 mm arriba
zc = HT + 9
for yy in (YT0, YT1):
    d.line([P(yy, TZ1 + 0.5), P(yy, zc + 2)], fill=(90, 90, 90), width=1)
cota(P(YT0, zc), P(YT1, zc))
bb = etiqueta((P((YT0 + YT1) / 2, zc + 3)[0], P(0, zc + 3)[1]), '51 mm\n(cara ancha, arriba — donde se posa la mano)', f_b, anchor='md')
# 32 mm dentro del tubo, junto a la cara de la calle
yc = YT0 + 7
cota(P(yc, TZ0), P(yc, TZ1))
d.text(P(yc + 1.2, (TZ0 + TZ1) / 2), '32', font=f_b, fill=(20, 20, 20), anchor='lm')
bb = etiqueta((40, 395), '32 mm\n(cara angosta,\nhacia la calle)', f_b)
lider(bb, P(YT0, TZ1 - 6), 'der')
# acrilico y tiras
bb = etiqueta((40, 860), 'Acrílico 4.5 mm', f_b)
lider(bb, P(-ACR / 2, GL[0] + 6), 'der')
bb = etiqueta((40, 690), 'Tira LED 10 mm\n(renglones cada %g mm,\n%g mm libres entre tiras)' % (PASO, PASO - TIRA_W), f_s)
lider(bb, P(-ACR - TIRA_T / 2, TIRAS[1]), 'der')
# tornillo
bb = etiqueta((40, 205), 'Tornillo M5 x %d\n+ rondana (cabeza del lado\nde la calle, ENTRE tiras)' % TORN, f_l)
lider(bb, P((cab0 + cab1) / 2, ZS[1] + 4), 'der')
# cuerpo / tapa / tuerca
bb = etiqueta((1290, 150), 'Cuerpo impreso en C\n(40 mm de ancho)', f_l)
lider(bb, P(TF + 30, HT - 4), 'izq')
bb = etiqueta((1290, 255), 'Tuerca M5 cautiva\n(alojamiento hexagonal)', f_l)
lider(bb, P(YT1 + TP - 2, ZS[1] + 3), 'izq')
bb = etiqueta((1290, 440), 'Tapa impresa\n(%g mm)' % TP, f_l)
lider(bb, P(YT1 + TP / 2, (TZ0 + TZ1) / 2 + 3), 'izq')
bb = etiqueta((1290, 560), 'PTR 32 x 51 hueco\n(pared ~%.1f mm)' % PARED, f_l)
lider(bb, P(YT1 - PARED / 2, TZ0 + 8), 'izq')
bb = etiqueta((1290, 960), 'Barrote 12 mm (punteado:\nqueda DETRÁS del corte).\nLa abrazadera va ENTRE\ndos barrotes, el tornillo\nde abajo pasa a un lado.', f_s)
lider(bb, P(yb1 - 1, ZB + 6), 'izq')
# alturas de la abrazadera, a la derecha de la tapa
yh = YT1 + TP + 9
for z in (0, FLI, FLI + H + HOLG, HT):
    d.line([P(YT1 + TP + 1, z), P(yh + 2, z)], fill=(90, 90, 90), width=1)
for z0, z1, txt in ((0, FLI, 'ceja inf. %g' % FLI), (FLI, FLI + H + HOLG, '%g + %g holg.' % (H, HOLG)),
                    (FLI + H + HOLG, HT, 'ceja sup. %g' % FLS)):
    cota(P(yh, z0), P(yh, z1))
    d.text((P(yh, 0)[0] + 10, P(0, (z0 + z1) / 2)[1]), txt, font=f_s, fill=(20, 20, 20), anchor='lm')
yh2 = yh + 20
for z in (0, HT):
    d.line([P(yh + 2, z), P(yh2 + 2, z)], fill=(90, 90, 90), width=1)
cota(P(yh2, 0), P(yh2, HT))
d.text((P(yh2, 0)[0] + 8, P(0, HT / 2 - 12)[1]), 'alto\n%g' % HT, font=f_b, fill=(20, 20, 20), anchor='la')
# separacion entre tornillos, a la izquierda (entre los ejes de los barrenos)
yd = -ACR - 22
for z in ZS:
    d.line([P(-ACR - 9, z), P(yd - 2, z)], fill=(90, 90, 90), width=1)
cota(P(yd, ZS[0]), P(yd, ZS[1]))
d.multiline_text((P(yd, 0)[0] - 10, P(0, (ZS[0] + ZS[1]) / 2)[1]), '%g mm\nentre\nbarrenos' % SEP,
                 font=f_b, fill=(20, 20, 20), anchor='rm', align='right')
# nota de la reticula
etiqueta((40, 950), '%g mm = %d renglones de tira\n(paso %g mm): las cabezas\nquedan entre tiras'
         % (SEP, round(SEP / PASO), PASO), f_l, fondo=(255, 248, 200), borde=(160, 120, 0))

# lados
yl = 1205
flecha((580, yl), (300, yl), (20, 60, 140), 5, 22)
d.text((300, yl - 16), 'Lado calle', font=f_t, fill=(20, 60, 140), anchor='lb')
flecha((1020, yl), (1300, yl), (20, 110, 40), 5, 22)
d.text((1300, yl - 16), 'Lado balcón', font=f_t, fill=(20, 110, 40), anchor='rb')

d.text((W / 2, 28), 'Corte transversal del barandal con la abrazadera (vista de lado, a escala)', font=f_t, fill=(15, 15, 15), anchor='mt')
d.text((W / 2, 72), 'PTR 32 x 51 ACOSTADO: cara de 51 mm horizontal arriba, caras de 32 mm verticales',
       font=f_l, fill=(60, 60, 60), anchor='mt')
d.text((W / 2, HH - 30), 'escala: %g px = 1 mm   |   medidas en mm' % S, font=f_s, fill=(90, 90, 90), anchor='md')
img.save(SALIDA, quality=92)
print('OK', SALIDA)
