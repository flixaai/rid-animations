# -*- coding: utf-8 -*-
"""
rid2d.py - engine grafis berita TV, presenter wanita berhijab, & 36 ikon vektor.
"""
import math, os, glob, functools, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps

SS = 3

# ---------------------------------------------------------------- palet
OUT = (28, 32, 46)
WHITE = (255, 255, 255)
NAVY = (22, 36, 76)
BLUE = (36, 100, 212)
RED = (220, 34, 42)
ORANGE = (244, 120, 40)
YELLOW = (255, 214, 38)
GOLD = (244, 196, 70)
GOLD_SH = (214, 160, 40)
GREEN = (44, 168, 92)
GREEN_L = (120, 200, 110)
PINK = (244, 150, 178)

# Karakter presenter berita wanita berhijab
SKIN = (250, 214, 180)
SKIN_SH = (234, 184, 146)
SKIN_LINE = (196, 132, 100)
HIJAB = (212, 76, 106)       # rose-maroon elegan, kontras di studio gelap
HIJAB_SH = (168, 46, 76)
HIJAB_HI = (234, 120, 146)
BLAZER = (34, 48, 86)
BLAZER_SH = (22, 32, 62)
BLAZER_HI = (56, 76, 128)
INNER_SHIRT = (248, 250, 255)
MOUTH = (176, 40, 56)
TONGUE = (244, 116, 120)
BLUSH = (246, 146, 156)
EYE = (22, 22, 30)

NEWS_BG_DARK = (12, 20, 44)
NEWS_CARD = (20, 32, 66)
NEWS_CARD_ALT = (26, 38, 76)
NEWS_RED = (214, 28, 36)
NEWS_YELLOW = (255, 214, 38)
NEWS_TEXT = (244, 246, 252)
NEWS_MUTED = (182, 194, 220)

LATAR = {
    "berita": ((16, 28, 64), (8, 14, 34)),
    "studio": ((18, 34, 78), (10, 18, 42)),
    "merah": ((86, 14, 22), (24, 8, 14)),
    "biru_gelap": ((14, 42, 92), (8, 18, 46)),
    "abu_gelap": ((30, 34, 46), (14, 16, 24)),
    "biru": ((222, 236, 252), (200, 222, 248)),
    "abu": ((240, 242, 246), (222, 226, 234)),
}

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.path.join(HERE, "..", "assets", "fonts")]


def _fc(q):
    try:
        return subprocess.run(["fc-match", "-f", "%{file}", q], capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


@functools.lru_cache(None)
def font_path(weight="black"):
    want = {
        "black": ["Black", "ExtraBold", "Heavy", "Bold"],
        "bold": ["ExtraBold", "Bold", "SemiBold"],
        "semi": ["SemiBold", "Bold", "Medium"],
    }[weight]
    for d in FONT_DIRS:
        files = glob.glob(os.path.join(d, "*.ttf")) + glob.glob(os.path.join(d, "*.otf"))
        for w in want:
            for f in files:
                if w.lower() in os.path.basename(f).lower():
                    return f
        if files:
            return files[0]
    for fam in ["Inter", "Montserrat", "Roboto", "Nunito", "Liberation Sans", "DejaVu Sans"]:
        for w in want:
            f = _fc(f"{fam}:style={w}")
            if f and fam.split()[0].lower() in os.path.basename(f).lower():
                return f
    return _fc("sans:bold")


@functools.lru_cache(None)
def font(size, weight="black"):
    return ImageFont.truetype(font_path(weight), max(6, int(size)))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x, s=1.7):
    x = clamp(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def lerp(a, b, t):
    return a + (b - a) * t


class Pen:
    def __init__(self, img, k, ow=6):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.k = k
        self.ow = ow

    def P(self, x, y):
        return (x * self.k, y * self.k)

    def B(self, x0, y0, x1, y1):
        return [x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k]

    def W(self, w):
        return max(1, int(round(w * self.k)))

    def _o(self, ow):
        ow = self.ow if ow is None else ow
        return (OUT, self.W(ow)) if ow else (None, 0)

    def ell(self, x0, y0, x1, y1, fill, ow=None, oc=None):
        o, w = self._o(ow)
        self.d.ellipse(self.B(x0, y0, x1, y1), fill=fill, outline=(oc or o) if w else None, width=w)

    def rr(self, x0, y0, x1, y1, r, fill, ow=None, oc=None):
        o, w = self._o(ow)
        self.d.rounded_rectangle(self.B(x0, y0, x1, y1), radius=r * self.k, fill=fill,
                                 outline=(oc or o) if w else None, width=w)

    def poly(self, pts, fill, ow=None, oc=None):
        o, w = self._o(ow)
        P = [self.P(*p) for p in pts]
        self.d.polygon(P, fill=fill)
        if w:
            self.d.line(P + [P[0], P[1]], fill=oc or o, width=w, joint="curve")

    def line(self, pts, w, fill, ow=None, cap=True):
        ow = self.ow if ow is None else ow
        P = [self.P(*p) for p in pts]
        if ow:
            ww = self.W(w + 2 * ow)
            self.d.line(P, fill=OUT, width=ww, joint="curve")
            if cap:
                for q in (P[0], P[-1]):
                    self.d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=OUT)
        ww = self.W(w)
        self.d.line(P, fill=fill, width=ww, joint="curve")
        if cap:
            for q in (P[0], P[-1]):
                self.d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=fill)

    def stroke(self, pts, w, col=OUT):
        P = [self.P(*p) for p in pts]
        ww = self.W(w)
        self.d.line(P, fill=col, width=ww, joint="curve")
        for q in (P[0], P[-1]):
            self.d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=col)

    def arc(self, x0, y0, x1, y1, a0, a1, w, col=OUT):
        self.d.arc(self.B(x0, y0, x1, y1), a0, a1, fill=col, width=self.W(w))

    def chord(self, x0, y0, x1, y1, a0, a1, fill, ow=None):
        o, w = self._o(ow)
        self.d.chord(self.B(x0, y0, x1, y1), a0, a1, fill=fill, outline=o if w else None, width=w)

    def soft(self, x0, y0, x1, y1, col, alpha=120):
        lay = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse(self.B(x0, y0, x1, y1), fill=col + (alpha,))
        self.img.alpha_composite(lay)


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _finish(img, out_w, out_h):
    return img.resize((max(1, int(out_w)), max(1, int(out_h))), Image.LANCZOS)


# ================================================================ PRESENTER WANITA BERHIJAB
CW, CH, CX = 720, 680, 360

EKSPRESI = {
    "serius": ("buka", "normal", ("datar", 0)),
    "tegas": ("buka", "marah", ("datar", 0)),
    "senang": ("buka", "normal", ("buka", 2)),
    "senyum": ("buka", "normal", ("senyum", 0)),
    "kaget": ("besar", "naik", ("o", 0)),
    "mikir": ("buka", "miring", ("datar", 0)),
    "sedih": ("buka", "sedih", ("cemberut", 0)),
}
POSE = ["siaran", "tunjuk_samping", "tunjuk_atas", "mikir", "lambai", "diam"]


def _face(p, ey, ex, eyes, brows, mouth, blink):
    C = CX
    p.soft(C - ex - 44, ey + 30, C - ex + 6, ey + 56, BLUSH, 120)
    p.soft(C + ex - 6, ey + 30, C + ex + 44, ey + 56, BLUSH, 120)
    for s in (-1, 1):
        x = C + s * ex
        if blink:
            p.arc(x - 20, ey - 14, x + 20, ey + 14, 20, 160, 6)
        else:
            r = 1.16 if eyes == "besar" else 1.0
            p.ell(x - 21 * r, ey - 30 * r, x + 21 * r, ey + 30 * r, EYE, ow=0)
            p.ell(x - 3, ey - 23 * r, x + 12, ey - 8 * r, WHITE, ow=0)
            p.ell(x - 12, ey + 9, x - 4, ey + 17, WHITE, ow=0)
    by = ey - 50
    for s in (-1, 1):
        x = C + s * ex
        if brows == "marah":
            p.stroke([(x - s * 24, by + 2), (x + s * 18, by + 13)], 7)
        elif brows == "sedih":
            p.stroke([(x - s * 22, by + 14), (x + s * 18, by + 2)], 6)
        elif brows == "naik":
            p.arc(x - 22, by - 16, x + 22, by + 12, 200, 340, 6)
        elif brows == "miring" and s == 1:
            p.arc(x - 22, by - 18, x + 22, by + 10, 200, 340, 6)
        else:
            p.arc(x - 22, by - 8, x + 22, by + 18, 205, 335, 6)
    p.arc(C - 9, ey + 32, C + 9, ey + 46, 20, 160, 4, SKIN_LINE)
    my = ey + 72
    kind, lv = mouth
    if kind == "buka":
        o = {1: 0.35, 2: 0.7, 3: 1.0}.get(lv, 0.7)
        w = 25 + 12 * o
        h = 13 + 28 * o
        lay = Image.new("RGBA", p.img.size, (0, 0, 0, 0))
        q = Pen(lay, p.k)
        q.chord(C - w, my - h, C + w, my + h, 0, 180, MOUTH, ow=0)
        q.ell(C - w * 0.6, my + h * 0.3, C + w * 0.6, my + h * 1.25, TONGUE, ow=0)
        m = Image.new("L", p.img.size, 0)
        ImageDraw.Draw(m).chord(p.B(C - w, my - h, C + w, my + h), 0, 180, fill=255)
        lay.putalpha(ImageChops.multiply(lay.getchannel("A"), m))
        p.img.alpha_composite(lay)
        p.d.chord(p.B(C - w, my - h, C + w, my + h), 0, 180, outline=OUT, width=p.W(5))
    elif kind == "senyum":
        p.arc(C - 28, my - 24, C + 28, my + 12, 25, 155, 6)
    elif kind == "o":
        p.ell(C - 14, my - 6, C + 14, my + 28, MOUTH, ow=5)
    elif kind == "datar":
        p.stroke([(C - 18, my + 8), (C + 18, my + 6)], 6)
    elif kind == "cemberut":
        p.arc(C - 22, my + 4, C + 22, my + 34, 205, 335, 6)


def _hand_open(p, x, y, up=False, s=1.25):
    base = -90 if up else -35
    fingers = []
    for a, l in zip((base - 33, base - 11, base + 11, base + 33), (34, 42, 40, 32)):
        r = math.radians(a)
        fingers.append([(x + math.cos(r) * 16 * s, y + math.sin(r) * 16 * s),
                        (x + math.cos(r) * (16 + l) * s, y + math.sin(r) * (16 + l) * s)])
    r = math.radians(base - 95 if up else base - 85)
    fingers.append([(x + math.cos(r) * 10 * s, y + math.sin(r) * 10 * s),
                    (x + math.cos(r) * 40 * s, y + math.sin(r) * 40 * s)])
    fw = 15 * s
    for f in fingers:
        p.stroke(f, fw + 12, OUT)
    p.ell(x - 30 * s, y - 28 * s, x + 30 * s, y + 28 * s, SKIN, ow=6)
    for f in fingers:
        p.stroke(f, fw, SKIN)
    p.ell(x - 23 * s, y - 21 * s, x + 23 * s, y + 21 * s, SKIN, ow=0)


def _fist(p, x, y, index=False, s=1.25):
    if index:
        p.rr(x - 10 * s, y - 74 * s, x + 14 * s, y - 10 * s, 12 * s, SKIN)
    p.ell(x - 30 * s, y - 28 * s, x + 30 * s, y + 26 * s, SKIN)
    p.stroke([(x - 14 * s, y - 6 * s), (x + 16 * s, y - 6 * s)], 3, SKIN_LINE)


def _arm_anchor(p, pose):
    C = CX
    sh = (C + 158, 545)
    if pose == "siaran":
        # dua lengan rapi di depan ala presenter berita
        p.line([(C - 158, 545), (C - 186, 650), (C - 30, 640)], 56, BLAZER)
        p.line([sh, (C + 186, 650), (C + 30, 640)], 56, BLAZER)
        p.ell(C - 48, 616, C + 4, 664, SKIN)
        p.ell(C - 4, 616, C + 48, 664, SKIN)
    elif pose == "tunjuk_samping":
        el, wr = (C + 240, 618), (C + 272, 508)
        p.line([sh, el, wr], 58, BLAZER)
        _hand_open(p, wr[0] + 10, wr[1] - 20)
    elif pose == "tunjuk_atas":
        el, wr = (C + 230, 625), (C + 238, 505)
        p.line([sh, el, wr], 58, BLAZER)
        _fist(p, wr[0], wr[1] - 20, index=True)
    elif pose == "lambai":
        el, wr = (C + 248, 542), (C + 260, 412)
        p.line([sh, el, wr], 56, BLAZER)
        _hand_open(p, wr[0], wr[1] - 24, up=True)
    elif pose == "mikir":
        el, wr = (C + 130, 660), (C + 40, 500)
        p.line([sh, el, wr], 56, BLAZER)
        _fist(p, C + 34, 462)


def _anchor_girl(p, expr, mouth, blink, pose):
    C = CX
    eyes, brows, _ = EKSPRESI.get(expr, EKSPRESI["serius"])
    # blazer navy formal + blus dalam putih
    p.rr(C - 216, 512, C + 216, 840, 124, BLAZER)
    p.poly([(C - 74, 514), (C + 74, 514), (C + 28, 675), (C - 28, 675)], INNER_SHIRT, ow=5)
    # kerah blazer
    p.poly([(C - 98, 514), (C - 46, 520), (C - 28, 675), (C - 92, 625)], BLAZER_HI, ow=5)
    p.poly([(C + 98, 514), (C + 46, 520), (C + 28, 675), (C + 92, 625)], BLAZER_HI, ow=5)
    # clip-on mic berita di kerah
    p.rr(C + 42, 578, C + 58, 606, 5, (30, 34, 44), ow=3)
    p.ell(C + 44, 574, C + 56, 586, NEWS_RED, ow=2)

    if pose not in ("diam", "mikir", "siaran"):
        _arm_anchor(p, pose)

    # hijab rapi menjuntai formal di atas bahu
    drape = (
        bez((C - 112, 300), (C - 182, 410), (C - 176, 540), (C - 122, 625), 18)
        + [(C, 650)]
        + bez((C + 122, 625), (C + 176, 540), (C + 182, 410), (C + 112, 300), 18)
    )
    p.poly(drape, HIJAB)
    p.arc(C - 118, 430, C + 118, 595, 30, 150, 5, HIJAB_SH)
    # kepala kerudung
    p.ell(C - 148, 92, C + 148, 440, HIJAB)
    p.soft(C - 118, 106, C - 30, 176, HIJAB_HI, 150)
    p.arc(C - 120, 350, C + 120, 470, 25, 155, 6, HIJAB_SH)
    # wajah
    p.ell(C - 116, 150, C + 116, 414, SKIN, ow=6)
    _face(p, 286, 50, eyes, brows, mouth, blink)
    if pose in ("mikir", "siaran"):
        _arm_anchor(p, pose)


@functools.lru_cache(maxsize=64)
def karakter(kind, h, expr="serius", mouth=None, blink=False, pose="siaran", flip=False):
    """Sprite RGBA presenter wanita berhijab, tinggi h piksel (cache dibatasi 64 agar hemat RAM)."""
    if mouth is None:
        mouth = EKSPRESI.get(expr, EKSPRESI["serius"])[2]
    if expr == "mikir" and pose in ("diam", "siaran"):
        pose = "mikir"
    k = h / CH * SS
    img = Image.new("RGBA", (int(CW * k), int(CH * k)), (0, 0, 0, 0))
    _anchor_girl(Pen(img, k, ow=6), expr, mouth, blink, pose)
    out = _finish(img, CW * h / CH, h)
    return out.transpose(Image.FLIP_LEFT_RIGHT) if flip else out


# ================================================================ IKON (200x200 unit)
def _arrow(p, x0, y0, x1, y1, w, col):
    ang = math.atan2(y1 - y0, x1 - x0)
    hx, hy = math.cos(ang), math.sin(ang)
    nx, ny = -hy, hx
    hl = w * 1.6
    hw = w * 1.25
    bx, by = x1 - hx * hl, y1 - hy * hl
    pts = [(x0 + nx * w / 2, y0 + ny * w / 2), (bx + nx * w / 2, by + ny * w / 2), (bx + nx * hw, by + ny * hw),
           (x1, y1), (bx - nx * hw, by - ny * hw), (bx - nx * w / 2, by - ny * w / 2), (x0 - nx * w / 2, y0 - ny * w / 2)]
    p.poly(pts, col)


def _coin(p, x, y, w=96):
    p.ell(x - w / 2, y, x + w / 2, y + 34, GOLD_SH)
    p.rr(x - w / 2, y - 10, x + w / 2, y + 17, 0, GOLD_SH, ow=0)
    p.stroke([(x - w / 2, y - 8), (x - w / 2, y + 17)], 6)
    p.stroke([(x + w / 2, y - 8), (x + w / 2, y + 17)], 6)
    p.ell(x - w / 2, y - 26, x + w / 2, y + 8, GOLD)


def ic_koin(p):
    for i in range(4):
        _coin(p, 100, 150 - i * 26)
    p.ell(72, 63, 128, 81, GOLD_SH, ow=3)


def ic_celengan(p):
    p.ell(16, 104, 50, 120, PINK)
    p.rr(52, 140, 82, 186, 12, PINK)
    p.rr(118, 140, 148, 186, 12, PINK)
    p.ell(22, 52, 172, 168, PINK)
    p.poly([(56, 70), (66, 30), (96, 58)], PINK)
    p.ell(146, 88, 192, 132, (240, 128, 160))
    p.ell(158, 102, 166, 116, OUT, ow=0)
    p.ell(173, 102, 181, 116, OUT, ow=0)
    p.ell(118, 80, 132, 96, EYE, ow=0)
    p.rr(76, 58, 120, 68, 5, OUT, ow=0)


def ic_tanaman(p):
    p.stroke([(100, 120), (100, 70)], 8, (60, 140, 70))
    p.poly(bez((100, 80), (60, 30), (20, 50), (18, 60), 12) + bez((18, 60), (40, 100), (80, 100), (100, 80), 12), GREEN_L)
    p.poly(bez((100, 70), (130, 10), (180, 20), (184, 30), 12) + bez((184, 30), (170, 80), (130, 90), (100, 70), 12), GREEN)
    p.poly([(52, 132), (148, 132), (136, 192), (64, 192)], (196, 110, 70))
    p.rr(44, 118, 156, 140, 8, (214, 128, 84))


def ic_troli(p):
    for x0, c in ((66, (250, 200, 40)), (96, (60, 130, 220)), (124, (240, 90, 80))):
        p.rr(x0, 34 + (x0 % 3) * 6, x0 + 30, 92, 4, c, ow=4)
    p.stroke([(10, 40), (36, 40), (58, 140), (162, 140)], 8, (40, 90, 190))
    p.poly([(40, 88), (178, 88), (162, 132), (54, 132)], (110, 170, 240))
    p.ell(56, 152, 82, 178, OUT, ow=0)
    p.ell(138, 152, 164, 178, OUT, ow=0)


def ic_kardus_turun(p):
    p.poly([(30, 70), (100, 50), (170, 70), (100, 92)], (222, 170, 110))
    p.poly([(30, 70), (100, 92), (100, 182), (30, 156)], (196, 140, 86))
    p.poly([(100, 92), (170, 70), (170, 156), (100, 182)], (176, 120, 70))
    _arrow(p, 150, 40, 168, 180, 26, RED)


def ic_uang_naik(p):
    for i, dy in enumerate((0, -16, -32)):
        p.poly([(18, 130 + dy), (120, 100 + dy), (150, 156 + dy), (48, 186 + dy)],
               (120, 196, 120) if i % 2 else (90, 176, 100))
    _arrow(p, 158, 170, 164, 20, 28, RED)


def ic_roti(p):
    p.poly(bez((20, 140), (10, 60), (190, 50), (182, 136), 20), (226, 160, 80))
    p.ell(20, 108, 182, 160, (214, 140, 66))


def ic_bbm(p):
    p.rr(40, 30, 126, 180, 14, (226, 52, 52))
    p.rr(56, 48, 110, 96, 8, (255, 230, 230), ow=4)
    p.rr(28, 172, 138, 190, 6, (120, 30, 30))
    p.stroke([(126, 80), (160, 90), (160, 150), (176, 150)], 8)


def ic_susu(p):
    p.poly([(52, 70), (100, 30), (148, 70)], (230, 238, 250))
    p.rr(52, 70, 148, 186, 8, WHITE)
    p.rr(52, 100, 148, 150, 0, (90, 150, 230), ow=0)


def ic_grafik(p):
    for x, h, c in ((30, 50, (250, 150, 80)), (78, 90, (244, 110, 70)), (126, 140, RED)):
        p.rr(x, 180 - h, x + 40, 184, 6, c)
    _arrow(p, 30, 110, 176, 22, 18, RED)


def ic_centang(p):
    p.ell(20, 20, 180, 180, GREEN, ow=8)
    p.stroke([(58, 102), (88, 132), (144, 70)], 22, WHITE)


def ic_dompet(p):
    p.poly([(60, 40), (170, 30), (180, 90), (70, 100)], (120, 196, 120))
    p.rr(20, 64, 180, 180, 22, (150, 92, 50))
    p.rr(120, 110, 186, 150, 12, (120, 72, 38))
    p.ell(140, 120, 160, 140, GOLD, ow=3)


def ic_rumah(p):
    p.rr(40, 90, 160, 182, 6, (250, 236, 210))
    p.poly([(20, 98), (100, 24), (180, 98)], (226, 80, 70))
    p.rr(84, 120, 116, 182, 4, (150, 92, 50))


def ic_lampu(p):
    for a in range(0, 360, 45):
        if 30 < a < 150:
            continue
        r = math.radians(a)
        p.stroke([(100 + 76 * math.cos(r), 84 - 76 * math.sin(r)),
                  (100 + 92 * math.cos(r), 84 - 92 * math.sin(r))], 7, YELLOW)
    p.ell(46, 30, 154, 138, (255, 222, 90))
    p.rr(72, 126, 128, 168, 8, (170, 176, 190))


def ic_jam(p):
    p.ell(24, 24, 176, 176, WHITE, ow=10, oc=(80, 140, 230))
    p.stroke([(100, 100), (100, 52)], 8)
    p.stroke([(100, 100), (134, 118)], 8)


def ic_buku(p):
    p.rr(30, 30, 170, 176, 10, (60, 120, 220))
    p.rr(46, 30, 170, 160, 8, (90, 150, 240))
    p.rr(74, 60, 146, 84, 4, WHITE, ow=3)


def ic_tameng(p):
    p.poly(
        bez((100, 18), (130, 34), (160, 36), (170, 40), 8)
        + bez((170, 40), (176, 120), (130, 168), (100, 186), 12)
        + bez((100, 186), (70, 168), (24, 120), (30, 40), 12)
        + bez((30, 40), (40, 36), (70, 34), (100, 18), 8),
        (80, 140, 230)
    )
    p.stroke([(68, 100), (92, 124), (136, 76)], 16, WHITE)


def ic_bintang(p):
    pts = []
    for i in range(10):
        r = 86 if i % 2 == 0 else 38
        a = math.radians(-90 + i * 36)
        pts.append((100 + r * math.cos(a), 104 + r * math.sin(a)))
    p.poly(pts, YELLOW)


def ic_hp(p):
    p.rr(50, 14, 150, 186, 18, (50, 56, 76))
    p.rr(60, 34, 140, 160, 6, (190, 222, 255), ow=0)
    p.rr(70, 50, 130, 70, 4, WHITE, ow=0)


def ic_keranjang(p):
    p.arc(46, 20, 154, 120, 180, 360, 10)
    p.poly([(16, 76), (184, 76), (164, 180), (36, 180)], (226, 160, 80))


def ic_seru(p):
    p.ell(20, 20, 180, 180, (250, 200, 40), ow=8)
    p.rr(88, 44, 112, 122, 12, OUT, ow=0)
    p.ell(86, 134, 114, 162, OUT, ow=0)


def ic_tanya(p):
    p.ell(20, 20, 180, 180, (110, 160, 240), ow=8)
    f = font(int(120 * p.k), "black")
    p.d.text(p.P(100, 104), "?", font=f, fill=WHITE, anchor="mm")


def ic_silang(p):
    p.ell(20, 20, 180, 180, RED, ow=8)
    p.stroke([(66, 66), (134, 134)], 20, WHITE)
    p.stroke([(134, 66), (66, 134)], 20, WHITE)


def ic_orang(p):
    for x, c in ((60, (110, 160, 240)), (140, (240, 130, 160)), (100, (120, 196, 120))):
        y = 30 if x == 100 else 50
        p.ell(x - 26, y, x + 26, y + 52, SKIN)
        p.rr(x - 40, y + 58, x + 40, y + 140, 30, c)


def ic_hati(p):
    p.poly(
        bez((100, 182), (40, 140), (6, 100), (20, 62), 12)
        + bez((20, 62), (34, 20), (88, 22), (100, 60), 10)
        + bez((100, 60), (112, 22), (166, 20), (180, 62), 10)
        + bez((180, 62), (194, 100), (160, 140), (100, 182), 12),
        (240, 90, 110)
    )


def ic_kalender(p):
    p.rr(24, 34, 176, 180, 14, WHITE)
    p.rr(24, 34, 176, 76, 12, RED)
    for x in (60, 140):
        p.rr(x - 6, 18, x + 6, 50, 6, (120, 126, 140))


def ic_toko(p):
    p.rr(30, 84, 170, 182, 4, (250, 240, 226))
    for i in range(5):
        c = RED if i % 2 == 0 else WHITE
        p.poly([(20 + i * 32, 40), (52 + i * 32, 40), (52 + i * 32, 84), (20 + i * 32, 84)], c, ow=4)
    p.rr(70, 116, 110, 182, 3, (110, 160, 240))


def ic_target(p):
    for r, c in ((84, RED), (60, WHITE), (36, RED), (14, WHITE)):
        p.ell(100 - r, 100 - r, 100 + r, 100 + r, c, ow=5)
    _arrow(p, 182, 22, 104, 98, 12, (60, 60, 70))


def ic_mikrofon(p):
    p.rr(74, 24, 126, 100, 26, (70, 78, 96))
    p.rr(64, 96, 136, 120, 8, RED)
    p.stroke([(100, 120), (100, 174)], 14, (50, 56, 72))
    p.rr(66, 168, 134, 184, 8, (50, 56, 72))


def ic_koran(p):
    p.rr(24, 30, 176, 176, 12, (242, 244, 248))
    p.rr(40, 46, 160, 76, 4, RED, ow=0)
    p.rr(40, 90, 96, 152, 4, (120, 160, 220), ow=0)
    for y in (94, 116, 138, 158):
        p.stroke([(108, y), (160, y)], 6, (90, 100, 120))


def ic_dunia(p):
    p.ell(22, 22, 178, 178, (54, 130, 226))
    p.ell(52, 54, 106, 108, GREEN_L, ow=0)
    p.ell(108, 80, 154, 146, GREEN, ow=0)
    p.arc(24, 60, 176, 140, 0, 180, 5, (200, 226, 255))
    p.arc(64, 24, 136, 176, 90, 270, 5, (200, 226, 255))


def ic_gedung(p):
    p.poly([(22, 74), (100, 24), (178, 74)], (210, 218, 232))
    p.rr(30, 74, 170, 168, 4, (236, 240, 248))
    for x in (52, 84, 116, 148):
        p.rr(x - 8, 86, x + 8, 156, 2, (160, 172, 196), ow=3)
    p.rr(20, 164, 180, 184, 4, (140, 152, 176))


def ic_palu_hukum(p):
    p.poly([(36, 56), (92, 26), (118, 72), (62, 102)], (170, 104, 56))
    p.stroke([(88, 78), (158, 148)], 18, (130, 76, 40))
    p.rr(28, 156, 124, 182, 8, (150, 92, 50))


def ic_lokasi(p):
    p.poly(bez((100, 184), (36, 120), (36, 36), (100, 24), 16)
           + bez((100, 24), (164, 36), (164, 120), (100, 184), 16), RED)
    p.ell(74, 54, 126, 106, WHITE)


def ic_kamera(p):
    p.rr(20, 54, 136, 152, 16, (56, 64, 84))
    p.poly([(136, 84), (184, 58), (184, 148), (136, 122)], (80, 90, 114))
    p.ell(50, 76, 106, 132, (130, 190, 248))
    p.ell(34, 66, 50, 82, RED, ow=0)


def ic_megafon(p):
    p.poly([(30, 88), (144, 40), (144, 154), (30, 118)], RED)
    p.rr(140, 36, 162, 158, 10, WHITE)
    p.rr(48, 116, 74, 174, 8, (60, 68, 86))


IKON = {
    "koin": ic_koin, "celengan": ic_celengan, "tanaman": ic_tanaman, "troli": ic_troli,
    "kardus_turun": ic_kardus_turun, "uang_naik": ic_uang_naik, "roti": ic_roti, "bbm": ic_bbm,
    "susu": ic_susu, "grafik": ic_grafik, "centang": ic_centang, "dompet": ic_dompet, "rumah": ic_rumah,
    "lampu": ic_lampu, "jam": ic_jam, "buku": ic_buku, "tameng": ic_tameng, "bintang": ic_bintang,
    "hp": ic_hp, "keranjang": ic_keranjang, "seru": ic_seru, "tanya": ic_tanya, "silang": ic_silang,
    "orang": ic_orang, "hati": ic_hati, "kalender": ic_kalender, "toko": ic_toko, "target": ic_target,
    "mikrofon": ic_mikrofon, "koran": ic_koran, "dunia": ic_dunia, "gedung": ic_gedung,
    "palu_hukum": ic_palu_hukum, "lokasi": ic_lokasi, "kamera": ic_kamera, "megafon": ic_megafon,
}


@functools.lru_cache(maxsize=256)
def ikon(name, size):
    fn = IKON.get(name, ic_bintang)
    k = size / 200 * SS
    img = Image.new("RGBA", (int(200 * k), int(200 * k)), (0, 0, 0, 0))
    fn(Pen(img, k, ow=6))
    return _finish(img, size, size)


@functools.lru_cache(maxsize=64)
def lingkaran_ikon(name, size, bg=(255, 214, 38)):
    k = SS
    img = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse([0, 0, size * k - 1, size * k - 1], fill=bg + (255,))
    im = img.resize((size, size), Image.LANCZOS)
    ic = ikon(name, int(size * 0.68))
    im.alpha_composite(ic, ((size - ic.width) // 2, (size - ic.height) // 2))
    return im


# ================================================================ TEKS & UI
def _tokens(text):
    out = []
    parts = text.split("**")
    prev_end_space = True
    for i, part in enumerate(parts):
        acc = i % 2 == 1
        first = True
        for j, line in enumerate(part.split("\n")):
            if j > 0:
                out.append(("\n", acc, False))
                first = False
            for k, w in enumerate(line.split(" ")):
                if w:
                    glue = first and k == 0 and j == 0 and not prev_end_space and bool(out) and out[-1][0] != "\n"
                    out.append((w, acc, glue))
                    first = False
                elif k == 0 and j == 0:
                    first = False
        if part:
            prev_end_space = part[-1] in " \n"
    return out


def _split_long_word(w, f, max_w):
    if f.getlength(w) <= max_w:
        return [w]
    out, cur = [], ""
    for ch in w:
        if cur and f.getlength(cur + ch) > max_w:
            out.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def teks(text, size, max_w, color=NEWS_TEXT, accent=NEWS_YELLOW, weight="black",
         align="left", spacing=1.16, stroke=0, stroke_col=(0, 0, 0)):
    f = font(size, weight)
    sp = f.getlength(" ")
    lines, cur, cw = [], [], 0
    for w, acc, glue in _tokens(text):
        if w == "\n":
            lines.append(cur)
            cur, cw = [], 0
            continue
        for sub_idx, sw in enumerate(_split_long_word(w, f, max(size, max_w))):
            wl = f.getlength(sw)
            is_glue = glue and sub_idx == 0
            if is_glue and cur:
                cur.append((sw, acc, wl, True))
                cw += wl
                continue
            if cur and cw + sp + wl > max_w:
                lines.append(cur)
                cur, cw = [], 0
            cur.append((sw, acc, wl, False))
            cw += (sp if cw else 0) + wl
    lines.append(cur)
    lh = int(size * spacing)
    widths = [sum(x[2] for x in L) + sp * max(0, sum(1 for x in L[1:] if not x[3])) for L in lines]
    W = int(max(widths + [1])) + 6 + stroke * 2
    H = lh * len(lines) + int(size * 0.3) + stroke * 2
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, L in enumerate(lines):
        x = 2 + stroke + {
            "left": 0,
            "center": (W - 4 - stroke * 2 - widths[i]) / 2,
            "right": W - 4 - stroke * 2 - widths[i],
        }[align]
        y = stroke + i * lh
        for n_, (w, acc, wl, glue) in enumerate(L):
            if n_ > 0 and not glue:
                x += sp
            d.text((x, y), w, font=f, fill=accent if acc else color, stroke_width=stroke, stroke_fill=stroke_col)
            x += wl
    return img


def bayangan(img, blur=14, off=(0, 8), alpha=75):
    pad = blur * 3
    W, H = img.width + pad * 2, img.height + pad * 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = img.getchannel("A").point(lambda v: v * alpha // 255)
    blk = Image.new("RGBA", img.size, (0, 0, 0, 0))
    blk.putalpha(a)
    sh.alpha_composite(blk, (pad + off[0], pad + off[1]))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    sh.alpha_composite(img, (pad, pad))
    return sh


def kartu(w, h, r=28, fill=NEWS_CARD, border=(62, 86, 148), shadow=True, alpha=240):
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle(
        [0, 0, w * k - 1, h * k - 1],
        radius=r * k,
        fill=fill + (alpha,),
        outline=(border + (255,)) if border else None,
        width=3 * k if border else 0,
    )
    img = img.resize((w, h), Image.LANCZOS)
    return bayangan(img, blur=12, off=(0, 6), alpha=80) if shadow else img


def pil_judul(text, size, fill=NEWS_RED, color=WHITE, pad=(0.75, 0.36), max_w=2000, radius=14):
    t = teks(text, size, max_w, color=color, accent=NEWS_YELLOW, weight="black", align="center")
    pw, ph = int(size * pad[0]), int(size * pad[1])
    w, h = t.width + pw * 2, t.height + ph * 2 - int(size * 0.2)
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=radius * k, fill=fill + (255,))
    img = img.resize((w, h), Image.LANCZOS)
    img.alpha_composite(t, (pw, ph - int(size * 0.1)))
    return bayangan(img, blur=8, off=(0, 4), alpha=70)


def badge_berita(text, size, fill=NEWS_RED, dot=True):
    t = teks(text.upper(), size, 1200, color=WHITE, accent=NEWS_YELLOW, weight="black")
    pad_x = int(size * 0.65)
    pad_y = int(size * 0.28)
    dot_space = int(size * 0.9) if dot else 0
    w = t.width + pad_x * 2 + dot_space
    h = t.height + pad_y * 2 - int(size * 0.12)
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=10 * k, fill=fill + (242,))
    if dot:
        cx, cy, rr = int((pad_x + size * 0.26) * k), h * k // 2, int(size * 0.22 * k)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=WHITE + (255,))
    img = img.resize((w, h), Image.LANCZOS)
    img.alpha_composite(t, (pad_x + dot_space, pad_y - int(size * 0.06)))
    return bayangan(img, blur=6, off=(0, 3), alpha=80)


def watermark_channel(text, size):
    t = teks(text.upper(), size, 1200, color=WHITE, accent=NEWS_RED, weight="black",
             stroke=max(2, int(size * 0.08)), stroke_col=(0, 0, 0))
    pad_x = int(size * 0.45)
    pad_y = int(size * 0.22)
    w, h = t.width + pad_x * 2, t.height + pad_y * 2
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=10 * k, fill=(10, 14, 28, 175))
    d.rounded_rectangle([0, 0, int(10 * k), h * k - 1], radius=4 * k, fill=NEWS_RED + (255,))
    img = img.resize((w, h), Image.LANCZOS)
    img.alpha_composite(t, (pad_x + int(size * 0.12), pad_y - int(size * 0.05)))
    return img


def lower_third(headline, sub=None, W=1920, u=1.0, dark_scrim=True):
    max_tw = int(W * 0.88)
    fs = int((60 if len(headline) < 58 else 50) * u)
    ht = teks(headline.upper(), fs, max_tw, color=NEWS_YELLOW, accent=WHITE, weight="black",
              align="left", spacing=1.08, stroke=max(2, int(4 * u)), stroke_col=(0, 0, 0))
    st = teks(sub.upper(), int(26 * u), max_tw, color=WHITE, accent=NEWS_YELLOW, weight="bold") if sub else None
    bar_h = ht.height + (st.height + int(18 * u) if st else 0) + int(42 * u)
    img = Image.new("RGBA", (W, bar_h), (0, 0, 0, 0))
    if dark_scrim:
        g = Image.new("RGBA", (1, 128), (0, 0, 0, 0))
        for i in range(128):
            a = int(232 * (i / 127) ** 0.75)
            g.putpixel((0, i), (8, 12, 24, a))
        img.alpha_composite(g.resize((W, bar_h), Image.BILINEAR), (0, 0))
    x0 = int(W * 0.045)
    d = ImageDraw.Draw(img)
    y_top = int(18 * u)
    d.rectangle([x0 - int(18 * u), y_top, x0 - int(6 * u), bar_h - int(14 * u)], fill=NEWS_RED + (255,))
    if st:
        img.alpha_composite(badge_berita(sub, int(24 * u), fill=NEWS_RED, dot=False), (x0, y_top - int(10 * u)))
        y_top += st.height + int(16 * u)
    img.alpha_composite(ht, (x0, y_top))
    return img


@functools.lru_cache(maxsize=16)
def ticker_strip(text, height, font_size):
    sep = "   ●   "
    unit = teks(text.upper() + sep, font_size, 100000, color=WHITE, accent=NEWS_YELLOW, weight="bold")
    uw = max(1, unit.width)
    strip = Image.new("RGBA", (uw, height), (0, 0, 0, 0))
    strip.alpha_composite(unit, (0, max(0, (height - unit.height) // 2)))
    return strip


@functools.lru_cache(maxsize=16)
def pip_bg(w, h, r=20):
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=r * k, fill=(16, 28, 62, 238),
                          outline=(220, 34, 42, 255), width=5 * k)
    return img.resize((w, h), Image.LANCZOS)


def pip_compose(spr, w, h, r=20):
    box = pip_bg(w, h, r).copy()
    inner = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    inner.alpha_composite(spr, ((w - spr.width) // 2, h - int(spr.height * 0.88)))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([4, 4, w - 5, h - 5], radius=max(4, r - 3), fill=255)
    inner.putalpha(ImageChops.multiply(inner.getchannel("A"), m))
    box.alpha_composite(inner)
    return bayangan(box, blur=10, off=(0, 6), alpha=95)


def muat_foto(path):
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def foto_crop_zoom(im, w, h, zoom=1.0, pan=(0.0, 0.0)):
    sw, sh = im.size
    target_ar = w / max(1, h)
    src_ar = sw / max(1, sh)
    if src_ar > target_ar:
        cw, ch = sh * target_ar, sh
    else:
        cw, ch = sw, sw / target_ar
    cw /= max(1.0, zoom)
    ch /= max(1.0, zoom)
    cx = sw * clamp(0.5 + pan[0] * 0.25, 0.2, 0.8)
    cy = sh * clamp(0.5 + pan[1] * 0.25, 0.2, 0.8)
    x0 = clamp(cx - cw / 2, 0, max(0, sw - cw))
    y0 = clamp(cy - ch / 2, 0, max(0, sh - ch))
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.BILINEAR)


def gambar_sorot(img, cx, cy, r, u=1.0):
    d = ImageDraw.Draw(img)
    rr = int(r)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 40, 40, 120), width=max(4, int(11 * u)))
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(228, 28, 36, 255), width=max(2, int(6 * u)))


def _grad(W, H, top, bot):
    g = Image.new("RGB", (1, 256))
    for i in range(256):
        t = i / 255
        g.putpixel((0, i), tuple(int(lerp(a, b, t)) for a, b in zip(top, bot)))
    return g.resize((W, H), Image.BILINEAR)


@functools.lru_cache(maxsize=32)
def latar(name, W, H):
    top, bot = LATAR.get(name, LATAR["berita"])
    img = _grad(W, H, top, bot).convert("RGBA")
    if name in ("berita", "studio", "merah", "biru_gelap", "abu_gelap"):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        glow_col = (210, 32, 42, 42) if name != "merah" else (255, 80, 60, 48)
        d.ellipse([-0.2 * W, -0.25 * H, 0.45 * W, 0.55 * H], fill=glow_col)
        d.ellipse([0.55 * W, 0.45 * H, 1.25 * W, 1.3 * H], fill=(42, 110, 235, 36))
        step = max(40, int(min(W, H) * 0.08))
        for x in range(0, W, step):
            d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10), width=1)
        for y in range(0, H, step):
            d.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
        d.polygon([(W * 0.65, 0), (W, 0), (W, H), (W * 0.42, H)], fill=(255, 255, 255, 9))
        img.alpha_composite(lay)
    return img.convert("RGB")