# -*- coding: utf-8 -*-
"""
rid2d.py - engine grafis berita TV BLACKER JEMBER, presenter hijab, logo kilau, foto mulus, & 46 ikon.
"""
import math, os, glob, functools, subprocess, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps

SS = 3

OUT = (26, 30, 44)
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

SKIN = (250, 214, 180)
SKIN_SH = (234, 184, 146)
SKIN_LINE = (196, 132, 100)
INNER_SHIRT = (248, 250, 255)
MOUTH = (176, 40, 56)
TONGUE = (244, 116, 120)
BLUSH = (246, 146, 156)
EYE = (22, 22, 30)

HIJAB_PALET = {
    "hijau_emerald": ((26, 138, 98), (16, 98, 68), (58, 174, 130), (30, 44, 80), (20, 30, 58), (52, 72, 124)),
    "hijau_sage":    ((86, 148, 118), (58, 112, 86), (124, 182, 152), (34, 46, 74), (22, 32, 54), (56, 74, 116)),
    "hijau_olive":   ((78, 126, 76), (52, 92, 52), (114, 162, 110), (36, 44, 68), (24, 30, 48), (58, 70, 104)),
    "maroon":        ((172, 46, 72), (126, 28, 50), (206, 78, 104), (26, 38, 68), (18, 26, 50), (46, 64, 110)),
    "milo":          ((184, 136, 106), (144, 100, 74), (212, 168, 138), (28, 42, 76), (18, 28, 54), (50, 70, 118)),
    "biru_slate":    ((58, 116, 188), (38, 84, 146), (94, 148, 214), (28, 34, 52), (18, 24, 38), (48, 58, 86)),
    "dusty_rose":    ((196, 94, 122), (154, 64, 90), (224, 130, 156), (30, 44, 78), (20, 30, 56), (52, 72, 120)),
    "ungu_plum":     ((124, 74, 158), (90, 48, 120), (158, 108, 192), (28, 38, 68), (18, 26, 48), (48, 64, 108)),
}

NEWS_CARD = (20, 32, 66)
NEWS_CARD_ALT = (26, 38, 76)
NEWS_RED = (214, 28, 36)
NEWS_YELLOW = (255, 214, 38)
NEWS_TEXT = (244, 246, 252)
NEWS_MUTED = (182, 194, 220)

LATAR = {
    "berita":        ((16, 28, 64), (8, 14, 34)),
    "studio":        ((18, 34, 78), (10, 18, 42)),
    "hukum":         ((62, 16, 28), (18, 10, 24)),
    "ekonomi":       ((14, 46, 62), (8, 20, 36)),
    "internasional": ((14, 42, 92), (8, 18, 46)),
    "viral":         ((38, 22, 68), (14, 12, 34)),
    "merah":         ((86, 14, 22), (24, 8, 14)),
    "abu_gelap":     ((30, 34, 46), (14, 16, 24)),
    "abu":           ((240, 242, 246), (222, 226, 234)),
}

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.path.join(HERE, "..", "assets", "fonts")]


def pilih_palet_hijab(judul, req="auto"):
    if req and req != "auto" and req in HIJAB_PALET:
        return req
    keys = list(HIJAB_PALET.keys())
    h = int(hashlib.sha256((judul or "berita").encode("utf-8")).hexdigest(), 16)
    return keys[h % len(keys)]


def pilih_latar_tema(judul, req="auto"):
    if req and req != "auto" and req in LATAR:
        return req
    tema = ["berita", "studio", "ekonomi", "internasional", "hukum", "viral", "abu_gelap"]
    h = int(hashlib.sha256((judul or "berita").encode("utf-8")).hexdigest(), 16)
    return tema[h % len(tema)]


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
    def __init__(self, img, k, ow=5):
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


# ================================================================ PRESENTER WANITA BERHIJAB PROPORSIONAL
CW, CH, CX = 760, 760, 380

EKSPRESI = {
    "serius": ("buka", "normal", ("senyum_tipis", 0)),
    "tegas":  ("buka", "tegas",  ("datar", 0)),
    "senang": ("buka", "normal", ("buka", 2)),
    "senyum": ("buka", "normal", ("senyum", 0)),
    "kaget":  ("besar", "naik",  ("o", 0)),
    "mikir":  ("buka", "miring", ("datar", 0)),
    "sedih":  ("buka", "sedih",  ("cemberut", 0)),
}
POSE = ["siaran", "tunjuk_samping", "tunjuk_atas", "mikir", "lambai", "diam"]


def _face(p, ey, ex, eyes, brows, mouth, blink):
    C = CX
    p.soft(C - ex - 32, ey + 22, C - ex + 8, ey + 44, BLUSH, 105)
    p.soft(C + ex - 8, ey + 22, C + ex + 32, ey + 44, BLUSH, 105)
    for s in (-1, 1):
        x = C + s * ex
        if blink:
            p.arc(x - 16, ey - 10, x + 16, ey + 10, 20, 160, 5)
        else:
            r = 1.14 if eyes == "besar" else 1.0
            p.ell(x - 16 * r, ey - 22 * r, x + 16 * r, ey + 22 * r, EYE, ow=0)
            p.ell(x - 2, ey - 17 * r, x + 10, ey - 5 * r, WHITE, ow=0)
            p.ell(x - 9, ey + 7, x - 3, ey + 13, WHITE, ow=0)
    by = ey - 38
    for s in (-1, 1):
        x = C + s * ex
        if brows == "tegas":
            p.stroke([(x - s * 18, by + 2), (x + s * 15, by + 8)], 5)
        elif brows == "sedih":
            p.stroke([(x - s * 16, by + 10), (x + s * 14, by + 2)], 5)
        elif brows == "naik":
            p.arc(x - 17, by - 12, x + 17, by + 8, 200, 340, 5)
        elif brows == "miring" and s == 1:
            p.arc(x - 17, by - 14, x + 17, by + 6, 200, 340, 5)
        else:
            p.arc(x - 17, by - 6, x + 17, by + 14, 205, 335, 5)
    p.arc(C - 7, ey + 22, C + 7, ey + 34, 20, 160, 3.5, SKIN_LINE)
    my = ey + 54
    kind, lv = mouth
    if kind == "buka":
        o = {1: 0.35, 2: 0.7, 3: 1.0}.get(lv, 0.7)
        w = 19 + 9 * o
        h = 10 + 21 * o
        lay = Image.new("RGBA", p.img.size, (0, 0, 0, 0))
        q = Pen(lay, p.k)
        q.chord(C - w, my - h, C + w, my + h, 0, 180, MOUTH, ow=0)
        q.ell(C - w * 0.6, my + h * 0.3, C + w * 0.6, my + h * 1.25, TONGUE, ow=0)
        m = Image.new("L", p.img.size, 0)
        ImageDraw.Draw(m).chord(p.B(C - w, my - h, C + w, my + h), 0, 180, fill=255)
        lay.putalpha(ImageChops.multiply(lay.getchannel("A"), m))
        p.img.alpha_composite(lay)
        p.d.chord(p.B(C - w, my - h, C + w, my + h), 0, 180, outline=OUT, width=p.W(4.5))
    elif kind == "senyum":
        p.arc(C - 22, my - 18, C + 22, my + 10, 25, 155, 5)
    elif kind == "senyum_tipis":
        p.arc(C - 16, my - 10, C + 16, my + 8, 25, 155, 4.5)
    elif kind == "o":
        p.ell(C - 11, my - 5, C + 11, my + 21, MOUTH, ow=4.5)
    elif kind == "datar":
        p.stroke([(C - 14, my + 5), (C + 14, my + 4)], 5)
    elif kind == "cemberut":
        p.arc(C - 17, my + 2, C + 17, my + 26, 205, 335, 5)


def _hand_open(p, x, y, up=False, s=0.92):
    base = -90 if up else -28
    fingers = []
    for a, l in zip((base - 30, base - 10, base + 10, base + 30), (30, 36, 35, 28)):
        r = math.radians(a)
        fingers.append([(x + math.cos(r) * 14 * s, y + math.sin(r) * 14 * s),
                        (x + math.cos(r) * (14 + l) * s, y + math.sin(r) * (14 + l) * s)])
    r = math.radians(base - 90 if up else base - 82)
    fingers.append([(x + math.cos(r) * 9 * s, y + math.sin(r) * 9 * s),
                    (x + math.cos(r) * 34 * s, y + math.sin(r) * 34 * s)])
    fw = 13 * s
    for f in fingers:
        p.stroke(f, fw + 9, OUT)
    p.ell(x - 24 * s, y - 22 * s, x + 24 * s, y + 22 * s, SKIN, ow=5)
    for f in fingers:
        p.stroke(f, fw, SKIN)
    p.ell(x - 18 * s, y - 16 * s, x + 18 * s, y + 16 * s, SKIN, ow=0)


def _fist(p, x, y, s=0.92):
    p.ell(x - 24 * s, y - 22 * s, x + 24 * s, y + 22 * s, SKIN, ow=5)
    p.stroke([(x - 10 * s, y - 4 * s), (x + 12 * s, y - 4 * s)], 2.5, SKIN_LINE)


def _arm_anchor(p, pose, blz):
    C = CX
    sh = (C + 172, 442)
    if pose == "siaran":
        p.line([(C - 172, 442), (C - 196, 565), (C - 32, 608)], 48, blz)
        p.line([sh, (C + 196, 565), (C + 32, 608)], 48, blz)
        p.ell(C - 42, 588, C + 4, 628, SKIN, ow=5)
        p.ell(C - 4, 588, C + 42, 628, SKIN, ow=5)
    elif pose == "tunjuk_samping":
        p.line([(C - 172, 442), (C - 194, 565), (C - 68, 610)], 48, blz)
        _fist(p, C - 60, 610, s=0.88)
        el, wr = (C + 238, 540), (C + 290, 446)
        p.line([sh, el, wr], 48, blz)
        _hand_open(p, wr[0] + 8, wr[1] - 16, up=False, s=0.92)
    elif pose == "tunjuk_atas":
        p.line([(C - 172, 442), (C - 194, 565), (C - 68, 610)], 48, blz)
        _fist(p, C - 60, 610, s=0.88)
        el, wr = (C + 238, 520), (C + 276, 392)
        p.line([sh, el, wr], 48, blz)
        _hand_open(p, wr[0] + 4, wr[1] - 18, up=True, s=0.9)
    elif pose == "lambai":
        p.line([(C - 172, 442), (C - 194, 565), (C - 68, 610)], 48, blz)
        _fist(p, C - 60, 610, s=0.88)
        el, wr = (C + 246, 488), (C + 272, 355)
        p.line([sh, el, wr], 48, blz)
        _hand_open(p, wr[0], wr[1] - 20, up=True, s=0.92)
    elif pose == "mikir":
        p.line([(C - 172, 442), (C - 194, 565), (C - 68, 610)], 48, blz)
        _fist(p, C - 60, 610, s=0.88)
        el, wr = (C + 178, 560), (C + 44, 382)
        p.line([sh, el, wr], 46, blz)
        _fist(p, C + 36, 350, s=0.88)


def _draw_desk(p):
    C = CX
    p.rr(C - 340, 628, C + 340, 775, 22, (20, 32, 66), ow=5)
    p.rr(C - 340, 628, C + 340, 650, 12, (46, 70, 130), ow=4)
    p.rr(C - 260, 662, C + 260, 672, 5, (220, 34, 42), ow=0)


def _anchor_girl(p, expr, mouth, blink, pose, pal_name, desk=True):
    C = CX
    hij, hij_sh, hij_hi, blz, blz_sh, blz_hi = HIJAB_PALET.get(pal_name, HIJAB_PALET["hijau_emerald"])
    eyes, brows, _ = EKSPRESI.get(expr, EKSPRESI["serius"])

    p.rr(C - 220, 392, C + 220, 775, 108, blz)
    p.poly([(C - 74, 392), (C + 74, 392), (C + 26, 560), (C - 26, 560)], INNER_SHIRT, ow=4.5)
    p.poly([(C - 102, 394), (C - 50, 400), (C - 24, 560), (C - 92, 515)], blz_hi, ow=4.5)
    p.poly([(C + 102, 394), (C + 50, 400), (C + 24, 560), (C + 92, 515)], blz_hi, ow=4.5)
    p.stroke([(C - 156, 470), (C - 166, 610)], 4, blz_sh)
    p.stroke([(C + 156, 470), (C + 166, 610)], 4, blz_sh)
    p.rr(C + 44, 488, C + 58, 514, 4, (28, 32, 42), ow=2.5)
    p.ell(C + 46, 484, C + 56, 494, RED, ow=1.5)

    if pose not in ("diam", "mikir", "siaran"):
        _arm_anchor(p, pose, blz)

    drape = (
        bez((C - 94, 240), (C - 118, 340), (C - 106, 420), (C, 466), 16)
        + bez((C, 466), (C + 106, 420), (C + 118, 340), (C + 94, 240), 16)
    )
    p.poly(drape, hij)
    p.arc(C - 84, 320, C + 84, 428, 28, 152, 4.5, hij_sh)

    p.ell(C - 114, 78, C + 114, 342, hij)
    p.arc(C - 92, 94, C + 92, 220, 200, 320, 6, hij_hi)
    p.arc(C - 96, 278, C + 96, 366, 24, 156, 5, hij_sh)

    p.ell(C - 90, 120, C + 90, 324, SKIN, ow=5)
    _face(p, 218, 38, eyes, brows, mouth, blink)

    if pose in ("mikir", "siaran"):
        _arm_anchor(p, pose, blz)
    if desk:
        _draw_desk(p)


@functools.lru_cache(maxsize=64)
def karakter(kind, h, expr="serius", mouth=None, blink=False, pose="siaran", flip=False, palette="hijau_emerald", desk=True):
    if mouth is None:
        mouth = EKSPRESI.get(expr, EKSPRESI["serius"])[2]
    if expr == "mikir" and pose in ("diam", "siaran"):
        pose = "mikir"
    k = h / CH * SS
    img = Image.new("RGBA", (int(CW * k), int(CH * k)), (0, 0, 0, 0))
    _anchor_girl(Pen(img, k, ow=5), expr, mouth, blink, pose, palette, desk=desk)
    out = _finish(img, CW * h / CH, h)
    return out.transpose(Image.FLIP_LEFT_RIGHT) if flip else out


# ================================================================ IKON (46 IKON BERITA & UMUM)
def _arrow(p, x0, y0, x1, y1, w, col):
    ang = math.atan2(y1 - y0, x1 - x0)
    hx, hy = math.cos(ang), math.sin(ang)
    nx, ny = -hy, hx
    hl, hw = w * 1.6, w * 1.25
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


# ---- 10 IKON TAMBAHAN BERITA/HUKUM/TEKNOLOGI ----
def ic_dokumen(p):
    p.rr(36, 20, 164, 180, 12, WHITE)
    p.rr(56, 46, 112, 62, 4, RED, ow=0)
    for y in (84, 108, 132, 156):
        p.stroke([(56, y), (144, y)], 8, (110, 124, 156))


def ic_timbangan(p):
    p.stroke([(100, 34), (100, 170)], 10, GOLD)
    p.rr(58, 164, 142, 182, 6, GOLD_SH)
    p.stroke([(36, 58), (164, 58)], 9, GOLD)
    p.arc(20, 86, 68, 132, 0, 180, 7, GOLD_SH)
    p.arc(132, 86, 180, 132, 0, 180, 7, GOLD_SH)
    p.stroke([(44, 58), (24, 108)], 4, OUT)
    p.stroke([(44, 58), (64, 108)], 4, OUT)
    p.stroke([(156, 58), (136, 108)], 4, OUT)
    p.stroke([(156, 58), (176, 108)], 4, OUT)


def ic_polisi(p):
    p.poly([(100, 20), (168, 46), (156, 132), (100, 182), (44, 132), (32, 46)], (34, 62, 134))
    p.poly([(100, 44), (142, 62), (134, 120), (100, 152), (66, 120), (58, 62)], GOLD, ow=4)
    p.ell(84, 80, 116, 112, RED, ow=3)


def ic_komputer(p):
    p.rr(20, 28, 180, 140, 14, (44, 54, 78))
    p.rr(34, 42, 166, 122, 6, (130, 194, 248), ow=0)
    p.rr(86, 140, 114, 166, 4, (80, 92, 116))
    p.rr(56, 164, 144, 180, 6, (60, 70, 92))


def ic_mobil(p):
    p.poly([(46, 94), (66, 52), (136, 52), (156, 94)], (80, 150, 236))
    p.rr(20, 92, 180, 148, 18, (54, 118, 214))
    p.ell(40, 132, 74, 166, OUT)
    p.ell(126, 132, 160, 166, OUT)
    p.ell(50, 142, 64, 156, WHITE, ow=0)
    p.ell(136, 142, 150, 156, WHITE, ow=0)


def ic_pesawat(p):
    p.poly([(22, 112), (176, 56), (144, 108), (178, 148), (112, 134), (72, 174), (76, 130)], (110, 180, 248))


def ic_api(p):
    p.poly(bez((100, 180), (26, 168), (28, 90), (86, 36), 14)
           + bez((86, 36), (92, 74), (112, 68), (124, 26), 10)
           + bez((124, 26), (176, 86), (174, 168), (100, 180), 14), ORANGE)
    p.poly(bez((100, 176), (64, 166), (64, 116), (100, 82), 10)
           + bez((100, 82), (136, 116), (136, 166), (100, 176), 10), YELLOW, ow=0)


def ic_uang_kertas(p):
    p.rr(20, 56, 180, 144, 14, (78, 174, 106))
    p.rr(34, 70, 166, 130, 8, (130, 212, 150), ow=3)
    p.ell(76, 78, 124, 122, (78, 174, 106), ow=3)


def ic_dpr(p):
    p.arc(46, 34, 154, 130, 180, 360, 14, GREEN_L)
    p.rr(24, 96, 176, 174, 10, (226, 232, 244))
    for x in (48, 82, 118, 152):
        p.rr(x - 6, 108, x + 6, 162, 2, (130, 148, 182), ow=0)


def ic_sinyal(p):
    p.ell(84, 136, 116, 168, RED)
    p.arc(54, 94, 146, 186, 215, 325, 10, YELLOW)
    p.arc(30, 62, 170, 202, 215, 325, 10, WHITE)
    p.arc(10, 30, 190, 210, 215, 325, 10, (110, 184, 248))


IKON = {
    "koin": ic_koin, "celengan": ic_celengan, "tanaman": ic_tanaman, "troli": ic_troli,
    "kardus_turun": ic_kardus_turun, "uang_naik": ic_uang_naik, "roti": ic_roti, "bbm": ic_bbm,
    "susu": ic_susu, "grafik": ic_grafik, "centang": ic_centang, "dompet": ic_dompet, "rumah": ic_rumah,
    "lampu": ic_lampu, "jam": ic_jam, "buku": ic_buku, "tameng": ic_tameng, "bintang": ic_bintang,
    "hp": ic_hp, "keranjang": ic_keranjang, "seru": ic_seru, "tanya": ic_tanya, "silang": ic_silang,
    "orang": ic_orang, "hati": ic_hati, "kalender": ic_kalender, "toko": ic_toko, "target": ic_target,
    "mikrofon": ic_mikrofon, "koran": ic_koran, "dunia": ic_dunia, "gedung": ic_gedung,
    "palu_hukum": ic_palu_hukum, "lokasi": ic_lokasi, "kamera": ic_kamera, "megafon": ic_megafon,
    "dokumen": ic_dokumen, "timbangan": ic_timbangan, "polisi": ic_polisi, "komputer": ic_komputer,
    "mobil": ic_mobil, "pesawat": ic_pesawat, "api": ic_api, "uang_kertas": ic_uang_kertas,
    "dpr": ic_dpr, "sinyal": ic_sinyal,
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


def ikon_atau_file(name, size, projdir=""):
    if name and (name.lower().endswith(".png") or name.lower().endswith(".jpg") or "/" in name):
        p = name if os.path.isabs(name) else os.path.join(projdir, name)
        if os.path.exists(p):
            im = ImageOps.exif_transpose(Image.open(p)).convert("RGBA")
            im.thumbnail((size, size), Image.LANCZOS)
            out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
            return out
    return ikon(name, size)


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
    pad_y = int(size * 0.26)
    dot_space = int(size * 0.9) if dot else 0
    w = t.width + pad_x * 2 + dot_space
    h = t.height + pad_y * 2 - int(size * 0.12)
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=8 * k, fill=fill + (245,))
    if dot:
        cx, cy, rr = int((pad_x + size * 0.26) * k), h * k // 2, int(size * 0.22 * k)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=WHITE + (255,))
    img = img.resize((w, h), Image.LANCZOS)
    img.alpha_composite(t, (pad_x + dot_space, pad_y - int(size * 0.06)))
    return bayangan(img, blur=6, off=(0, 3), alpha=70)


@functools.lru_cache(maxsize=32)
def logo_channel(text, size, shimmer_step=-1):
    custom = os.path.join(HERE, "..", "assets", "logo.png")
    if os.path.exists(custom):
        base = Image.open(custom).convert("RGBA")
        h = max(24, int(size * 1.45))
        w = max(24, int(base.width * h / max(1, base.height)))
        base = base.resize((w, h), Image.LANCZOS)
    else:
        base = teks(text.upper(), int(size * 1.05), 1400, color=(248, 250, 255), accent=NEWS_RED,
                    weight="black", stroke=max(2, int(size * 0.07)), stroke_col=(0, 0, 0))
    if shimmer_step >= 0:
        phase = shimmer_step / 14.0
        w, h = base.size
        sw = max(14, int(w * 0.26))
        cx = -sw + (w + sw * 2) * phase
        tilt = int(h * 0.45)
        shine = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(shine).polygon([
            (cx - sw / 2, h),
            (cx + sw / 2, h),
            (cx + sw / 2 + tilt, 0),
            (cx - sw / 2 + tilt, 0),
        ], fill=(255, 255, 255, 195))
        shine = shine.filter(ImageFilter.GaussianBlur(max(2, int(size * 0.16))))
        shine.putalpha(ImageChops.multiply(shine.getchannel("A"), base.getchannel("A")))
        out = base.copy()
        out.alpha_composite(shine)
    else:
        out = base
    return bayangan(out, blur=6, off=(0, 3), alpha=125)


def lower_third(headline, sub=None, W=1920, u=1.0, dark_scrim=True):
    max_tw = int(W * 0.88)
    fs = int((56 if len(headline) < 58 else 46) * u)
    ht = teks(headline.upper(), fs, max_tw, color=NEWS_YELLOW, accent=WHITE, weight="black",
              align="left", spacing=1.08, stroke=max(2, int(4 * u)), stroke_col=(0, 0, 0))
    bdg = badge_berita(sub, int(23 * u), fill=NEWS_RED, dot=True) if sub else None
    bar_h = ht.height + (bdg.height + int(6 * u) if bdg else 0) + int(36 * u)
    img = Image.new("RGBA", (W, bar_h), (0, 0, 0, 0))
    if dark_scrim:
        g = Image.new("RGBA", (1, 128), (0, 0, 0, 0))
        for i in range(128):
            a = int(234 * (i / 127) ** 0.72)
            g.putpixel((0, i), (8, 12, 24, a))
        img.alpha_composite(g.resize((W, bar_h), Image.BILINEAR), (0, 0))
    x0 = int(W * 0.045)
    d = ImageDraw.Draw(img)
    y_top = int(14 * u)
    d.rectangle([x0 - int(18 * u), y_top, x0 - int(7 * u), bar_h - int(14 * u)], fill=NEWS_RED + (255,))
    if bdg:
        img.alpha_composite(bdg, (x0 - int(10 * u), y_top - int(10 * u)))
        y_top += bdg.height - int(4 * u)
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
def pip_bg(w, h, r=18):
    k = 2
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=r * k,
                                          fill=(16, 28, 62, 242), outline=(220, 34, 42, 255), width=5 * k)
    return img.resize((w, h), Image.LANCZOS)


def pip_compose(spr, w, h, r=18):
    box = pip_bg(w, h, r).copy()
    inner = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    inner.alpha_composite(spr, ((w - spr.width) // 2, max(6, int(h * 0.06))))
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
        cw, ch = sh * target_ar, float(sh)
    else:
        cw, ch = float(sw), sw / target_ar
    cw /= max(1.0, zoom)
    ch /= max(1.0, zoom)
    cx = sw * clamp(0.5 + pan[0] * 0.25, 0.2, 0.8)
    cy = sh * clamp(0.5 + pan[1] * 0.25, 0.2, 0.8)
    x0 = clamp(cx - cw / 2, 0.0, max(0.0, sw - cw))
    y0 = clamp(cy - ch / 2, 0.0, max(0.0, sh - ch))
    return im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def buat_blur_bg(im, W, H, u=1.0):
    bg = foto_crop_zoom(im, W, H, zoom=1.12).filter(ImageFilter.GaussianBlur(max(12, int(22 * u))))
    return Image.blend(bg, Image.new("RGB", (W, H), (8, 12, 24)), 0.50)


def foto_bingkai(im, W, H, bg_blur=None, safe_y=(60, 620), zoom=1.0, u=1.0, sorot=None, prog=0.0, utuh=False):
    bg = (bg_blur if bg_blur is not None else buat_blur_bg(im, W, H, u)).copy().convert("RGBA")
    y0, y1 = safe_y
    avail_h = max(120, int((y1 - y0) * 0.94))
    max_fw = int(W * (0.78 if utuh else 0.72))
    sw, sh = im.size
    sc = min(max_fw / max(1, sw), avail_h / max(1, sh))
    fw, fh = max(40, int(sw * sc)), max(40, int(sh * sc))

    if utuh:
        fg = im.resize((fw, fh), Image.LANCZOS).convert("RGBA")
    else:
        fg = im.resize((fw, fh), Image.BILINEAR, box=(
            sw * (1 - 1 / zoom) / 2,
            sh * (1 - 1 / zoom) / 2,
            sw * (1 + 1 / zoom) / 2,
            sh * (1 + 1 / zoom) / 2,
        )).convert("RGBA")

    if isinstance(sorot, dict) and prog >= 0.15:
        sx = int(sorot.get("x", 0.5) * fw)
        sy = int(sorot.get("y", 0.5) * fh)
        sr = int(sorot.get("r", 0.18) * min(fw, fh))
        gambar_sorot(fg, sx, sy, sr, u)

    pad = max(3, int(4 * u))
    frame = Image.new("RGBA", (fw + pad * 2, fh + pad * 2), (244, 247, 255, 255))
    frame.alpha_composite(fg, (pad, pad))
    sh_frame = bayangan(frame, blur=14, off=(0, 6), alpha=125)
    cy = (y0 + y1) / 2
    bg.alpha_composite(sh_frame, ((W - sh_frame.width) // 2, int(cy - sh_frame.height / 2)))
    return bg.convert("RGB")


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
    if name != "abu":
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        glow_col = (210, 32, 42, 40) if name not in ("ekonomi", "internasional") else (38, 170, 130, 38)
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