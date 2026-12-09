"""Post-proceso: resplandor (bloom) de los LEDs sobre un render.  uso: python glow.py entrada.png salida.jpg [ganancia]"""
import sys
from PIL import Image, ImageFilter, ImageChops, ImageEnhance

src, dst = sys.argv[1], sys.argv[2]
gain = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
im = Image.open(src).convert('RGB')
# solo lo muy brillante (LEDs) genera resplandor
hi = im.point(lambda v: 0 if v < 215 else int((v - 215) * 255 / 40))
mask = hi.convert('L').point(lambda v: 255 if v > 40 else 0)
hi = Image.composite(im, Image.new('RGB', im.size), mask)
out = im
for r, g in ((3, 0.9), (12, 1.3), (45, 1.6)):
    out = ImageChops.add(out, ImageEnhance.Brightness(hi.filter(ImageFilter.GaussianBlur(r))).enhance(g * gain))
out.save(dst, quality=92)
print('ok', dst)
