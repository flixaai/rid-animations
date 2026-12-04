# -*- coding: utf-8 -*-
"""galeri.py - lembar QA: palet hijab presenter, pose, logo kilau, lower-third, & 36 ikon."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import rid2d as R

out = sys.argv[1] if len(sys.argv) > 1 else "galeri.png"
names = list(R.IKON)
cols = 12
rows = math.ceil(len(names) / cols)
W = 2400
H = 1120 + rows * 230
img = R.latar("berita", W, H).convert("RGBA")

logo = R.logo_channel("BLACKER", 40, shimmer_step=7)
hl = R.lower_third("CONTOH HEADLINE BERITA TERBARU SKALA NASIONAL", "TERKINI", W=W, u=1.0)
img.alpha_composite(logo, (W - logo.width - 40, 26))
img.alpha_composite(hl, (0, 120))

for i, pal in enumerate(R.HIJAB_PALET):
    s = R.karakter("wanita", 290, "serius", pose="siaran", palette=pal, desk=True)
    img.alpha_composite(s, (30 + i * 290, 380))
    img.alpha_composite(R.teks(pal, 22, 260, color=R.WHITE), (70 + i * 290, 675))

for i, pose in enumerate(R.POSE):
    s = R.karakter("wanita", 270, "senyum", pose=pose, palette="hijau_emerald", desk=True)
    img.alpha_composite(s, (30 + i * 380, 740))
    img.alpha_composite(R.teks(pose, 24, 300, color=R.NEWS_YELLOW), (120 + i * 380, 1015))

for i, n in enumerate(names):
    x = 50 + (i % cols) * 190
    y = 1100 + (i // cols) * 230
    img.alpha_composite(R.ikon(n, 130), (x, y))
    img.alpha_composite(R.teks(n, 24, 180, color=R.WHITE, weight="semi"), (x, y + 140))

img.convert("RGB").save(out)
print(out)