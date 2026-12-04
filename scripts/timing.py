# -*- coding: utf-8 -*-
"""
timing.py - jadwal adegan + pemotongan VO otomatis saat memutar video klip ("jeda_vo": true).
"""
import json, os, re, subprocess
import numpy as np


def durasi(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True
    ).stdout.strip()
    return float(out)


def jeda(path, db=-34, min_d=0.18):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", f"silencedetect=noise={db}dB:d={min_d}", "-f", "null", "-"],
        capture_output=True, text=True
    ).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    D = durasi(path)
    return [(s, en[i] if i < len(en) else D) for i, s in enumerate(st)]


def _bobot(sc):
    t = re.sub(r"\[[^\]]*\]", "", sc.get("narasi") or "")
    return max(8, len(t.strip()))


def _resolve(p, projdir):
    if not p:
        return None
    return p if os.path.isabs(p) else os.path.join(projdir, p)


def _sub_jadwal(grp, v_start, v_end, mids, out_offset):
    """Bagi sub-segmen adegan narasi pada rentang waktu VO [v_start, v_end]."""
    m = len(grp)
    if m == 1:
        return [(out_offset, out_offset + (v_end - v_start))]
    span = max(0.5, v_end - v_start)
    min_step = min(1.0, max(0.35, span / max(1, m)))
    w = np.array([_bobot(sc) for sc in grp], float)
    cum = np.concatenate([[0], np.cumsum(w) / w.sum()])
    b = v_start + span * cum
    for i in range(1, m):
        max_allowed = v_end - (m - i) * min_step
        if "mulai" in grp[i]:
            b[i] = max(b[i - 1] + 0.35, min(float(grp[i]["mulai"]), max_allowed))
            continue
        cand = [x for x in mids if abs(x - b[i]) < 1.6 and x > b[i - 1] + min_step]
        if cand:
            b[i] = min(cand, key=lambda x: abs(x - b[i]))
        b[i] = max(b[i], b[i - 1] + min_step)
        b[i] = min(b[i], max_allowed)
    b[0] = v_start
    b[m] = v_end
    return [(out_offset + float(b[i] - v_start), out_offset + float(b[i + 1] - v_start)) for i in range(m)]


def rencana_audio(adegan, vo=None, tail=0.8, projdir=""):
    """Buat jadwal lengkap termasuk jeda VO otomatis ketika ada adegan video bersuara ('jeda_vo': true)."""
    n = len(adegan)
    if n == 0:
        return {"ts": [], "total": 0.0, "vo_segs": [], "clip_segs": []}

    if not vo:
        ts, t = [], 0.0
        clip_segs = []
        for sc in adegan:
            if "mulai" in sc:
                t = float(sc["mulai"])
            vp = _resolve(sc.get("video"), projdir)
            if sc.get("jeda_vo") and vp and os.path.exists(vp):
                cd = durasi(vp)
                d = min(float(sc.get("durasi", cd)), cd) if "durasi" in sc else cd
                clip_segs.append((t, vp, 0.0, d, float(sc.get("vol_video", 1.0))))
            else:
                words = len(re.sub(r"\[[^\]]*\]", "", sc.get("narasi") or "").split())
                d = float(sc.get("durasi", max(2.5, words / 2.6 + 0.7)))
            ts.append([t, t + d])
            t += d
        for i in range(n - 1):
            ts[i][1] = max(ts[i][0] + 0.4, ts[i + 1][0])
            ts[i + 1][0] = ts[i][1]
        return {"ts": [tuple(x) for x in ts], "total": ts[-1][1], "vo_segs": [], "clip_segs": clip_segs}

    D = durasi(vo)
    sil = jeda(vo)
    lead = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    end_speech = sil[-1][0] if sil and sil[-1][1] >= D - 0.05 else D
    if end_speech <= lead + 0.2:
        lead, end_speech = 0.0, D
    mids = [(s + e) / 2 for s, e in sil if lead < (s + e) / 2 < end_speech]

    # Kelompokkan adegan narasi dan adegan jeda_vo
    has_pause = any(bool(sc.get("jeda_vo")) for sc in adegan)
    if not has_pause:
        ts = _sub_jadwal(adegan, 0.0, D + tail, mids, 0.0)
        return {
            "ts": ts,
            "total": D + tail,
            "vo_segs": [(0.0, 0.0, D)],
            "clip_segs": [],
        }

    # Bagi durasi VO di antara segmen sebelum & sesudah klip video
    nar_indices = [i for i, sc in enumerate(adegan) if not sc.get("jeda_vo")]
    total_w = sum(_bobot(adegan[i]) for i in nar_indices) or 1

    # Hitung titik potong VO untuk tiap grup narasi
    segments = []  # ("vo", [idx...], v_start, v_end) atau ("clip", idx, clip_dur, path)
    cur_grp = []
    acc_w = 0.0
    prev_v = 0.0

    for idx, sc in enumerate(adegan):
        if sc.get("jeda_vo"):
            if cur_grp:
                target = lead + (end_speech - lead) * (acc_w / total_w)
                cand = [x for x in mids if abs(x - target) < 2.5 and x > prev_v + 0.8 and x < end_speech - 0.4]
                split_v = min(cand, key=lambda x: abs(x - target)) if cand else max(prev_v + 0.8, min(target, end_speech - 0.4))
                segments.append(("vo", cur_grp, prev_v, split_v))
                prev_v = split_v
                cur_grp = []
            vp = _resolve(sc.get("video"), projdir)
            if vp and os.path.exists(vp):
                cd = durasi(vp)
                d = min(float(sc.get("durasi", cd)), cd) if "durasi" in sc else cd
            else:
                d = float(sc.get("durasi", 4.0))
            segments.append(("clip", idx, d, vp, float(sc.get("vol_video", 1.0))))
        else:
            cur_grp.append(idx)
            acc_w += _bobot(sc)

    if cur_grp:
        segments.append(("vo", cur_grp, prev_v, D))

    ts = [None] * n
    vo_segs = []
    clip_segs = []
    out_t = 0.0
    for si, seg in enumerate(segments):
        if seg[0] == "vo":
            _, grp, vs, ve = seg
            is_last = (si == len(segments) - 1)
            extra = tail if is_last else 0.0
            sub = _sub_jadwal([adegan[i] for i in grp], vs, ve + extra, mids, out_t)
            for idx, ab in zip(grp, sub):
                ts[idx] = ab
            vo_segs.append((out_t, vs, ve))
            out_t += (ve - vs) + extra
        else:
            _, idx, cd, vp, vol = seg
            ts[idx] = (out_t, out_t + cd)
            if vp:
                clip_segs.append((out_t, vp, 0.0, cd, vol))
            out_t += cd

    if segments and segments[-1][0] == "clip":
        idx = segments[-1][1]
        ts[idx] = (ts[idx][0], ts[idx][1] + tail)
        out_t += tail

    return {"ts": ts, "total": out_t, "vo_segs": vo_segs, "clip_segs": clip_segs}


def jadwal(adegan, vo=None, tail=0.8, projdir=""):
    p = rencana_audio(adegan, vo, tail=tail, projdir=projdir)
    return p["ts"], p["total"]


def levels(vo, fps, total, plan=None):
    """Tingkat buka mulut per frame (0..3); otomatis diam saat jeda_vo."""
    sr = 16000
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", vo, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True
    ).stdout
    x_src = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    N = int(np.ceil(total * fps))

    if plan and plan.get("vo_segs"):
        x = np.zeros(int(np.ceil(total * sr)) + sr, np.float32)
        for out_s, in_s, in_e in plan["vo_segs"]:
            a0, a1 = int(in_s * sr), min(len(x_src), int(in_e * sr))
            b0 = int(out_s * sr)
            ln = max(0, a1 - a0)
            if ln > 0 and b0 < len(x):
                x[b0:b0 + ln] = x_src[a0:a0 + min(ln, len(x) - b0)]
    else:
        x = x_src

    hop = sr / fps
    rms = np.zeros(N, np.float32)
    for i in range(N):
        a = int(i * hop)
        seg = x[a:a + int(hop)]
        if len(seg):
            rms[i] = np.sqrt(np.mean(seg * seg))
    p = np.percentile(rms[rms > 0], 95) if np.any(rms > 0) else 1.0
    r = rms / max(p, 1e-6)
    lv = np.zeros(N, np.int8)
    lv[r > 0.18] = 1
    lv[r > 0.42] = 2
    lv[r > 0.7] = 3
    return lv