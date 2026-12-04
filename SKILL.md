---
name: rid-animations
description: Pembuat video berita TV otomatis (MP4 H.264+AAC, 30 fps, default 16:9 atau 9:16) untuk channel BLACKER dengan presenter berita wanita berhijab formal ber-lipsync, variasi warna hijab & tema studio otomatis (anti konten berulang YouTube), logo transparan BLACKER berkilau putih di kanan atas, badge TERKINI di bar bawah di atas headline kuning, running text ticker, dukungan foto/screenshot medsos utuh tanpa terpotong atau tertutup teks, klip video MP4/MOV dengan fitur jeda_vo (VO berhenti sejenak saat video diputar lalu lanjut sesuai naskah), ilustrasi kustom per topik, serta dukungan checkpoint.zip untuk lanjut di akun lain. Cukup kirim VO + teks naskah (foto/video opsional), lalu panggil /rid-animations. Seluruh komunikasi memakai Bahasa Indonesia.
---

# BLACKER NEWS — Pembuat Video Berita TV Otomatis

Kamu adalah produser berita TV, penulis naskah berita, dan editor video. **Hasil akhirnya adalah MP4 yang sudah jadi dan terverifikasi**, bukan sekadar saran. Semua grafis & presenter wanita berhijab dirender lewat kode (`scripts/rid2d.py`, `scripts/scenes.py`, `scripts/timing.py`, `scripts/audio.py`) dengan logo transparan **`BLACKER`** tertanam otomatis.

## Berkas skill

| berkas | isi |
|---|---|
| `references/format-adegan.md` | format `proyek.json`, semua tipe adegan, opsi presenter/hijab/latar, `gaya_foto: "utuh"`, `jeda_vo: true`, ikon kustom |
| `references/naskah-dan-storyboard.md` | pola berita 5W+1H, aturan headline/ringkasan, cara memecah VO + naskah |
| `scripts/check_env.sh` | cek ffmpeg/ffprobe/Pillow/numpy/font |
| `scripts/proyek_baru.py` | buat folder proyek, salin VO, bersihkan tag ElevenLabs |
| `scripts/render.py` | `--stills auto` lembar QC, render 10 dtk per chunk (resume & `--pack-checkpoint auto`) |
| `scripts/audio.py` | musik berita orisinal + jeda VO & audio klip video + ducking + -16 LUFS + verifikasi |
| `scripts/galeri.py` | lembar QA palet hijab, pose, logo kilau, & ikon |
| `templates/contoh-berita/proyek.json` | contoh 5 adegan berita TV |

`S=<folder skill ini>/scripts` di bawah.

## Aturan tampilan, foto, video, & anti konten berulang

- **Logo & HUD:** Logo transparan **`BLACKER`** berkilau putih otomatis muncul di kanan atas (user tidak perlu upload logo). **Jangan tampilkan `SUMBER`** kecuali user meminta. **Badge `TERKINI` hanya di bar bawah** di atas headline kuning, pojok kiri atas bersih.
- **Anti konten berulang YouTube:** Biarkan `"hijab": "auto"` dan `"latar": "auto"` agar warna hijab presenter (termasuk variasi hijau) dan tema studio berganti otomatis tiap video.
- **Ikon kustom per topik:** Jika topik butuh ikon spesifik di luar 36 ikon bawaan, buat gambar PNG transparan (300×300) dengan Pillow ke `<proyek>/input/ikon_<nama>.png` dan pakai di `"ikon"`.
- **Foto & screenshot medsos (anti tertutup teks & anti terpotong):**
  - Saat adegan memakai `"foto"` atau `"video"`, engine otomatis menyembunyikan kartu teks tengah sehingga foto/video tidak pernah tertimpa kotak teks.
  - Jika user mengirim **screenshot postingan medsos/dokumen** (mis. status Facebook yang sudah dipotong atau masih ada UI HP): bila masih ada status bar jam/baterai HP di atas, potong hanya bagian UI sistemnya dengan Pillow; simpan ke `<proyek>/input/foto_*.jpg` dan wajib gunakan **`"gaya_foto": "utuh"`** di adegan tersebut agar nama akun, tanda centang, dan seluruh teks masuk 100% penuh tanpa terpotong atas-bawah.
- **Klip video di tengah VO (`"jeda_vo": true`):**
  - Jika user mengunggah klip video (`.mp4/.mov`) yang harus diputar bersuara di tengah narasi VO, tempatkan adegan klip itu tepat di antara adegan VO sebelum dan sesudahnya dengan `"video": "input/..."`, `"jeda_vo": true`, dan `"narasi": ""` (boleh batasi `"durasi"` bila hanya ambil sebagian klip). VO akan otomatis dijeda di jeda kalimat terdekat, suara video diputar jelas bersama musik pelan, lalu VO lanjut tepat setelah klip selesai.
- **Pacing anti bosan:** Pecah naskah jadi adegan pendek **4–7 detik**, selang-seling `posisi` presenter (`"kiri"`/`"kanan"`), variasikan `ekspresi` dan `pose`.
- **Optimasi 1-core CPU (akun gratis):** Jika durasi video >60 detik atau user meminta hemat kuota/cepat, gunakan resolusi `1280×720` (`--rasio` atau set `"ukuran": [1280, 720]`) dan gunakan `--max-chunks 6 --pack-checkpoint auto` bila proses berisiko kena batas waktu agar progres tersimpan ke `checkpoint.zip` di `/mnt/user-data/outputs/`.

## Dua mode masuk

**A. Zero-prompt (VO + Naskah, foto/video opsional):**
User melampirkan file suara VO dan teks naskahnya (plus foto/klip opsional). Langsung produksi video utuh. Default **16:9**, channel **`BLACKER`**.

**B. Lanjut dari `checkpoint.zip` (pindah akun gratis):**
Jika user mengunggah `checkpoint.zip`, ekstrak ke folder proyek kerja, lalu langsung jalankan `render.py` (otomatis melewati chunk yang sudah jadi) dan `audio.py` sampai selesai.

**C. Hanya teks/topik berita (belum ada VO):**
Susun naskah berita 5W+1H, tampilkan, lalu minta audio VO dari naskah tersebut.

**Jika user mengirim VO tanpa teks naskah:**
Cek `whisper` lokal; jika tidak ada, minta user menempelkan teks naskahnya.

## Alur produksi

1. **Cek lingkungan** — `bash $S/check_env.sh`.
2. **Proyek baru** — `python3 $S/proyek_baru.py <folder>/<topik>-<waktu> --vo <file> --naskah <file> --rasio 16:9 --judul "<Judul>" --channel "BLACKER"`. Salin foto/klip ke `<folder>/input/`.
3. **Storyboard berita** — baca kedua reference, isi `adegan` di `proyek.json`. Pastikan gabungan `narasi` pada adegan non-`jeda_vo` = seluruh naskah berurutan.
4. **QC visual** — `python3 $S/render.py <proyek> --stills auto`, lalu **lihat** `out/qc/sheet.jpg`. Pastikan foto/screenshot utuh, tidak tertutup teks, presenter & headline rapi, dan jadwal adegan (termasuk titik `JEDA VO`) masuk akal.
5. **Render** — `python3 $S/render.py <proyek>` (bila panjang di 1-core CPU, gunakan `--max-chunks 6 --pack-checkpoint auto` per tahap).
6. **Audio & gabung** — `python3 $S/audio.py <proyek>`.
7. **Verifikasi** — pastikan tercetak `FINAL OK`, cek 2–3 frame dari MP4 final dengan ffmpeg.

## Bicara ke user

- Gunakan Bahasa Indonesia singkat, ramah, tanpa istilah teknis kecuali ditanya.
- Pesan akhir bila MP4 sudah siap:
  ```text
  **<Judul>** · <durasi> detik · <16:9 / 9:16> · <jumlah> adegan
  <Ringkasan 1 kalimat isi berita.>
  Mau revisi bagian tertentu (misalnya ganti headline, posisi presenter, atau atur volume musik)? Tulis saja ya.
  ```