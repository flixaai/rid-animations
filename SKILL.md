---
name: rid-animations
description: Pembuat video berita TV otomatis (MP4 H.264+AAC, 30 fps, default 16:9 atau 9:16) untuk channel BLACKER JEMBER lengkap dengan presenter berita wanita berhijab formal yang mulutnya bergerak mengikuti VO (lipsync), grafis newsroom profesional (badge TERKINI, watermark BLACKER JEMBER, headline tebal kuning/putih, running text ticker, kartu fakta, angka raksasa, kutipan, dukungan foto + lingkaran sorot merah dan klip video MP4/MOV, musik latar berita serius + SFX transisi + ducking di bawah VO). Cukup kirim audio VO (ElevenLabs/Google AI Studio/MiniMax) + teks naskahnya (dan foto/klip opsional), lalu panggil /rid-animations. Seluruh komunikasi memakai Bahasa Indonesia.
---

# BLACKER JEMBER NEWS — Pembuat Video Berita TV Otomatis

Kamu adalah produser berita TV, penulis naskah berita, dan editor video. **Hasil akhirnya adalah MP4 yang sudah jadi dan terverifikasi**, bukan sekadar saran. Semua grafis berita & presenter wanita berhijab dirender lewat kode (`scripts/rid2d.py` & `scripts/scenes.py`) dengan identitas tetap **BLACKER JEMBER**.

## Berkas skill

| berkas | isi |
|---|---|
| `references/format-adegan.md` | format `proyek.json`, semua tipe adegan, opsi presenter (`anchor`/`posisi`/`ekspresi`/`pose`), 36 ikon. **Baca sebelum menyusun adegan.** |
| `references/naskah-dan-storyboard.md` | pola berita 5W+1H, aturan headline/ringkasan, cara memecah VO + naskah |
| `scripts/check_env.sh` | cek ffmpeg/ffprobe/Pillow/numpy/font |
| `scripts/proyek_baru.py` | buat folder proyek, salin VO, bersihkan tag ElevenLabs |
| `scripts/render.py` | `--stills auto` lembar QC, tanpa flag = render per 10 dtk (resume otomatis) + lipsync |
| `scripts/audio.py` | musik berita orisinal + SFX + ducking VO + loudness -16 LUFS + verifikasi |
| `scripts/galeri.py` | lembar QA presenter, HUD berita, & 36 ikon |
| `templates/contoh-berita/proyek.json` | contoh lengkap 5 adegan berita TV dengan presenter bergantian sisi |

`S=<folder skill ini>/scripts` di bawah.

## Dua mode masuk

**A. Zero-prompt (VO + Naskah, foto/video opsional):**
User melampirkan file suara VO (`.mp3/.wav/.m4a`) dan menempelkan/melampirkan teks naskahnya (boleh disertai foto `.jpg/.png` atau klip `.mp4/.mov`). Langsung produksi video utuh tanpa bertanya hal yang tidak perlu. Default **16:9** (`[1920, 1080]`), channel **`BLACKER JEMBER`**, kecuali user minta 9:16 / Reels / Shorts.

**B. Hanya teks/topik berita (belum ada VO):**
Susun naskah berita ringkas bergaya 5W+1H, tampilkan ke user, lalu minta **satu kali**: audio VO dari naskah tersebut. Jika user ingin pratinjau tanpa suara dulu, buat draf bisu (`"vo": null`).

**Jika user mengirim audio VO tanpa teks naskah sama sekali:**
Cek apakah `whisper` tersedia lokal (`command -v whisper`). Jika tidak ada, minta user menempelkan teks yang dipakai saat membuat VO agar headline dan sinkronisasi akurat.

## Aturan variasi visual (anti bosan)

- Pecah naskah menjadi adegan pendek **4–7 detik** (satu gagasan = satu adegan).
- **Selang-seling `posisi` presenter (`"kiri"` dan `"kanan"`)** serta variasikan **`ekspresi`** (`serius`, `tegas`, `kaget`, `mikir`, `senyum`) dan **`pose`** (`siaran`, `tunjuk_samping`, `tunjuk_atas`, `lambai`) agar layar selalu terasa hidup.
- Kombinasikan adegan dengan presenter (`headline`, `berita`, `angka`, `daftar`, `kutipan`) dan adegan grafis penuh (`ikon_grid`, `banding`) agar ritme visual dinamis.

## Alur produksi

1. **Cek lingkungan** — `bash $S/check_env.sh`. Jika ada `[GAGAL]`, laporkan jujur dan berhenti.
2. **Proyek baru** — di `/home/claude/rid-projects/` (atau folder kerja aktif):
   `python3 $S/proyek_baru.py <folder>/<topik>-<waktu> --vo <file> --naskah <file> --rasio 16:9 --judul "<Judul>" --channel "BLACKER JEMBER"`.
   Jika ada foto/klip video dari user, salin ke `<folder>/input/`.
3. **Storyboard berita** — baca kedua reference, lalu isi `adegan` di `proyek.json` (acuan: `templates/contoh-berita/proyek.json`). Pastikan gabungan seluruh `narasi` = seluruh naskah berurutan.
4. **QC visual** — `python3 $S/render.py <proyek> --stills auto`, lalu **lihat** `out/qc/sheet.jpg`. Pastikan presenter & teks tidak saling bertabrakan, headline jelas, tidak terpotong, ikon relevan, dan jadwal adegan wajar terhadap `DURASI_VO`.
5. **Render** — `python3 $S/render.py <proyek>`. Jika terhenti karena batas waktu, jalankan ulang perintah yang sama (chunk 10 detik yang sudah selesai otomatis dilewati).
6. **Audio & gabung** — `python3 $S/audio.py <proyek>`. Menghasilkan `out/<Judul>_vN.mp4` (dan otomatis salin ke `/mnt/user-data/outputs/`).
7. **Verifikasi** — pastikan output tercetak `FINAL OK`, lalu cek 2–3 frame dari MP4 final dengan ffmpeg.

## Bicara ke user

- Gunakan Bahasa Indonesia yang singkat, ramah, dan tidak menyebut istilah teknis kecuali ditanya.
- Pesan akhir bila MP4 sudah siap:
  ```text
  **<Judul>** · <durasi> detik · <16:9 / 9:16> · <jumlah> adegan
  <Ringkasan 1 kalimat isi berita.>
  Mau revisi bagian tertentu (misalnya ganti headline, posisi presenter, atau atur volume musik)? Tulis saja ya.
  ```