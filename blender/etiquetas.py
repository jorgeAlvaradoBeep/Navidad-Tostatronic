"""
Pone cotas y etiquetas (en espanol) sobre el render 3D de la orientacion del PTR.

  python blender/etiquetas.py <carpeta_tmp> <salida.jpg>

<carpeta_tmp> es la misma que se paso a sujetadores.py: contiene ptr_orientacion_raw.png y
ptr_orientacion_pts.json (puntos 3D ya proyectados a pixeles con world_to_camera_view).
"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont

TMP, OUT = sys.argv[1], sys.argv[2]
J = json.load(open(TMP + '/ptr_orientacion_pts.json'))
pt = {k: (v[0], v[1]) for k, v in J['pts'].items()}
img = Image.open(TMP + '/ptr_orientacion_raw.png').convert('RGB')
d = ImageDraw.Draw(img)
F, FB = 'C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'
f_b, f_l, f_t = ImageFont.truetype(FB, 28), ImageFont.truetype(F, 24), ImageFont.truetype(FB, 38)
AMA = (255, 214, 0)


def add(a, b, k=1.0):
    return (a[0] + k * b[0], a[1] + k * b[1])


def unit(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def linea(p0, p1, col=AMA, w=3):
    d.line([p0, p1], fill=(0, 0, 0), width=w + 4)
    d.line([p0, p1], fill=col, width=w)


def punta(p0, p1, col=AMA, s=16, w=3):
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    tri = [p1, (p1[0] + s * math.cos(a + 2.7), p1[1] + s * math.sin(a + 2.7)),
           (p1[0] + s * math.cos(a - 2.7), p1[1] + s * math.sin(a - 2.7))]
    d.polygon(tri, fill=col, outline=(0, 0, 0))


def cota(a, b, off, ext_col=AMA):
    """cota entre a y b desplazada 'off' (vector en px), con lineas de extension"""
    A, B = add(a, off), add(b, off)
    linea(a, add(A, off, 0.25), ext_col, 2)
    linea(b, add(B, off, 0.25), ext_col, 2)
    linea(A, B)
    punta(B, A)
    punta(A, B)
    return ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)


def caja(xy, texto, font=f_b, borde=AMA):
    bb = d.multiline_textbbox(xy, texto, font=font, spacing=5)
    r = [bb[0] - 12, bb[1] - 9, bb[2] + 12, bb[3] + 9]
    d.rectangle(r, fill=(20, 20, 24), outline=borde, width=3)
    d.multiline_text(xy, texto, font=font, fill=(255, 255, 255), spacing=5)
    return r


def lider(r, p, col=AMA):
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    # sale del lado de la caja mas cercano al punto
    if p[0] > r[2]:
        s = (r[2], cy)
    elif p[0] < r[0]:
        s = (r[0], cy)
    elif p[1] > r[3]:
        s = (cx, r[3])
    else:
        s = (cx, r[1])
    linea(s, p, col, 3)
    d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill=col, outline=(0, 0, 0), width=2)


arriba = unit(pt['h32_a'], pt['h32_b'])             # direccion +Z en pantalla
balcon = unit(pt['top51_a'], pt['top51_b'])         # direccion +Y (hacia el balcon) en pantalla
largo = unit(pt['top51_a'], pt['mano'])             # direccion +X (a lo largo del barandal)

# 51 mm: arista superior del extremo del tubo
m51 = cota(pt['top51_a'], pt['top51_b'], (0, -45))
r = caja((40, 150), '51 mm  (cara ancha, ARRIBA —\ndonde se posa la mano)')
lider(r, m51)
# 32 mm: arista vertical del lado de la calle
m32 = cota(pt['h32_a'], pt['h32_b'], (-45, 0))
r = caja((40, 520), '32 mm  (cara angosta,\nvertical, hacia la CALLE)')
lider(r, m32)
# acrilico
r = caja((1180, 870), 'Acrílico 4.5 mm\n(del lado de la calle)')
lider(r, pt['acr'])
# tornillo
r = caja((1210, 300), 'Tornillo M5 x %d\n(2 por abrazadera,\n%g mm entre barrenos)' % (J['torn'], J['sep']))
lider(r, pt['cabeza'])
# tiras: las cabezas caen en los huecos entre renglones
r = caja((1080, 465), 'Tiras LED (paso %g mm):\nlas cabezas quedan ENTRE tiras' % J['paso'], f_l)
lider(r, pt['tira'])
# abrazadera
r = caja((1210, 110), 'Abrazadera impresa\n(cuerpo + tapa)', f_l)
lider(r, pt['abrazadera'])
# barrote
r = caja((630, 740), 'Barrote 12 mm\n(cada ~125 mm)', f_l)
lider(r, pt['barrote'])

# lado calle / lado balcon (flechas en la direccion real del eje calle-balcon)
c = (360, 800) if 'centro_lados' not in pt else pt['centro_lados']
pb, pc = add(c, balcon, 170), add(c, balcon, -170)
linea(c, pb, (90, 220, 110), 6)
punta(c, pb, (90, 220, 110), 26)
linea(c, pc, (110, 170, 255), 6)
punta(c, pc, (110, 170, 255), 26)
caja(add(pb, (-60, -60)), 'Lado balcón', f_b, (90, 220, 110))
caja(add(pc, (10, 10)), 'Lado calle', f_b, (110, 170, 255))

titulo = '¿Así está tu barandal?  PTR 32 x 51 ACOSTADO (51 arriba, 32 de alto)'
bb = d.textbbox((800, 22), titulo, font=f_t, anchor='mt')
d.rectangle([bb[0] - 14, bb[1] - 8, bb[2] + 14, bb[3] + 8], fill=(20, 20, 24), outline=AMA, width=3)
d.text((800, 22), titulo, font=f_t, fill=(255, 255, 255), anchor='mt')
img.save(OUT, quality=92)
print('OK', OUT)
