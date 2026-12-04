# -*- coding: utf-8 -*-
"""
audio.py - musik berita + SFX + jeda VO saat klip video diputar + ducking + verifikasi.
"""
import os, sys, json, re, argparse, subprocess, wave
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timing

SR = 44100


def _env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(1e-4, a)) * np.exp(-t / max(1e-4, d))


def musik_berita(total, bpm=112, seed=2):
    rng = np.random.default_rng(seed)
    n = int((total + 1.5) * SR)
    out = np.zeros(n, np.float32)
    beat = 60.0 / bpm
    chords = [[50, 57, 62], [46, 53, 58], [48, 55, 60], [45, 52, 57]]
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12.0)

    bar = 0
    t = 0.0
    while t < total:
        ch = chords[bar % 4]
        for k in range(16):
            tt = t + k * (beat / 4.0)
            if tt >= total:
                break
            a = int(tt * SR)
            if k % 2 == 0:
                m = ch[0] if k in (0, 6, 12) else ch[1]
                ln = int(0.24 * SR)
                tb = np.arange(ln) / SR
                s = (np.sin(2 * np.pi * hz(m - 12) * tb) + 0.3 * np.sin(2 * np.pi * hz(m) * tb))
                s *= _env(ln, 0.005, 0.11) * (0.48 if k % 4 == 0 else 0.25)
                out[a:a + ln] += s[:max(0, n - a)]
            ln_t = int(0.035 * SR)
            tk = rng.standard_normal(ln_t) * _env(ln_t, 0.001, 0.01) * (0.09 if k % 4 == 0 else 0.04)
            out[a:a + ln_t] += tk[:max(0, n - a)]
        a0 = int(t * SR)
        ln_p = int(beat * 4.0 * SR)
        tp = np.arange(ln_p) / SR
        pad = sum(np.sin(2 * np.pi * hz(m + 12) * tp) for m in ch) / len(ch)
        pad *= np.sin(np.pi * tp / (beat * 4.0)) * 0.22
        out[a0:a0 + ln_p] += pad[:max(0, n - a0)]
        t += beat * 4.0
        bar += 1

    out = out[:max(1, int(total * SR))]
    fade_out = max(1, int(min(2.0, total / 4) * SR))
    fade_in = max(1, int(min(0.3, total / 4) * SR))
    out[-fade_out:] *= np.linspace(1, 0, fade_out)
    out[:fade_in] *= np.linspace(0, 1, fade_in)
    return out / (np.abs(out).max() + 1e-6) * 0.78


def marimba(f, dur, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
    return s * _env(n, 0.003, 0.28) * vel


def musik_ceria(total, bpm=100, seed=1):
    rng = np.random.default_rng(seed)
    n = int((total + 1) * SR)
    out = np.zeros(n, np.float32)
    beat = 60 / bpm
    chords = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    pat = [0, 1, 2, 1, 0, 2, 1, 2]
    bar = 0
    t = 0.0
    while t < total:
        ch = chords[bar % 4]
        for k in range(8):
            tt = t + k * beat / 2
            if tt >= total:
                break
            m = ch[pat[k]] + 12 + (12 if (bar % 8 >= 4 and k in (3, 7)) else 0)
            s = marimba(hz(m), 0.6, 0.35 if k % 2 else 0.5)
            a = int(tt * SR)
            out[a:a + len(s)] += s[:max(0, n - a)]
            if k % 2 == 1:
                ln = int(0.05 * SR)
                sh = rng.standard_normal(ln) * _env(ln, 0.002, 0.015) * 0.06
                out[a:a + ln] += sh[:max(0, n - a)]
        t += beat * 4
        bar += 1
    out = out[:max(1, int(total * SR))]
    fade_out = max(1, int(min(2.0, total / 4) * SR))
    fade_in = max(1, int(min(0.3, total / 4) * SR))
    out[-fade_out:] *= np.linspace(1, 0, fade_out)
    out[:fade_in] *= np.linspace(0, 1, fade_in)
    return out / (np.abs(out).max() + 1e-6) * 0.8


def sfx(kind):
    if kind == "pop":
        n = int(0.07 * SR)
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * 420 * t) * _env(n, 0.002, 0.022) * 0.45
    if kind == "ding":
        n = int(0.45 * SR)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 880 * t) + 0.45 * np.sin(2 * np.pi * 1320 * t)) * _env(n, 0.003, 0.14) * 0.35
    if kind == "naik":
        n = int(0.32 * SR)
        t = np.arange(n) / SR
        f = 320 + 520 * (t / max(1e-4, t[-1])) ** 1.5
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / max(1e-4, t[-1])) * 0.35
    if kind == "whoosh":
        n = int(0.28 * SR)
        rng = np.random.default_rng(3)
        x = rng.standard_normal(n)
        x = np.convolve(x, np.ones(22) / 22, "same")
        return x * np.sin(np.pi * np.arange(n) / n) ** 2 * 1.1
    return np.zeros(1)


def _decode_stereo(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True
    ).stdout
    if not raw:
        return np.zeros((0, 2), np.float32)
    return (np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def _fade_edges(seg, ms=18):
    if len(seg) < 4:
        return seg
    k = min(len(seg) // 2, int(SR * ms / 1000))
    if k > 0:
        w = np.linspace(0.0, 1.0, k, dtype=np.float32)[:, None]
        seg[:k] *= w
        seg[-k:] *= w[::-1]
    return seg


def _build_speech_track(total, vo, plan):
    """Rakit track ucapan (VO terjeda rapi + suara asli klip video yang disetarakan volumenya)."""
    n_tot = int(np.ceil(total * SR))
    buf = np.zeros((n_tot, 2), np.float32)
    vo_rms = 0.08
    if vo and plan.get("vo_segs"):
        src = _decode_stereo(vo)
        nz = np.abs(src) > 0.01
        if np.any(nz):
            vo_rms = float(np.sqrt(np.mean(src[nz] ** 2)))
        for out_s, in_s, in_e in plan["vo_segs"]:
            a0, a1 = int(in_s * SR), min(len(src), int(in_e * SR))
            b0 = int(out_s * SR)
            if a1 > a0 and b0 < n_tot:
                seg = _fade_edges(src[a0:a1].copy(), 18)
                ln = min(len(seg), n_tot - b0)
                buf[b0:b0 + ln] += seg[:ln]

    for out_s, cpath, c_in, c_dur, vol in plan.get("clip_segs", []):
        if not cpath or not os.path.exists(cpath):
            continue
        csrc = _decode_stereo(cpath)
        if len(csrc) == 0:
            continue
        a0 = int(c_in * SR)
        a1 = min(len(csrc), int((c_in + c_dur) * SR))
        b0 = int(out_s * SR)
        if a1 > a0 and b0 < n_tot:
            seg = _fade_edges(csrc[a0:a1].copy(), 25)
            nz = np.abs(seg) > 0.01
            if np.any(nz):
                c_rms = float(np.sqrt(np.mean(seg[nz] ** 2)))
                gain = min(3.0, max(0.3, vo_rms / max(c_rms, 1e-4))) * vol
                seg = np.clip(seg * gain, -0.95, 0.95)
            ln = min(len(seg), n_tot - b0)
            buf[b0:b0 + ln] += seg[:ln]
    return buf


def tulis_wav(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], 1) if x.ndim == 1 else x
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def probe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames",
         "-of", "json", path],
        capture_output=True, text=True
    ).stdout
    return json.loads(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proyek")
    ap.add_argument("--musik", default=None)
    ap.add_argument("--vol-musik", type=float, default=None)
    ap.add_argument("--tanpa-sfx", action="store_true")
    a = ap.parse_args()

    pd = os.path.abspath(a.proyek)
    out = os.path.join(pd, "out")
    with open(os.path.join(pd, "proyek.json"), encoding="utf-8") as f:
        proj = json.load(f)
    with open(os.path.join(out, "timeline.json"), encoding="utf-8") as f:
        tl = json.load(f)

    total = float(tl["durasi"])
    vo = tl["vo"]
    plan = tl.get("plan") or timing.rencana_audio(proj["adegan"], vo, projdir=pd)
    has_speech = bool(vo or plan.get("clip_segs"))

    mus = a.musik or proj.get("musik", "auto")
    vm = a.vol_musik if a.vol_musik is not None else float(proj.get("vol_musik", 0.16 if has_speech else 0.35))

    mpath = None
    if mus and mus != "none":
        mpath = os.path.join(out, "musik.wav")
        if mus in ("auto", "berita"):
            tulis_wav(mpath, musik_berita(total, bpm=int(proj.get("bpm", 112))))
        elif mus == "ceria":
            tulis_wav(mpath, musik_ceria(total, bpm=int(proj.get("bpm", 100))))
        else:
            src = mus if os.path.isabs(mus) else os.path.join(pd, mus)
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", src, "-t", f"{total:.3f}",
                 "-af", f"afade=t=out:st={max(0, total-2):.3f}:d=2", "-ar", str(SR), "-ac", "2", mpath],
                check=True
            )

    spath = os.path.join(out, "sfx.wav")
    track = np.zeros(int(total * SR) + SR, np.float32)
    if not a.tanpa_sfx and proj.get("sfx", True):
        last = {}
        with open(os.path.join(out, "events.json"), encoding="utf-8") as f:
            events = json.load(f)
        for t, k in events:
            if t - last.get(k, -9) < 0.12:
                continue
            last[k] = t
            s = sfx(k)
            i = int(t * SR)
            track[i:i + len(s)] += s[:max(0, len(track) - i)]
    tulis_wav(spath, track[:int(total * SR)] * 0.45)

    vopath = None
    if has_speech:
        vopath = os.path.join(out, "speech.wav")
        tulis_wav(vopath, _build_speech_track(total, vo, plan))

    ins = ["-i", os.path.join(out, "video_bisu.mp4")]
    fl = []
    mixes = []
    idx = 1
    if vopath:
        ins += ["-i", vopath]
        fl.append(f"[{idx}:a]aresample={SR},aformat=channel_layouts=stereo,apad=whole_dur={total:.3f},asplit=2[vo][key]")
        idx += 1
    if mpath:
        ins += ["-i", mpath]
        if vopath:
            fl.append(f"[{idx}:a]volume={vm}[m0]")
            fl.append("[m0][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[mus]")
        else:
            fl.append(f"[{idx}:a]volume={vm}[mus]")
        mixes.append("[mus]")
        idx += 1
    ins += ["-i", spath]
    fl.append(f"[{idx}:a]volume=0.5[sx]")
    mixes.append("[sx]")
    if vopath:
        mixes = ["[vo]"] + mixes
    fl.append("".join(mixes) + f"amix=inputs={len(mixes)}:normalize=0:duration=first,atrim=0:{total:.3f},loudnorm=I=-16:TP=-1.5:LRA=11,aresample={SR}[a]")

    base = re.sub(r"[^A-Za-z0-9_-]+", "-", proj.get("judul", "video")).strip("-") or "video"
    v = 1
    while os.path.exists(os.path.join(out, f"{base}_v{v}.mp4")):
        v += 1
    dst = os.path.join(out, f"{base}_v{v}.mp4")

    cmd = [
        "ffmpeg", "-y", "-v", "error", *ins,
        "-filter_complex", ";".join(fl),
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-t", f"{total:.3f}", "-movflags", "+faststart", dst
    ]
    subprocess.run(cmd, check=True)

    info = probe(dst)
    dur = float(info["format"]["duration"])
    vs = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    au = [s for s in info["streams"] if s["codec_type"] == "audio"]
    ok = abs(dur - total) < 0.25 and vs["codec_name"] == "h264" and au and au[0]["codec_name"] == "aac"
    if vo:
        ok = ok and dur + 0.05 >= timing.durasi(vo)

    print(f"{'FINAL OK' if ok else 'FINAL PERIKSA'} {dst}")
    if os.path.isdir("/mnt/user-data/outputs"):
        import shutil
        shutil.copy(dst, "/mnt/user-data/outputs/")
        print("DELIVER", os.path.join("/mnt/user-data/outputs", os.path.basename(dst)))
    print(
        f"  durasi {dur:.2f} dtk | {vs['width']}x{vs['height']} {vs['r_frame_rate']} | "
        f"frame {vs.get('nb_frames')} | video {vs['codec_name']} | audio {au[0]['codec_name'] if au else '-'}"
        + (" | VO utuh" if vo else " | TANPA VO (draf)")
    )


if __name__ == "__main__":
    main()