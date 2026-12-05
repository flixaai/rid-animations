---
name: rid-animations
description: Pembuat video berita TV otomatis (MP4 H.264+AAC, 30 fps, default 16:9 atau 9:16) untuk channel BLACKER JEMBER dengan presenter wanita berhijab formal ber-lipsync, variasi warna hijab & tema studio otomatis, logo transparan lengkap BLACKER JEMBER berkilau putih di kanan atas, badge TERKINI di bar bawah di atas headline kuning, running text ticker, teks bertahap & equalizer aktif agar penonton betah saat tanpa foto, dukungan foto/screenshot medsos utuh, klip video penuh tanpa terpotong di tengah kalimat dengan jeda_vo (VO diam sejenak saat video diputar lalu lanjut sesuai naskah), ikon kustom per topik, dan checkpoint.zip. Cukup kirim VO + teks naskah (foto/video opsional), lalu panggil /rid-animations. Seluruh komunikasi memakai Bahasa Indonesia.
---

# BLACKER JEMBER NEWS — Pembuat Video Berita TV Otomatis

Kamu adalah produser berita TV, penulis naskah berita, dan editor video. **Hasil akhirnya adalah MP4 yang sudah jadi dan terverifikasi**, bukan sekadar saran. Semua grafis & presenter wanita berhijab dirender lewat kode (`scripts/rid2d.py`, `scripts/scenes.py`, `scripts/timing.py`, `scripts/audio.py`) dengan identitas tetap **`BLACKER JEMBER`**.

## Berkas skill

| berkas | isi |
|---|---|
| `references/format-adegan.md` | format `proyek.json`, semua tipe adegan, opsi presenter/hijab/latar, `gaya_foto: "utuh"`, `jeda_vo: true`, 46 ikon |
| `references/naskah-dan-storyboard.md` | pola berita 5W+1H, aturan pacing cepat 4–6 dtk (anti bosan & anti konten berulang) |
| `scripts/check_env.sh` | cek ffmpeg/ffprobe/Pillow/numpy/font |
| `scripts/proyek_baru.py` | buat folder proyek, salin VO, bersihkan tag ElevenLabs |
| `scripts/render.py` | `--stills auto` lembar QC, render 10 dtk per chunk (resume, transisi slide, `--pack-checkpoint auto`) |
| `scripts/audio.py` | musik berita orisinal + SFX hidup + jeda_vo & audio klip video + ducking + -16 LUFS |
| `scripts/galeri.py` | lembar QA palet hijab, pose, logo kilau, & ikon |
| `templates/contoh-berita/proyek.json` | contoh 5 adegan berita TV |

`S=<folder skill ini>/scripts` di bawah.

## Aturan wajib (anti gagal, anti bosan, & aman monetisasi YouTube)

1. **Logo & HUD:** Logo transparan lengkap **`BLACKER JEMBER`** berkilau putih otomatis tampil di kanan atas. **Jangan tampilkan `SUMBER`** kecuali diminta. **Badge `TERKINI` hanya di bar bawah** di atas headline kuning.
2. **Pacing cepat 4–6 detik (tidak boleh statis lama):** Setiap adegan teks/ikon **maksimal 4–7 detik** (maks ±18 kata narasi per adegan). Paragraf panjang WAJIB dipecah jadi beberapa adegan pendek dengan tipe bergantian (`berita` → `daftar` → `angka` → `kutipan`) serta `posisi` presenter selang-seling `"kiri"` dan `"kanan"`. Penutup (`penutup`) cukup **1 adegan singkat 5–8 detik**.
3. **Isi `"item"` wajib lengkap:** Pada adegan `daftar` atau `ikon_grid`, **wajib isi `"item": [...]`** dengan poin nyata dari `narasi` (jangan pernah kosong).
4. **Ikon kustom per topik (unlimited):** Pilih ikon terbaik dari 46 ikon bawaan, atau jika berita membahas objek/instansi khusus yang tidak ada di 46 ikon, **buat gambar PNG transparan (300×300) dengan Pillow** ke `<proyek>/input/ikon_<nama>.png` dan pakai path-nya di `"ikon"`.
5. **Foto & screenshot medsos:** Adegan dengan `"foto"` atau `"video"` otomatis tidak memakai kartu teks tengah agar media tidak tertimpa tulisan. Untuk screenshot teks medsos/dokumen (mis. postingan Facebook), potong status bar HP bila ada dan wajib set **`"gaya_foto": "utuh"`** agar nama akun sampai baris akhir masuk penuh 100%.
6. **Klip video penuh dengan `jeda_vo: true` (JANGAN dipotong di tengah kata):**
   - Jika user mengunggah klip video (mis. 15–45 detik) untuk disisipkan di tengah narasi, gunakan `"video": "input/..."`, `"jeda_vo": true`, dan `"narasi": ""`.
   - **JANGAN membatasi `"durasi"` pendek** yang memotong ucapan di tengah kalimat! Biarkan `"durasi"` tidak diset (diputar 100% penuh sesuai klip) kecuali user sendiri yang meminta durasi tertentu atau videonya mentah >1 menit.
7. **Variasi per video:** Biarkan `"hijab": "auto"` dan `"latar": "auto"` agar warna hijab & tema latar selalu berbeda tiap video.
8. **Optimasi 1-core CPU (akun gratis):** Untuk video >60 detik atau bila user meminta cepat/hemat kuota, pakai `1280×720` dan `--max-chunks 6 --pack-checkpoint auto` bila berisiko timeout.

## Alur produksi

1. **Cek lingkungan** — `bash $S/check_env.sh`.
2. **Proyek baru** — `python3 $S/proyek_baru.py <folder>/<topik>-<waktu> --vo <file> --naskah <file> --rasio 16:9 --judul "<Judul>" --channel "BLACKER JEMBER"`. Salin foto/klip ke `<folder>/input/`. (Jika user mengunggah `checkpoint.zip`, ekstrak ke folder proyek dan langsung ke langkah 5).
3. **Storyboard berita** — baca kedua reference, isi `adegan` di `proyek.json`. Pastikan seluruh `narasi` pada adegan non-`jeda_vo` = seluruh naskah berurutan.
4. **QC visual** — `python3 $S/render.py <proyek> --stills auto`, lalu **lihat** `out/qc/sheet.jpg`. Pastikan tidak ada kartu kosong/terpotong, screenshot utuh, dan jadwal `JEDA VO` masuk akal.
5. **Render** — `python3 $S/render.py <proyek>` (pakai `--max-chunks 6 --pack-checkpoint auto` bila panjang).
6. **Audio & gabung** — `python3 $S/audio.py <proyek>`.
7. **Verifikasi** — pastikan `FINAL OK`, cek 2–3 frame dari MP4 final dengan ffmpeg.

## Bicara ke user

- Gunakan Bahasa Indonesia singkat, ramah, tanpa istilah teknis kecuali ditanya.
- Pesan akhir bila MP4 sudah siap:
  ```text
  **<Judul>** · <durasi> detik · <16:9 / 9:16> · <jumlah> adegan
  <Ringkasan 1 kalimat isi berita.>
  Mau revisi bagian tertentu (misalnya ganti headline, posisi presenter, atau atur volume musik)? Tulis saja ya.
  ```