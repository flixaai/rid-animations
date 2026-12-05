# -*- coding: utf-8 -*-
"""
scenes.py - adegan Berita TV BLACKER JEMBER:
- Logo BLACKER JEMBER transparan berkilau
- Animasi teks bertahap + equalizer suara aktif (anti bosan saat tanpa foto)
- Bebas bug "Poin berita" & bebas kotak kosong 4 detik
- Foto utuh / bingkai blur + klip video penuh tidak terpotong dengan jeda_vo
"""
import json, math, os, re, subprocess
from PIL import Image, ImageDraw
import rid2d as R

TR = 0.25


class El:
    def __init__(self, img, cx, cy, t0=0.0, anim="pop", dur=0.4, loop=None, sfx="pop", z=0):
        self.img, self.cx, self.cy, self.t0, self.anim, self.dur, self.loop, self.sfx, self.z = (
            img, cx, cy, t0, anim, dur, loop, sfx, z
        )


class Anchor:
    def __init__(self, h, cx, bottom, expr="serius", pose="siaran", flip=False, t0=0.0, pip=False):
        self.h, self.cx, self.bottom = int(h), cx, bottom
        self.expr, self.pose, self.flip, self.t0, self.pip = expr, pose, flip, t0, pip


def _probe_wh(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "json", path],
        capture_output=True, text=True
    ).stdout
    try:
        s = json.loads(r)["streams"][0]
        return int(s["width"]), int(s["height"])
    except Exception:
        return 1920, 1080


def _pecah_kalimat(txt, max_parts=3):
    """Pecah teks panjang menjadi 2-3 bagian bertahap agar layar dinamis mengikuti VO."""
    txt = txt.strip()
    if len(txt) < 55:
        return [txt]
    raw = [p.strip() for p in re.split(r"(?<=[,;:.!?])\s+", txt) if p.strip()]
    if len(raw) <= 1:
        words = txt.split()
        mid = len(words) // 2
        return [" ".join(words[:mid]), " ".join(words[mid:])]
    # Gabungkan bila terlalu banyak potongan pendek
    out = []
    for p in raw:
        if out and len(out[-1]) + len(p) < 62 and len(out) >= max_parts:
            out[-1] += " " + p
        elif out and len(out[-1]) < 28:
            out[-1] += " " + p
        else:
            out.append(p)
    while len(out) > max_parts:
        out[-2] += " " + out[-1]
        out.pop()
    return out


class VideoReader:
    def __init__(self, path, W, H, fps, gaya="auto", cy_ratio=0.44):
        self.path, self.W, self.H, self.fps = path, int(W), int(H), int(fps)
        self.proc = None
        self.next_idx = 0
        self.frame_bytes = self.W * self.H * 3
        vw, vh = _probe_wh(path)
        self.use_frame = (gaya == "bingkai") or (self.W > self.H and vw / max(1, vh) < 1.25)
        self.cy_ratio = cy_ratio

    def _vf(self):
        if self.use_frame:
            fh = int(self.H * 0.72)
            fw = int(self.W * 0.78)
            cy = int(self.H * self.cy_ratio)
            return (
                f"split[bg][fg];"
                f"[bg]scale={self.W}:{self.H}:force_original_aspect_ratio=increase,crop={self.W}:{self.H},"
                f"boxblur=18:2,eq=brightness=-0.22[b];"
                f"[fg]scale={fw}:{fh}:force_original_aspect_ratio=decrease[f];"
                f"[b][f]overlay=(W-w)/2:max(10\\,{cy}-h/2),setsar=1"
            )
        return f"scale={self.W}:{self.H}:force_original_aspect_ratio=increase,crop={self.W}:{self.H},setsar=1"

    def _start(self, start_frame=0):
        self.close()
        ss = max(0.0, start_frame / self.fps)
        cmd = [
            "ffmpeg", "-v", "error", "-stream_loop", "-1",
            "-ss", f"{ss:.3f}", "-i", self.path,
            "-vf", self._vf(),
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
            "-frames:v", "1", "-vf", self._vf(),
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
        self.photo_bg = None
        self.video = None
        self._last_cue = 0.0
        self._eq_box = None

        self.ticker_txt = spec.get("ticker", self.g.get("ticker"))
        self.channel_txt = spec.get("channel", self.g.get("channel", "BLACKER JEMBER"))
        self.badge_txt = spec.get("badge", self.g.get("badge", "TERKINI"))
        self.headline_txt = spec.get("headline")
        self.headline_sub = spec.get("sub_headline")
        self.pal_hijab = spec.get("hijab", self.g.get("hijab_resolved", "hijau_emerald"))
        self.default_latar = self.g.get("latar_resolved", "berita")

        self._ticker_h = int(52 * self.u) if self.ticker_txt else 0
        self._ticker_strip = R.ticker_strip(self.ticker_txt, self._ticker_h, int(27 * self.u)) if self.ticker_txt else None
        self._prep_media()

        tipe = spec.get("tipe", "berita").replace("-", "_")
        alias = {"dialog": "berita", "tanya": "headline", "definisi": "berita", "contoh": "daftar",
                 "checklist": "daftar", "sorak": "headline", "judul": "headline"}
        tipe = alias.get(tipe, tipe)
        if (self.photo or self.video) and not self.headline_txt and (spec.get("teks") or spec.get("judul")):
            self.headline_txt = spec.get("teks") or spec.get("judul")

        sub_hl = self.headline_sub if self.headline_sub is not None else self.badge_txt
        self._hud_hl = (
            R.lower_third(self.headline_txt, sub_hl, self.W, self.u)
            if self.headline_txt else None
        )

        if self.photo or self.video:
            self._build_media_scene()
        else:
            getattr(self, "b_" + tipe, self.b_berita)()
        self.els.sort(key=lambda e: e.z)

    def _resolve(self, p):
        if not p:
            return None
        return p if os.path.isabs(p) else os.path.join(self.projdir, p)

    def _prep_media(self):
        vp = self._resolve(self.s.get("video"))
        if vp and os.path.exists(vp):
            hl_est = 150 * self.u if (self.headline_txt or self.s.get("teks") or self.s.get("judul")) else 0
            cy_r = ((85 * self.u + (self.H - self._ticker_h - hl_est)) / 2) / self.H
            self.video = VideoReader(vp, self.W, self.H, self.fps, gaya=self.s.get("gaya_video", "auto"), cy_ratio=cy_r)
        fp = self._resolve(self.s.get("foto"))
        if fp and os.path.exists(fp):
            self.photo = R.muat_foto(fp)
            self.photo_bg = R.buat_blur_bg(self.photo, self.W, self.H, self.u)

    def _bg(self, default=None):
        self.bg = R.latar(self.s.get("latar", default or self.default_latar), self.W, self.H)

    def safe_box(self, with_anchor=False, side="kiri"):
        u = self.u
        y0 = 100 * u
        y1 = self.H - self._ticker_h - (self._hud_hl.height + 16 * u if self._hud_hl else 22 * u)
        if with_anchor:
            if self.land:
                if side == "kanan":
                    return (self.W * 0.04, y0, self.W * 0.65, max(y0 + 180 * u, y1))
                return (self.W * 0.35, y0, self.W * 0.96, max(y0 + 180 * u, y1))
            return (self.W * 0.05, y0, self.W * 0.95, max(y0 + 180 * u, y1 * 0.60))
        return (self.W * 0.05, y0, self.W * 0.95, max(y0 + 180 * u, y1))

    def _pasang_anchor(self, default_on=True, default_expr="serius", default_pose="tunjuk_samping", pip=False):
        if not self.s.get("anchor", default_on):
            return False, "kiri"
        side = self.s.get("posisi", "kiri")
        kanan = (side == "kanan")
        expr = self.s.get("ekspresi", default_expr)
        pose = self.s.get("pose", default_pose)
        if pip:
            h = int(285 * self.u)
            self.anchor = Anchor(h, 0, 0, expr=expr, pose="siaran", flip=kanan, pip=True)
            return True, side
        if self.land:
            h = int(self.H * 0.72)
            cx = self.W * (0.83 if kanan else 0.17)
        else:
            h = int(self.H * 0.36)
            cx = self.W * (0.76 if kanan else 0.24)
        hl_h = (self._hud_hl.height - 16 * self.u) if self._hud_hl else 0
        bottom = self.H - self._ticker_h - hl_h + 6 * self.u
        self.anchor = Anchor(h, cx, bottom, expr=expr, pose=pose, flip=kanan, pip=False)
        return True, side

    def _build_media_scene(self):
        default_pip = not bool(self.s.get("jeda_vo"))
        self._pasang_anchor(default_on=default_pip, default_expr="serius", pip=True)

    def cue(self, i, n, key=None, lo=0.28, hi=0.72):
        nar = re.sub(r"\*\*", "", (self.s.get("narasi") or "")).lower()
        span = max(0.6, self.dur - 0.35)
        t0 = None
        if key and nar:
            words = [w.strip("*.,!?:;\"'") for w in key.lower().replace("\n", " ").split() if len(w.strip("*.,!?:;")) > 2][:2]
            for w in words:
                m = re.search(r"\b" + re.escape(w) + r"\b", nar)
                if m:
                    t0 = m.start() / max(1, len(nar)) * span - 0.10
                    break
        if t0 is None:
            t0 = lo + (span * hi - lo) * (i / max(1, n - 1) if n > 1 else 0)
        if i == 0:
            t0 = min(t0, 0.48)
        t0 = max(lo if i == 0 else self._last_cue + 0.18, min(t0, self.dur - 0.45))
        self._last_cue = t0
        return t0

    def b_headline(self):
        self._bg()
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="serius", default_pose="siaran")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ic = R.ikon_atau_file(self.s.get("ikon", "dunia"), int((200 if self.land else 160) * u), self.projdir)
        tx_w = int((x1 - x0) * (0.72 if self.land else 1.0))

        pil = R.pil_judul(self.s["kategori"].upper(), int(30 * u), fill=R.NEWS_RED) if self.s.get("kategori") else None
        judul = self.s.get("judul") or self.s.get("teks") or self.s.get("headline") or "BERITA TERKINI"
        jt = R.teks(judul.upper(), int((60 if self.land else 48) * u), tx_w,
                    color=R.WHITE, accent=R.NEWS_YELLOW, align="left" if self.land else "center")
        st = (R.teks(self.s["subjudul"], int(32 * u), tx_w, color=R.NEWS_MUTED,
                     weight="semi", align="left" if self.land else "center")
              if self.s.get("subjudul") else None)

        if self.land:
            self.els.append(El(ic, x1 - ic.width * 0.52, cy, 0.22, "pop", 0.45, loop="goyang", z=1))
            tot_h = (pil.height + 16 * u if pil else 0) + jt.height + (16 * u + st.height if st else 0)
            y = cy - tot_h / 2
            if pil:
                self.els.append(El(pil, x0 + pil.width / 2, y + pil.height / 2, 0.12, "kiri", 0.35, z=2))
                y += pil.height + 16 * u
            self.els.append(El(jt, x0 + jt.width / 2, y + jt.height / 2, 0.25, "naik", 0.45, z=2))
            if st:
                y += jt.height + 16 * u
                self.els.append(El(st, x0 + st.width / 2, y + st.height / 2, 0.42, "fade", 0.4, sfx=None, z=2))
        else:
            tot_h = ic.height + 16 * u + (pil.height + 12 * u if pil else 0) + jt.height + (12 * u + st.height if st else 0)
            y = max(y0, cy - tot_h / 2)
            self.els.append(El(ic, cx, y + ic.height / 2, 0.22, "pop", 0.45, loop="goyang", z=1))
            y += ic.height + 16 * u
            if pil:
                self.els.append(El(pil, cx, y + pil.height / 2, 0.12, "kiri", 0.35, z=2))
                y += pil.height + 12 * u
            self.els.append(El(jt, cx, y + jt.height / 2, 0.25, "naik", 0.45, z=2))
            if st:
                y += jt.height + 12 * u
                self.els.append(El(st, cx, y + st.height / 2, 0.42, "fade", 0.4, sfx=None, z=2))

    def b_berita(self):
        self._bg()
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="serius", default_pose="tunjuk_samping")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cw = int(x1 - x0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

        ic_name = self.s.get("ikon", "koran")
        ic_sz = int((185 if self.land else 145) * u)
        if ic_name.lower().endswith((".png", ".jpg")) or "/" in ic_name:
            ic = R.ikon_atau_file(ic_name, ic_sz, self.projdir)
        else:
            ic = R.lingkaran_ikon(ic_name, ic_sz, bg=(255, 214, 38))

        txt = self.s.get("teks") or self.s.get("narasi") or ""
        parts = _pecah_kalimat(txt, max_parts=3) if self.dur >= 3.2 else [txt]
        tw = int(cw - ic_sz - 120 * u) if self.land else int(cw - 70 * u)
        fs = int((38 if len(txt) < 115 else 33) * u)
        t_imgs = [
            R.teks(p, fs, tw, color=R.WHITE, accent=R.NEWS_YELLOW,
                   align="left" if self.land else "center", weight="bold", spacing=1.16)
            for p in parts
        ]
        gap = int(12 * u)
        tot_th = sum(ti.height for ti in t_imgs) + gap * max(0, len(t_imgs) - 1)
        need_h = (max(ic.height, tot_th) + 100 * u) if self.land else (ic.height + tot_th + 110 * u)
        ch = int(min(y1 - y0, max(need_h, 300 * u)))

        card = R.kartu(cw, ch, r=int(24 * u), fill=R.NEWS_CARD, border=(68, 98, 168), alpha=238)
        self.els.append(El(card, cx, cy, 0.06, "pop", 0.38, sfx="whoosh", z=1))
        self._eq_box = (x0 + 34 * u, cy + ch / 2 - 36 * u)

        judul = self.s.get("judul")
        if judul:
            pil = R.pil_judul(judul.upper(), int(34 * u), fill=R.NEWS_RED, max_w=int(cw * 0.85))
            self.els.append(El(pil, x0 + pil.width / 2 + 24 * u, cy - ch / 2, 0.16, "kiri", 0.35, z=3))

        step = max(0.7, (self.dur - 1.0) / max(1, len(t_imgs)))
        if self.land:
            ix = x0 + ic_sz * 0.56 + 32 * u
            self.els.append(El(ic, ix, cy + 6 * u, 0.22, "pop", 0.38, loop="goyang", z=2))
            yy = cy + 6 * u - tot_th / 2
            tx_x = x0 + ic_sz + 78 * u
            for idx, ti in enumerate(t_imgs):
                t0 = 0.28 + idx * step
                self.els.append(El(ti, tx_x + ti.width / 2, yy + ti.height / 2, t0, "naik", 0.36,
                                   sfx="ding" if idx > 0 else None, z=2))
                yy += ti.height + gap
        else:
            self.els.append(El(ic, cx, cy - ch * 0.24, 0.22, "pop", 0.38, loop="goyang", z=2))
            yy = cy + 10 * u
            for idx, ti in enumerate(t_imgs):
                t0 = 0.28 + idx * step
                self.els.append(El(ti, cx, yy + ti.height / 2, t0, "naik", 0.36,
                                   sfx="ding" if idx > 0 else None, z=2))
                yy += ti.height + gap

    def b_angka(self):
        self._bg("hukum")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="kaget", default_pose="tunjuk_samping")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cw, ch = int((x1 - x0) * 0.96), int((y1 - y0) * 0.88)
        card = R.kartu(cw, ch, r=int(28 * u), fill=(26, 16, 26), border=(180, 44, 52), alpha=240)
        self.els.append(El(card, cx, cy, 0.05, "pop", 0.38, z=1))
        self._eq_box = (cx - cw / 2 + 34 * u, cy + ch / 2 - 36 * u)

        if self.s.get("judul"):
            pil = R.pil_judul(self.s["judul"].upper(), int(36 * u), fill=R.NEWS_RED)
            self.els.append(El(pil, cx, cy - ch / 2, 0.14, "pop", 0.35, z=3))

        big = R.teks(str(self.s.get("angka", "0")), int((155 if self.land else 125) * u), int(cw - 70 * u),
                     color=R.NEWS_YELLOW, align="center", weight="black")
        lab = R.teks(self.s.get("label", ""), int(40 * u), int(cw - 100 * u),
                     color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold")
        tot_h = big.height + 10 * u + lab.height
        by = cy - tot_h / 2 + 10 * u
        self.els.append(El(big, cx, by + big.height / 2, 0.25, "pop", 0.45, sfx="naik", z=2))
        self.els.append(El(lab, cx, by + big.height + 10 * u + lab.height / 2, 0.50, "naik", 0.35, sfx=None, z=2))
        if self.s.get("ikon"):
            ic = R.ikon_atau_file(self.s["ikon"], int(115 * u), self.projdir)
            self.els.append(El(ic, cx + cw / 2 - 75 * u, cy - ch / 2 + 75 * u, 0.58, "pop", 0.38, loop="goyang", z=3))

    def b_daftar(self):
        self._bg()
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="serius", default_pose="tunjuk_atas")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2

        items = self.s.get("item") or self.s.get("items") or []
        if not items:
            # Anti placeholder "Poin berita" — otomatis pecah teks narasi bila item kosong
            nar = (self.s.get("teks") or self.s.get("narasi") or "").strip()
            parts = [p.strip(" ,.") for p in re.split(r"[.;,]|\bdan\b|\bserta\b", nar) if len(p.strip()) > 8]
            items = [{"ikon": self.s.get("ikon", "koran"), "teks": p[:72]} for p in parts[:3]]
            if not items:
                items = [{"ikon": self.s.get("ikon", "koran"), "teks": self.s.get("judul") or "Fakta Berita"}]
        items = items[:4]
        n = len(items)

        pil = R.pil_judul((self.s.get("judul") or "POIN PENTING").upper(), int(40 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(pil, x0 + pil.width / 2, y0 + pil.height / 2, 0.10, "kiri", 0.32, z=3))

        top = y0 + pil.height + 14 * u
        rh = min(172 * u, (y1 - top) / max(1, n))
        rw = int(x1 - x0)
        for i, it in enumerate(items):
            if isinstance(it, str):
                ic_name, txt = self.s.get("ikon", "centang"), it
            else:
                ic_name, txt = it.get("ikon", "koran"), it.get("teks", "")
            ry = top + rh * (i + 0.5)
            t0 = self.cue(i, n, txt, lo=0.25)
            row_h = max(60, int(rh - 14 * u))
            row = R.kartu(rw, row_h, r=int(20 * u), fill=R.NEWS_CARD, border=(56, 84, 148), shadow=False, alpha=238)
            ic_sz = int(min(row_h * 0.72, 96 * u))
            ic = R.ikon_atau_file(ic_name, ic_sz, self.projdir)
            row.alpha_composite(ic, (int(24 * u), (row.height - ic.height) // 2))
            fs = int(min(38 * u, max(22 * u, row_h * 0.32)))
            t = R.teks(txt, fs, int(rw - ic.width - 84 * u), color=R.WHITE, accent=R.NEWS_YELLOW, weight="bold", spacing=1.1)
            if t.height > row.height - int(12 * u):
                t = R.teks(txt, int(fs * 0.76), int(rw - ic.width - 84 * u), color=R.WHITE, accent=R.NEWS_YELLOW, weight="bold", spacing=1.06)
            row.alpha_composite(t, (int(48 * u + ic.width), max(4, (row.height - t.height) // 2)))
            self.els.append(El(R.bayangan(row, blur=8, off=(0, 4), alpha=60), cx, ry, t0, "kanan", 0.36, sfx="ding", z=2))

    def b_kutipan(self):
        self._bg("studio")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="tegas", default_pose="siaran")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cw = int(x1 - x0)

        txt = self.s.get("teks") or self.s.get("kutipan") or self.s.get("narasi") or ""
        parts = _pecah_kalimat(txt, max_parts=3) if self.dur >= 3.2 else [txt]
        fs = int((39 if len(txt) < 120 else 32) * u)
        t_imgs = [
            R.teks(p, fs, int(cw - 130 * u), color=R.WHITE, accent=R.NEWS_YELLOW,
                   align="center", weight="bold", spacing=1.16)
            for p in parts
        ]
        gap = int(12 * u)
        tot_th = sum(ti.height for ti in t_imgs) + gap * max(0, len(t_imgs) - 1)
        ch = int(min(y1 - y0, max(320 * u, tot_th + 165 * u)))

        card = R.kartu(cw, ch, r=int(24 * u), fill=R.NEWS_CARD_ALT, border=(72, 108, 180), alpha=240)
        self.els.append(El(card, cx, cy, 0.06, "pop", 0.36, z=1))
        self._eq_box = (x0 + 34 * u, cy + ch / 2 - 36 * u)

        qmark = R.teks("“", int(120 * u), 200, color=R.NEWS_YELLOW, weight="black")
        self.els.append(El(qmark, x0 + 52 * u, cy - ch / 2 + 48 * u, 0.14, "pop", 0.3, sfx=None, z=3))

        step = max(0.7, (self.dur - 1.0) / max(1, len(t_imgs)))
        yy = cy - 10 * u - tot_th / 2
        for idx, ti in enumerate(t_imgs):
            t0 = 0.24 + idx * step
            self.els.append(El(ti, cx, yy + ti.height / 2, t0, "naik", 0.36,
                               sfx="ding" if idx > 0 else None, z=2))
            yy += ti.height + gap

        if self.s.get("tokoh") or self.s.get("narasumber"):
            nm = self.s.get("narasumber") or self.s.get("tokoh")
            pil = R.pil_judul(f"— {nm}".upper(), int(30 * u), fill=R.NEWS_RED, max_w=int(cw * 0.85))
            self.els.append(El(pil, cx, cy + ch / 2 - 8 * u, 0.45, "pop", 0.35, z=3))

    def b_ikon_grid(self):
        self._bg()
        u = self.u
        has_a, side = self._pasang_anchor(default_on=False, default_expr="serius", default_pose="tunjuk_samping")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2
        items = self.s.get("item") or self.s.get("items") or [{"ikon": "koran", "label": self.s.get("judul") or "Sorotan"}]
        items = items[:4]
        n = len(items)
        cols = n if (self.land or n <= 2) else 2
        rows = math.ceil(n / cols)
        cw = (x1 - x0 - 60 * u) / cols
        d = int(min(cw * 0.62, 225 * u, (y1 - y0 - 150 * u - rows * 130 * u) / rows))
        ch = d + 130 * u
        card_h = int(min(y1 - y0, 105 * u + rows * ch + 25 * u))
        ytop = (y0 + y1) / 2 - card_h / 2 + 12 * u
        card = R.kartu(int(x1 - x0), card_h, r=int(26 * u), fill=R.NEWS_CARD, border=(68, 98, 168), alpha=238)
        self.els.append(El(card, cx, ytop + card_h / 2, 0.05, "pop", 0.36, z=1))

        pil = R.pil_judul((self.s.get("judul") or "RANGKUMAN").upper(), int(42 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(pil, cx, ytop, 0.14, "pop", 0.34, z=3))

        for i, it in enumerate(items):
            r_, c_ = divmod(i, cols)
            in_row = min(cols, n - r_ * cols)
            ix = x0 + 30 * u + cw * (c_ + 0.5) + (cols - in_row) * cw / 2
            iy = ytop + 100 * u + ch * r_ + d / 2
            t0 = self.cue(i, n, it.get("label"), lo=0.25)
            ic_nm = it.get("ikon", "bintang")
            if ic_nm.lower().endswith((".png", ".jpg")) or "/" in ic_nm:
                ic_img = R.ikon_atau_file(ic_nm, d, self.projdir)
            else:
                ic_img = R.lingkaran_ikon(ic_nm, d, bg=R.NEWS_YELLOW)
            self.els.append(El(ic_img, ix, iy, t0, "pop", 0.36, loop="goyang", sfx="ding", z=2))
            t = R.teks(it.get("label", ""), int(36 * u), int(cw - 24 * u), color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold", spacing=1.1)
            self.els.append(El(t, ix, iy + d / 2 + 16 * u + t.height / 2, t0 + 0.10, "naik", 0.30, sfx=None, z=2))

    def b_banding(self):
        self._bg()
        u = self.u
        has_a, side = self._pasang_anchor(default_on=False, default_expr="mikir", default_pose="diam")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2
        pil = R.pil_judul((self.s.get("judul") or "PERBANDINGAN").upper(), int(44 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        self.els.append(El(pil, cx, y0 + pil.height / 2, 0.10, "pop", 0.34, z=3))

        top = y0 + pil.height + 16 * u
        sides = [self.s.get("kiri", {}), self.s.get("kanan", {})]
        vertical = not self.land
        for i, sd in enumerate(sides):
            if vertical:
                bx0, by0, bx1, by1 = x0, top + i * (y1 - top) / 2, x1, top + (i + 1) * (y1 - top) / 2 - 14 * u
            else:
                bx0, by0, bx1, by1 = x0 + i * (x1 - x0) / 2 + 12 * u, top, x0 + (i + 1) * (x1 - x0) / 2 - 12 * u, y1
            fill = [(58, 20, 30), (18, 46, 56)][i]
            border = [(210, 56, 64), (56, 168, 128)][i]
            t0 = 0.25 if i == 0 else self.cue(1, 2, sd.get("judul"), lo=0.75)
            bw = bx1 - bx0
            jt = R.teks(sd.get("judul", "").upper(), int(44 * u), int(bw - 40 * u),
                        color=[R.NEWS_YELLOW, (120, 236, 170)][i], align="center")
            isz = int(min((by1 - by0) * 0.32, 185 * u))
            tt = R.teks(sd.get("teks", ""), int(36 * u), int(bw - 60 * u), color=R.WHITE, accent=R.NEWS_YELLOW, align="center", weight="bold")
            ch = min(by1 - by0, 34 * u + jt.height + 16 * u + isz + 18 * u + tt.height + 34 * u)
            by0 = (by0 + by1) / 2 - ch / 2
            bxc = (bx0 + bx1) / 2
            card = R.kartu(int(bw), int(ch), r=int(24 * u), fill=fill, border=border, alpha=238)
            self.els.append(El(card, bxc, by0 + ch / 2, t0, "pop", 0.36, sfx="ding", z=1))
            y = by0 + 34 * u
            self.els.append(El(jt, bxc, y + jt.height / 2, t0 + 0.08, "naik", 0.28, sfx=None, z=2))
            y += jt.height + 16 * u
            self.els.append(El(R.ikon_atau_file(sd.get("ikon", "bintang"), isz, self.projdir), bxc, y + isz / 2, t0 + 0.14, "pop", 0.34, sfx=None, z=2))
            y += isz + 18 * u
            self.els.append(El(tt, bxc, y + tt.height / 2, t0 + 0.20, "naik", 0.28, sfx=None, z=2))

    def b_penutup(self):
        self._bg("studio")
        u = self.u
        has_a, side = self._pasang_anchor(default_on=True, default_expr="senyum", default_pose="lambai")
        x0, y0, x1, y1 = self.safe_box(has_a, side)
        cx = (x0 + x1) / 2

        ch_pil = R.pil_judul(self.channel_txt.upper(), int(52 * u), fill=R.NEWS_RED, max_w=int(x1 - x0))
        txt = self.s.get("teks") or "Ikuti terus perkembangan berita terbaru.\nSubscribe dan nyalakan lonceng notifikasi!"
        t = R.teks(txt, int(38 * u), int((x1 - x0) * 0.90), color=R.WHITE, accent=R.NEWS_YELLOW,
                   align="center", weight="bold", spacing=1.18)
        ikons = self.s.get("ikon", ["megafon", "dunia", "koran"])
        ic_sz = int(112 * u)
        gap1, gap2 = int(26 * u), int(28 * u)
        tot_h = ch_pil.height + gap1 + t.height + gap2 + ic_sz
        if tot_h > (y1 - y0):
            ic_sz = int(86 * u)
            gap1, gap2 = int(14 * u), int(16 * u)
            t = R.teks(txt, int(31 * u), int((x1 - x0) * 0.90), color=R.WHITE, accent=R.NEWS_YELLOW,
                       align="center", weight="bold", spacing=1.12)
            tot_h = ch_pil.height + gap1 + t.height + gap2 + ic_sz

        y = max(y0, (y0 + y1 - tot_h) / 2)
        self.els.append(El(ch_pil, cx, y + ch_pil.height / 2, 0.12, "pop", 0.42, z=3))
        y += ch_pil.height + gap1
        self.els.append(El(t, cx, y + t.height / 2, 0.28, "naik", 0.38, sfx=None, z=2))
        y += t.height + gap2
        n = len(ikons)
        for i, nm in enumerate(ikons):
            ix = cx + (i - (n - 1) / 2) * 165 * u
            self.els.append(El(R.ikon_atau_file(nm, ic_sz, self.projdir), ix, y + ic_sz / 2,
                               0.45 + i * 0.14, "pop", 0.34, loop="goyang", sfx="ding", z=2))

    def events(self):
        ev = [(self.start, "whoosh")]
        for e in self.els:
            if e.sfx and e.t0 < self.dur:
                ev.append((self.start + e.t0, e.sfx))
        return ev

    def _mouth_lv(self, gf, t):
        if self.s.get("jeda_vo"):
            return 0
        if self.levels is not None and len(self.levels) > 0:
            i = min(len(self.levels) - 1, max(0, (gf // 2) * 2))
            return int(self.levels[i])
        if self.sim_talk and t < self.dur - 0.35:
            return [0, 2, 3, 1, 2, 0, 3, 1][(gf // 3) % 8]
        return 0

    def _mouth(self, gf, t):
        lv = self._mouth_lv(gf, t)
        return ("buka", lv) if lv > 0 else None

    def frame(self, t, gf):
        u = self.u
        if self.video is not None:
            img = self.video.single(t) if self.still_mode else self.video.get(int(round(t * self.fps)))
        elif self.photo is not None:
            prog = R.clamp(t / max(0.1, self.dur))
            gaya = self.s.get("gaya_foto", "auto")
            sw, sh = self.photo.size
            utuh = (gaya == "utuh")
            zoom = 1.0 if utuh else (1.0 + 0.06 * prog)
            use_frame = utuh or (gaya == "bingkai") or (self.land and sw / max(1, sh) < 1.32)
            if use_frame:
                y0_s = 76 * u
                y1_s = self.H - self._ticker_h - (self._hud_hl.height + 12 * u if self._hud_hl else 18 * u)
                img = R.foto_bingkai(
                    self.photo, self.W, self.H, bg_blur=self.photo_bg,
                    safe_y=(y0_s, max(y0_s + 140, y1_s)),
                    zoom=zoom, u=u, sorot=self.s.get("sorot"), prog=prog, utuh=utuh
                )
            else:
                img = R.foto_crop_zoom(self.photo, self.W, self.H, zoom=zoom, pan=self.s.get("pan", (0.0, 0.0)))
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
            glow = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
            gx = int((0.15 + 0.7 * (0.5 + 0.5 * math.sin(gf / self.fps * 0.45))) * self.W)
            gy = int(0.15 * self.H)
            ImageDraw.Draw(glow).ellipse([gx - 260 * u, gy - 180 * u, gx + 260 * u, gy + 180 * u], fill=(255, 255, 255, 14))
            img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

        for e in self.els:
            if e.z <= 1:
                self._draw_el(img, e, t)

        # Equalizer suara berita aktif di sudut kartu (bikin layar tetap hidup mengikuti VO)
        if self._eq_box is not None and not self.photo and not self.video and t >= 0.3:
            ex, ey = self._eq_box
            lv = self._mouth_lv(gf, t)
            d = ImageDraw.Draw(img)
            for b in range(10):
                amp = (0.25 + 0.75 * abs(math.sin(gf * 0.35 + b * 0.8))) * (0.35 + 0.22 * lv)
                bh = max(4 * u, 22 * u * amp)
                bx = ex + b * 11 * u
                col = R.NEWS_YELLOW if b % 3 == 0 else R.NEWS_RED if b % 2 == 0 else (110, 180, 255)
                d.rounded_rectangle([bx, ey - bh, bx + 6 * u, ey], radius=max(1, int(2 * u)), fill=col)

        if self.anchor is not None and not self.anchor.pip:
            c = self.anchor
            k = R.ease_back((t - c.t0) / 0.48, 1.2)
            dy = (1 - k) * c.h * 0.22
            bob = math.sin(t * 2.1) * 3.0 * u
            blink = ((t + 0.7) % 3.4) < 0.11
            spr = R.karakter("wanita", c.h, c.expr, self._mouth(gf, t), blink, c.pose, c.flip,
                             palette=self.pal_hijab, desk=True)
            _paste(img, spr, c.cx - spr.width / 2, c.bottom - spr.height + dy + bob, R.clamp((t - c.t0) / 0.18))

        for e in self.els:
            if e.z > 1:
                self._draw_el(img, e, t)

        if self.channel_txt:
            cyc = (gf / self.fps) % 3.4
            step = min(14, int((cyc / 0.7) * 14)) if cyc < 0.7 else -1
            logo = R.logo_channel(self.channel_txt, int(34 * u), shimmer_step=step)
            _paste(img, logo, self.W - logo.width - 36 * u, 20 * u)

        if self._hud_hl is not None:
            a = R.clamp((t - 0.12) / 0.25)
            _paste(img, self._hud_hl, 0, self.H - self._ticker_h - self._hud_hl.height, a)

        if self.anchor is not None and self.anchor.pip:
            c = self.anchor
            pw, ph = int(235 * u), int(215 * u)
            blink = ((t + 0.7) % 3.4) < 0.11
            spr = R.karakter("wanita", c.h, c.expr, self._mouth(gf, t), blink, c.pose, c.flip,
                             palette=self.pal_hijab, desk=False)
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