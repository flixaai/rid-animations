# Menulis naskah berita & memecah jadi adegan

## Pola berita TV (5W+1H) & Pacing Anti Bosan

1. **Hook / Headline Utama** (`headline`) — 1–2 kalimat inti. 3–6 dtk.
2. **Konteks / Fakta** (`berita`) — ringkasan peristiwa atau foto/klip berita. 4–6 dtk.
3. **Angka / Data Kunci** (`angka` atau `banding`) — nominal, persentase, jumlah pihak. 4–6 dtk.
4. **Kronologi / Fakta Rinci** (`daftar` atau `ikon_grid`) — 2–4 poin ringkas. 4–7 dtk.
5. **Tanggapan / Kutipan** (`kutipan`) — pernyataan resmi (atau klip `video` dengan `jeda_vo: true`). 4–7 dtk.
6. **Penutup & CTA** (`penutup`) — cukup **1 adegan singkat** (5–8 dtk) berisi ajakan subscribe/like/komentar `BLACKER JEMBER`.

## Aturan ketat agar penonton betah & aman monetisasi

- **Dilarang diam lama di satu tampilan (>7 detik) pada adegan teks/ikon!** Jika satu paragraf panjang berdurasi 12–20 detik, **pecah menjadi 2–4 adegan pendek** (masing-masing 4–6 detik) dengan tipe & posisi presenter yang berganti-ganti (`berita` → `daftar` → `angka` → `kutipan`).
- **Jika user mengunggah klip video yang sudah dipotong (mis. 20–45 detik):** Jangan dipangkas paksa di tengah kata—biarkan `durasi` kosong agar diputar penuh dengan `jeda_vo: true`. Pastikan total durasi narasi VO milik user tetap mendominasi (minimal ~65–70% dari total video) agar aman dari *Reused Content*.
- **Teks layar = ringkasan padat**, bukan salinan seluruh paragraf panjang.
  - Headline bawah: maks 6–10 kata huruf kapital.
  - Item `daftar` / `ikon_grid`: maks 6–9 kata per item, dan wajib pakai kata dari `narasi` adegan itu.
- **Klip / foto bebas tertutup teks:** Adegan berfoto/video hanya menampilkan bingkai media + headline bawah + PiP opsional.