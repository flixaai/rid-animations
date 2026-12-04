# -*- coding: utf-8 -*-
"""galeri.py - lembar QA: semua ikon + contoh HUD berita. Pakai: python3 galeri.py out.png"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import rid2d as R

out = sys.argv[1] if len(sys.argv) > 1 else "galeri.png"
names = list(R.IKON)
cols = 12
rows = math.ceil(len(names) / cols)
W = 2400
H = 420 + rows * 230
img = R.latar("berita", W, H).convert("RGBA")

b = R.badge_berita("TERKINI", 34)
c = R.watermark_channel("BLACKER JEMBER", 34)
hl = R.lower_third("CONTOH HEADLINE BERITA TERBARU SKALA NASIONAL", "SOROT", W=W, u=1.0)
img.alpha_composite(b, (40, 30))
img.alpha_composite(c, (W - c.width - 40, 30))
img.alpha_composite(hl, (0, 140))

for i, n in enumerate(names):
    x = 50 + (i % cols) * 190
    y = 390 + (i // cols) * 230
    img.alpha_composite(R.ikon(n, 130), (x, y))
    img.alpha_composite(R.teks(n, 24, 180, color=R.WHITE, weight="semi"), (x, y + 140))

img.convert("RGB").save(out)
print(out)