"""
Sujetadores imprimibles en 3D (unidades: mm) -> STL + render de vista previa.

  blender --background --python blender/sujetadores.py -- <carpeta_stl> <carpeta_render> [carpeta_tmp]

  carpeta_tmp (opcional): donde se escriben ptr_orientacion_raw.png y ptr_orientacion_pts.json
  (puntos 3D proyectados a pixeles) que usa blender/etiquetas.py para poner las cotas.

PTR del barandal ACOSTADO: cara ancha de 51 mm arriba (donde se posa la mano), caras angostas
de 32 mm verticales hacia la calle y hacia el balcon -> fondo D = 51, alto H = 32.

Piezas:
  abrazadera_cuerpo / abrazadera_tapa : sujeta el acrilico al PTR del barandal (2 tornillos M5 pasados)
  peine_pantalla                      : regleta que fija 5 renglones de tira a paso exacto de 34 mm
  clip_muro                           : clip con oreja para pija + canal a presion para la tira colgante
"""
import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
STL_DIR, IMG_DIR = argv[0], argv[1]
TMP_DIR = argv[2] if len(argv) > 2 else IMG_DIR

# ------------------------------------------------------------------ parametros (AJUSTAR A LO MEDIDO)
PTR_D, PTR_H = 51.0, 32.0     # PTR 32 x 51 ACOSTADO: 51 de fondo (calle-balcon), 32 de alto
HOLG = 1.0                    # holgura total en el alto del tubo (pintura/soldadura)
ACR = 4.5                     # espesor del acrilico
TIRA_W, TIRA_T = 10.0, 3.0    # tira WS2812B con funda: ancho 10 medido; espesor 4 SIN CONFIRMAR
TOL = 0.6                     # holgura de impresion para la tira
PASO = 34.0                   # paso entre renglones de la pantalla (1020 mm / 30)
M5, M5_NUT = 5.5, 8.3         # barreno y entrecaras de tuerca M5
M3 = 3.4
PIJA = 4.6                    # barreno para pija #8

# Barrenos de la abrazadera: las cabezas + rondanas quedan en la cara de la calle del acrilico,
# donde van las tiras. Con SEP_BARRENOS multiplo de PASO, si una cabeza cae en el hueco entre
# dos renglones (24 mm libres) la otra tambien.
OFF_SUP = 9.5                 # centro del barreno superior SOBRE la cara superior del PTR
SEP_BARRENOS = 2 * PASO       # 68 mm entre barrenos = 2 renglones de tira
MARG = 9.0                    # material impreso del centro de cada barreno al borde exterior de su ceja


def geom_abrazadera(D, H, off_sup, sep):
    """Alturas de la abrazadera (z = 0 en la base del cuerpo, mm). Python puro: tambien lo usa seccion.py.
    fls/fli = ceja superior/inferior, zl/zu = barreno inferior/superior, tz0/tz1 = cara inf/sup del PTR."""
    fls = off_sup - HOLG / 2 + MARG
    fli = sep - off_sup - H - HOLG / 2 + MARG
    zl, zu = MARG, MARG + sep
    tz0 = fli + HOLG / 2
    tz1 = tz0 + H
    g = dict(fls=fls, fli=fli, zl=zl, zu=zu, tz0=tz0, tz1=tz1, ht=fli + H + HOLG + fls)
    assert abs((zu - tz1) - off_sup) < 1e-9
    # cada barreno debe quedar completamente fuera del hueco del tubo, con >= 2 mm de pared
    assert off_sup - HOLG / 2 - M5 / 2 >= 2.0, 'barreno superior invade el hueco del tubo'
    assert (tz0 - HOLG / 2) - zl - M5 / 2 >= 2.0, 'barreno inferior invade el hueco del tubo'
    if abs(sep / PASO - round(sep / PASO)) > 1e-9:
        print('AVISO: SEP_BARRENOS=%g no es multiplo de PASO=%g' % (sep, PASO))
    return g

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


def box(x0, x1, y0, y1, z0, z1, name='p'):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def cyl_y(d, x, z, y0, y1, n=48):
    """cilindro con eje en Y"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=d / 2, depth=y1 - y0,
                                        location=(x, (y0 + y1) / 2, z), rotation=(math.pi / 2, 0, 0))
    return bpy.context.object


def hex_y(af, x, z, y0, y1):
    return cyl_y(af / math.cos(math.radians(30)), x, z, y0, y1, n=6)


def boolean(a, b, op):
    m = a.modifiers.new('b', 'BOOLEAN')
    m.operation = op
    m.object = b
    m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(b, do_unlink=True)
    return a


def cut(a, b):
    return boolean(a, b, 'DIFFERENCE')


def add(a, b):
    return boolean(a, b, 'UNION')


def export(o, fname):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.wm.stl_export(filepath=STL_DIR + '/' + fname, export_selected_objects=True)
    d = o.dimensions
    print('STL %-34s %.1f x %.1f x %.1f mm' % (fname, d.x, d.y, d.z))


# ------------------------------------------------------------------ 1) abrazadera PTR + acrilico
CW, TF, TP = 40.0, 6.0, 7.0   # ancho, pared frontal, espesor de tapa (cejas: ver geom_abrazadera)


def abrazadera(D, H, off_sup, sep):
    """D = fondo del tubo (direccion calle-balcon), H = alto del tubo, off_sup = centro del barreno
    superior sobre la cara superior del tubo, sep = distancia entre barrenos. Devuelve (cuerpo, tapa, geom)."""
    g = geom_abrazadera(D, H, off_sup, sep)
    zs = (g['zl'], g['zu'])
    cuerpo = box(0, CW, 0, TF + D - 1.0, 0, g['ht'], 'cuerpo')
    cut(cuerpo, box(-1, CW + 1, TF, TF + D + 5, g['fli'], g['fli'] + H + HOLG))
    for z in zs:
        cut(cuerpo, cyl_y(M5, CW / 2, z, -1, TF + D + 5))
    tapa = box(0, CW, 0, TP, 0, g['ht'], 'tapa')
    for z in zs:
        cut(tapa, cyl_y(M5, CW / 2, z, -1, TP + 1))
        cut(tapa, hex_y(M5_NUT, CW / 2, z, TP - 4.2, TP + 1))
    return cuerpo, tapa, g


def chequeo(o):
    """imprime si la malla es un solo solido cerrado (manifold) y los centros de los barrenos"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    malas = sum(1 for e in bm.edges if not e.is_manifold)
    bm.verts.ensure_lookup_table()
    visto, islas = set(), 0
    for v0 in bm.verts:
        if v0.index in visto:
            continue
        islas += 1
        pila = [v0]
        visto.add(v0.index)
        while pila:
            v = pila.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in visto:
                    visto.add(w.index)
                    pila.append(w)
    print('   %-8s islas=%d  aristas no-manifold=%d  volumen=%.0f mm3'
          % (o.name, islas, malas, bm.calc_volume()))
    bm.free()


cuerpo, tapa, G0 = abrazadera(PTR_D, PTR_H, OFF_SUP, SEP_BARRENOS)
D0, H0 = PTR_D, PTR_H
export(cuerpo, 'abrazadera_cuerpo_ptr_acostado_32alto.stl')
export(tapa, 'abrazadera_tapa_ptr_acostado_32alto.stl')
chequeo(cuerpo)
chequeo(tapa)
print('   ceja sup %.1f | hueco %.1f | ceja inf %.1f | alto total %.1f mm'
      % (G0['fls'], H0 + HOLG, G0['fli'], G0['ht']))
print('   barrenos: sup %+.1f / inf %+.1f mm respecto a la cara superior del PTR, separacion %.3f mm'
      % (G0['zu'] - G0['tz1'], G0['zl'] - G0['tz1'], G0['zu'] - G0['zl']))
TORN = 5 * math.ceil((ACR + TF + D0 + TP + 6) / 5)
print('   tornillo M5 x %d mm' % TORN)

# ------------------------------------------------------------------ 2) peine para la pantalla
NS = 5
PB, PW = 3.0, 14.0                      # base y ancho
SL = TIRA_W + TOL                       # alto de la ranura
ST = TIRA_T + 0.4                       # fondo de la ranura
LIP, LIPT = 0.9, 1.2
peine = box(0, PW, 0, PB, 0, NS * PASO, 'peine')
edges = [0.0]
for j in range(NS):
    zc = PASO / 2 + j * PASO
    edges += [zc - SL / 2, zc + SL / 2]
edges.append(NS * PASO)
for k in range(0, len(edges), 2):
    z0, z1 = edges[k], edges[k + 1]
    add(peine, box(0, PW, PB - 0.01, PB + ST + LIPT, z0, z1))
    la = z0 - LIP if z0 > 0 else z0
    lb = z1 + LIP if z1 < NS * PASO else z1
    add(peine, box(0, PW, PB + ST, PB + ST + LIPT, la, lb))
for zc in (PASO, PASO * (NS - 1)):       # tornillos M3 en el centro de dos dientes
    cut(peine, cyl_y(M3, PW / 2, zc, -1, 20))
    cut(peine, cyl_y(6.5, PW / 2, zc, PB, 20))
export(peine, 'peine_pantalla_5x34mm.stl')

# ------------------------------------------------------------------ 3) clip de muro
WALL, BASE = 2.2, 2.4
CH = TIRA_W + TOL
CWID = CH + 2 * WALL
LC, LT = 30.0, 16.0                     # largo del canal, largo de la oreja
HWALL = BASE + TIRA_T + 0.4
clip = box(0, CWID, 0, BASE, 0, LC + LT, 'clip')
add(clip, box(0, CWID, 0, 4.0, LC, LC + LT))                       # oreja reforzada
for x0 in (0, CWID - WALL):
    add(clip, box(x0, x0 + WALL, 0, HWALL + LIPT, 0, LC))
add(clip, box(0, WALL + LIP, HWALL, HWALL + LIPT, 0, LC))           # pestañas que retienen la tira
add(clip, box(CWID - WALL - LIP, CWID, HWALL, HWALL + LIPT, 0, LC))
add(clip, box(CWID - 0.01, CWID + 3.2 + 1.6, 0, BASE, 0, LC))       # canal lateral: cable de retorno de datos
add(clip, box(CWID + 3.2, CWID + 3.2 + 1.6, 0, 5.2, 0, LC))
add(clip, box(CWID + 2.6, CWID + 3.3, 4.2, 5.2, 0, LC))
cut(clip, cyl_y(PIJA, CWID / 2, LC + LT / 2, -1, 10))
cut(clip, cyl_y(9.0, CWID / 2, LC + LT / 2, 2.4, 10))               # caja para la cabeza de la pija
export(clip, 'clip_muro.stl')

# ------------------------------------------------------------------ vista previa (ensamble)
import json
from bpy_extras.object_utils import world_to_camera_view


def mat(name, rgb, alpha=1.0, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


NAR = mat('pieza', (0.90, 0.28, 0.02), 1, 0.55)
NEG = mat('ptr', (0.035, 0.035, 0.04), 1, 0.45, 0.6)
ACRM = mat('acr', (0.18, 0.32, 0.55), 0.38, 0.05)
TIR = mat('tira', (0.85, 0.85, 0.82), 1, 0.4)
MET = mat('met', (0.80, 0.80, 0.82), 1, 0.25, 1)
PISO = mat('piso', (0.28, 0.28, 0.29), 1, 0.8)
FONDO = mat('fondo', (0.06, 0.06, 0.07), 1, 0.8)
MURO = mat('muro', (0.16, 0.26, 0.42), 1, 0.85)


def setm(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


HT = G0['ht']
ZS = (G0['zl'], G0['zu'])                       # alturas de los dos tornillos
TZ0 = G0['tz0']                                 # cara inferior del PTR
TZ1 = G0['tz1']                                 # cara superior del PTR (51 de ancho)
YT0, YT1 = TF, TF + D0                          # cara calle / cara balcon del PTR
PARED = 1.9
FLOOR = -260.0
BARS = (-167.5, -42.5, 82.5)                    # barrotes cada 125 mm, la abrazadera queda entre dos

# abrazadera montada: acrilico al frente (-Y), PTR dentro, tapa atras tocando el PTR
setm(cuerpo, NAR)
setm(tapa, NAR).location = (0, YT1, 0)
tubo = box(-200, 190, YT0, YT1, TZ0, TZ1, 'ptr')
cut(tubo, box(-210, 200, YT0 + PARED, YT1 - PARED, TZ0 + PARED, TZ1 - PARED))
setm(tubo, NEG)
for xb in BARS:
    setm(box(xb - 6, xb + 6, (YT0 + YT1) / 2 - 6, (YT0 + YT1) / 2 + 6, FLOOR, TZ0), NEG)
setm(box(-90, 190, -ACR, 0, -240, HT), ACRM)
# tiras sobre la cara de la calle del acrilico: los barrenos caen en las lineas de la reticula de 34 mm
# (centro del hueco entre renglones); los centros de las tiras quedan a +-17 mm
for k in range(-8, 3):
    zc = ZS[0] + PASO / 2 + k * PASO
    if zc - TIRA_W / 2 > -240 and zc + TIRA_W / 2 < HT:
        setm(box(-90, 190, -ACR - TIRA_T, -ACR, zc - TIRA_W / 2, zc + TIRA_W / 2, 'tira'), TIR)
for z in ZS:
    setm(cyl_y(5.0, CW / 2, z, -ACR - 1, -ACR - 1 + TORN), MET)          # vastago
    setm(cyl_y(10.0, CW / 2, z, -ACR - 1, -ACR), MET)                    # rondana
    setm(cyl_y(8.5, CW / 2, z, -ACR - 4.5, -ACR - 1), MET)               # cabeza
    setm(hex_y(8.0, CW / 2, z, YT1 + TP - 4.2, YT1 + TP - 0.2), MET)     # tuerca cautiva

# peine con 5 tiras horizontales sobre un tramo de acrilico, fondo oscuro detras
XP = 500
peine.rotation_euler = (0, 0, math.pi)          # la cara de las tiras mira a la calle (-Y)
setm(peine, NAR).location = (XP + PW, -ACR, 0)
setm(box(XP - 75, XP + PW + 75, -ACR, 0, -15, NS * PASO + 15), ACRM)
setm(box(XP - 140, XP + PW + 140, 40, 46, FLOOR, 260), FONDO)
for j in range(NS):
    zc = PASO / 2 + j * PASO
    setm(box(XP - 65, XP + PW + 65, -ACR - PB - TIRA_T - 0.2, -ACR - PB - 0.2,
             zc - TIRA_W / 2, zc + TIRA_W / 2), TIR)

# clip de muro con tira colgante (oreja arriba), contra un muro azul
XC = 820
clip.rotation_euler = (0, 0, math.pi)
setm(clip, NAR).location = (XC + CWID, 0, 60)
setm(box(XC - 110, XC + 130, 0, 10, FLOOR, 220), MURO)
setm(box(XC + WALL + TOL / 2, XC + WALL + TOL / 2 + TIRA_W, -BASE - TIRA_T - 0.2, -BASE - 0.2,
         -90, 60 + LC - 1), TIR)
setm(cyl_y(8.0, XC + CWID / 2, 60 + LC + LT / 2, -4.2, -2.4), MET)

setm(box(-700, 1300, -700, 700, FLOOR - 2, FLOOR, 'piso'), PISO)

world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.32, 0.34, 0.37, 1)
bg.inputs['Strength'].default_value = 1.0
sun = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN'))
sun.data.energy = 1.8
sun.data.angle = math.radians(3)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
col.objects.link(sun)

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0.0


def camara(nombre, loc, tgt, lens, res=(1600, 900)):
    cam = bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
    cam.data.lens = lens
    cam.data.clip_start, cam.data.clip_end = 1, 10000
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    bpy.context.view_layer.update()
    return cam


def grupo(o):
    if o.type != 'MESH' or o.name.startswith('piso'):
        return None
    xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
    xm = (min(xs) + max(xs)) / 2
    return 'abr' if xm < 300 else ('peine' if xm < 700 else 'clip')


def solo(g):
    """muestra en el render solo el grupo g (y el piso)"""
    for o in scene.objects:
        gg = grupo(o)
        if gg is not None:
            o.hide_render = gg != g


def render(path, fmt='JPEG'):
    scene.render.image_settings.file_format = fmt
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# A) orientacion del PTR (imagen cruda + puntos proyectados para las etiquetas)
RES_A = (1600, 1000)
solo('abr')
cam = camara('ptr_orientacion', (-470, -430, 330), (-75, 30, -10), 50, RES_A)
pts3d = {
    'top51_a': (-200, YT0, TZ1), 'top51_b': (-200, YT1, TZ1),
    'h32_a': (-200, YT0, TZ0), 'h32_b': (-200, YT0, TZ1),
    'mano': (-150, (YT0 + YT1) / 2, TZ1),
    'acr': (150, -ACR, ZS[0] - 5 * PASO),       # en un hueco entre tiras
    'tira': (150, -ACR - TIRA_T / 2, ZS[0] - 4 * PASO + PASO / 2 + TIRA_W / 2),  # cara de arriba de una tira
    'acr_borde_a': (-90, -ACR, -120), 'acr_borde_b': (-90, 0, -120),
    'cabeza': (CW / 2, -ACR - 4.5, ZS[1]),
    'cabeza_inf': (CW / 2, -ACR - 4.5, ZS[0]),
    'abrazadera': (CW / 2 + 12, YT0 + 20, HT),
    'barrote': (BARS[0], (YT0 + YT1) / 2 - 6, -90),
    'calle': (-200, -230, -40), 'balcon': (-200, 260, -40),
}
px = {}
for k, p in pts3d.items():
    v = world_to_camera_view(scene, cam, Vector(p))
    px[k] = [v.x * RES_A[0], (1 - v.y) * RES_A[1], v.z]
with open(TMP_DIR + '/ptr_orientacion_pts.json', 'w') as f:
    json.dump({'res': RES_A, 'pts': px, 'torn': TORN, 'sep': SEP_BARRENOS, 'paso': PASO}, f, indent=1)
render(TMP_DIR + '/ptr_orientacion_raw.png', 'PNG')

# C) demas vistas
solo('abr')
camara('sujetadores_atras', (-230, 400, 260), (25, 30, 15), 50)
render(IMG_DIR + '/sujetadores_atras.jpg')
solo('peine')
camara('sujetadores_peine', (XP - 190, -430, 260), (XP + 7, 0, 80), 50)
render(IMG_DIR + '/sujetadores_peine.jpg')
solo('clip')
camara('sujetadores_clip', (XC + 200, -300, 190), (XC + 8, 0, 45), 50)
render(IMG_DIR + '/sujetadores_clip.jpg')
bpy.ops.wm.save_as_mainfile(filepath=STL_DIR + '/sujetadores.blend')
print('LISTO')
