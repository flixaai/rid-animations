# Menulis naskah berita & memecah jadi adegan

## Pola berita TV (5W+1H)

1. **Hook / Headline Utama** (`headline`) — inti berita paling penting dalam 1–2 kalimat. 3–6 dtk.
2. **Konteks / Apa yang Terjadi** (`berita`) — ringkasan peristiwa utama (atau foto/klip bila ada). 5–8 dtk.
3. **Angka / Data Kunci** (`angka` atau `banding`) — nominal, persentase, jumlah korban/dampak. 4–6 dtk.
4. **Kronologi / Fakta Rinci** (`daftar` atau `ikon_grid`) — 3 poin ringkas. 6–8 dtk.
5. **Tanggapan / Kutipan** (`kutipan`) — pernyataan resmi atau kesimpulan analisis. 4–7 dtk.
6. **Penutup & CTA** (`penutup`) — ajakan singkat mengikuti update `BLACKER JEMBER`. 3–5 dtk.

Hindari tipe adegan yang sama persis berturut-turut bila tidak memakai foto/video berbeda.

## Aturan naskah & teks layar berita

- Bahasa Indonesia jurnalistik lugas, jelas, dan mudah didengar (±2,5 kata/detik).
- Durasi ideal 45 detik – 5 menit.
- **Headline bawah (`headline`)**: maksimal 6–10 kata, padat, huruf kapital, langsung ke inti.
- **Teks kartu (`teks`)**: ringkasan inti kalimat narasi (maks ±14 kata per kartu, ±7 kata per baris `daftar`). Jangan menyalin satu paragraf penuh ke layar.
- Fakta, angka, dan nama sumber harus sesuai dengan naskah/materi user.

## Memecah VO + naskah dari ElevenLabs / Google AI Studio

- User biasanya mengunggah file suara VO + menempelkan teks naskah yang dipakai untuk generate VO tersebut.
- Tag ElevenLabs (`[short pause]`, `[excited]`, dll.) dibuang otomatis oleh `proyek_baru.py`.
- Bagi naskah per kalimat/gagasan → satu adegan per gagasan (3–8 dtk).
- `narasi` tiap adegan = potongan teks naskah persis dan berurutan (gabungan seluruh `narasi` = seluruh naskah, tanpa hilang atau dobel).
- Untuk `daftar`/`ikon_grid`, tulis kata pada item memakai kata yang benar-benar ada di `narasi` adegan tersebut agar kemunculannya tepat saat diucapkan.