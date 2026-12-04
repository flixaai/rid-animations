# Format proyek.json & tipe adegan (Berita TV BLACKER + Presenter Hijab)

```json
{
  "judul": "Judul Video Berita",
  "channel": "BLACKER",
  "ukuran": [1920, 1080],
  "fps": 30,
  "vo": "input/vo.mp3",
  "musik": "auto",
  "vol_musik": 0.16,
  "bpm": 112,
  "sfx": true,
  "hijab": "auto",
  "latar": "auto",
  "badge": "TERKINI",
  "ticker": "BLACKER — MENYAJIKAN INFORMASI AKTUAL, CEPAT, DAN TERPERCAYA",
  "adegan": [ { ... }, { ... } ]
}
```

## Field umum (semua tipe)

| field | isi |
|---|---|
| `tipe` | `headline`, `berita`, `angka`, `daftar`, `kutipan`, `banding`, `ikon_grid`, `penutup` |
| `narasi` | **teks VO persis** yang diucapkan pada adegan ini (tanpa tag ElevenLabs). |
| `anchor` | `true` / `false` — tampilkan presenter wanita berhijab ber-lipsync di balik meja berita (atau PiP jika ada foto/video). |
| `posisi` | `"kiri"` / `"kanan"` — selang-seling sisi presenter antar adegan agar dinamis. |
| `hijab` | (opsional) `"auto"` (acak per video agar terhindar dari konten berulang), atau `hijau_emerald`, `hijau_sage`, `hijau_olive`, `maroon`, `milo`, `biru_slate`, `dusty_rose`, `ungu_plum`. |
| `ekspresi` | `serius` (default), `tegas`, `senyum`, `senang`, `kaget`, `mikir`, `sedih`. |
| `pose` | `siaran`, `tunjuk_samping`, `tunjuk_atas`, `mikir`, `lambai`, `diam`. |
| `headline` | (opsional) headline kuning/putih besar di bagian bawah layar (maks ±10 kata). Badge `TERKINI` otomatis muncul tepat di atas headline ini. |
| `sub_headline` | (opsional) ganti teks `"TERKINI"` di atas headline bawah (mis. `"SOROT"`, `"FAKTA"`). |
| `foto` | (opsional) path gambar `.jpg/.png`. Foto potret/kotak otomatis dibingkai di atas latar blur 16:9 agar wajah tidak terpotong. |
| `gaya_foto` | (opsional) `"auto"` atau `"bingkai"` (paksa bingkai + latar blur). |
| `sorot` | (opsional, jika pakai `foto`) lingkaran sorot merah: `{"x": 0.35, "y": 0.45, "r": 0.16}`. |
| `video` | (opsional) path klip `.mp4/.mov` (di-scale/crop & dibisukan otomatis di bawah VO). |
| `ikon` | nama ikon bawaan (36 ikon) **atau path gambar ikon kustom** buatan per topik, mis. `"input/ikon_topik.png"`. |
| `latar` | `"auto"` (bervariasi per topik), `berita`, `studio`, `hukum`, `ekonomi`, `internasional`, `viral`, `merah`, `abu_gelap`. |
| `mulai` | (opsional) paksa detik mulai adegan — untuk koreksi sinkron manual. |
| `durasi` | (opsional, hanya tanpa VO) lama adegan dalam detik. |

**Catatan HUD:** Pojok kanan atas hanya menampilkan logo transparan **`BLACKER`** dengan animasi kilau cahaya putih. Pojok kiri atas bersih; badge `TERKINI` tampil di bar bawah di atas headline. Tidak memakai teks `SUMBER`.

## Daftar ikon bawaan (36 ikon)
`koin, celengan, tanaman, troli, kardus_turun, uang_naik, roti, bbm, susu, grafik, centang, dompet, rumah, lampu, jam, buku, tameng, bintang, hp, keranjang, seru, tanya, silang, orang, hati, kalender, toko, target, mikrofon, koran, dunia, gedung, palu_hukum, lokasi, kamera, megafon`