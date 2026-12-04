# -*- coding: utf-8 -*-
"""
scenes.py - template adegan Full Gaya Berita TV + Presenter Wanita Berhijab (BLACKER JEMBER).
"""
import math, os, re, subprocess
from PIL import Image
import rid2d as R

TR = 0.28


class El:
    def __init__(self, img, cx, cy, t0=0.0, anim="pop", dur=0.4, loop=None, sfx="pop", z=0):
        self.img, self.cx, self.cy, self.t0, self.anim, self.dur, self.loop, self.sfx, self.z = (
            img, cx, cy, t0, anim, dur, loop, sfx, z
        )


class Anchor:
    def __init__(self, h, cx, bottom, expr="serius", pose="siaran", flip=False, t0=0.0, pip=False):
        self.h, self.cx, self.bottom = int(h), cx, bottom
        self.expr, self.pose, self.flip, self.t0, self.pip = expr, pose, flip, t0, pip


class VideoReader:
    def __init__(self, path, W, H, fps):
        self.path, self.W, self.H, self.fps = path, int(W), int(H), int(fps)
        self.proc = None
        self.next_idx = 0
        self.frame_bytes = self.W * self.H * 3

    def _start(self, start_frame=0):
        self.close()
        ss = max(0.0, start_frame / self.fps)
        cmd = [
            "ffmpeg", "-v", "error", "-stream_loop", "-1",
            "-ss", f"{ss:.3f}", "-i", self.path,
            "-vf", f"scale={self.W}:{self.H}:force_original_aspect_ratio=increase,crop={self.W}:{self.H},setsar=1",
            "-r", str(self.fps), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=self.frame_bytes * 2)
        self.next_idx = start_frame

    def get(self, idx):
        idx = max(0, int(idx))
        if self.proc is None or idx < self.next_idx or idx - self.next_idx > 15:
            self._start(idx)
        while self.next_idx <= idx:
            raw = self.proc.stdout.read(self.frame_bytes)
            if len(raw) < self.frame_bytes:
                self._start(idx)
                raw = self.proc.stdout.read(self.frame_bytes)
                if len(raw) < self.frame_bytes:
                    return Image.new("RGB", (self.W, self.H), (12, 20, 44))
            self.next_idx += 1
        return Image.frombytes("RGB", (self.W, self.H), raw)

    def single(self, t):
        cmd = [
            "ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", self.path,
            "-frames:v", "1",
            "-vf", f"scale={self.W}:{self.H}:force_original_aspect_ratio=increase,crop={self.W}:{self.H},setsar=1",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
        ]
        raw = subprocess.run(cmd, capture_output=True).stdout
        if len(raw) < self.frame_bytes:
            return Image.new("RGB", (self.W, self.H), (12, 20, 44))
        return Image.frombytes("RGB", (self.W, self.H), raw[:self.frame_bytes])

    def close(self):
        if self.proc is not None:
            try:
                self.proc.kill()
                self.proc.wait()
            except Exception:
                pass
            self.proc = None

    def __del__(self):
        self.close()


def _paste(base, img, x, y, alpha=1.0):
    if alpha <= 0.003:
        return
    if alpha < 0.999:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    base.paste(img, (int(round(x)), int(round(y))), img)


class Scene:
    def __init__(self, spec, W, H, start, end, fps, projdir="", global_cfg=None,
                 still_mode=False, levels=None, sim_talk=False):
        self.s, self.W, self.H, self.start, self.end, self.fps = spec, W, H, start, end, fps
        self.dur = max(0.2, end - start)
        self.projdir = projdir
        self.g = global_cfg or {}
        self.still_mode = still_mode
        self.levels = levels
        self.sim_talk = sim_talk
        self.land = W >= H
        self.u = (H / 1080) if self.land else (W / 1080)
        self.els = []
        self.anchor = None
        self.bg = None
        self.photo = None
        self.video = None
        self._last_cue = 0.0

        # Inisialisasi HUD & ticker_h LEBIH DULU sebelum builder adegan memanggil safe_box()
        self.ticker_txt = spec.get("ticker", self.g.get("ticker"))
        self.channel_txt = spec.get("channel", self.g.get("channel", "BLACKER JEMBER"))
        self.badge_txt = spec.get("badge", self.g.get("badge", "TERKINI"))
        self.sumber_txt = spec.get("sumber", self.g.get("sumber"))
        self.headline_txt = spec.get("headline")
        self.headline_sub = spec.get("sub_headline")

        self._ticker_h = int(52 * self.u) if self.ticker_txt else 0
        self._ticker_strip = R.ticker_strip(self.ticker_txt, self._ticker_h, int(27 * self.u)) if self.ticker_txt else None
        self._hud_badge = R.badge_berita(self.badge_txt, int(28 * self.u)) if self.badge_txt else None
        self._hud_chan = R.watermark_channel(self.channel_txt, int(28 * self.u)) if self.channel_txt else None
        self._hud_src = (
            R.teks(f"SUMBER: {self.sumber_txt}".upper(), int(22 * self.u), int(self.W * 0.45),
                   color=R.WHITE, weight="bold", stroke=2, stroke_col=(0, 0, 0))
            if self.sumber_txt else None
        )

        self._prep_media()

        tipe = spec.get("tipe", "berita").replace("-", "_")
        alias = {"dialog": "berita", "tanya": "headline", "definisi": "berita", "contoh": "daftar",
                 "checklist": "daftar", "sorak": "headline", "judul": "headline"}
        tipe = alias.get(tipe, tipe)
        getattr(self, "b_" + tipe, self.b_berita)()
        self.els.sort(key=lambda e: e.z)

        self._hud_hl = (
            R.lower_third(self.headline_txt, self.headline_sub, self.W, self.u)
            if self.headline_txt else None
        )

    def _resolve(self, p):
        if not p:
            return None
        return p if os.path.isabs(p) else os.path.join(self.projdir, p)

    def _prep_media(self):
        vp = self._resolve(self.s.get("video"))
        if vp and os.path.exists(vp):
            self.video = VideoReader(vp, self.W, self.H, self.fps)
        fp = self._resolve(self.s.get("foto"))
        if fp and os.path.exists(fp):
            self.photo = R.muat_foto(fp)

    def _bg(self, default="berita"):
        self.bg = R.latar(self.s.get("latar", default), self.W, self.H)

    def safe_box(self, with_anchor=False, side="kiri"):
        u = self.u
        y0 = 105 * u
        y1 = self.H - self._ticker_h
        if self.headline_txt:
            y1 -= 170 * u
        else:
            y1 -= 24 * u
        if with_anchor:
            if self.land:
                if side == "kanan":
                    return (self.W * 0.04, y0, self.W * 0.64, max(y0 + 180 * u, y1))
                return (self.W * 0.36, y0, self.W * 0.96, max(y0 + 180 * u, y1))
            return (self.W * 0.05, y0, self.W * 0.95, max(y0 + 180 * u, y1 * 0.62))
        return (self.W * 0.05, y0, self.W * 0.95, max(y0 + 180 * u, y1))

    def _pasang_anchor(self, default_on=True, default_expr="serius", default_pose="tunjuk_samping", pip=False):
        if not self.s.get("anchor", default_on):
            return False, "kiri"
        side = self.s.get("posisi", "kiri")
        kanan = (side == "kanan")
        expr = self.s.get("ekspresi", default_expr)
        pose = self.s.get("pose", default_pose)
        if pip:
            h = int(310 * self.u)
            self.anchor = Anchor(h, 0, 0, expr=expr, pose="siaran", flip=kanan, pip=True)
            return True, side
        if self.land:
            h = int(self.H * 0.78)
            cx = self.W * (0.82 if kanan else 0.18)
        else:
            h = int(self.H * 0.38)
            cx = self.W * (0.76 if kanan else 0.24)
        bottom = self.H - self._ticker_h - (110 * self.u if self.headline_txt else 0) + h * 0.06
        self.anchor = Anchor(h, cx, bottom, expr=expr, pose=pose, flip=kanan, pip=False)
        return True, side

    def cue(self, i, n, key=None, lo=0.35, hi=0.72):
        nar = re.sub(r"\*\*", "", (self.s.get("narasi") or "")).lower()
        span = max(0.6, self.dur - 0.35)
        t0 = None
        if key and nar:
            words = [w.strip("*.,!?:;\"'") for w in key.lower().replace("\n", " ").split() if len(w.strip("*.,!?:;")) > 2][:2]
            for w in words:
                m = re.search(r"\b" + re.escape(w) + r"\b", nar)
                if m:
                    t0 = m.start() / max(1, len(nar)) * span - 0.12
                    break
        if t0 is None:
            t0 = lo + (span * hi - lo) * (i / max(1, n - 1) if n > 1 else 0)
        t0 = max(lo if i == 0 else self._last_cue + 0.18, min(t0, self.dur - 0.45))
        self._last_cue = t0
        return t0

    # ------------------------------------------------------------ tipe adegan berita
    def b_headline(self):
        self._bg("berita")
        u = self.u
        if self.photo or self.video:
            if not self.headline_txt and (self.s.get("judul") or self.s.get("teks")):
                self.headline_txt = self.s.get("judul") or self.s.get("teks")
            self._pasang_anchor(default_on=True, default_expr="serius", pip=True)
            return

        has_a, side = self._pasang_anchor(default_on=True, default_expr="serius", default_pose="siaran")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ic = R.ikon(self.s.get("ikon", "dunia"), int((210 if self.land else 170) * u))
        if self.land:
            self.els.append(El(ic, x1 - ic.width * 0.55, cy, 0.25, "pop", 0.45, loop="goyang", z=1))
            tx_w = int((x1 - x0) * 0.72)
            tx_cx = x0 + tx_w / 2
        else:
            self.els.append(El(ic, cx, y0 + ic.height * 0.5, 0.25, "pop", 0.45, loop="goyang", z=1))
            tx_w = int(x1 - x0)
            tx_cx = cx

        if self.s.get("kategori"):
            pil = R.pil_judul(self.s["kategori"].upper(), int(32 * u), fill=R.NEWS_RED)
            self.els.append(El(pil, tx_cx if not self.land else x0 + pil.width / 2,
                               (cy - 165 * u) if self.land else (y0 + ic.height + 40 * u), 0.15, "kiri", 0.35, z=2))
        judul = self.s.get("judul") or self.s.get("teks") or self.s.get("headline") or "BERITA TERKINI"
        jt = R.teks(judul.upper(), int((64 if self.land else 52) * u), tx_w,
                    color=R.WHITE, accent=R.NEWS_YELLOW, align="left" if self.land else "center")
        self.els.append(El(jt, tx_cx if not self.land else x0 + jt.width / 2,
                           (cy + 10 * u) if self.land else (y0 + ic.height + 125 * u + jt.height / 2), 0.28, "naik", 0.45, z=2))
        if self.s.get("subjudul"):
            st = R.teks(self.s["subjudul"], int(34 * u), tx_w, color=R.NEWS_MUTED,
                        weight="semi", align="left" if self.land else "center")
            self.els.append(El(st, tx_cx if not self.land else x0 + st.width / 2,
                               (cy + 150 * u) if self.land else (y0 + ic.height + 215 * u + jt.height), 0.45, "fade", 0.4, sfx=None, z=2))

    def b_berita(self):
        self._bg("berita")
        if self.photo or self.video:
            if not self.headline_txt and (self.s.get("teks") or self.s.get("judul")):
                self.headline_txt = self.s.get("teks") or self.s.get("judul")
            self._pasang_anchor(default_on=True, default_expr="serius", pip=True)
            return

        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="serius", default_pose="tunjuk_samping")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cw, ch = int(x1 - x0), int(min((y1 - y0), 600 * u))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        card = R.kartu(cw, ch, r=int(24 * u), fill=R.NEWS_CARD, border=(68, 98, 168), alpha=238)
        self.els.append(El(card, cx, cy, 0.08, "pop", 0.4, sfx="whoosh", z=1))

        judul = self.s.get("judul")
        if judul:
            pil = R.pil_judul(judul.upper(), int(36 * u), fill=R.NEWS_RED, max_w=int(cw * 0.85))
            self.els.append(El(pil, x0 + pil.width / 2 + 24 * u, cy - ch / 2, 0.18, "kiri", 0.35, z=3))

        ic_name = self.s.get("ikon", "koran")
        ic_sz = int((190 if self.land else 160) * u)
        ic = R.lingkaran_ikon(ic_name, ic_sz, bg=(255, 214, 38))
        txt = self.s.get("teks") or self.s.get("narasi") or ""
        if self.land:
            ix = x0 + ic_sz * 0.62 + 34 * u
            self.els.append(El(ic, ix, cy + 12 * u, 0.25, "pop", 0.4, loop="goyang", z=2))
            tw = int(cw - ic_sz - 125 * u)
            fs = int((42 if len(txt) < 110 else 36) * u)
            t = R.teks(txt, fs, tw, color=R.WHITE, accent=R.NEWS_YELLOW, weight="bold", spacing=1.18)
            self.els.append(El(t, x0 + ic_sz + 85 * u + t.width / 2, cy + 12 * u, 0.35, "naik", 0.4, sfx=None, z=2))
        else:
            self.els.append(El(ic, cx, cy - ch * 0.22, 0.25, "pop", 0.4, loop="goyang", z=2))
            t = R.teks(txt, int(36 * u), int(cw - 70 * u), color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold")
            self.els.append(El(t, cx, cy + ch * 0.18, 0.35, "naik", 0.4, sfx=None, z=2))

    def b_angka(self):
        self._bg("merah")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="kaget", default_pose="tunjuk_samping")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cw, ch = int((x1 - x0) * 0.96), int((y1 - y0) * 0.86)
        card = R.kartu(cw, ch, r=int(28 * u), fill=(26, 16, 26), border=(180, 44, 52), alpha=240)
        self.els.append(El(card, cx, cy, 0.05, "pop", 0.38, z=1))

        if self.s.get("judul"):
            pil = R.pil_judul(self.s["judul"].upper(), int(36 * u), fill=R.NEWS_RED)
            self.els.append(El(pil, cx, cy - ch / 2, 0.15, "pop", 0.35, z=3))

        big = R.teks(str(self.s.get("angka", "0")), int((165 if self.land else 135) * u), int(cw - 70 * u),
                     color=R.NEWS_YELLOW, align="center", weight="black")
        self.els.append(El(big, cx, cy - 32 * u, 0.28, "pop", 0.45, sfx="naik", z=2))
        lab = R.teks(self.s.get("label", ""), int(42 * u), int(cw - 100 * u),
                     color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold")
        self.els.append(El(lab, cx, cy + big.height / 2 + 12 * u, 0.55, "naik", 0.35, sfx=None, z=2))
        if self.s.get("ikon"):
            ic = R.ikon(self.s["ikon"], int(125 * u))
            self.els.append(El(ic, cx + cw / 2 - 80 * u, cy - ch / 2 + 80 * u, 0.65, "pop", 0.38, loop="goyang", z=3))

    def b_daftar(self):
        self._bg("berita")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="serius", default_pose="tunjuk_atas")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2
        items = self.s.get("item", [])[:4] or ["Poin berita"]
        n = len(items)
        pil = R.pil_judul((self.s.get("judul") or "POIN PENTING").upper(), int(42 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(pil, x0 + pil.width / 2, y0 + 26 * u, 0.12, "kiri", 0.35, z=3))

        top = y0 + 80 * u
        rh = min(172 * u, (y1 - top) / max(1, n))
        rw = int(x1 - x0)
        for i, it in enumerate(items):
            if isinstance(it, str):
                ic_name, txt = "centang", it
            else:
                ic_name, txt = it.get("ikon", "koran"), it.get("teks", "")
            ry = top + rh * (i + 0.5)
            t0 = self.cue(i, n, txt, lo=0.45)
            row_h = int(rh - 16 * u)
            row = R.kartu(rw, row_h, r=int(20 * u), fill=R.NEWS_CARD, border=(56, 84, 148), shadow=False, alpha=238)
            ic_sz = int(min(row_h * 0.75, 100 * u))
            ic = R.ikon(ic_name, ic_sz)
            row.alpha_composite(ic, (int(24 * u), (row.height - ic.height) // 2))
            fs = int(min(40 * u, max(24 * u, row_h * 0.34)))
            t = R.teks(txt, fs, int(rw - ic.width - 84 * u), color=R.WHITE, accent=R.NEWS_YELLOW, weight="bold", spacing=1.1)
            if t.height > row.height - int(12 * u):
                t = R.teks(txt, int(fs * 0.78), int(rw - ic.width - 84 * u), color=R.WHITE, accent=R.NEWS_YELLOW, weight="bold", spacing=1.08)
            row.alpha_composite(t, (int(48 * u + ic.width), max(4, (row.height - t.height) // 2)))
            self.els.append(El(R.bayangan(row, blur=8, off=(0, 4), alpha=60), cx, ry, t0, "kanan", 0.38, z=2))

    def b_kutipan(self):
        self._bg("studio")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="tegas", default_pose="siaran")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cw, ch = int(x1 - x0), int(min(y1 - y0, 560 * u))
        card = R.kartu(cw, ch, r=int(24 * u), fill=R.NEWS_CARD_ALT, border=(72, 108, 180), alpha=240)
        self.els.append(El(card, cx, cy, 0.08, "pop", 0.38, z=1))

        qmark = R.teks("“", int(130 * u), 200, color=R.NEWS_YELLOW, weight="black")
        self.els.append(El(qmark, x0 + 55 * u, cy - ch / 2 + 52 * u, 0.16, "pop", 0.3, sfx=None, z=3))

        txt = self.s.get("teks") or self.s.get("kutipan") or self.s.get("narasi") or ""
        t = R.teks(txt, int((42 if len(txt) < 120 else 35) * u), int(cw - 140 * u),
                   color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold", spacing=1.18)
        self.els.append(El(t, cx, cy - 18 * u, 0.25, "naik", 0.4, sfx=None, z=2))

        if self.s.get("tokoh") or self.s.get("narasumber"):
            nm = self.s.get("narasumber") or self.s.get("tokoh")
            pil = R.pil_judul(f"— {nm}".upper(), int(32 * u), fill=R.NEWS_RED, max_w=int(cw * 0.85))
            self.els.append(El(pil, cx, cy + ch / 2 - 10 * u, 0.5, "pop", 0.35, z=3))

    def b_ikon_grid(self):
        self._bg("berita")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=False, default_expr="serius", default_pose="tunjuk_samping")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2
        items = self.s.get("item", [])[:4] or [{"ikon": "koran", "label": "Fakta"}]
        n = len(items)
        cols = n if (self.land or n <= 2) else 2
        rows = math.ceil(n / cols)
        cw = (x1 - x0 - 60 * u) / cols
        d = int(min(cw * 0.65, 240 * u, (y1 - y0 - 150 * u - rows * 130 * u) / rows))
        ch = d + 135 * u
        card_h = int(110 * u + rows * ch + 25 * u)
        ytop = (y0 + y1) / 2 - card_h / 2 + 15 * u
        card = R.kartu(int(x1 - x0), card_h, r=int(26 * u), fill=R.NEWS_CARD, border=(68, 98, 168), alpha=238)
        self.els.append(El(card, cx, ytop + card_h / 2, 0.06, "pop", 0.4, z=1))

        pil = R.pil_judul((self.s.get("judul") or "RANGKUMAN").upper(), int(44 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(pil, cx, ytop, 0.16, "pop", 0.35, z=3))

        for i, it in enumerate(items):
            r_, c_ = divmod(i, cols)
            in_row = min(cols, n - r_ * cols)
            ix = x0 + 30 * u + cw * (c_ + 0.5) + (cols - in_row) * cw / 2
            iy = ytop + 105 * u + ch * r_ + d / 2
            t0 = self.cue(i, n, it.get("label"), lo=0.45)
            self.els.append(El(R.lingkaran_ikon(it.get("ikon", "bintang"), d, bg=R.NEWS_YELLOW), ix, iy, t0, "pop", 0.4, loop="goyang", z=2))
            t = R.teks(it.get("label", ""), int(38 * u), int(cw - 24 * u), color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold", spacing=1.1)
            self.els.append(El(t, ix, iy + d / 2 + 18 * u + t.height / 2, t0 + 0.12, "naik", 0.32, sfx=None, z=2))

    def b_banding(self):
        self._bg("berita")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=False, default_expr="mikir", default_pose="diam")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2
        pil = R.pil_judul((self.s.get("judul") or "PERBANDINGAN").upper(), int(46 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(pil, cx, y0 + 28 * u, 0.12, "pop", 0.35, z=3))

        sides = [self.s.get("kiri", {}), self.s.get("kanan", {})]
        vertical = not self.land
        for i, sd in enumerate(sides):
            if vertical:
                bx0, by0, bx1, by1 = x0, y0 + 95 * u + i * (y1 - y0 - 95 * u) / 2, x1, y0 + 95 * u + (i + 1) * (y1 - y0 - 95 * u) / 2 - 16 * u
            else:
                bx0, by0, bx1, by1 = x0 + i * (x1 - x0) / 2 + 12 * u, y0 + 95 * u, x0 + (i + 1) * (x1 - x0) / 2 - 12 * u, y1
            fill = [(58, 20, 30), (18, 46, 56)][i]
            border = [(210, 56, 64), (56, 168, 128)][i]
            t0 = 0.32 if i == 0 else self.cue(1, 2, sd.get("judul"), lo=0.8)
            bw = bx1 - bx0
            jt = R.teks(sd.get("judul", "").upper(), int(46 * u), int(bw - 40 * u),
                        color=[R.NEWS_YELLOW, (120, 236, 170)][i], align="center")
            isz = int(min((by1 - by0) * 0.32, 195 * u))
            tt = R.teks(sd.get("teks", ""), int(38 * u), int(bw - 60 * u), color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold")
            ch = min(by1 - by0, 36 * u + jt.height + 18 * u + isz + 20 * u + tt.height + 36 * u)
            by0 = (by0 + by1) / 2 - ch / 2
            bxc = (bx0 + bx1) / 2
            card = R.kartu(int(bw), int(ch), r=int(24 * u), fill=fill, border=border, alpha=238)
            self.els.append(El(card, bxc, by0 + ch / 2, t0, "pop", 0.38, z=1))
            y = by0 + 36 * u
            self.els.append(El(jt, bxc, y + jt.height / 2, t0 + 0.08, "naik", 0.28, sfx=None, z=2))
            y += jt.height + 18 * u
            self.els.append(El(R.ikon(sd.get("ikon", "bintang"), isz), bxc, y + isz / 2, t0 + 0.15, "pop", 0.35, sfx=None, z=2))
            y += isz + 20 * u
            self.els.append(El(tt, bxc, y + tt.height / 2, t0 + 0.22, "naik", 0.28, sfx=None, z=2))

    def b_penutup(self):
        self._bg("studio")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="senyum", default_pose="lambai")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ch_pil = R.pil_judul(self.channel_txt.upper(), int(58 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(ch_pil, cx, cy - 110 * u, 0.15, "pop", 0.45, z=3))
        txt = self.s.get("teks") or "Ikuti terus perkembangan berita terbaru.\nSubscribe dan nyalakan lonceng notifikasi!"
        t = R.teks(txt, int(42 * u), int((x1 - x0) * 0.88), color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold")
        self.els.append(El(t, cx, cy + 20 * u, 0.35, "naik", 0.4, sfx=None, z=2))
        ikons = self.s.get("ikon", ["megafon", "dunia", "koran"])
        n = len(ikons)
        for i, nm in enumerate(ikons):
            sz = int(125 * u)
            ix = cx + (i - (n - 1) / 2) * 180 * u
            self.els.append(El(R.ikon(nm, sz), ix, cy + 155 * u, 0.55 + i * 0.15, "pop", 0.35, loop="goyang", z=2))

    # ------------------------------------------------------------ render & lipsync
    def events(self):
        ev = [(self.start, "whoosh")]
        for e in self.els:
            if e.sfx and e.t0 < self.dur:
                ev.append((self.start + e.t0, e.sfx))
        return ev

    def _mouth(self, gf, t):
        lv = 0
        if self.levels is not None and len(self.levels) > 0:
            i = min(len(self.levels) - 1, max(0, (gf // 2) * 2))
            lv = int(self.levels[i])
        elif self.sim_talk and t < self.dur - 0.35:
            lv = [0, 2, 3, 1, 2, 0, 3, 1][(gf // 3) % 8]
        if lv == 0:
            return None
        return ("buka", lv)

    def frame(self, t, gf):
        u = self.u
        if self.video is not None:
            img = self.video.single(t) if self.still_mode else self.video.get(int(round(t * self.fps)))
        elif self.photo is not None:
            prog = R.clamp(t / max(0.1, self.dur))
            img = R.foto_crop_zoom(self.photo, self.W, self.H, zoom=1.0 + 0.08 * prog, pan=self.s.get("pan", (0.0, 0.0)))
            sorot = self.s.get("sorot")
            if isinstance(sorot, dict) and t >= 0.35:
                sx = int(sorot.get("x", 0.5) * self.W)
                sy = int(sorot.get("y", 0.5) * self.H)
                sr = int(sorot.get("r", 0.16) * min(self.W, self.H))
                k = R.ease_back(R.clamp((t - 0.35) / 0.45), 1.4)
                img = img.convert("RGBA")
                R.gambar_sorot(img, sx, sy, max(10, sr * k), u)
                img = img.convert("RGB")
        else:
            img = self.bg.copy()

        for e in self.els:
            if e.z <= 1:
                self._draw_el(img, e, t)

        if self.anchor is not None and not self.anchor.pip:
            c = self.anchor
            k = R.ease_back((t - c.t0) / 0.48, 1.2)
            dy = (1 - k) * c.h * 0.25
            bob = math.sin(t * 2.1) * 3.5 * u
            blink = ((t + 0.7) % 3.4) < 0.11
            spr = R.karakter("wanita", c.h, c.expr, self._mouth(gf, t), blink, c.pose, c.flip)
            _paste(img, spr, c.cx - spr.width / 2, c.bottom - spr.height + dy + bob, R.clamp((t - c.t0) / 0.18))

        for e in self.els:
            if e.z > 1:
                self._draw_el(img, e, t)

        if self._hud_badge is not None:
            _paste(img, self._hud_badge, 36 * u, 26 * u)
        if self._hud_chan is not None:
            _paste(img, self._hud_chan, self.W - self._hud_chan.width - 36 * u, 26 * u)
        if self._hud_src is not None:
            sy = (26 * u + self._hud_chan.height + 8 * u) if self._hud_chan else 28 * u
            _paste(img, self._hud_src, self.W - self._hud_src.width - 40 * u, sy)
        if self._hud_hl is not None:
            a = R.clamp((t - 0.12) / 0.25)
            _paste(img, self._hud_hl, 0, self.H - self._ticker_h - self._hud_hl.height, a)

        if self.anchor is not None and self.anchor.pip:
            c = self.anchor
            pw, ph = int(250 * u), int(230 * u)
            blink = ((t + 0.7) % 3.4) < 0.11
            spr = R.karakter("wanita", c.h, c.expr, self._mouth(gf, t), blink, c.pose, c.flip)
            pip = R.pip_compose(spr, pw, ph, r=int(18 * u))
            px = (self.W - pip.width - 28 * u) if c.flip else (28 * u)
            py = self.H - self._ticker_h - (self._hud_hl.height if self._hud_hl else 0) - pip.height + 16 * u
            _paste(img, pip, px, py, R.clamp(t / 0.25))

        if self._ticker_strip is not None:
            th = self._ticker_h
            ty = self.H - th
            bar = Image.new("RGBA", (self.W, th), (150, 18, 26, 245))
            sw = self._ticker_strip.width
            off = int((gf / self.fps) * 145 * u) % sw
            x = -off
            while x < self.W:
                bar.alpha_composite(self._ticker_strip, (x, 0))
                x += sw
            _paste(img, bar, 0, ty)
        return img

    def _draw_el(self, img, e, t):
        if t < e.t0:
            return
        u = self.u
        x = R.clamp((t - e.t0) / e.dur)
        im = e.img
        a = 1.0
        dx = dy = 0.0
        sc = 1.0
        if e.anim == "pop":
            sc = 0.6 + 0.4 * R.ease_back(x, 1.8)
            a = R.clamp(x * 3)
        elif e.anim == "naik":
            dy = (1 - R.ease_out(x)) * 50 * u
            a = R.clamp(x * 2.2)
        elif e.anim == "fade":
            a = R.ease_out(x)
        elif e.anim == "kiri":
            dx = -(1 - R.ease_out(x)) * 90 * u
            a = R.clamp(x * 2.2)
        elif e.anim == "kanan":
            dx = (1 - R.ease_out(x)) * 110 * u
            a = R.clamp(x * 2.2)
        if e.loop == "goyang" and x >= 1:
            dy += math.sin((t - e.t0) * 2.4 + e.cx * 0.01) * 5 * u
        if abs(sc - 1) > 0.004:
            im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        _paste(img, im, e.cx - im.width / 2 + dx, e.cy - im.height / 2 + dy, a)