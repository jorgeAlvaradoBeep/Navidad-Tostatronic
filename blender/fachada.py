"""
Fachada Tostatronic + decoracion navideña WS2812B  (Blender, modo headless)

Uso:
  blender --background --python blender/fachada.py -- --mode noche --cam calle \
          --rows 17 --cols 60 --wall_pitch 0.20 --out render/noche_calle.png [--blend escena.blend]

Unidades: metros.  X = a lo largo de la fachada (0..7.2), Y = hacia la calle es negativo, Z = altura.
"""
import bpy, bmesh, sys, math, random, argparse
from mathutils import Vector

# ----------------------------------------------------------------------------- parametros
ap = argparse.ArgumentParser()
ap.add_argument('--mode', default='noche', choices=['noche', 'dia'])
ap.add_argument('--cam', default='calle', choices=['calle', 'cerca', 'pantalla', 'lado'])
ap.add_argument('--rows', type=int, default=30)        # renglones de tira en la pantalla
ap.add_argument('--cols', type=int, default=60)        # LEDs por renglon (30/m * 2 m = 60)
ap.add_argument('--wall_pitch', type=float, default=0.20)  # distancia entre tiras colgantes
ap.add_argument('--wall_density', type=int, default=30)    # LED/m tiras colgantes
ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--res', type=int, default=1600)
ap.add_argument('--out', default='//render.png')
ap.add_argument('--blend', default='')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
A = ap.parse_args(argv)
random.seed(7)

# medidas reales (las dadas por Jorge) y estimadas de la foto
W = 7.20            # ancho fachada (dato)
Z_BALC = 3.00       # nivel de piso del balcon (estimado)
H_BALC = 2.90       # piso de balcon a techo (dato)
Z_CEIL = Z_BALC + H_BALC
RAIL_H = 1.02       # barandal (dato)
PTR_A, PTR_B = 0.0508, 0.03175   # PTR 2" x 1 1/4"
BD = 0.90           # volado del balcon (estimado)
RO = 1.10           # volado de la losa de azotea (estimado)
XW0 = 0.50          # inicio del muro de planta alta (a la izquierda hay un remetimiento)
SCR_W, SCR_H = 2.00, 1.02      # pantalla de acrilico (dato)
SCR_X0 = 4.08       # posicion de la pantalla (como en el montaje)

# ----------------------------------------------------------------------------- utilidades
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


def mat(name, rgb, rough=0.8, metal=0.0, alpha=1.0, emit=None, estr=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Alpha'].default_value = alpha
    if emit:
        key = 'Emission Color' if 'Emission Color' in b.inputs else 'Emission'
        b.inputs[key].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m


M = dict(
    azul=mat('azul', (0.03, 0.33, 0.80), 0.9),
    azul_osc=mat('azul_osc', (0.02, 0.20, 0.55), 0.9),
    blanco=mat('blanco', (0.85, 0.85, 0.85), 0.9),
    gris=mat('gris', (0.45, 0.45, 0.45), 0.9),
    negro=mat('negro', (0.012, 0.012, 0.012), 0.45, 0.6),
    vidrio=mat('vidrio', (0.02, 0.03, 0.04), 0.05, 0.3),
    cortina=mat('cortina', (0.80, 0.80, 0.78), 0.5, 0.3),
    concreto=mat('concreto', (0.35, 0.34, 0.33), 0.95),
    asfalto=mat('asfalto', (0.05, 0.05, 0.055), 0.9),
    hoja=mat('hoja', (0.06, 0.30, 0.03), 0.8),
    tronco=mat('tronco', (0.25, 0.20, 0.15), 0.9),
    vecino_d=mat('vecino_d', (0.50, 0.42, 0.37), 0.95),
    vecino_i=mat('vecino_i', (0.35, 0.55, 0.30), 0.95),
    interior=mat('interior', (0.03, 0.03, 0.03), 0.9),
    pcb=mat('pcb', (0.9, 0.9, 0.9), 0.6),
    acrilico=mat('acrilico', (0.015, 0.015, 0.02), 0.08, 0.0, 0.80),
    clip=mat('clip', (0.9, 0.45, 0.05), 0.5),
    letrero=mat('letrero', (0.9, 0.9, 0.95), 0.5),
)


def box(name, x0, x1, y0, y1, z0, z1, m):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(M[m] if isinstance(m, str) else m)
    col.objects.link(o)
    return o


def boxes(name, lst, m):
    """Muchas cajas en una sola malla. lst = [(x0,x1,y0,y1,z0,z1), ...]"""
    V, F = [], []
    for (x0, x1, y0, y1, z0, z1) in lst:
        n = len(V)
        V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        F += [tuple(n + i for i in q) for q in
              [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(M[m] if isinstance(m, str) else m)
    col.objects.link(o)
    return o


def text(name, body, x, y, z, size, m, ext=0.004):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = ext
    cu.align_x = 'CENTER'
    cu.space_character = 1.25
    o = bpy.data.objects.new(name, cu)
    o.location = (x, y, z)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.data.materials.append(M[m])
    col.objects.link(o)
    return o


# ----------------------------------------------------------------------------- entorno
box('calle', -15, 22, -30, -2.6, -0.2, 0.0, 'asfalto')
box('banqueta', -15, 22, -2.6, 0.5, -0.2, 0.15, 'concreto')
box('vecino_der', W + 0.02, W + 7, -0.05, 8, 0, 6.4, 'vecino_d')
box('vecino_der_balcon', W + 0.02, W + 7, -0.9, 0, 3.0, 4.1, 'vecino_d')
box('vecino_izq', -8, -0.02, 0.6, 8, 0, 3.4, 'vecino_i')

# ----------------------------------------------------------------------------- planta baja
ZG = 0.15
Z_SL0 = Z_BALC - 0.32           # lecho bajo de la losa del balcon
box('pb_fondo', 0, W, 0.25, 8, ZG, Z_SL0, 'interior')
box('pb_pilar1', 1.53, 2.13, 0, 0.3, ZG, Z_SL0, 'azul')
box('pb_pilar2', 4.00, 4.87, 0, 0.3, ZG, Z_SL0, 'azul')
box('pb_pilar3', 6.89, W, 0, 0.3, ZG, Z_SL0, 'azul')
box('pb_pilar0', 0.0, 0.25, 0, 0.3, ZG, Z_SL0, 'azul')
box('pb_dintel', 0, W, 0, 0.3, 2.60, Z_SL0, 'azul')
# cortina cerrada (izq) con laminas, cortina enrollada (der), porton
boxes('cortina', [(2.13, 4.00, 0.10, 0.13, ZG + i * 0.08, ZG + i * 0.08 + 0.072) for i in range(31)], 'cortina')
box('cortina_fondo', 2.13, 4.00, 0.13, 0.15, ZG, 2.6, 'gris')
boxes('cortina_rollo', [(4.87, 6.89, 0.10, 0.13, 2.25 + i * 0.08, 2.25 + i * 0.08 + 0.072) for i in range(5)], 'cortina')
box('porton', 0.25, 1.53, 0.12, 0.15, ZG, 2.6, 'negro')
box('aviso', 4.10, 4.77, -0.01, 0.0, 0.95, 2.45, 'blanco')
box('letrero', 3.35, 5.57, -0.06, -0.02, 2.66, 2.92, 'negro')
text('t_letrero', 'TOSTATRONIC', 4.46, -0.062, 2.71, 0.17, 'letrero')
text('t_cortina', 'TOSTATRONIC', 3.06, 0.098, 1.42, 0.17, 'azul_osc')
text('t_avisos', 'AVISOS', 4.435, -0.012, 2.0, 0.10, 'negro')
# mercancia de la tienda (bultos sencillos)
boxes('tienda', [(5.0, 5.6, 0.6, 1.2, ZG, 1.0), (5.7, 6.2, 0.5, 1.0, ZG, 1.25), (6.3, 6.8, 0.8, 1.4, ZG, 1.9),
                 (5.0, 6.8, 2.5, 2.9, ZG, 2.3)], 'gris')

# ----------------------------------------------------------------------------- balcon y planta alta
box('balcon_losa', 0, W, -BD, 0.3, Z_SL0, Z_BALC, 'azul')
box('pa_muro', XW0, W, 0, 0.2, Z_BALC, Z_CEIL, 'azul')
box('pa_muro_gris', XW0, 1.90, -0.004, 0.0, Z_BALC, 5.30, 'gris')
box('pa_remetido', 0, XW0, 0.6, 0.8, Z_BALC, Z_CEIL, 'gris')
box('azotea_losa', 0, W, -RO, 0.3, Z_CEIL, Z_CEIL + 0.45, 'azul')
box('azotea_plafon', 0.01, W - 0.01, -RO + 0.01, 0, Z_CEIL - 0.005, Z_CEIL, 'blanco')
boxes('gargolas', [(1.75, 1.85, -RO - 0.18, -RO, Z_CEIL + 0.18, Z_CEIL + 0.28),
                   (5.2, 5.3, -RO - 0.18, -RO, Z_CEIL + 0.18, Z_CEIL + 0.28)], 'tronco')


def ventana(name, x0, x1, z0, z1, ncol=4, zt=5.05):
    box(name + '_v', x0, x1, -0.01, 0.0, z0, z1, 'vidrio')
    L = [(x0, x1, -0.04, 0, z1 - 0.04, z1), (x0, x1, -0.04, 0, z0, z0 + 0.04), (x0, x1, -0.04, 0, zt - 0.02, zt + 0.02)]
    for i in range(ncol + 1):
        x = x0 + (x1 - x0) * i / ncol
        L.append((x - 0.02, x + 0.02, -0.04, 0, z0, z1))
    # proteccion: barrotes horizontales
    for i in range(1, 9):
        z = z0 + (zt - z0) * i / 9
        L.append((x0, x1, -0.05, -0.04, z - 0.006, z + 0.006))
    boxes(name + '_marco', L, 'negro')


ventana('vent_izq', 1.96, 3.98, Z_BALC + 0.10, 5.50)
ventana('vent_der', 4.56, 6.70, Z_BALC + 0.10, 5.50)

# barandal: PTR 2" x 1 1/4" arriba y abajo, postes, barrotes de 1/2"
YR = -BD + 0.06                                # eje del barandal
rail = []
x_a, x_b = XW0 + 0.05, W - 0.12
zt0 = Z_BALC + RAIL_H - PTR_A
rail.append((x_a, x_b, YR - PTR_B / 2, YR + PTR_B / 2, zt0, zt0 + PTR_A))                 # pasamanos
rail.append((x_a, x_b, YR - PTR_B / 2, YR + PTR_B / 2, Z_BALC + 0.08, Z_BALC + 0.08 + PTR_A))  # inferior
POSTS = [x_a + (x_b - x_a) * i / 3 for i in range(4)]
for xp in POSTS:
    rail.append((xp - PTR_B / 2, xp + PTR_B / 2, YR - PTR_A / 2, YR + PTR_A / 2, Z_BALC, Z_BALC + RAIL_H))
n = int((x_b - x_a) / 0.125)
for i in range(1, n):
    x = x_a + (x_b - x_a) * i / n
    rail.append((x - 0.006, x + 0.006, YR - 0.006, YR + 0.006, Z_BALC + 0.08, zt0))
for xs in (x_a, x_b):                           # retornos laterales
    rail.append((xs - PTR_B / 2, xs + PTR_B / 2, YR, 0, zt0, zt0 + PTR_A))
    for j in range(1, 6):
        y = YR * (1 - j / 6)
        rail.append((xs - 0.006, xs + 0.006, y - 0.006, y + 0.006, Z_BALC, zt0))
boxes('barandal', rail, 'negro')

# ----------------------------------------------------------------------------- arbol
bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=2.6, location=(1.55, -2.0, 1.4))
bpy.context.object.data.materials.append(M['tronco'])
bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=1.6, location=(1.15, -2.0, 2.6), rotation=(0, -0.5, 0))
bpy.context.object.data.materials.append(M['tronco'])
for i in range(22):
    r = random.uniform(0.45, 0.85)
    loc = (random.gauss(1.2, 0.75), random.gauss(-2.0, 0.45), random.gauss(3.75, 0.45))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc)
    bpy.context.object.data.materials.append(M['hoja'])
    bpy.ops.object.shade_smooth()

# ----------------------------------------------------------------------------- LEDs
def led_material(name, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_name = 'ledcol'
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(at.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


def led_mesh(name, pts, y, size, m):
    """pts = [(x, z, (r,g,b)), ...] -> un cuadrito emisivo por LED, mirando a la calle (-Y)."""
    V, F, C = [], [], []
    h = size / 2
    for (x, z, c) in pts:
        n = len(V)
        V += [(x - h, y, z - h), (x + h, y, z - h), (x + h, y, z + h), (x - h, y, z + h)]
        F.append((n, n + 1, n + 2, n + 3))
        C += [c] * 4
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    at = me.color_attributes.new(name='ledcol', type='FLOAT_COLOR', domain='POINT')
    for i, c in enumerate(C):
        at.data[i].color = (c[0], c[1], c[2], 1.0)
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(m)
    col.objects.link(o)
    return o


LEDM = led_material('led', 14.0)

# ---- contenido de la pantalla (arbolito + FELIZ NAVIDAD + nieve) --------------
FONT = {
    'F': ['11111', '10000', '10000', '11110', '10000', '10000', '10000'],
    'E': ['11111', '10000', '10000', '11110', '10000', '10000', '11111'],
    'L': ['10000', '10000', '10000', '10000', '10000', '10000', '11111'],
    'I': ['111', '010', '010', '010', '010', '010', '111'],
    'Z': ['11111', '00001', '00010', '00100', '01000', '10000', '11111'],
    'N': ['10001', '11001', '10101', '10101', '10011', '10001', '10001'],
    'A': ['01110', '10001', '10001', '11111', '10001', '10001', '10001'],
    'V': ['10001', '10001', '10001', '10001', '01010', '01010', '00100'],
    'D': ['11110', '10001', '10001', '10001', '10001', '10001', '11110'],
}
ROJO, VERDE, NIEVE, ORO, CAFE = (1, 0.02, 0.02), (0.02, 1, 0.08), (0.55, 0.7, 1.0), (1, 0.7, 0.0), (0.5, 0.2, 0.02)
COLS, ROWS = A.cols, A.rows
sx = max(1, round(COLS / 60))           # escala horizontal del arte (60 LED/m -> 2)
sy = max(1, ROWS // 17)                 # escala vertical
gw, gh = COLS // sx, ROWS // sy         # resolucion logica del arte
art = {}


def put(i, j, c):
    if 0 <= i < gw and 0 <= j < gh:
        art[(i, j)] = c


def word(t, i0, j0, c):
    i = i0
    for ch in t:
        g = FONT[ch]
        for r, row in enumerate(g):
            for k, bit in enumerate(row):
                if bit == '1':
                    put(i + k, j0 + r, c)
        i += len(g[0]) + 1


def wlen(t):
    return sum(len(FONT[ch][0]) + 1 for ch in t) - 1


j_off = (gh - 17) // 2
put(6, j_off + 0, ORO)
for r in range(12):
    half = min(5, 1 + (r % 4) + r // 4)
    for i in range(6 - half, 6 + half + 1):
        put(i, j_off + 1 + r, VERDE)
for (i, j, c) in [(5, 4, ROJO), (8, 7, ORO), (3, 10, (0.1, 0.3, 1)), (7, 11, ROJO), (9, 12, ORO), (4, 7, NIEVE)]:
    put(i, j_off + j, c)
for r in (13, 14, 15):
    for i in (5, 6, 7):
        put(i, j_off + r, CAFE)
x_txt = 14
word('FELIZ', x_txt + (gw - x_txt - wlen('FELIZ')) // 2, j_off + 1, ROJO)
word('NAVIDAD', x_txt + (gw - x_txt - wlen('NAVIDAD')) // 2, j_off + 9, VERDE)
for _ in range(int(gw * gh * 0.02)):
    p = (random.randrange(gw), random.randrange(gh))
    if p not in art:
        art[p] = NIEVE

# ---- pantalla: acrilico + tiras horizontales + LEDs ---------------------------
Y_ACR = YR - PTR_A / 2 - 0.012          # cara trasera del acrilico (deja espacio al sujetador)
ACR_T = 0.0045
Z_S0 = Z_BALC + RAIL_H - SCR_H          # la pantalla cubre la altura del barandal
box('acrilico', SCR_X0, SCR_X0 + SCR_W, Y_ACR - ACR_T, Y_ACR, Z_S0, Z_S0 + SCR_H, 'acrilico')
row_pitch = SCR_H / ROWS
col_pitch = SCR_W / COLS
strips, pts = [], []
for j in range(ROWS):
    zc = Z_S0 + SCR_H - (j + 0.5) * row_pitch
    strips.append((SCR_X0 + 0.005, SCR_X0 + SCR_W - 0.005, Y_ACR - ACR_T - 0.0015, Y_ACR - ACR_T, zc - 0.006, zc + 0.006))
    for i in range(COLS):
        c = art.get((i // sx, j // sy), (0, 0, 0))
        pts.append((SCR_X0 + (i + 0.5) * col_pitch, zc, c))
boxes('pantalla_tiras', strips, 'pcb')
led_mesh('pantalla_leds', pts, Y_ACR - ACR_T - 0.0025, 0.008, LEDM)
# sujetadores (representacion): abrazaderas al pasamanos y al tubo inferior
cl = []
for xc in (SCR_X0 + 0.25, SCR_X0 + 1.0, SCR_X0 + 1.75):
    for zc in (zt0 + PTR_A / 2, Z_BALC + 0.08 + PTR_A / 2):
        cl.append((xc - 0.02, xc + 0.02, Y_ACR, YR + PTR_B / 2 + 0.004, zc - PTR_A / 2 - 0.004, zc + PTR_A / 2 + 0.004))
boxes('sujetadores_pantalla', cl, 'clip')

# ---- tiras colgantes en el muro, bajo el techo --------------------------------
LENS = [0.6, 0.4, 1.0, 0.6, 0.8, 0.4, 0.8, 1.0, 0.4, 0.6]
PAL = [(1, 1, 1), (0.45, 0.75, 1.0), (1.0, 0.85, 0.55)]
Z_TOP = Z_CEIL - 0.05
x0w, x1w = XW0 + 0.10, W - 0.10
nstr = int((x1w - x0w) / A.wall_pitch) + 1
wstrips, wpts, wclips = [], [], []
total_m = 0
for i in range(nstr):
    x = x0w + i * (x1w - x0w) / max(1, nstr - 1)
    L = LENS[i % len(LENS)]
    total_m += L
    wstrips.append((x - 0.005, x + 0.005, -0.0045, -0.003, Z_TOP - L, Z_TOP))
    wclips.append((x - 0.011, x + 0.011, -0.008, 0, Z_TOP - 0.004, Z_TOP + 0.030))      # clip superior con pija
    wclips.append((x - 0.011, x + 0.011, -0.008, 0, Z_TOP - L - 0.004, Z_TOP - L + 0.012))  # clip inferior
    nl = int(round(L * A.wall_density))
    for k in range(nl):
        z = Z_TOP - (k + 0.5) / A.wall_density
        tw = random.choice([1, 1, 1, .75, .45])
        fade = 0.55 + 0.45 * k / nl
        c = tuple(v * tw * fade for v in PAL[i % 3])
        wpts.append((x, z, c))
boxes('muro_tiras', wstrips, 'pcb')
boxes('muro_clips', wclips, 'clip')
led_mesh('muro_leds', wpts, -0.0055, 0.008, LEDM)
print('RESUMEN pantalla: %d x %d = %d LEDs, paso vertical %.1f mm, paso horizontal %.1f mm, %.1f m de tira'
      % (COLS, ROWS, COLS * ROWS, row_pitch * 1000, col_pitch * 1000, ROWS * SCR_W))
print('RESUMEN muro: %d tiras, %.1f m de tira, %d LEDs' % (nstr, total_m, len(wpts)))

# ----------------------------------------------------------------------------- luz / mundo
world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
if A.mode == 'dia':
    bg.inputs['Color'].default_value = (0.18, 0.42, 1.0, 1)
    bg.inputs['Strength'].default_value = 1.2
    sun = bpy.data.lights.new('sol', 'SUN')
    sun.energy = 4.0
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sol', sun)
    so.rotation_euler = (math.radians(52), 0, math.radians(-35))
    col.objects.link(so)
else:
    bg.inputs['Color'].default_value = (0.004, 0.007, 0.022, 1)
    bg.inputs['Strength'].default_value = 1.0
    lamp = bpy.data.lights.new('farol', 'POINT')
    lamp.energy = 500
    lamp.color = (1.0, 0.75, 0.45)
    lamp.shadow_soft_size = 0.3
    lo = bpy.data.objects.new('farol', lamp)
    lo.location = (-5.0, -7.0, 7.5)
    col.objects.link(lo)

# ----------------------------------------------------------------------------- camara
CAMS = {
    'calle': ((3.9, -8.3, 1.65), (3.6, 0, 3.35), 24),
    'cerca': ((4.3, -5.2, 2.2), (4.4, 0, 4.7), 26),
    'pantalla': ((5.08, -3.6, 3.3), (5.08, -BD, 3.52), 35),
    'lado': ((9.2, -5.5, 4.6), (4.2, -0.3, 4.5), 30),
}
loc, tgt, lens = CAMS[A.cam]
cam = bpy.data.cameras.new('cam')
cam.lens = lens
co = bpy.data.objects.new('cam', cam)
co.location = loc
co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
col.objects.link(co)
scene.camera = co

# ----------------------------------------------------------------------------- render
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = A.samples
scene.cycles.use_denoising = True
scene.cycles.sample_clamp_indirect = 4.0
scene.cycles.max_bounces = 4
scene.render.resolution_x = A.res
scene.render.resolution_y = int(A.res * 3 / 4)
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = A.out
if A.blend:
    bpy.ops.wm.save_as_mainfile(filepath=A.blend)
bpy.ops.render.render(write_still=True)
print('RENDER_OK', A.out)
