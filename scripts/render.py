# -*- coding: utf-8 -*-
"""
render.py - render video bisu (chunk 10 dtk + resume + lipsync + transisi TV + checkpoint.zip).
"""
import os, sys, json, math, time, glob, hashlib, zipfile, shutil, subprocess, argparse
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import rid2d as R
import timing
from scenes import Scene, TR


def muat(projdir):
    with open(os.path.join(projdir, "proyek.json"), encoding="utf-8") as f:
        proj = json.load(f)
    W, H = proj.get("ukuran", [1920, 1080])
    fps = int(proj.get("fps", 30))
    vo = proj.get("vo")
    vo = os.path.join(projdir, vo) if vo and not os.path.isabs(vo) else vo
    if vo and not os.path.exists(vo):
        sys.exit(f"[GAGAL] file VO tidak ditemukan: {vo}")
    plan = timing.rencana_audio(proj["adegan"], vo, projdir=projdir)
    return proj, W, H, fps, vo, plan


class Film:
    def __init__(self, projdir, still_mode=False):
        self.proj, self.W, self.H, self.fps, self.vo, self.plan = muat(projdir)
        self.ts, self.total = self.plan["ts"], self.plan["total"]
        self.lv = timing.levels(self.vo, self.fps, self.total, plan=self.plan) if (self.vo and not still_mode) else None
        judul = self.proj.get("judul", "berita")
        gcfg = {
            "channel": self.proj.get("channel", "BLACKER JEMBER"),
            "ticker": self.proj.get("ticker"),
            "badge": self.proj.get("badge", "TERKINI"),
            "hijab_resolved": R.pilih_palet_hijab(judul, self.proj.get("hijab", "auto")),
            "latar_resolved": R.pilih_latar_tema(judul, self.proj.get("latar", "auto")),
        }
        self.scenes = [
            Scene(
                dict(sc), self.W, self.H, a, b, self.fps,
                projdir=projdir, global_cfg=gcfg, still_mode=still_mode,
                levels=self.lv, sim_talk=(self.vo is None)
            )
            for sc, (a, b) in zip(self.proj["adegan"], self.ts)
        ]
        self.N = int(math.ceil(self.total * self.fps))

    def frame(self, f):
        f = max(0, min(self.N - 1, int(f)))
        T = f / self.fps
        i = 0
        while i + 1 < len(self.scenes) and T >= self.scenes[i + 1].start:
            i += 1
        sc = self.scenes[i]
        img = sc.frame(T - sc.start, f)
        if i > 0 and T - sc.start < TR:
            pv = self.scenes[i - 1]
            a = (T - sc.start) / TR
            s_a = a * a * (3 - 2 * a)
            prev_img = pv.frame(T - pv.start, f)
            if i % 3 == 1:
                dx = int((1.0 - R.ease_out(a)) * self.W * 0.22)
                out = prev_img.copy()
                out.paste(img, (dx, 0))
                img = Image.blend(prev_img, out, s_a)
            else:
                img = Image.blend(prev_img, img, s_a)
        return img


_FILM = None


def _init(projdir):
    global _FILM
    _FILM = Film(projdir, still_mode=False)


def _chunk_ok(path, expected_frames):
    if not os.path.exists(path) or os.path.getsize(path) < 1024:
        return False
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path],
        capture_output=True, text=True
    )
    try:
        return r.returncode == 0 and int(r.stdout.strip()) == expected_frames
    except ValueError:
        return False


def _chunk(args):
    a, b, path = args
    expected = b - a
    if _chunk_ok(path, expected):
        return path, expected, True

    tmp = path + ".tmp.mp4"
    F = _FILM
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{F.W}x{F.H}", "-r", str(F.fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-r", str(F.fps), tmp
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for f in range(a, b):
            p.stdin.write(F.frame(f).convert("RGB").tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode("utf-8", errors="ignore")
    rc = p.wait()
    if rc != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(f"ffmpeg gagal di chunk {os.path.basename(path)}: {err}")
    os.replace(tmp, path)
    return path, expected, False


def _pack_checkpoint(projdir, dst):
    out = os.path.join(projdir, "out")
    if dst == "auto":
        dst = os.path.join(out, "checkpoint.zip")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in ("proyek.json", os.path.join("out", "work", ".sig")):
            fp = os.path.join(projdir, rel)
            if os.path.exists(fp):
                zf.write(fp, rel)
        inp = os.path.join(projdir, "input")
        if os.path.isdir(inp):
            for root, _, files in os.walk(inp):
                for fn in files:
                    fp = os.path.join(root, fn)
                    zf.write(fp, os.path.relpath(fp, projdir))
        for cp in sorted(glob.glob(os.path.join(projdir, "out", "work", "c*.mp4"))):
            zf.write(cp, os.path.relpath(cp, projdir))
    print("CHECKPOINT", dst)
    if os.path.isdir("/mnt/user-data/outputs"):
        shutil.copy(dst, "/mnt/user-data/outputs/")
        print("DELIVER", os.path.join("/mnt/user-data/outputs", os.path.basename(dst)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proyek")
    ap.add_argument("--stills")
    ap.add_argument("--jobs", type=int, default=max(1, min(8, os.cpu_count() or 1)))
    ap.add_argument("--max-chunks", type=int, default=0)
    ap.add_argument("--pack-checkpoint", default=None)
    a = ap.parse_args()
    projdir = os.path.abspath(a.proyek)
    out = os.path.join(projdir, "out")
    os.makedirs(out, exist_ok=True)

    if a.stills:
        F = Film(projdir, still_mode=True)
        if not F.scenes:
            sys.exit("[GAGAL] proyek.json belum memiliki adegan.")
        if a.stills == "auto":
            times = [min(s.end - 0.05, s.start + max(0.25, s.dur * 0.72)) for s in F.scenes]
        else:
            times = [float(x) for x in a.stills.split(",")]
        qc = os.path.join(out, "qc")
        os.makedirs(qc, exist_ok=True)
        ims = []
        for t in times:
            im = F.frame(int(round(t * F.fps))).convert("RGB")
            ims.append(im)
            im.save(os.path.join(qc, f"t{t:06.2f}.jpg"), quality=88)
        cols = 3 if F.W >= F.H else 4
        tw = 640 if F.W >= F.H else 360
        th = int(tw * F.H / F.W)
        rows = math.ceil(len(ims) / cols)
        sheet = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * th + (rows + 1) * 8), (20, 24, 36))
        for i, im in enumerate(ims):
            r, c = divmod(i, cols)
            sheet.paste(im.resize((tw, th), Image.LANCZOS), (8 + c * (tw + 8), 8 + r * (th + 8)))
        sheet.save(os.path.join(qc, "sheet.jpg"), quality=88)
        print("STILLS", os.path.join(qc, "sheet.jpg"))
        for idx, s in enumerate(F.scenes):
            ket = " (JEDA VO)" if s.s.get("jeda_vo") else ""
            print(f"  adegan {idx+1:2d} {s.s.get('tipe', 'berita'):10s} {s.start:6.2f}-{s.end:6.2f}{ket}")
        return

    t0 = time.time()
    F = Film(projdir, still_mode=False)
    if not F.scenes:
        sys.exit("[GAGAL] proyek.json belum memiliki adegan.")

    with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "durasi": F.total,
                "fps": F.fps,
                "ukuran": [F.W, F.H],
                "vo": F.vo,
                "plan": F.plan,
                "adegan": [{"tipe": s.s.get("tipe"), "mulai": round(s.start, 3), "selesai": round(s.end, 3)} for s in F.scenes]
            },
            f, indent=1, ensure_ascii=False
        )
    ev = sorted(e for s in F.scenes for e in s.events())
    with open(os.path.join(out, "events.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f)

    wd = os.path.join(out, "work")
    os.makedirs(wd, exist_ok=True)
    sig = hashlib.sha256(json.dumps(F.proj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    sig_file = os.path.join(wd, ".sig")
    old_sig = open(sig_file, encoding="utf-8").read().strip() if os.path.exists(sig_file) else ""
    if old_sig != sig:
        for p in glob.glob(os.path.join(wd, "c*.mp4*")):
            os.remove(p)
        with open(sig_file, "w", encoding="utf-8") as f:
            f.write(sig)

    n_workers = max(1, a.jobs)
    chunk_frames = max(150, F.fps * 10)
    all_jobs = [
        (i, min(F.N, i + chunk_frames), os.path.join(wd, f"c{idx:03d}.mp4"))
        for idx, i in enumerate(range(0, F.N, chunk_frames))
    ]
    todo = [j for j in all_jobs if not _chunk_ok(j[2], j[1] - j[0])]
    if a.max_chunks > 0:
        todo = todo[:a.max_chunks]

    print(
        f"render {F.N} frame ({F.total:.1f} dtk) {F.W}x{F.H}@{F.fps} | "
        f"total {len(all_jobs)} bagian, tersisa {len(todo)} diproses ({n_workers} proses) ...",
        flush=True
    )
    del F

    if todo:
        with Pool(min(n_workers, len(todo)), initializer=_init, initargs=(projdir,)) as pool:
            for path, k, skipped in pool.imap_unordered(_chunk, todo):
                ket = "lanjut (sudah ada)" if skipped else "selesai"
                print(f"  {ket} {os.path.basename(path)} {k} frame", flush=True)

    remaining = [j for j in all_jobs if not _chunk_ok(j[2], j[1] - j[0])]
    if remaining:
        done_cnt = len(all_jobs) - len(remaining)
        print(f"BELUM_SELESAI {done_cnt}/{len(all_jobs)} bagian selesai.")
        if a.pack_checkpoint:
            _pack_checkpoint(projdir, a.pack_checkpoint)
        return

    lst = os.path.join(wd, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for j in all_jobs:
            safe_p = j[2].replace("'", "'\\''")
            f.write(f"file '{safe_p}'\n")
    dst = os.path.join(out, "video_bisu.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", dst], check=True)
    print(f"VIDEO_BISU {dst}  ({time.time()-t0:.0f} dtk)")
    if a.pack_checkpoint:
        _pack_checkpoint(projdir, a.pack_checkpoint)


if __name__ == "__main__":
    main()